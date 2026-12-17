package org.triaevum.android;

import android.app.Activity;
import android.app.ProgressDialog;
import android.content.Intent;
import android.os.Bundle;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import org.json.JSONObject;
import java.io.*;

/** A transparent bridge keeps Python and driver checks outside the game process. */
public final class GraphicsDriverPickerActivity extends Activity {
    private static final int PICK = 4660;
    private ProgressDialog progress;
    private boolean busy;
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        if(state != null) {
            if(state.getBoolean("importing",false))complete("La importación del controlador se interrumpió. El controlador anterior no ha cambiado.",false);
            return;
        }
        if (!new File("/dev/kgsl-3d0").exists() && !new File("/dev/mali0").exists()) {
            complete("Los controladores personalizados requieren un dispositivo Adreno o Mali compatible.",false); return;
        }
        try { startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*")
            .addCategory(Intent.CATEGORY_OPENABLE).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION), PICK); }
        catch (RuntimeException error) { complete("No hay ningún explorador de archivos disponible.",false); }
    }
    private void complete(String message, boolean success) {
        if(isDestroyed())return;
        if(progress != null)progress.dismiss();
        setResult(success?RESULT_OK:RESULT_CANCELED,new Intent().putExtra("driver-message",message));
        finish();
    }
    @Override protected void onActivityResult(int request,int result,Intent intent) {
        super.onActivityResult(request,result,intent);
        if(request!=PICK)return;
        if(result!=RESULT_OK || intent==null || intent.getData()==null) { complete("",false); return; }
        busy=true;
        progress=ProgressDialog.show(this,"Controlador gráfico","Comprobando el paquete del controlador…",true,false);
        new Thread(() -> {
            File input = null;
            try {
                input = File.createTempFile("graphics-driver-", ".zip",getCacheDir());
                try(InputStream source=getContentResolver().openInputStream(intent.getData()); OutputStream output=new FileOutputStream(input)) {
                    if(source==null)throw new IOException("Archivo no disponible");
                    byte[] block=new byte[65536]; int count; long size=0;
                    while((count=source.read(block))!=-1) {
                        size+=count; if(size>128L*1024*1024)throw new IOException("El paquete del controlador supera los 128 MiB");
                        output.write(block,0,count);
                    }
                }
                if(!Python.isStarted())Python.start(new AndroidPlatform(getApplicationContext()));
                String recordText=Python.getInstance().getModule("driver_package").callAttr("install_json",input.getAbsolutePath(),GraphicsDriver.root(this).getAbsolutePath(),android.os.Build.VERSION.SDK_INT).toString();
                JSONObject record=new JSONObject(recordText);
                runOnUiThread(() -> {
                    if(isDestroyed())return;
                    progress.setMessage("Comprobando la compatibilidad con Vulkan…");
                    GraphicsDriver.check(this,record,checked -> {
                        if(checked.containsKey("error")){complete(checked.getString("error"),false);return;}
                        try {
                            GraphicsDriver.select(this,record);
                            complete(new File("/dev/mali0").exists()
                                ? "Controlador seleccionado. La compatibilidad con Mali es experimental; la comprobación inicial no verifica el juego."
                                : "Controlador comprobado y seleccionado.",true);
                        } catch(Exception error) { complete("No se pudo guardar la selección. El controlador anterior no ha cambiado.",false); }
                    });
                });
            } catch(Exception error) {
                runOnUiThread(() -> complete("Falló la importación. Elige un ZIP de controlador Android ARM64 para tu GPU que incluya un meta.json válido. El controlador actual no ha cambiado.",false));
            } finally { if(input!=null)input.delete(); }
        },"graphics-driver-import").start();
    }
    @Override protected void onSaveInstanceState(Bundle state) {
        state.putBoolean("importing",busy); super.onSaveInstanceState(state);
    }
    @Override public void onBackPressed() { if(!busy)super.onBackPressed(); }
    @Override protected void onDestroy() {
        if(progress != null)progress.dismiss();
        super.onDestroy();
        if(isFinishing())android.os.Process.killProcess(android.os.Process.myPid());
    }
}
