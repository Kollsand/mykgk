package hu.kgkiranytu.proba;
import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.CalendarContract;
import android.view.WindowInsets;
import android.webkit.*;
import android.widget.FrameLayout;
import android.widget.Toast;
import java.io.*;
import java.time.*;
import org.json.*;
/** A csomagolt weboldalt mutatja; minden külső link a telefon saját alkalmazásában nyílik. */
public final class MainActivity extends Activity {
 static final String HOME="https://appassets.androidplatform.net/";
 private WebView view;
 private String oldal;
 private JSONObject var;
 @Override public void onCreate(Bundle state){
  super.onCreate(state);
  view=new WebView(this);
  FrameLayout layout=new FrameLayout(this);layout.setBackgroundColor(Color.rgb(16,38,89));layout.addView(view);
  if(Build.VERSION.SDK_INT>=35)layout.setOnApplyWindowInsetsListener((v,w)->{
   android.graphics.Insets a=w.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());
   v.setPadding(a.left,a.top,a.right,a.bottom);return WindowInsets.CONSUMED;});
  setContentView(layout);
  WebSettings s=view.getSettings();
  s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(false);
  oldal=getIntent().getStringExtra("oldal");
  // Csak a becsomagolt oldal éri el: más lap ebben a nézetben nem nyílhat meg.
  view.addJavascriptInterface(new Hid(),"kgkAndroid");
  view.setWebViewClient(new WebViewClient(){
   @Override public void onPageFinished(WebView v,String u){megnyit();}
   // A lapon belülről csak a friss adatfájl tölthető le, minden más hálózati kérés tiltva marad.
   @Override public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest q){
    Uri u=q.getUrl();String p=u.getPath();
    if(q.isForMainFrame()||"data".equals(u.getScheme())||"https".equals(u.getScheme())&&p!=null&&p.endsWith("/adatok.json"))return null;
    return new WebResourceResponse("text/plain","UTF-8",new ByteArrayInputStream(new byte[0]));
   }
   @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest q){
    Uri u=q.getUrl();String k=u.getScheme();
    if(u.toString().startsWith(HOME))return false;
    if(q.isForMainFrame()&&("https".equals(k)||"http".equals(k)||"mailto".equals(k)||"tel".equals(k))){
     String a="mailto".equals(k)?Intent.ACTION_SENDTO:"tel".equals(k)?Intent.ACTION_DIAL:Intent.ACTION_VIEW;
     try{startActivity(new Intent(a,u));}
     catch(ActivityNotFoundException e){Toast.makeText(MainActivity.this,"Nincs megfelelő alkalmazás.",Toast.LENGTH_SHORT).show();}
    }
    return true;
   }});
  try(InputStream in=getAssets().open("index.html");ByteArrayOutputStream b=new ByteArrayOutputStream()){
   byte[] c=new byte[16384];int n;while((n=in.read(c))!=-1)b.write(c,0,n);
   view.loadDataWithBaseURL(HOME+"index.html",b.toString("UTF-8"),"text/html","UTF-8",HOME+"index.html");
  }catch(IOException e){finish();}
 }
 @Override protected void onNewIntent(Intent i){super.onNewIntent(i);oldal=i.getStringExtra("oldal");megnyit();}
 private void megnyit(){if(oldal!=null&&oldal.matches("[a-z-]+"))view.evaluateJavascript("location.hash='#"+oldal+"'",null);oldal=null;}

 /** Az oldal kérései: értesítés, naptár, megosztás. */
 private final class Hid{
  @JavascriptInterface public String post(String s){
   try{JSONObject o=new JSONObject(s);
    switch(o.getString("t")){
     case "naptar":runOnUiThread(()->naptar(o));return "ok";
     case "fajl":runOnUiThread(()->{try{startActivityForResult(new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"),2);}catch(ActivityNotFoundException e){Toast.makeText(MainActivity.this,"Nincs megfelelő alkalmazás.",Toast.LENGTH_SHORT).show();}});return "ok";
     case "megosztas":runOnUiThread(()->indit(Intent.createChooser(new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT,o.optString("szoveg")),null)));return "ok";
     case "emlekezteto":case "hirek":
      if(o.optBoolean("kerdez")&&!Ertesito.szabad(MainActivity.this)&&Build.VERSION.SDK_INT>=33&&checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED){
       runOnUiThread(()->{var=o;requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},1);});return "var";}
      return beallit(o);
    }
   }catch(JSONException e){/* ismeretlen kérés */}
   return "ismeretlen";
  }
 }
 private String beallit(JSONObject o){
  boolean szabad=Ertesito.szabad(this);
  if("hirek".equals(o.optString("t")))Ertesito.hirek(this,o);else Ertesito.hataridok(this,o);
  return szabad?"ok":"tiltva";
 }
 // A kiválasztott naptárfájl szövege csak az oldalnak megy át, az app nem másolja és nem küldi el.
 @Override protected void onActivityResult(int k,int e,Intent i){
  super.onActivityResult(k,e,i);if(k!=2||e!=RESULT_OK||i==null||i.getData()==null)return;
  try(InputStream in=getContentResolver().openInputStream(i.getData());ByteArrayOutputStream b=new ByteArrayOutputStream()){
   byte[] c=new byte[16384];int n;while((n=in.read(c))!=-1&&b.size()<5000000)b.write(c,0,n);
   view.evaluateJavascript("window.kgkFajl&&kgkFajl("+JSONObject.quote(b.toString("UTF-8")).replace("\u2028","\\u2028").replace("\u2029","\\u2029")+")",null);
  }catch(Exception x){Toast.makeText(this,"A fájl nem olvasható.",Toast.LENGTH_SHORT).show();}
 }
 @Override public void onRequestPermissionsResult(int k,String[] p,int[] e){
  if(var==null)return;String v=beallit(var);var=null;view.evaluateJavascript("window.kgkValasz&&kgkValasz('"+v+"')",null);
 }
 private void naptar(JSONObject o){
  try{long a=LocalDate.parse(o.getString("a")).atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli(),b=LocalDate.parse(o.getString("b")).plusDays(1).atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli();
   indit(new Intent(Intent.ACTION_INSERT,CalendarContract.Events.CONTENT_URI).putExtra(CalendarContract.EXTRA_EVENT_BEGIN_TIME,a).putExtra(CalendarContract.EXTRA_EVENT_END_TIME,b)
    .putExtra(CalendarContract.EXTRA_EVENT_ALL_DAY,true).putExtra(CalendarContract.Events.TITLE,o.optString("cim")).putExtra(CalendarContract.Events.DESCRIPTION,o.optString("jegyzet")));
  }catch(Exception e){/* hibás dátum */}
 }
 private void indit(Intent i){try{startActivity(i);}catch(ActivityNotFoundException e){Toast.makeText(this,"Nincs megfelelő alkalmazás.",Toast.LENGTH_SHORT).show();}}
 @Override public void onBackPressed(){if(view.canGoBack())view.goBack();else super.onBackPressed();}
}
