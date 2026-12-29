package hu.kgkiranytu.proba;
import android.app.*;
import android.app.job.*;
import android.content.*;
import java.io.*;
import java.net.*;
import java.time.*;
import java.util.*;
import org.json.*;
/** Értesítések szerver nélkül: a telefon maga nézi meg a beállított határidőket és a nyilvános adatfájlt. */
public final class Ertesito extends JobService {
 static final int HATARIDO=1,HIR=2,HETI=2;
 static final ZoneId BP=ZoneId.of("Europe/Budapest");
 private volatile Thread fut;
 static SharedPreferences tar(Context c){return c.getSharedPreferences("ertesito",MODE_PRIVATE);}
 static boolean szabad(Context c){return c.getSystemService(NotificationManager.class).areNotificationsEnabled();}

 /** Amit a számítás a telefonból használ, hogy telefon nélkül is kipróbálható legyen. */
 interface Hely{boolean szabad();String olvas(String k,String ha);void ir(String k,String v);void szol(String csatorna,int id,String cim,String szoveg,String oldal);}
 static Hely hely(Context c){return new Hely(){
  public boolean szabad(){return Ertesito.szabad(c);}
  public String olvas(String k,String ha){return tar(c).getString(k,ha);}
  public void ir(String k,String v){tar(c).edit().putString(k,v).commit();}
  public void szol(String a,int id,String b,String t,String o){Ertesito.szol(c,a,id,b,t,o);}};}

 /** Az oldal által küldött beállítás mentése. Ami ki van kapcsolva, arra nem indul semmi. */
 static void hataridok(Context c,JSONObject o){
  JSONArray l=o.optBoolean("be")?o.optJSONArray("lista"):null;
  JSONArray k=o.optBoolean("be")?o.optJSONArray("orak"):null;
  tar(c).edit().putString("lista",l==null?"[]":l.toString()).putString("orak",k==null?"[]":k.toString()).commit();
  utemez(c,HATARIDO,l!=null&&l.length()>0||k!=null&&k.length()>0);
  ora(c);
 }
 static void hirek(Context c,JSONObject o){
  tar(c).edit().putString("hir",o.toString()).apply();
  utemez(c,HIR,o.optBoolean("hirek")||o.optBoolean("esemenyek"));
 }
 private static void utemez(Context c,int id,boolean be){
  JobScheduler s=c.getSystemService(JobScheduler.class);
  if(!be){s.cancel(id);return;}
  if(s.getPendingJob(id)!=null)return;
  JobInfo.Builder b=new JobInfo.Builder(id,new ComponentName(c,Ertesito.class)).setPersisted(true).setPeriodic((id==HIR?6:1)*3600000L);
  if(id==HIR)b.setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY);
  s.schedule(b.build());
 }

 @Override public boolean onStartJob(JobParameters p){
  fut=new Thread(()->{
   boolean ujra=false;
   try{if(p.getJobId()==HIR)hirNezes(hely(this),letolt(new JSONObject(tar(this).getString("hir","{}")).getString("url")),ZonedDateTime.now(BP));else{ora(this);hataridoNezes(hely(this),ZonedDateTime.now(BP));}}
   catch(IOException e){ujra=true;}catch(Exception e){/* hibás adatnál a következő alkalom próbálja újra */}
   jobFinished(p,ujra);
  });fut.start();return true;
 }
 @Override public boolean onStopJob(JobParameters p){if(fut!=null)fut.interrupt();return true;}

 private static String letolt(String cim)throws IOException{
  if(!cim.startsWith("https://"))throw new IOException("cim");
  HttpURLConnection k=(HttpURLConnection)new URL(cim).openConnection();k.setConnectTimeout(15000);k.setReadTimeout(15000);
  try(InputStream in=k.getInputStream();ByteArrayOutputStream b=new ByteArrayOutputStream()){
   if(k.getResponseCode()!=200)throw new IOException("valasz");
   byte[] c=new byte[16384];int n;while((n=in.read(c))!=-1){b.write(c,0,n);if(b.size()>4000000)throw new IOException("nagy");}
   return b.toString("UTF-8");
  }finally{k.disconnect();}
 }

 /** A határidő előtti napon 9 óra után szól, mindegyikről egyszer. */
 static int hataridoNezes(Hely c,ZonedDateTime most)throws JSONException{
  if(!c.szabad())return 0;
  JSONArray l=new JSONArray(c.olvas("lista","[]")),v=new JSONArray(c.olvas("szolt","[]"));
  Set<String> volt=new HashSet<>(),marad=new LinkedHashSet<>();int n=0;for(int i=0;i<v.length();i++)volt.add(v.getString(i));
  for(int i=0;i<l.length();i++){
   JSONObject x=l.getJSONObject(i);LocalDate nap=LocalDate.parse(x.getString("a")),ma=most.toLocalDate();String kulcs=x.getString("a")+x.getString("cim");
   if(ma.isAfter(nap))continue;
   if(volt.contains(kulcs)){marad.add(kulcs);continue;}
   if(most.isBefore(nap.minusDays(1).atTime(9,0).atZone(BP)))continue;
   String t=x.optString("szoveg");if(ma.equals(nap))t=t.replaceFirst("^Holnap","Ma").replaceFirst("^Tomorrow","Today");
   c.szol("hataridok",kulcs.hashCode(),x.getString("cim"),t,x.optString("oldal","hataridoim"));marad.add(kulcs);n++;
  }
  c.ir("szolt",new JSONArray(marad).toString());return n;
 }

 /** Óra előtti jelzés: szól, ami esedékes, és beállítja a következőt. Újraindítás után is ez fut. */
 public static final class Ora extends BroadcastReceiver{@Override public void onReceive(Context c,Intent i){ora(c);}}
 static synchronized void ora(Context c){
  long k=0;try{k=oraNezes(hely(c),ZonedDateTime.now(BP));}catch(Exception e){/* hibás adatnál nincs jelzés */}
  AlarmManager m=c.getSystemService(AlarmManager.class);
  // Pontos ébresztéshez külön engedély kellene. Az első tízperces ablakban szól, a második takarékos módban is.
  for(int n=0;n<2;n++){
   PendingIntent p=PendingIntent.getBroadcast(c,n,new Intent(c,Ora.class),PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);
   if(k==0)m.cancel(p);else if(n==0)m.setWindow(AlarmManager.RTC_WAKEUP,k,600000,p);else m.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP,k,p);
  }
 }
 /** 35 perccel az óra előttől az óra kezdetéig szól, mindegyikről egyszer. Eredmény: a következő jelzés ideje, vagy 0. */
 static long oraNezes(Hely c,ZonedDateTime most)throws JSONException{
  JSONArray l=new JSONArray(c.olvas("orak","[]")),v=new JSONArray(c.olvas("oraszolt","[]"));
  Set<String> volt=new HashSet<>(),marad=new LinkedHashSet<>();for(int i=0;i<v.length();i++)volt.add(v.getString(i));
  long kov=0;boolean szabad=c.szabad();
  for(int i=0;i<l.length();i++){
   JSONObject x=l.getJSONObject(i);ZonedDateTime a=LocalDateTime.parse(x.getString("kezdet")).atZone(BP),j=a.minusMinutes(35);String kulcs=x.getString("kezdet")+x.getString("cim");
   if(!most.isBefore(a))continue;
   if(most.isBefore(j)){long t=j.toInstant().toEpochMilli();if(kov==0||t<kov)kov=t;continue;}
   if(!szabad)continue;
   if(!volt.contains(kulcs))c.szol("orak",kulcs.hashCode(),x.getString("cim"),x.optString("szoveg"),"oraim");
   marad.add(kulcs);
  }
  c.ir("oraszolt",new JSONArray(marad).toString());return kov;
 }

 /** Új hír vagy esemény esetén szól, hét nap alatt legfeljebb kétszer. A többi a következő értesítésbe kerül. */
 static int hirNezes(Hely c,String adat,ZonedDateTime most)throws JSONException{
  if(!c.szabad())return 0;
  JSONObject b=new JSONObject(c.olvas("hir","{}")),r=new JSONObject(adat).getJSONObject("reszek");boolean en=b.optBoolean("en");
  Set<String> latott=new HashSet<>();JSONArray l=b.optJSONArray("latott");for(int i=0;l!=null&&i<l.length();i++)latott.add(l.getString(i));
  List<String> uj=new ArrayList<>(),cimek=new ArrayList<>();boolean csakEsemeny=true;
  if(b.optBoolean("hirek")){JSONArray h=r.getJSONArray("hirek");for(int i=0;i<h.length();i++){String u=h.getJSONArray(i).getString(1);if(!latott.contains(u)){uj.add(u);cimek.add(h.getJSONArray(i).getString(0));csakEsemeny=false;}}}
  if(b.optBoolean("esemenyek")){JSONArray h=r.getJSONArray("esemenyek");for(int i=0;i<h.length();i++){String u=h.getJSONObject(i).getString("u");if(!latott.contains(u)){uj.add(u);cimek.add(h.getJSONObject(i).getString("n"));}}}
  if(uj.isEmpty())return 0;
  long t=most.toInstant().toEpochMilli();JSONArray regi=new JSONArray(c.olvas("mikor","[]")),mikor=new JSONArray();
  for(int i=0;i<regi.length();i++)if(t-regi.getLong(i)<7*86400000L)mikor.put(regi.getLong(i));
  if(mikor.length()>=HETI)return 0;
  int n=uj.size();
  c.szol("hirek",HIR,n==1?(en?"New from the faculty":"Új a Karon"):(en?n+" new items from the faculty":n+" újdonság a Karon"),cimek.get(0),csakEsemeny?"esemenyek":"hirek");
  for(String u:uj)l=(l==null?new JSONArray():l).put(u);
  mikor.put(t);b.put("latott",l);c.ir("hir",b.toString());c.ir("mikor",mikor.toString());return n;
 }

 private static void szol(Context c,String csatorna,int id,String cim,String szoveg,String oldal){
  NotificationManager m=c.getSystemService(NotificationManager.class);
  m.createNotificationChannel(new NotificationChannel(csatorna,csatorna.equals("hirek")?"Hírek és események":csatorna.equals("orak")?"Óráim":"Határidők",NotificationManager.IMPORTANCE_DEFAULT));
  PendingIntent p=PendingIntent.getActivity(c,oldal.hashCode(),new Intent(c,MainActivity.class).putExtra("oldal",oldal).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_SINGLE_TOP|Intent.FLAG_ACTIVITY_CLEAR_TOP),PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);
  m.notify(id,new Notification.Builder(c,csatorna).setSmallIcon(c.getResources().getIdentifier("ertesites","drawable",c.getPackageName()))
   .setContentTitle(cim).setContentText(szoveg).setStyle(new Notification.BigTextStyle().bigText(szoveg)).setColor(0xff08265b).setAutoCancel(true).setContentIntent(p).build());
 }
}
