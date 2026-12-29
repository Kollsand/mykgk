package hu.kgkiranytu.proba;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.WindowInsets;
import android.webkit.*;
import android.widget.FrameLayout;
import android.widget.Toast;
import java.io.*;
/** A csomagolt weboldalt mutatja; minden külső link a telefon saját alkalmazásában nyílik. */
public final class MainActivity extends Activity {
 static final String HOME="https://appassets.androidplatform.net/";
 private WebView view;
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
  view.setWebViewClient(new WebViewClient(){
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
 @Override public void onBackPressed(){if(view.canGoBack())view.goBack();else super.onBackPressed();}
}
