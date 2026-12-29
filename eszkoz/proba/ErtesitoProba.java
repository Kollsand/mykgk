package hu.kgkiranytu.proba;
import java.nio.file.*;import java.time.*;import java.util.*;import org.json.*;
/** Telefon nélküli próba: java -cp <osztályok>:<android-all.jar> hu.kgkiranytu.proba.ErtesitoProba web/adatok.json */
public class ErtesitoProba{
 static class H implements Ertesito.Hely{Map<String,String> m=new HashMap<>();List<String> k=new ArrayList<>();boolean sz=true;
  public boolean szabad(){return sz;}public String olvas(String a,String b){return m.getOrDefault(a,b);}public void ir(String a,String b){m.put(a,b);}
  public void szol(String a,int i,String b,String t,String o){k.add(a+"|"+b+"|"+t+"|"+o);}}
 static int jo;static void egy(Object a,Object b){if(!a.equals(b))throw new AssertionError(a+" helyett "+b);jo++;}
 static String be(JSONObject r,boolean h,boolean e,int kihagy)throws Exception{JSONArray l=new JSONArray(),n=r.getJSONArray("hirek"),m=r.getJSONArray("esemenyek");
  for(int i=kihagy;i<n.length();i++)l.put(n.getJSONArray(i).getString(1));for(int i=0;i<m.length();i++)l.put(m.getJSONObject(i).getString("u"));
  return new JSONObject().put("hirek",h).put("esemenyek",e).put("latott",l).toString();}
 public static void main(String[] x)throws Exception{
  String adat=new String(Files.readAllBytes(Paths.get(x[0])),"UTF-8");JSONObject r=new JSONObject(adat).getJSONObject("reszek");
  ZonedDateTime t=ZonedDateTime.of(2026,12,29,20,0,0,0,Ertesito.BP);H c=new H();
  c.m.put("hir",be(r,true,true,0));egy(0,Ertesito.hirNezes(c,adat,t));
  c.m.put("hir",be(r,true,false,2));egy(2,Ertesito.hirNezes(c,adat,t));egy(1,c.k.size());egy(0,Ertesito.hirNezes(c,adat,t.plusHours(6)));
  c.m.put("hir",be(r,true,false,1));egy(1,Ertesito.hirNezes(c,adat,t.plusDays(1)));
  c.m.put("hir",be(r,true,false,3));egy(0,Ertesito.hirNezes(c,adat,t.plusDays(2)));// heti keret
  egy(3,Ertesito.hirNezes(c,adat,t.plusDays(7).plusHours(1)));// a keret után pótolja
  c.m.put("hir",be(r,false,true,5));egy(0,Ertesito.hirNezes(c,adat,t.plusDays(30)));
  c.sz=false;c.m.put("hir",be(r,true,true,5));egy(0,Ertesito.hirNezes(c,adat,t.plusDays(60)));c.sz=true;
  for(String s:c.k)System.out.println(s);c.k.clear();
  c.m.put("lista","[{cim:'A',a:'2026-12-31',szoveg:'Holnap. X'},{cim:'B',a:'2027-01-10',szoveg:'Holnap. '}]");
  egy(0,Ertesito.hataridoNezes(c,t));egy(0,Ertesito.hataridoNezes(c,t.plusHours(12)));egy(1,Ertesito.hataridoNezes(c,t.plusHours(13)));egy(0,Ertesito.hataridoNezes(c,t.plusHours(14)));
  egy("hataridok|A|Holnap. X|hataridoim",c.k.get(0));egy(1,Ertesito.hataridoNezes(c,ZonedDateTime.of(2027,1,10,1,0,0,0,Ertesito.BP)));egy("hataridok|B|Ma. |hataridoim",c.k.get(1));
  egy(0,Ertesito.hataridoNezes(c,ZonedDateTime.of(2027,1,11,1,0,0,0,Ertesito.BP)));
  c.k.clear();c.m.put("orak","[{kezdet:'2027-01-14T08:00',cim:'08:00 P',szoveg:'TA.2.14'},{kezdet:'2027-01-14T08:20',cim:'08:20 M',szoveg:''},{kezdet:'2027-03-29T10:00',cim:'10:00 S',szoveg:''}]");
  ZonedDateTime o=ZonedDateTime.of(2027,1,14,8,0,0,0,Ertesito.BP);
  egy(o.minusMinutes(35).toInstant().toEpochMilli(),Ertesito.oraNezes(c,o.minusDays(3)));egy(0,c.k.size());
  egy(o.minusMinutes(15).toInstant().toEpochMilli(),Ertesito.oraNezes(c,o.minusMinutes(35)));egy("orak|08:00 P|TA.2.14|oraim",c.k.get(0));
  Ertesito.oraNezes(c,o.minusMinutes(30));egy(1,c.k.size());Ertesito.oraNezes(c,o.minusMinutes(5));egy(2,c.k.size());
  egy(ZonedDateTime.of(2027,3,29,9,25,0,0,Ertesito.BP).toInstant().toEpochMilli(),Ertesito.oraNezes(c,o.plusHours(1)));egy(2,c.k.size());
  c.m.put("orak","[]");egy(0L,Ertesito.oraNezes(c,o));
  System.out.println(jo+" ellenőrzés rendben");}
}
