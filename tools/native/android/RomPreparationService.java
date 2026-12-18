package org.triaevum.android;

import android.app.*;
import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.os.*;
import android.provider.OpenableColumns;
import android.util.AtomicFile;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import org.json.JSONObject;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicBoolean;

/** Runs in :preparation, so Python/compiler memory is released before gameplay. */
public final class RomPreparationService extends Service {
    static final String STATUS = "org.triaevum.android.ROM_SETUP_STATUS";
    static final String CANCEL = "cancel";
    static final String RANDOMIZER_JOB = "randomizer-job";
    private final AtomicBoolean running = new AtomicBoolean();
    private final AtomicBoolean cancelRequested = new AtomicBoolean();
    private PowerManager.WakeLock wakeLock;
    private volatile File cancelFile;
    private volatile File randomizerJob;
    private long startedAt, stageStartedAt;
    private String currentStage = "";
    private PendingIntent pending;
    private final java.util.Map<String, Long> previousDurations = new java.util.HashMap<>();
    private final Handler lifecycle = new Handler(Looper.getMainLooper());
    private final Runnable shutdown = () -> { if (!running.get()) android.os.Process.killProcess(android.os.Process.myPid()); };

    @Override public IBinder onBind(Intent intent) { return null; }
    @Override public int onStartCommand(Intent intent, int flags, int id) {
        if (intent != null && CANCEL.equals(intent.getAction())) {
            cancelRequested.set(true);
            try { if (cancelFile != null) new FileOutputStream(cancelFile).close(); }
            catch (IOException error) { progress("error", "No se pudo cancelar la preparación. Mantén la aplicación abierta."); }
            if (!running.get()) stopSelf();
            return START_NOT_STICKY;
        }
        String jobId = intent == null ? null : intent.getStringExtra(RANDOMIZER_JOB);
        File job = jobId == null ? null : randomizerJob(this, jobId);
        if (jobId != null && job == null) return START_NOT_STICKY;
        lifecycle.removeCallbacks(shutdown);
        if (!running.compareAndSet(false, true)) {
            if (job != null && !job.equals(randomizerJob))
                writeRandomizerStatus(job, "error", "Ya hay otra preparación en curso.");
            return START_NOT_STICKY;
        }
        randomizerJob = job;
        cancelRequested.set(false);
        NotificationManager manager = getSystemService(NotificationManager.class);
        manager.createNotificationChannel(new NotificationChannel("rom-setup", "Preparación de ROM", NotificationManager.IMPORTANCE_LOW));
        Intent open = new Intent().setClassName(getPackageName(), "org.triaevum.android.TriAevumActivity").addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
        pending = PendingIntent.getActivity(this, 0, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        startForeground(204, new Notification.Builder(this, "rom-setup")
            .setSmallIcon(android.R.drawable.stat_sys_download).setContentTitle("Ocarina ReTuned")
            .setContentText(job == null ? "Preparando la ROM en este dispositivo" : "Preparando el aleatorizador").setContentIntent(pending)
            .setOngoing(true).setProgress(0, 0, true).build());
        PowerManager power = getSystemService(PowerManager.class);
        wakeLock = power.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, getPackageName() + ":rom-setup");
        wakeLock.acquire(6 * 60 * 60 * 1000L);
        final String selected = intent == null ? null : intent.getStringExtra("uri");
        startedAt = stageStartedAt = System.currentTimeMillis();
        try {
            File timings = new File(PreparedGameStorage.root(this), "native-data/setup-timings.json");
            JSONObject previous = new JSONObject(new String(java.nio.file.Files.readAllBytes(timings.toPath()), StandardCharsets.UTF_8));
            if ("complete".equals(previous.optString("outcome"))) {
                org.json.JSONArray stages = previous.getJSONArray("stages");
                for (int i = 0; i < stages.length(); i++) {
                    JSONObject stage = stages.getJSONObject(i);
                    previousDurations.merge(stage.getString("stage"), Math.round(stage.getDouble("seconds") * 1000), Long::sum);
                }
            }
        } catch (Exception ignored) { }
        final boolean reuseInputs = intent != null && intent.getBooleanExtra("reuse-inputs", false);
        new Thread(() -> {
            if (job == null) prepare(selected, reuseInputs);
            else prepareRandomizer(job);
        }, "retuned-rom-setup").start();
        return START_NOT_STICKY;
    }

    static File randomizerJob(Context context, String id) {
        if (id == null || !id.matches("[0-9a-f]{32}")) return null;
        try {
            File job = new File(PreparedGameStorage.root(context), "randomizer/jobs/" + id);
            File seed = new File(job, "seed.json");
            return seed.isFile() && seed.length() > 0 && seed.length() <= 8 * 1024 * 1024 ? job : null;
        } catch (IOException error) {
            android.util.Log.e("ReTunedSetup", "App media storage is unavailable; cannot inspect the randomizer job.", error);
            return null;
        }
    }

    private static void writeRandomizerStatus(File job, String stage, String message) {
        try {
            AtomicFile file = new AtomicFile(new File(job, "status.json"));
            byte[] bytes = new JSONObject().put("stage", stage).put("message", message)
                .put("worker_pid", android.os.Process.myPid())
                .toString().getBytes(StandardCharsets.UTF_8);
            FileOutputStream output = file.startWrite();
            try { output.write(bytes); file.finishWrite(output); }
            catch (IOException error) { file.failWrite(output); throw error; }
        } catch (Exception error) {
            android.util.Log.e("ReTunedSetup", "Could not save randomizer status", error);
        }
    }

    public void progress(String stage, String message) {
        progressDetailed(stage, message, -1, -1);
    }

    public synchronized void progressDetailed(String stage, String message, long completed, long total) {
        if (randomizerJob != null) {
            writeRandomizerStatus(randomizerJob, stage, message);
            return;
        }
        long now = System.currentTimeMillis();
        if (!stage.equals(currentStage)) {
            if (PreparationProgress.index(currentStage) >= 0 && !stage.equals("error") && !stage.equals("cancelled"))
                getSharedPreferences("preparation-timings", MODE_PRIVATE).edit().putLong(currentStage, now - stageStartedAt).apply();
            currentStage = stage; stageStartedAt = now;
        }
        long previous = getSharedPreferences("preparation-timings", MODE_PRIVATE)
            .getLong(stage, previousDurations.getOrDefault(stage, -1L));
        try {
            JSONObject status = new JSONObject().put("stage", stage).put("message", message)
                .put("completed", completed).put("total", total).put("started_at", startedAt)
                .put("stage_started_at", stageStartedAt).put("previous_duration", previous).put("updated_at", now);
            AtomicFile file = new AtomicFile(new File(PreparedGameStorage.root(this), "rom-setup-status.json"));
            FileOutputStream output = file.startWrite();
            try { output.write(status.toString().getBytes(StandardCharsets.UTF_8)); file.finishWrite(output); }
            catch (Exception error) { file.failWrite(output); throw error; }
            sendBroadcast(new Intent(STATUS).setPackage(getPackageName()).putExtra("stage", stage)
                .putExtra("message", message).putExtra("progress", status.toString()));
            int position = PreparationProgress.position(stage, completed, total);
            if (running.get() && position >= 0) getSystemService(NotificationManager.class).notify(204,
                new Notification.Builder(this, "rom-setup").setSmallIcon(android.R.drawable.stat_sys_download)
                    .setContentTitle("Ocarina ReTuned · " + PreparationProgress.step(stage))
                    .setContentText(message).setContentIntent(pending).setOngoing(!stage.equals("complete"))
                    .setProgress(PreparationProgress.MAX, position, false).build());
        } catch (Exception error) { android.util.Log.e("ReTunedSetup", "Could not save setup status", error); }
    }

    private void prepareRandomizer(File job) {
        cancelFile = new File(job, "cancel");
        File privateModule = new File(new File(getFilesDir(), "native-runtime"), "randomizer-title.so");
        try {
            PreparedGameStorage.migrateLegacy(this);
            File root = PreparedGameStorage.root(this);
            try (PreparationSession session = PreparationSession.acquire(new File(root, "native-data"))) {
                progress("tools", "Preparando las herramientas locales del aleatorizador…");
                File kit = PreparationKit.install(this);
                if (cancelFile.exists()) { progress("cancelled", "Se canceló la preparación del aleatorizador."); return; }
                if (!Python.isStarted()) Python.start(new AndroidPlatform(getApplicationContext()));
                Python.getInstance().getModule("retuned_setup_entry").callAttr("prepare_randomizer",
                    kit.getAbsolutePath(), getApplicationInfo().nativeLibraryDir,
                    new File(root, "randomizer").getAbsolutePath(), job.getAbsolutePath(), this,
                    privateModule.getAbsolutePath());
                progress("complete", "El aleatorizador está listo.");
            }
        } catch (Exception error) {
            android.util.Log.e("ReTunedSetup", "Local randomizer preparation failed", error);
            if (cancelFile.exists()) progress("cancelled", "Se canceló la preparación del aleatorizador.");
            else progress("error", "No se pudo completar la preparación del aleatorizador. Consulta el registro de preparación.");
        } finally {
            privateModule.delete();
            new File(privateModule.getParentFile(), "randomizer-title.so.partial").delete();
            finishWorker();
        }
    }

    private void finishWorker() {
        lifecycle.post(() -> {
            running.set(false);
            cancelFile = null;
            randomizerJob = null;
            if (wakeLock != null && wakeLock.isHeld()) wakeLock.release();
            stopForeground(STOP_FOREGROUND_REMOVE); stopSelf();
            lifecycle.postDelayed(shutdown, 300);
        });
    }

    private void prepare(String selected, boolean reuseInputs) {
        File input = null;
        File recoveredModule = null;
        File privateModule = new File(new File(getFilesDir(), "native-runtime"), "preparation-title.so");
        try {
            PreparedGameStorage.migrateLegacy(this);
            File root = PreparedGameStorage.root(this);
            input = new File(root, ".rom-input-" + UUID.randomUUID() + ".cci");
            File internal = new File(root, "native-data");
            try (PreparationSession session = PreparationSession.acquire(internal)) {
                if (selected == null && !reuseInputs) throw new IOException("Elige la ROM para iniciar la configuración.");
                File userdata = root;
                if (!internal.isDirectory() && !internal.mkdirs()) throw new IOException("No se pudo crear la carpeta de datos del juego.");
                recoveredModule = findReusableTitleModule(internal);
                if (recoveredModule != null)
                    PreparedGameStorage.stagePreparationModule(this, recoveredModule);
                new File(internal, ".rom-setup.lock").delete();
                cancelFile = new File(internal, "cancel-request"); cancelFile.delete();
                if (cancelRequested.get()) new FileOutputStream(cancelFile).close();
                progress("tools", "Preparando las herramientas locales…");
                File kit = PreparationKit.install(this);
                if (cancelFile.exists()) { progress("cancelled", "Se canceló la preparación. La ROM y las partidas no han cambiado."); return; }
                if (reuseInputs) {
                    if (new StatFs(root.getPath()).getAvailableBytes() < 1610612736L)
                        throw new IOException("No hay suficiente espacio para actualizar el juego preparado. Libera unos 2 GB e inténtalo de nuevo.");
                } else {
                    Uri uri = Uri.parse(selected);
                    long size = -1;
                    try (Cursor cursor = getContentResolver().query(uri, new String[] {OpenableColumns.SIZE}, null, null, null)) {
                        if (cursor != null && cursor.moveToFirst() && !cursor.isNull(0)) size = cursor.getLong(0);
                    }
                    long required = 1610612736L + (size > 0 ? size : 1073741824L);
                    if (new StatFs(root.getPath()).getAvailableBytes() < required)
                        throw new IOException("No hay suficiente espacio para la configuración. Libera unos 3 GB e inténtalo de nuevo.");
                    progress("copying", "Leyendo la ROM. El archivo original no se modificará…");
                    try (InputStream source = getContentResolver().openInputStream(uri); FileOutputStream output = new FileOutputStream(input)) {
                        if (source == null) throw new IOException("No se pudo abrir la ROM.");
                        byte[] block = new byte[4 * 1024 * 1024]; int count; long total = 0, lastReport = 0;
                        while ((count = source.read(block)) != -1) {
                            if (cancelFile.exists()) { progress("cancelled", "Se canceló la preparación. La ROM y las partidas no han cambiado."); return; }
                            total += count;
                            if (total > 4294967296L) throw new IOException("El archivo es demasiado grande para ser una ROM compatible.");
                            output.write(block, 0, count);
                            long now = System.currentTimeMillis();
                            if (now - lastReport >= 500) {
                                progressDetailed("copying", "Reading your ROM…", total, size); lastReport = now;
                            }
                        }
                        output.getFD().sync();
                        progressDetailed("copying", "Lectura de la ROM completada.", total, total);
                    }
                }
                if (!Python.isStarted()) Python.start(new AndroidPlatform(getApplicationContext()));
                Python.getInstance().getModule("retuned_setup_entry").callAttr("prepare",
                    kit.getAbsolutePath(), getApplicationInfo().nativeLibraryDir,
                    reuseInputs ? "" : input.getAbsolutePath(), internal.getAbsolutePath(),
                    userdata.getAbsolutePath(), cancelFile.getAbsolutePath(),
                    PreparationUpdate.expected(this), this,
                    recoveredModule == null ? "" : recoveredModule.getAbsolutePath(),
                    privateModule.getAbsolutePath());
            }
        } catch (Exception error) {
            android.util.Log.e("ReTunedSetup", "Local preparation failed", error);
            progress("error", error.getMessage() == null ? "No se pudo completar la configuración. Vuelve a elegir la ROM e inténtalo de nuevo." : error.getMessage());
        } finally {
            privateModule.delete();
            new File(privateModule.getParentFile(), "preparation-title.source").delete();
            if (input != null) input.delete();
            if (selected != null) {
                try { getContentResolver().releasePersistableUriPermission(Uri.parse(selected), Intent.FLAG_GRANT_READ_URI_PERMISSION); }
                catch (SecurityException ignored) { }
            }
            finishWorker();
        }
    }

    private File findReusableTitleModule(File internal) throws IOException {
        java.util.ArrayList<File> candidates = new java.util.ArrayList<>();
        File[] partials = internal.listFiles((directory, name) -> name.startsWith(".rom-setup-"));
        if (partials == null) throw new IOException("Cannot inspect interrupted ROM preparation files.");
        java.util.Arrays.sort(partials, java.util.Comparator.comparingLong(File::lastModified).reversed());
        for (File partial : partials) {
            if (java.nio.file.Files.isSymbolicLink(partial.toPath()) || !partial.isDirectory()) continue;
            File build = new File(partial, "build");
            if (!java.nio.file.Files.isSymbolicLink(build.toPath()))
                candidates.add(new File(build, "triaevum_title_aot.so"));
        }
        candidates.add(new File(internal, "triaevum_title_aot.so"));

        File installations = new File(internal, "installations");
        if (installations.exists()) {
            if (java.nio.file.Files.isSymbolicLink(installations.toPath()) || !installations.isDirectory())
                throw new IOException("Prepared game installations are invalid.");
            File[] installed = installations.listFiles();
            if (installed == null) throw new IOException("Cannot inspect prepared game installations.");
            for (File installation : installed) {
                if (!java.nio.file.Files.isSymbolicLink(installation.toPath()) && installation.isDirectory())
                    candidates.add(new File(installation, "triaevum_title_aot.so"));
            }
        }
        for (File candidate : candidates) {
            if (!java.nio.file.Files.isSymbolicLink(candidate.toPath()) &&
                    candidate.isFile() && candidate.length() > 0)
                return candidate;
        }
        return null;
    }

    @Override public void onTimeout(int startId, int foregroundServiceType) {
        progress("error", "La configuración tardó demasiado. La ROM y las partidas no han cambiado; inténtalo de nuevo.");
        if (wakeLock != null && wakeLock.isHeld()) wakeLock.release();
        stopForeground(STOP_FOREGROUND_REMOVE); stopSelf();
        android.os.Process.killProcess(android.os.Process.myPid());
    }
}
