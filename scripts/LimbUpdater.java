package com.max2idea.android.limbo.main;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.provider.Settings;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import androidx.core.content.FileProvider;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.*;
import java.net.*;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.Locale;

public final class LimbUpdater {
    private static final String API = "https://api.github.com/repos/Jfdedit3/Limb/releases/latest";
    private final Activity activity;
    private volatile boolean busy;
    private File apk;
    private static final class NoRelease extends IOException {}
    public LimbUpdater(Activity activity) { this.activity=activity; }

    private static HttpURLConnection connect(String url) throws Exception {
        URL u=new URL(url);
        for(int i=0;i<8;i++){
            if(!"https".equals(u.getProtocol())) throw new IOException("HTTPS requis");
            HttpURLConnection c=(HttpURLConnection)u.openConnection();
            c.setInstanceFollowRedirects(false);
            c.setConnectTimeout(15000); c.setReadTimeout(30000);
            c.setRequestProperty("User-Agent","Limb-ARM64-Updater");
            int status=c.getResponseCode();
            if(status>=300 && status<400){
                String loc=c.getHeaderField("Location"); c.disconnect();
                if(loc==null) throw new IOException("Redirection invalide");
                u=new URL(u,loc); continue;
            }
            if(status!=200){c.disconnect();if(status==404 && API.equals(url))throw new NoRelease();throw new IOException("HTTP "+status);}
            return c;
        }
        throw new IOException("Trop de redirections");
    }
    private static String read(String url) throws Exception {
        HttpURLConnection c=connect(url);
        try(InputStream in=c.getInputStream(); ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] b=new byte[8192]; int n;
            while((n=in.read(b))!=-1){out.write(b,0,n);if(out.size()>2097152)throw new IOException("Réponse trop volumineuse");}
            return out.toString("UTF-8");
        } finally {c.disconnect();}
    }
    private PackageInfo installed() throws Exception {
        return activity.getPackageManager().getPackageInfo(activity.getPackageName(),PackageManager.GET_SIGNATURES);
    }
    public String version(){
        try{return installed().versionName+" ("+installed().versionCode+")";}catch(Exception e){return "?";}
    }
    private void ui(Runnable r){activity.runOnUiThread(()->{if(!activity.isFinishing()&&!activity.isDestroyed())r.run();});}
    private void message(String s){new AlertDialog.Builder(activity).setTitle("Mises à jour Limb").setMessage(s).setPositiveButton("OK",null).show();}
    public void check(boolean auto){
        if(busy)return;
        busy=true;
        new Thread(()->{
            try{
                JSONObject release=new JSONObject(read(API));
                String tag=release.getString("tag_name");
                if(!tag.matches("v[0-9]+"))throw new IOException("Version de publication invalide");
                int version=Integer.parseInt(tag.substring(1));
                if(version<=installed().versionCode){busy=false;if(!auto)ui(()->message("Limb est à jour : "+version()));return;}
                JSONArray assets=release.getJSONArray("assets");
                JSONObject binary=null,hash=null;
                for(int i=0;i<assets.length();i++){
                    JSONObject a=assets.getJSONObject(i);
                    if("Limb-ARM64.apk".equals(a.getString("name")))binary=a;
                    if("Limb-ARM64.apk.sha256".equals(a.getString("name")))hash=a;
                }
                if(binary==null||hash==null)throw new IOException("APK ou empreinte absente");
                final String url=binary.getString("browser_download_url");
                final long size=binary.getLong("size");
                final String sha=read(hash.getString("browser_download_url")).trim().split("\\s+")[0].toLowerCase(Locale.ROOT);
                if(!sha.matches("[a-f0-9]{64}")||size<=0)throw new IOException("Métadonnées invalides");
                ui(()->{
                    busy=false;
                    if(auto) download(url,size,sha,version);
                    else new AlertDialog.Builder(activity).setTitle("Nouvelle version "+tag)
                        .setMessage(String.format(Locale.FRANCE,"Installée : %s\nTaille : %.1f Mo",version(),size/1048576.0))
                        .setPositiveButton("Télécharger",(d,w)->download(url,size,sha,version))
                        .setNegativeButton("Plus tard",null).show();
                });
            }catch(NoRelease e){busy=false;if(!auto)ui(()->new AlertDialog.Builder(activity).setTitle("Mises à jour Limb").setMessage("Aucune mise à jour publique disponible pour le moment. Version installée : "+version()).setPositiveButton("OK",null).setNeutralButton("GitHub",(d,w)->activity.startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse("https://github.com/Jfdedit3/Limb/releases")))).show());}
            catch(Exception e){busy=false;if(!auto)ui(()->message("Vérification impossible : "+e.getMessage()));}
        }).start();
    }
    private void download(String url,long size,String sha,int version){
        if(busy)return;
        busy=true;
        LinearLayout box=new LinearLayout(activity);box.setOrientation(LinearLayout.VERTICAL);box.setPadding(32,24,32,24);
        TextView status=new TextView(activity); status.setText("Connexion…");box.addView(status);
        ProgressBar bar=new ProgressBar(activity,null,android.R.attr.progressBarStyleHorizontal);bar.setMax(100);box.addView(bar);
        final java.util.concurrent.atomic.AtomicBoolean cancel=new java.util.concurrent.atomic.AtomicBoolean(false);
        AlertDialog dialog=new AlertDialog.Builder(activity).setTitle("Téléchargement de Limb").setView(box).setCancelable(false)
            .setNegativeButton("Annuler",(d,w)->cancel.set(true)).create();dialog.show();
        new Thread(()->{
            File tmp=null;
            try{
                File dir=new File(activity.getCacheDir(),"limb-updates");if(!dir.mkdirs()&&!dir.isDirectory())throw new IOException("Cache inaccessible");
                tmp=new File(dir,"update.part.apk");File target=new File(dir,"Limb-ARM64.apk");
                MessageDigest md=MessageDigest.getInstance("SHA-256");
                HttpURLConnection c=connect(url); long total=0,start=System.nanoTime(),last=0;
                try(InputStream in=c.getInputStream();FileOutputStream out=new FileOutputStream(tmp)){
                    byte[] b=new byte[131072];int n;
                    while((n=in.read(b))!=-1){
                        if(cancel.get())throw new IOException("Annulé");
                        total+=n;if(total>size)throw new IOException("Taille incorrecte");
                        out.write(b,0,n);md.update(b,0,n);
                        long now=System.nanoTime();
                        if(now-last>200000000L||total==size){
                            last=now;final long bytes=total;final double speed=bytes/1048576.0/Math.max(.1,(now-start)/1e9);
                            ui(()->{bar.setProgress((int)(bytes*100/size));status.setText(String.format(Locale.FRANCE,"%.1f / %.1f Mo · %.1f Mo/s",bytes/1048576.0,size/1048576.0,speed));});
                        }
                    }
                }finally{c.disconnect();}
                StringBuilder hex=new StringBuilder();for(byte b:md.digest())hex.append(String.format(Locale.ROOT,"%02x",b&255));
                if(cancel.get()||total!=size||!hex.toString().equals(sha))throw new IOException("Intégrité APK incorrecte");
                PackageInfo current=installed();
                PackageInfo incoming=activity.getPackageManager().getPackageArchiveInfo(tmp.getAbsolutePath(),PackageManager.GET_SIGNATURES);
                if(incoming==null||!current.packageName.equals(incoming.packageName)||incoming.versionCode!=version||version<=current.versionCode||
                    current.signatures==null||incoming.signatures==null||!Arrays.equals(current.signatures,incoming.signatures))
                    throw new IOException("APK incompatible ou signature différente");
                if(target.exists()&&!target.delete())throw new IOException("Cache occupé");
                if(!tmp.renameTo(target))throw new IOException("Impossible de finaliser l'APK");
                apk=target;busy=false;
                ui(()->{dialog.dismiss();install();});
            }catch(Exception e){if(tmp!=null)tmp.delete();busy=false;ui(()->{dialog.dismiss();if(!cancel.get())message(e.getMessage());});}
        }).start();
    }
    public void install(){
        if(apk==null||!apk.isFile()){message("Téléchargez d'abord une mise à jour.");return;}
        if(Build.VERSION.SDK_INT>=26&&!activity.getPackageManager().canRequestPackageInstalls()){
            new AlertDialog.Builder(activity).setTitle("Autorisation Android").setMessage("Autorisez Limb à installer des applications, puis revenez et choisissez Installer l’APK téléchargé.")
                .setPositiveButton("Autoriser",(d,w)->activity.startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,Uri.parse("package:"+activity.getPackageName())))).setNegativeButton("Annuler",null).show();return;
        }
        Uri uri=FileProvider.getUriForFile(activity,activity.getPackageName()+".updates",apk);
        Intent i=new Intent(Intent.ACTION_VIEW);i.setDataAndType(uri,"application/vnd.android.package-archive");i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try{activity.startActivity(i);}catch(Exception e){message(e.getMessage());}
    }
}
