// SPDX-License-Identifier: GPL-2.0-or-later
package org.triaevum.android;

import android.app.*;
import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.os.*;
import android.provider.OpenableColumns;
import android.graphics.Color;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.util.*;

/** Available before gameplay; file replacement never happens in a running guest session. */
public final class SaveFilesActivity extends Activity {
    private static final int IMPORT=4620,EXPORT=4621,FOLDER=4622;
    private long generation=0;private boolean busy=false;private TextView message;private final List<Button> buttons=new ArrayList<>(),customButtons=new ArrayList<>();
    private final Handler handler=new Handler(Looper.getMainLooper());
    private final Runnable refresh=new Runnable(){public void run(){if(message!=null)message.setText(SaveFiles.status());for(Button b:customButtons)b.setVisibility(SaveFiles.folder(SaveFilesActivity.this)==null?View.GONE:View.VISIBLE);handler.postDelayed(this,500);}};
    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    @Override public void onCreate(Bundle state){
        super.onCreate(state);ScrollView scroll=new ScrollView(this);scroll.setFillViewport(true);scroll.setFitsSystemWindows(true);scroll.setBackgroundColor(Color.rgb(8,14,20));
        LinearLayout panel=new LinearLayout(this);panel.setOrientation(LinearLayout.VERTICAL);panel.setPadding(dp(28),dp(24),dp(28),dp(24));scroll.addView(panel);
        text(panel,"Ocarina ReTuned — Partidas",22);
        text(panel,"Importa partidas de Citra/Azahar o exporta un ZIP. Los estados de guardado son independientes.",17);
        text(panel,"Para Syncthing, elige una carpeta como Documents/ReTuned Saves. Los cambios se cargarán al volver a abrir la aplicación; las nuevas partidas se copiarán automáticamente. Juega en un solo dispositivo sincronizado a la vez.",17);
        message=text(panel,"",16);
        button(panel,"Importar partidas",()->picker(new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_ALLOW_MULTIPLE,true).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION),IMPORT));
        button(panel,"Exportar partidas",()->picker(new Intent(Intent.ACTION_CREATE_DOCUMENT).setType("application/zip").addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_TITLE,"Ocarina-ReTuned-Saves.zip"),EXPORT));
        button(panel,"Elegir carpeta personalizada",()->picker(new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE).putExtra(Intent.EXTRA_LOCAL_ONLY,true).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION),FOLDER));
        button(panel,"Usar partidas de la carpeta",()->resolve(false));customButtons.add(buttons.get(buttons.size()-1));
        button(panel,"Conservar partidas de la aplicación",()->resolve(true));customButtons.add(buttons.get(buttons.size()-1));
        button(panel,"Use app save folder",()->{
            if(SaveFiles.folder(this)==null){SaveFiles.status("Se usa la carpeta de partidas de la aplicación.");return;}
            new AlertDialog.Builder(this).setTitle("¿Dejar de usar la carpeta personalizada?").setMessage("Las partidas actuales de la aplicación seguirán disponibles. No se eliminarán los archivos de la carpeta seleccionada.").setNegativeButton("Cancelar",null).setPositiveButton("Usar carpeta de la aplicación",(d,w)->work("Desconectando carpeta personalizada…",()->{if(!SaveFiles.prefs(this).edit().remove("tree").remove("baseline").commit())throw new IOException("No se pudo guardar el ajuste de carpeta");SaveFiles.status("Se usa la carpeta de partidas de la aplicación. Se conservaron los archivos de la carpeta personalizada.");})).show();
        });
        customButtons.add(buttons.get(buttons.size()-1));
        button(panel,"Diagnóstico de inicio",()->startActivity(new Intent(this,StartupDiagnosticsActivity.class)));
        button(panel,getIntent().getBooleanExtra("return-to-caller",false)?"Listo":"Continuar al inicio",this::prepareAndLaunch);
        setContentView(scroll);
        SaveFiles.status(SaveFiles.folder(this)==null?"Se usa la carpeta de partidas de la aplicación.":"Hay una carpeta personalizada seleccionada. El acceso usa el permiso de documentos de Android.");
        if(state==null&&getIntent().getBooleanExtra("launch-game",false))prepareAndLaunch();
        else if(state==null){String action=getIntent().getStringExtra("action");int index="import".equals(action)?0:"export".equals(action)?1:"folder".equals(action)?2:-1;if(index>=0)handler.post(()->buttons.get(index).performClick());}
    }
    private TextView text(LinearLayout parent,String value,int size){TextView v=new TextView(this);v.setText(value);if(size>=20)InterfaceTypography.heading(v);else InterfaceTypography.body(v);v.setTextColor(Color.WHITE);LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.bottomMargin=dp(14);parent.addView(v,p);return v;}
    private void button(LinearLayout parent,String name,Runnable action){Button b=new Button(this);b.setText(name);b.setAllCaps(false);b.setTextColor(Color.WHITE);InterfaceTypography.button(b,false);
        android.graphics.drawable.GradientDrawable shape=new android.graphics.drawable.GradientDrawable();shape.setCornerRadius(dp(10));shape.setColor(new android.content.res.ColorStateList(new int[][]{{android.R.attr.state_pressed},{android.R.attr.state_focused},{}},new int[]{Color.rgb(35,83,137),Color.rgb(35,83,137),Color.rgb(17,38,66)}));b.setBackground(shape);
        b.setMinHeight(dp(52));b.setOnClickListener(v->action.run());LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.bottomMargin=dp(8);parent.addView(b,p);buttons.add(b);}
    private void busy(boolean value){busy=value;for(Button b:buttons)b.setEnabled(!value);}
    private interface Task {void run()throws Exception;}
    private void work(String status,Task task){final long token=++generation;busy(true);SaveFiles.status(status);SaveFiles.WORK.execute(()->{try{task.run();}catch(Exception e){SaveFiles.status("Falló la operación de partidas: "+SaveFiles.message(e)+" Se conservaron las partidas existentes, salvo que la importación ya hubiera terminado.");}finally{runOnUiThread(()->{if(generation==token)busy(false);});}});}
    private void picker(Intent intent,int request){try{startActivityForResult(intent,request);}catch(Exception e){SaveFiles.status("No se pudo abrir el selector de archivos: "+SaveFiles.message(e));}}
    private void prepareAndLaunch(){work("Comprobando la carpeta de partidas…",()->{SaveFiles.prepare(this);runOnUiThread(()->{if(!getIntent().getBooleanExtra("return-to-caller",false))startActivity(new Intent().setClassName(getPackageName(),"org.triaevum.android.RetunedGameActivity"));finish();});});}
    private void resolve(boolean app){Uri tree=SaveFiles.folder(this);if(tree==null){SaveFiles.status("Elige primero una carpeta personalizada para las partidas.");return;}
        new AlertDialog.Builder(this).setTitle(app?"¿Conservar las partidas de la aplicación?":"¿Usar las partidas de la carpeta?")
            .setMessage(app?"Se reemplazarán las partidas coincidentes de la carpeta seleccionada por las de la aplicación.":"Se reemplazarán las partidas coincidentes de la aplicación por las de la carpeta seleccionada. Se conservará una copia local de recuperación.")
            .setNegativeButton("Cancelar",null).setPositiveButton("Continuar",(d,w)->work("Actualizando copias de las partidas…",()->SaveFiles.useFolder(this,tree,app))).show();
    }
    private String name(Uri uri)throws IOException {
        try(Cursor c=getContentResolver().query(uri,new String[]{OpenableColumns.DISPLAY_NAME},null,null,null)){if(c!=null&&c.moveToFirst()&&!c.isNull(0))return c.getString(0);}throw new IOException("Cannot read selected filename");
    }
    @Override protected void onActivityResult(int request,int result,Intent data){
        super.onActivityResult(request,result,data);if(result!=RESULT_OK||data==null){SaveFiles.status("Se canceló la selección. Las partidas no han cambiado.");return;}
        if(request==IMPORT){
            List<Uri> uris=new ArrayList<>();if(data.getClipData()!=null){for(int i=0;i<data.getClipData().getItemCount();i++)uris.add(data.getClipData().getItemAt(i).getUri());}else if(data.getData()!=null)uris.add(data.getData());
            work("Leyendo las partidas seleccionadas…",()->{
                if(uris.isEmpty()||uris.size()>7)throw new IOException("Selecciona hasta siete archivos de partida o un ZIP");Map<String,byte[]> files=new TreeMap<>();
                for(Uri uri:uris){String name=name(uri);try(InputStream in=getContentResolver().openInputStream(uri)){
                    if(name.toLowerCase(Locale.ROOT).endsWith(".zip")){if(uris.size()!=1)throw new IOException("Selecciona un único ZIP, sin otros archivos");files.putAll(SaveFilesCore.readZip(in));}
                    else SaveFilesCore.add(files,name,SaveFilesCore.read(in,Math.max(0,SaveFilesCore.size(name))));
                }}
                runOnUiThread(()->new AlertDialog.Builder(this).setTitle("¿Importar "+files.size()+" archivos de partida?").setMessage("Se reemplazarán las partidas coincidentes de la aplicación. Se conservarán los demás espacios y la carpeta de partidas anterior como copia local de recuperación.")
                    .setNegativeButton("Cancelar",(d,w)->SaveFiles.status("Se canceló la importación. Las partidas no han cambiado."))
                    .setPositiveButton("Importar",(d,w)->work("Importando partidas…",()->{SaveFilesCore.install(SaveFiles.root(this),files);SaveFiles.status("Partidas importadas. Vuelve al inicio para cargarlas.");SaveFiles.committed(this);})).show());
            });
        }else if(request==EXPORT&&data.getData()!=null){Uri uri=data.getData();work("Exportando partidas…",()->{Map<String,byte[]> files=SaveFilesCore.local(SaveFiles.root(this));if(files.isEmpty())throw new IOException("Aún no hay partidas del juego para exportar");try(OutputStream out=getContentResolver().openOutputStream(uri,"wt")){if(out==null)throw new IOException("No se pudo escribir el ZIP seleccionado");SaveFilesCore.writeZip(files,out);}SaveFiles.status("ZIP de partidas exportado. Contiene archivos normales de guardado del juego.");});
        }else if(request==FOLDER&&data.getData()!=null){Uri tree=data.getData();
            try{int flags=data.getFlags()&(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION);if(flags!=(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION))throw new IOException("Elige una carpeta local con permiso de escritura");getContentResolver().takePersistableUriPermission(tree,flags);}catch(Exception e){SaveFiles.status("No se pudo conservar el permiso de carpeta: "+SaveFiles.message(e));return;}
            work("Comprobando la carpeta seleccionada…",()->{SaveDocumentStore store=new SaveDocumentStore(this,tree);store.probe();Map<String,byte[]> remote=store.read(),local=SaveFilesCore.local(SaveFiles.root(this));
                if(remote.isEmpty()||SaveFilesCore.digest(remote).equals(SaveFilesCore.digest(local))){SaveFiles.useFolder(this,tree,true);return;}
                runOnUiThread(()->new AlertDialog.Builder(this).setTitle("Esta carpeta ya contiene partidas").setMessage("Elige qué copia conservar para las partidas coincidentes. Se mantendrán los demás espacios.")
                    .setNegativeButton("Cancelar",(d,w)->SaveFiles.status("Se canceló la selección de carpeta. La selección anterior no ha cambiado."))
                    .setNeutralButton("Conservar partidas de la aplicación",(d,w)->work("Seleccionando carpeta de partidas…",()->SaveFiles.useFolder(this,tree,true)))
                    .setPositiveButton("Usar partidas de la carpeta",(d,w)->work("Seleccionando carpeta de partidas…",()->SaveFiles.useFolder(this,tree,false))).show());
            });
        }
    }
    @Override protected void onResume(){super.onResume();handler.post(refresh);}
    @Override protected void onPause(){handler.removeCallbacks(refresh);super.onPause();}
    @Override public void onBackPressed(){if(!busy)super.onBackPressed();}
}
