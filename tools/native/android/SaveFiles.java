// SPDX-License-Identifier: GPL-2.0-or-later
package org.triaevum.android;

import android.content.*;
import android.net.Uri;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;

/** Small immutable snapshots cross the native commit boundary; document I/O runs on one worker. */
public final class SaveFiles {
    static final ExecutorService WORK=Executors.newSingleThreadExecutor(r->new Thread(r,"retuned-save-files"));
    private static volatile String status="";
    static SharedPreferences prefs(Context c){return c.getSharedPreferences("save-files",0);}
    static File root(Context c)throws IOException {
        return new File(PreparedGameStorage.root(c),"saves");
    }
    static Uri folder(Context c){String value=prefs(c).getString("tree","");return value.isEmpty()?null:Uri.parse(value);}
    public static String status(){return status;}
    static void status(String text){status=text;}
    static void baseline(Context c,Map<String,byte[]> files){if(!prefs(c).edit().putString("baseline",SaveFilesCore.digest(files)).commit())throw new IllegalStateException("Could not save folder sync state");}
    static void prepare(Context c)throws IOException {
        Uri tree=folder(c);if(tree==null){status="Se usa la carpeta de partidas de la aplicación.";return;}
        SaveDocumentStore store=new SaveDocumentStore(c,tree);Map<String,byte[]> remote=store.read(),local=SaveFilesCore.local(root(c));
        String base=prefs(c).getString("baseline","");String r=SaveFilesCore.digest(remote),l=SaveFilesCore.digest(local);
        if(r.equals(l)){baseline(c,local);status="La carpeta personalizada de partidas está actualizada.";return;}
        if(base.isEmpty()||(!r.equals(base)&&!l.equals(base)))throw new IOException("Both app saves and folder saves changed. Open Save files and choose Use folder saves or Keep app saves.");
        if(r.equals(base))store.publish(local,base);
        else {
            if(remote.isEmpty())throw new IOException("The selected folder has no saves. App saves are preserved. Open Save files to choose which copy to keep.");
            SaveFilesCore.install(root(c),remote); // Preserve other local slots; synchronize their merged set as well.
            local=SaveFilesCore.local(root(c));store.publish(local,r);
        }
        baseline(c,local);status="La carpeta personalizada de partidas está actualizada.";
    }
    public static void committed(Context context){
        Context c=context.getApplicationContext();if(folder(c)==null)return;
        try{
            final Map<String,byte[]> snapshot=SaveFilesCore.local(root(c));
            WORK.execute(()->{try{Uri tree=folder(c);if(tree==null)return;SaveDocumentStore store=new SaveDocumentStore(c,tree);store.publish(snapshot,prefs(c).getString("baseline",""));baseline(c,snapshot);status="Partida copiada a la carpeta personalizada.";}catch(Exception e){status="La carpeta personalizada requiere atención: "+message(e)+" Las partidas de la aplicación están a salvo."; }});
        }catch(Exception e){status="No se pudieron sincronizar las partidas: "+message(e);}
    }
    static void useFolder(Context c,Uri tree,boolean keepApp)throws IOException {
        SaveDocumentStore store=new SaveDocumentStore(c,tree);store.probe();Map<String,byte[]> remote=store.read(),local=SaveFilesCore.local(root(c));
        if(!keepApp&&!remote.isEmpty()){SaveFilesCore.install(root(c),remote);local=SaveFilesCore.local(root(c));}
        else if(keepApp){Map<String,byte[]> missing=new TreeMap<>(remote);for(String name:local.keySet())missing.remove(name);if(!missing.isEmpty()){SaveFilesCore.install(root(c),missing);local=SaveFilesCore.local(root(c));}}
        store.publish(local,SaveFilesCore.digest(remote));
        if(!prefs(c).edit().putString("tree",tree.toString()).putString("baseline",SaveFilesCore.digest(local)).commit())throw new IOException("Could not retain save folder selection");
        status="Carpeta personalizada seleccionada. Las partidas se cargan antes de jugar y se actualizan después de guardar en el juego.";
    }
    static String message(Exception e){return e.getMessage()==null?e.getClass().getSimpleName():e.getMessage();}
    public static void open(android.app.Activity activity){open(activity,"");}
    public static void open(android.app.Activity activity,String action){activity.runOnUiThread(()->activity.startActivity(new Intent(activity,SaveFilesActivity.class).putExtra("return-to-caller",true).putExtra("action",action)));}
    public static void launch(android.app.Activity activity){activity.startActivity(new Intent(activity,SaveFilesActivity.class).putExtra("launch-game",true));activity.finish();}
}
