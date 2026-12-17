package org.triaevum.android;

import android.app.*;
import android.content.*;
import android.content.pm.*;
import android.os.Build;
import java.util.*;

/** Local startup report containing checkpoints and bounded native exception details. */
public final class StartupDiagnostics extends Application {
    private static final int NATIVE_STDERR_LIMIT = 16 * 1024;

    static android.content.SharedPreferences prefs(Context c) { return c.getSharedPreferences("startup-diagnostics", 0); }
    static synchronized void stage(Context c, String stage) { prefs(c).edit().putString("stage", stage).commit(); }
    static void graphics(Context c, int api, int vendor, int driver) {
        String value = ((api >>> 22) & 127) + "." + ((api >>> 12) & 1023) + "." + (api & 4095)
            + ", vendor=0x" + Integer.toHexString(vendor) + ", driver=0x" + Integer.toHexString(driver);
        prefs(c).edit().putString("runtime_vulkan", value).commit();
    }
    static void candidate(Context c, int api, int vendor, int driver) {
        String value = ((api >>> 22) & 127) + "." + ((api >>> 12) & 1023) + "." + (api & 4095)
            + ", vendor=0x" + Integer.toHexString(vendor) + ", driver=0x" + Integer.toHexString(driver);
        String previous = prefs(c).getString("vulkan_candidates", "");
        if (previous.length() < 1024) prefs(c).edit().putString("vulkan_candidates",
            previous.isEmpty() ? value : previous + "\n" + value).commit();
    }
    static synchronized void nativeException(Context c, String message) {
        String detail = StartupReport.nativeException(message);
        nativeStage(c, 14);
        prefs(c).edit().putString("failure", prefs(c).getString("failure", "")
            + "\nNative error: " + detail
            + "\nVulkan candidates:\n" + prefs(c).getString("vulkan_candidates", "not captured")).commit();
    }
    static synchronized void nativeStage(Context c, int code) {
        String[] stages = {"entrada nativa", "carga del módulo del juego", "configuración del entorno del juego", "lectura del manifiesto del proceso",
            "carga de fuentes y recursos de interfaz", "asignación de memoria del juego", "memoria del juego asignada", "creación del contexto del renderizador",
            "inicialización de Vulkan", "recursos de presentación de Vulkan", "preparación de sombreadores",
            "inicio de la ejecución del juego", "inicialización del juego completada", "procesamiento del primer fotograma", "excepción del entorno nativo",
            "creación de la instancia Vulkan", "creación de la superficie Vulkan", "selección del dispositivo físico Vulkan",
            "creación del dispositivo lógico Vulkan", "creación de la caché de canalizaciones Vulkan", "creación de recursos de comandos Vulkan"};
        if (code < 0 || code >= stages.length) return;
        String snapshot = "memoria no disponible";
        try {
            ActivityManager.MemoryInfo memory = new ActivityManager.MemoryInfo();
            c.getSystemService(ActivityManager.class).getMemoryInfo(memory);
            snapshot = "MiB disponibles=" + memory.availMem / 1048576 + ", memoria baja del sistema=" + memory.lowMemory
                + ", PSS del proceso KiB=" + android.os.Debug.getPss()
                + ", montón nativo MiB=" + android.os.Debug.getNativeHeapAllocatedSize() / 1048576;
        } catch (RuntimeException ignored) { }
        android.content.SharedPreferences p = prefs(c);
        String[] old = p.getString("native_history", "").split("\n");
        StringBuilder history = new StringBuilder();
        for (int i = Math.max(0, old.length - 11); i < old.length; i++)
            if (!old[i].isEmpty()) history.append(old[i]).append('\n');
        history.append(stages[code]).append(": ").append(snapshot);
        android.content.SharedPreferences.Editor edit = p.edit().putString("stage", stages[code])
            .putString("native_stage", stages[code]).putString("native_history", history.toString());
        if (code == 14) edit.putBoolean("pending", true).putString("failure",
            "El entorno nativo devolvió una excepción.\nÚltima fase nativa: " + p.getString("native_stage", "no capturada")
                + "\nControlador gráfico cargado: " + p.getString("active_driver", "no capturado")
                + "\nVulkan en ejecución: " + p.getString("runtime_vulkan", "no capturado")
                + "\nPuntos de inicio:\n" + history);
        edit.commit();
    }
    @Override public void onCreate() {
        super.onCreate();
        // ROM preparation has its own process and must not overwrite game startup evidence.
        if (!getPackageName().equals(Application.getProcessName())) return;
        android.content.SharedPreferences p = prefs(this);
        long previous = p.getLong("session", 0);
        String failure = "";
        if (Build.VERSION.SDK_INT >= 30 && previous > 0) {
            try {
                for (ApplicationExitInfo exit : getSystemService(ActivityManager.class).getHistoricalProcessExitReasons(null, 0, 12)) {
                    if (!getPackageName().equals(exit.getProcessName()) || exit.getTimestamp() < previous) continue;
                    int reason = exit.getReason();
                    if (reason == ApplicationExitInfo.REASON_CRASH || reason == ApplicationExitInfo.REASON_CRASH_NATIVE || reason == ApplicationExitInfo.REASON_ANR || reason == ApplicationExitInfo.REASON_INITIALIZATION_FAILURE || reason == ApplicationExitInfo.REASON_LOW_MEMORY ||
                            (reason == ApplicationExitInfo.REASON_EXIT_SELF && exit.getStatus() != 0)) {
                        failure = "Motivo de salida de Android=" + reason + " (" + exitName(reason) + "), estado=" + exit.getStatus()
                            + "\nÚltima fase: " + p.getString("stage", "desconocida")
                            + "\nÚltima muestra PSS KiB=" + exit.getPss() + ", RSS KiB=" + exit.getRss()
                            + "; estas muestras no representan el máximo de memoria."
                            + "\nÚltima fase nativa: " + p.getString("native_stage", "no capturada")
                            + "\nControlador gráfico cargado: " + p.getString("active_driver", "no capturado")
                            + "\nVulkan en ejecución: " + p.getString("runtime_vulkan", "no capturado")
                            + "\nCandidatos Vulkan:\n" + p.getString("vulkan_candidates", "no capturados")
                            + "\nPuntos de inicio:\n" + p.getString("native_history", "no capturados");
                        if (reason == ApplicationExitInfo.REASON_CRASH_NATIVE && Build.VERSION.SDK_INT >= 31) {
                            try { failure += "\n" + NativeCrashReport.read(exit.getTraceInputStream()); }
                            catch (java.io.IOException | RuntimeException ignored) { failure += "\nTraza nativa no disponible."; }
                        }
                        failure += "\nSalida de error nativa:\n" + readNativeStderr(this);
                    }
                    break;
                }
            } catch (RuntimeException ignored) { }
        }
        String nativeStderr = readNativeStderr(this);
        if (failure.isEmpty() && previous > 0 && containsNativeFailure(nativeStderr)) {
            failure = "El entorno nativo informó de un error al iniciar.\nÚltima fase: "
                + p.getString("stage", "desconocida") + "\nSalida de error nativa:\n" + nativeStderr;
        }
        // Keep the structural Java trace recorded by the uncaught handler as well as Android's exit reason.
        if (!failure.isEmpty() && p.getLong("java_session", -1) == previous)
            failure += "\n" + p.getString("java_failure", "");
        android.content.SharedPreferences.Editor edit = p.edit().putLong("session", System.currentTimeMillis())
            .remove("active_driver").remove("native_stage").remove("native_history").remove("runtime_vulkan").remove("vulkan_candidates");
        if (!failure.isEmpty()) edit.putString("failure", failure).putBoolean("pending", true);
        edit.commit();
        Thread.UncaughtExceptionHandler previousHandler = Thread.getDefaultUncaughtExceptionHandler();
        Thread.setDefaultUncaughtExceptionHandler((thread, error) -> {
            try { failure(this, error); }
            catch (Throwable ignored) { }
            if (previousHandler != null) previousHandler.uncaughtException(thread, error);
            else { android.os.Process.killProcess(android.os.Process.myPid()); System.exit(10); }
        });
    }
    private static String exitName(int reason) {
        switch (reason) {
            case ApplicationExitInfo.REASON_CRASH: return "fallo de Java";
            case ApplicationExitInfo.REASON_CRASH_NATIVE: return "fallo nativo";
            case ApplicationExitInfo.REASON_ANR: return "proceso sin respuesta";
            case ApplicationExitInfo.REASON_INITIALIZATION_FAILURE: return "fallo de inicialización";
            case ApplicationExitInfo.REASON_LOW_MEMORY: return "memoria insuficiente";
            case ApplicationExitInfo.REASON_EXIT_SELF: return "salida del proceso";
            default: return "otro";
        }
    }
    static void failure(Context c, Throwable error) {
        String detail = "Java failure at " + prefs(c).getString("stage", "unknown") + "\n" + StartupReport.exception(error);
        prefs(c).edit().putString("failure", detail).putString("java_failure", detail).putLong("java_session", prefs(c).getLong("session", 0)).putBoolean("pending", true).commit();
    }
    static boolean recover(Activity a) {
        if (!prefs(a).getBoolean("pending", false)) return false;
        a.startActivity(new Intent(a, StartupDiagnosticsActivity.class)); a.finish(); return true;
    }
    static String report(Context c) {
        String nativeStderr = readNativeStderr(c);
        String version = "unknown";
        try { version = c.getPackageManager().getPackageInfo(c.getPackageName(), 0).versionName; } catch (PackageManager.NameNotFoundException ignored) { }
        StringBuilder out = new StringBuilder("Informe de inicio de Ocarina ReTuned\nAplicación: ").append(version)
            .append("\nDispositivo: ").append(Build.MANUFACTURER).append(' ').append(Build.MODEL)
            .append("\nAPI de Android: ").append(Build.VERSION.SDK_INT)
            .append("\nABI: ").append(Arrays.toString(Build.SUPPORTED_ABIS));
        ActivityManager.MemoryInfo memory = new ActivityManager.MemoryInfo(); c.getSystemService(ActivityManager.class).getMemoryInfo(memory);
        out.append("\nRAM MiB: ").append(memory.totalMem / 1048576).append("; disponible MiB: ").append(memory.availMem / 1048576);
        for (FeatureInfo feature : c.getPackageManager().getSystemAvailableFeatures()) {
            if ("android.hardware.vulkan.version".equals(feature.name) || "android.hardware.vulkan.level".equals(feature.name)) out.append('\n').append(feature.name).append(": ").append(feature.version);
        }
        out.append("\nLos valores de Vulkan son capacidades anunciadas por el sistema, no una prueba del controlador.")
            .append("\nControlador gráfico seleccionado: ").append(GraphicsDriver.name(c))
            .append("\nControlador gráfico cargado: ").append(prefs(c).getString("active_driver", "no capturado"))
            .append("\nROM preparada: ").append(RomSetupActivity.ready(c))
            .append("\nFase actual: ").append(prefs(c).getString("stage", "desconocida"))
            .append("\nFase nativa actual: ").append(prefs(c).getString("native_stage", "no capturada"))
            .append("\nVulkan en ejecución: ").append(prefs(c).getString("runtime_vulkan", "no capturado"))
            .append("\nCandidatos Vulkan:\n").append(prefs(c).getString("vulkan_candidates", "no capturados"))
            .append("\nError anterior: ").append(prefs(c).getString("failure", "No se capturaron errores. Android 10 no informa de los motivos de salida nativos anteriores."));
        out.append("\nÚltima salida de error nativa:\n").append(nativeStderr);
        appendPreparation(out, c);
        return out.toString();
    }

    static boolean clearNativeStderr(Context context) {
        boolean cleared = true;
        for (java.io.File file : nativeStderrFiles(context)) {
            if (!file.isFile()) continue;
            try (java.io.FileOutputStream output = new java.io.FileOutputStream(file, false)) {
                output.getFD().sync();
            } catch (java.io.IOException error) {
                android.util.Log.w("StartupDiagnostics", "Could not clear previous native stderr.", error);
                cleared = false;
            }
        }
        return cleared;
    }

    private static boolean containsNativeFailure(String stderr) {
        return stderr.contains("usage: oot3d_native_game")
            || stderr.contains("oot3d_native_game:")
            || stderr.contains("failed to mount native demo resources")
            || stderr.contains("Main OTR file not found");
    }

    private static String readNativeStderr(Context context) {
        java.util.ArrayList<java.io.File> candidates = nativeStderrFiles(context);
        String emptyLog = null;
        for (java.io.File file : candidates) {
            if (!file.isFile()) continue;
            try (java.io.RandomAccessFile input = new java.io.RandomAccessFile(file, "r")) {
                long length = input.length();
                int count = (int)Math.min(length, NATIVE_STDERR_LIMIT);
                byte[] bytes = new byte[count];
                input.seek(length - count);
                input.readFully(bytes);
                String text = new String(bytes, java.nio.charset.StandardCharsets.UTF_8)
                    .replaceAll("[\\p{Cntrl}&&[^\\n\\t\\r]]", "");
                if (length > count) text = "[Se omitieron bytes anteriores del registro]\n" + text;
                if (!text.trim().isEmpty()) return text;
                emptyLog = "El registro de error nativo está vacío (" + file.getAbsolutePath() + ").";
            } catch (java.io.IOException error) {
                emptyLog = "No se pudo leer el registro de error nativo (" + file.getAbsolutePath() + "): "
                    + error.getClass().getSimpleName();
            }
        }
        return emptyLog == null ? "El registro de error nativo no está disponible." : emptyLog;
    }

    private static java.util.ArrayList<java.io.File> nativeStderrFiles(Context context) {
        java.util.ArrayList<java.io.File> candidates = new java.util.ArrayList<>();
        java.io.File external = context.getExternalFilesDir(null);
        if (external != null)
            candidates.add(new java.io.File(new java.io.File(external, "logs"), "native-stderr.log"));
        candidates.add(new java.io.File(new java.io.File(context.getFilesDir(), "logs"), "native-stderr.log"));
        try {
            candidates.add(new java.io.File(new java.io.File(PreparedGameStorage.root(context), "logs"),
                "native-stderr.log"));
        } catch (java.io.IOException ignored) { }
        java.util.HashSet<String> seen = new java.util.HashSet<>();
        java.util.ArrayList<java.io.File> unique = new java.util.ArrayList<>();
        for (java.io.File file : candidates) {
            try {
                if (seen.add(file.getCanonicalPath())) unique.add(file);
            } catch (java.io.IOException ignored) {
                if (seen.add(file.getAbsolutePath())) unique.add(file);
            }
        }
        return unique;
    }

    private static void appendPreparation(StringBuilder out, Context context) {
        try {
            java.io.File file = new java.io.File(PreparedGameStorage.root(context), "native-data/setup-activity.json");
            if (file.length() > 65536) return;
            org.json.JSONObject activity = new org.json.JSONObject(new String(
                java.nio.file.Files.readAllBytes(file.toPath()), java.nio.charset.StandardCharsets.UTF_8));
            String stage = activity.optString("stage");
            if (!stage.matches("[a-z]{1,24}")) return;
            out.append("\nFase de preparación: ").append(stage)
                .append("; completado: ").append(activity.optLong("completed", -1))
                .append('/').append(activity.optLong("total", -1))
                .append("; procesos de trabajo: ").append(activity.optInt("workers", 0))
                .append("; MiB disponibles: ").append(activity.optLong("available_bytes", 0) / 1048576)
                .append("; antigüedad de la muestra (s): ").append(Math.max(0,
                    System.currentTimeMillis() / 1000 - activity.optLong("updated_at", 0)))
                .append("; aviso de inactividad de CPU: ").append(activity.optBoolean("no_cpu_activity_warning"));
            org.json.JSONArray processes = activity.optJSONArray("processes");
            if (processes != null) for (int i = 0; i < Math.min(4, processes.length()); i++) {
                org.json.JSONObject worker = processes.getJSONObject(i);
                out.append("\nCompilador ").append(i + 1).append(": ciclos de CPU ")
                    .append(worker.optLong("cpu_ticks", -1)).append("; MiB residentes ")
                    .append(worker.optLong("resident_bytes", 0) / 1048576);
            }
        } catch (Exception ignored) { }
    }
}
