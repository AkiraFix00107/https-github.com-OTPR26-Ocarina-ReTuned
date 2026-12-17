// SPDX-License-Identifier: GPL-2.0-or-later
package org.triaevum.android;

import android.content.Context;
import android.util.AtomicFile;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.*;
import java.nio.channels.FileChannel;
import java.nio.channels.FileLock;
import java.nio.channels.OverlappingFileLockException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/** Persistent, user-accessible root shared by preparation, saves and native launch. */
final class PreparedGameStorage {
    private static final String MIGRATION_MARKER = ".prepared-game-storage-v1";

    static File root(Context context) throws IOException {
        File[] directories = context.getExternalMediaDirs();
        if (directories == null || directories.length == 0 || directories[0] == null)
            throw new IOException("App media storage is unavailable.");
        File root = directories[0].getCanonicalFile();
        if (!root.isDirectory() && !root.mkdirs())
            throw new IOException("Cannot create app media storage.");
        if (!root.canRead() || !root.canWrite())
            throw new IOException("App media storage is not accessible.");
        return root;
    }

    static File rootOrThrow(Context context) {
        try { return root(context); }
        catch (IOException error) { throw new IllegalStateException("Prepared game storage is unavailable.", error); }
    }

    static String[] runtimeArguments(Context context, String[] arguments) throws IOException {
        ArrayList<String> result = normalizeMediaPaths(context, arguments);
        int manifestIndex = argumentValueIndex(result, "--a32-process-manifest");
        if (manifestIndex >= 0)
            result.set(manifestIndex, processManifest(context, result.get(manifestIndex)).getAbsolutePath());
        int pluginCount = 0;
        for (int i = 0; i + 1 < result.size(); i++) {
            if ("--launch-profile".equals(result.get(i)))
                return runtimeProfileArguments(context, new File(result.get(i + 1)));
            if ("--title-plugin".equals(result.get(i))) {
                if (++pluginCount > 1) throw new IOException("The selected run has multiple native game modules.");
                File source = new File(result.get(i + 1));
                result.set(i + 1, stageTitlePlugin(context, rebaseManagedFile(context, source)).getAbsolutePath());
            }
        }
        return result.toArray(new String[0]);
    }

    static String[] runtimeProfileArguments(Context context, File profile) throws IOException {
        if (!profile.isFile() || profile.length() > 1024 * 1024)
            throw new IOException("The prepared launch profile is unavailable.");
        try {
            JSONObject data = new JSONObject(new String(Files.readAllBytes(profile.toPath()), StandardCharsets.UTF_8));
            JSONArray stored = data.getJSONArray("arguments");
            ArrayList<String> values = new ArrayList<>(stored.length());
            for (int i = 0; i < stored.length(); i++) values.add(stored.getString(i));
            ArrayList<String> arguments = normalizeMediaPaths(context, values.toArray(new String[0]));
            int manifestIndex = argumentValueIndex(arguments, "--a32-process-manifest");
            if (manifestIndex < 0)
                throw new IOException("The prepared launch profile has no process manifest.");
            File manifest = processManifest(context, arguments.get(manifestIndex));
            arguments.set(manifestIndex, manifest.getAbsolutePath());

            int pluginIndex = argumentValueIndex(arguments, "--title-plugin");
            File source = pluginIndex < 0
                ? new File(manifest.getParentFile(), "triaevum_title_aot.so")
                : rebaseManagedFile(context, new File(arguments.get(pluginIndex)));
            if (!source.isFile())
                throw new IOException("The prepared native game module is unavailable.");
            String stagedModule = stageTitlePlugin(context, source).getAbsolutePath();
            if (pluginIndex < 0) {
                arguments.add("--title-plugin");
                arguments.add(stagedModule);
            } else {
                arguments.set(pluginIndex, stagedModule);
            }

            File runtimeProfile = new File(new File(context.getFilesDir(), "native-runtime"), "native-launch.json");
            JSONArray rewritten = new JSONArray();
            for (String value : arguments) rewritten.put(value);
            data.put("arguments", rewritten);
            writeAtomic(runtimeProfile, data.toString().getBytes(StandardCharsets.UTF_8));
            return new String[]{"--launch-profile", runtimeProfile.getAbsolutePath()};
        } catch (org.json.JSONException error) {
            throw new IOException("The prepared launch profile is invalid.", error);
        }
    }

    private static ArrayList<String> normalizeMediaPaths(Context context, String[] source) throws IOException {
        ArrayList<String> arguments = new ArrayList<>(java.util.Arrays.asList(source));
        File root = root(context);
        setPathArgument(arguments, "--resource-root", root);
        setPathArgument(arguments, "--config", new File(root, "config/native-game.json"));
        setPathArgument(arguments, "--controls-config", new File(root, "config/controls.json"));
        setPathArgument(arguments, "--save-data", new File(root, "saves"));
        File rendererCache = new File(root, "cache");
        if (!rendererCache.isDirectory() && !rendererCache.mkdirs())
            throw new IOException("Cannot create the renderer cache directory.");
        setPathArgument(arguments, "--renderer-cache-directory", rendererCache);
        setPathArgument(arguments, "--output", new File(root, "logs/native-summary.json"));
        return arguments;
    }

    private static void setPathArgument(List<String> arguments, String option, File path) throws IOException {
        int index = argumentValueIndex(arguments, option);
        if (index >= 0) {
            arguments.set(index, path.getAbsolutePath());
        } else {
            arguments.add(option);
            arguments.add(path.getAbsolutePath());
        }
    }

    private static int argumentValueIndex(List<String> arguments, String option) throws IOException {
        int valueIndex = -1;
        for (int i = 0; i < arguments.size(); i++) {
            if (!option.equals(arguments.get(i))) continue;
            if (valueIndex >= 0) throw new IOException("The launch profile repeats " + option + ".");
            if (i + 1 >= arguments.size()) throw new IOException("The launch profile is missing a value for " + option + ".");
            valueIndex = i + 1;
        }
        return valueIndex;
    }

    static File rebaseManagedFile(Context context, File source) throws IOException {
        File root = root(context);
        File absolute = source.getAbsoluteFile();
        for (String managedRoot : new String[]{"native-data", "randomizer"}) {
            File ancestor = absolute;
            while (ancestor != null && !managedRoot.equals(ancestor.getName()))
                ancestor = ancestor.getParentFile();
            if (ancestor == null) continue;
            String relative = absolute.getPath().substring(ancestor.getPath().length() + 1);
            File rebased = new File(new File(root, managedRoot), relative);
            if (rebased.isFile()) return rebased.getCanonicalFile();
            throw new IOException("Prepared game data is unavailable in app media storage.");
        }
        return absolute.getCanonicalFile();
    }

    static File processManifest(Context context, String path) throws IOException {
        File manifest = rebaseManagedFile(context, new File(path));
        if (!manifest.isFile())
            throw new IOException("The prepared game process manifest is unavailable.");
        return manifest;
    }

    private static File stageTitlePlugin(Context context, File source) throws IOException {
        return stageModule(context, source, "title-plugin.so");
    }

    static File stagePreparationModule(Context context, File source) throws IOException {
        if (!"triaevum_title_aot.so".equals(source.getName()))
            throw new IOException("The recovered native game module has an invalid name.");
        return stageModule(context, source, "preparation-title.so");
    }

    private static File stageModule(Context context, File source, String targetName) throws IOException {
        if (Files.isSymbolicLink(source.toPath()))
            throw new IOException("The prepared native game module is invalid.");
        source = source.getCanonicalFile();
        if (!source.isFile() || source.length() == 0)
            throw new IOException("The prepared native game module is unavailable.");
        String sourceDigest = sha256(source);
        File directory = new File(context.getFilesDir(), "native-runtime");
        if (!directory.isDirectory() && !directory.mkdirs())
            throw new IOException("Cannot create the native module loader cache.");
        File target = new File(directory, targetName);
        File identityFile = new File(directory, targetName.substring(0, targetName.length() - 3) + ".source");
        String identity = source.getPath() + "\n" + sourceDigest;
        if (target.isFile() && target.length() == source.length() && identityFile.isFile() &&
                identity.equals(new String(Files.readAllBytes(identityFile.toPath()), StandardCharsets.UTF_8)) &&
                sourceDigest.equals(sha256(target)))
            return target;

        AtomicFile atomic = new AtomicFile(target);
        FileOutputStream output = atomic.startWrite();
        try (InputStream input = new FileInputStream(source)) {
            byte[] block = new byte[1024 * 1024];
            int count;
            while ((count = input.read(block)) != -1) output.write(block, 0, count);
            output.getFD().sync();
            atomic.finishWrite(output);
        } catch (IOException error) {
            atomic.failWrite(output);
            throw error;
        }
        if (target.length() != source.length() || !sourceDigest.equals(sha256(target)))
            throw new IOException("The native game module copy failed verification.");
        writeAtomic(identityFile, identity.getBytes(StandardCharsets.UTF_8));
        return target;
    }

    private static void writeAtomic(File destination, byte[] contents) throws IOException {
        AtomicFile atomic = new AtomicFile(destination);
        FileOutputStream output = atomic.startWrite();
        try {
            output.write(contents);
            output.getFD().sync();
            atomic.finishWrite(output);
        } catch (IOException error) {
            atomic.failWrite(output);
            throw error;
        }
    }

    private static String sha256(File file) throws IOException {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            try (InputStream input = new FileInputStream(file)) {
                byte[] block = new byte[1024 * 1024];
                int count;
                while ((count = input.read(block)) != -1) digest.update(block, 0, count);
            }
            StringBuilder result = new StringBuilder(64);
            for (byte value : digest.digest()) result.append(String.format("%02x", value & 0xff));
            return result.toString();
        } catch (NoSuchAlgorithmException error) {
            throw new IOException("SHA-256 is unavailable.", error);
        }
    }

    static void migrateLegacy(Context context) throws IOException {
        File root = root(context);
        File marker = new File(root, MIGRATION_MARKER);
        if (marker.isFile()) return;

        File lockFile = new File(root, ".prepared-game-storage-migration.lock");
        try (FileChannel channel = FileChannel.open(lockFile.toPath(),
                StandardOpenOption.CREATE, StandardOpenOption.WRITE)) {
            FileLock lock;
            try { lock = channel.tryLock(); }
            catch (OverlappingFileLockException error) { throw new IOException("Prepared game storage migration is already running."); }
            if (lock == null) throw new IOException("Prepared game storage migration is already running.");
            try (lock) {
                if (marker.isFile()) return;
                File files = context.getFilesDir().getCanonicalFile();
                File external = context.getExternalFilesDir(null);
                external = external == null ? null : external.getCanonicalFile();
                File legacyData = new File(files, "native-data");
                File legacyRandomizer = new File(files, "randomizer");
                File legacyTextureLinks = new File(files, "retuned-texture-links");
                File newData = new File(root, "native-data");
                File newRandomizer = new File(root, "randomizer");

                mergeTree(legacyData, newData);
                mergeTree(legacyRandomizer, newRandomizer);
                mergeTree(legacyTextureLinks, new File(root, "retuned-texture-links"));
                mergeFile(new File(files, "rom-setup-status.json"), new File(root, "rom-setup-status.json"));
                if (external != null) {
                    for (String name : new String[]{"saves", "config", "cache", "logs", "player-models", "lower-equipment"})
                        mergeTree(new File(external, name), new File(root, name));
                    File oldProfile = new File(external, "native-launch.json");
                    File newProfile = new File(root, "native-launch.json");
                    if (!newProfile.exists()) mergeFile(oldProfile, newProfile);
                }

                rebaseProfile(new File(root, "native-launch.json"), root, files, external);
                String textureIndex = context.getSharedPreferences("texture-folder", Context.MODE_PRIVATE)
                    .getString("index", "");
                String oldTexturePrefix = legacyTextureLinks.getPath() + File.separator;
                if (textureIndex.startsWith(oldTexturePrefix)) {
                    String updated = new File(root, "retuned-texture-links").getPath()
                        + textureIndex.substring(legacyTextureLinks.getPath().length());
                    if (!context.getSharedPreferences("texture-folder", Context.MODE_PRIVATE).edit()
                            .putString("index", updated).commit())
                        throw new IOException("Could not update the saved texture-folder location.");
                }

                deleteTree(legacyData);
                deleteTree(legacyRandomizer);
                deleteTree(legacyTextureLinks);
                new File(files, "rom-setup-status.json").delete();
                if (external != null) {
                    for (String name : new String[]{"native-launch.json", "saves", "config", "cache", "logs", "player-models", "lower-equipment"})
                        deleteTree(new File(external, name));
                }
                try (FileOutputStream output = new FileOutputStream(marker)) {
                    output.write("1\n".getBytes(StandardCharsets.US_ASCII));
                    output.getFD().sync();
                }
            }
        }
    }

    private static void rebaseProfile(File profile, File root, File legacyFiles, File legacyExternal) throws IOException {
        if (!profile.isFile()) return;
        if (profile.length() > 1024 * 1024) throw new IOException("Launch settings are too large to migrate.");
        try {
            JSONObject data = new JSONObject(new String(Files.readAllBytes(profile.toPath()), StandardCharsets.UTF_8));
            JSONArray arguments = data.getJSONArray("arguments");
            String oldData = new File(legacyFiles, "native-data").getCanonicalPath();
            String newData = new File(root, "native-data").getCanonicalPath();
            String oldRandomizer = new File(legacyFiles, "randomizer").getCanonicalPath();
            String newRandomizer = new File(root, "randomizer").getCanonicalPath();
            String oldTextureLinks = new File(legacyFiles, "retuned-texture-links").getCanonicalPath();
            String newTextureLinks = new File(root, "retuned-texture-links").getCanonicalPath();
            String oldExternal = legacyExternal == null ? null : legacyExternal.getCanonicalPath();
            String newRoot = root.getCanonicalPath();
            for (int i = 0; i < arguments.length(); i++) {
                String value = arguments.optString(i, null);
                if (value == null) continue;
                value = rebase(value, oldData, newData);
                value = rebase(value, oldRandomizer, newRandomizer);
                value = rebase(value, oldTextureLinks, newTextureLinks);
                if (oldExternal != null) value = rebase(value, oldExternal, newRoot);
                arguments.put(i, value);
            }
            writeAtomic(profile, data.toString().getBytes(StandardCharsets.UTF_8));
        } catch (org.json.JSONException error) {
            throw new IOException("Existing launch settings could not be migrated safely.", error);
        }
    }

    private static String rebase(String value, String oldRoot, String newRoot) {
        if (value.equals(oldRoot)) return newRoot;
        if (value.startsWith(oldRoot + File.separator))
            return newRoot + value.substring(oldRoot.length());
        return value;
    }

    private static void mergeTree(File source, File destination) throws IOException {
        if (!source.exists()) return;
        if (Files.isSymbolicLink(source.toPath())) throw new IOException("Legacy prepared game data contains a symbolic link.");
        if (!source.isDirectory()) { mergeFile(source, destination); return; }
        if (destination.exists() && (!destination.isDirectory() || Files.isSymbolicLink(destination.toPath())))
            throw new IOException("Prepared game storage contains a conflicting path: " + destination.getName());
        if (!destination.isDirectory() && !destination.mkdirs())
            throw new IOException("Cannot create prepared game directory: " + destination.getName());
        File[] children = source.listFiles();
        if (children == null) throw new IOException("Cannot read legacy prepared game directory: " + source.getName());
        java.util.Arrays.sort(children, Comparator.comparing(File::getName));
        for (File child : children) mergeTree(child, new File(destination, child.getName()));
    }

    private static void mergeFile(File source, File destination) throws IOException {
        if (!source.exists()) return;
        if (Files.isSymbolicLink(source.toPath()) || !source.isFile())
            throw new IOException("Legacy prepared game file is invalid: " + source.getName());
        if (destination.exists()) {
            if (!destination.isFile() || Files.isSymbolicLink(destination.toPath()) || !sameContents(source, destination))
                throw new IOException("Prepared game storage has conflicting data: " + destination.getName());
            return;
        }
        File parent = destination.getParentFile();
        if (!parent.isDirectory() && !parent.mkdirs()) throw new IOException("Cannot create prepared game storage.");
        File temporary = File.createTempFile(".prepared-copy-", ".pending", parent);
        try {
            try (InputStream input = new FileInputStream(source); FileOutputStream output = new FileOutputStream(temporary)) {
                byte[] block = new byte[1024 * 1024];
                int count;
                while ((count = input.read(block)) != -1) output.write(block, 0, count);
                output.getFD().sync();
            }
            if (!sameContents(source, temporary)) throw new IOException("Prepared game copy failed verification.");
            if (!temporary.renameTo(destination)) throw new IOException("Cannot publish prepared game file: " + destination.getName());
        } finally { temporary.delete(); }
    }

    private static boolean sameContents(File left, File right) throws IOException {
        if (left.length() != right.length()) return false;
        try (InputStream a = new FileInputStream(left); InputStream b = new FileInputStream(right)) {
            byte[] first = new byte[65536], second = new byte[65536];
            while (true) {
                int countA = a.read(first), countB = b.read(second);
                if (countA != countB) return false;
                if (countA < 0) return true;
                for (int i = 0; i < countA; i++) if (first[i] != second[i]) return false;
            }
        }
    }

    private static void deleteTree(File file) {
        if (Files.isSymbolicLink(file.toPath())) { file.delete(); return; }
        File[] children = file.listFiles();
        if (children != null) for (File child : children) deleteTree(child);
        file.delete();
    }
}
