"""Két változat: ../proba.html (egy fájl, privát próba) és ../web/ (saját tárhelyre, telepíthető)."""
import pathlib,json,base64,hashlib,re,subprocess
d=pathlib.Path(__file__).parent;o=d.parent;w=o/'web';w.mkdir(exist_ok=True)
s=(d/'app.html').read_text()
nev=json.loads((d/'nev.json').read_text());HU,EN=nev['hu'],nev['en']
assert all(0<len(x)<31 and not set(x)&set('<>&"\'\\`{}') for x in nev.values())
s=s.replace('{{NEV}}',HU).replace('{{NAME}}',EN).replace('{{SZLOGEN}}',nev['szlogen_hu']).replace('{{SLOGAN}}',nev['szlogen_en'])
# KGK Karrier: "hamarosan" = a gomb az appon belüli tájékoztatót nyitja, "el" = a portált.
kar=json.loads((d/'kapcsolok.json').read_text())['karrier']; assert kar in('hamarosan','el')
# A verziószám egy helyen él: android/AndroidManifest.xml.
ver=re.search(r'versionName="([\d.]+)"',(o/'android/AndroidManifest.xml').read_text())[1];s=s.replace('{{VER}}',ver)
# Béta idején ide mennek a hibajelzések. Üresen hagyva a kari cím áll a láblécben.
hiba=json.loads((d/'kapcsolok.json').read_text()).get('hibajelzes','');assert not hiba or re.fullmatch(r'[\w.-]+@([\w-]+\.)*uni-obuda\.hu',hiba)
assert s.count('{{HIBAJELZES}}')==1;s=s.replace('{{HIBAJELZES}}',hiba)
(w/'valtozat.json').write_text(json.dumps({'v':ver}))
assert s.count('/*KARRIER_EL*/false')==1
s=s.replace('/*KARRIER_EL*/false','true' if kar=='el' else 'false')
cim=(d/'cim.txt').read_text().strip()
assert not cim or cim.startswith('https://') and cim.endswith('/')
s=s.replace("/*SITE*/''",json.dumps(cim))
for a,f in (('/*MAP*/null','map.json'),('/*QR*/','qrcode.js'),('/*ADAT*/null','../web/adatok.json'),('/*SEEN*/{}','../frissito/ellenorzott.json')):
    assert s.count(a)==1; s=s.replace(a,(d/f).read_text().replace('</script','<\\/script'))
for f in ('slider2.jpg','mi.jpg','suli.jpg','ad-pm.jpg','ad-emba.jpg','ad-kkv.jpg','fel-1.jpg','fel-2.jpg'):
    s=s.replace(f,'data:image/jpeg;base64,'+base64.b64encode((d/f).read_bytes()).decode())
(o/'proba.html').write_text(s.replace('<!--HOSTED-->\n',''))
head='''<meta name="robots" content="noindex,nofollow"><link rel="manifest" href="manifest.webmanifest"><link rel="icon" href="icon-192.png"><link rel="apple-touch-icon" href="apple-touch-icon.png"><meta name="theme-color" content="#08265b"><meta name="apple-mobile-web-app-title" content="%s">'''%HU
h=s.replace('<!--HOSTED-->',head);(w/'index.html').write_text(h)
# Feliratkozható naptárak a Saját határidőimhez
subprocess.run(['node',str(o/'eszkoz/naptar.mjs')],check=True)
(w/'manifest.webmanifest').write_text(json.dumps({"id":"./","name":HU+" – "+nev["szlogen_hu"],"short_name":HU,"lang":"hu","start_url":"./","scope":"./","display":"standalone","background_color":"#08265b","theme_color":"#08265b","icons":[{"src":f"icon-{n}.png","sizes":f"{n}x{n}","type":"image/png","purpose":p} for n in (192,512) for p in ("any","maskable")]},ensure_ascii=False,indent=1))
v=hashlib.sha1(h.encode()).hexdigest()[:8]
(w/'sw.js').write_text('''const C='kgk-%s',F=['./','adatok.json','manifest.webmanifest','icon-192.png','icon-512.png'];
addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F.map(u=>new Request(u,{cache:'reload'})))).then(()=>skipWaiting())));
addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('kgk-')&&x!==C).map(x=>caches.delete(x)))).then(()=>clients.claim())));
// Előbb a friss oldal, net nélkül a mentett.
addEventListener('fetch',e=>{if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin)return;
 e.respondWith(fetch(e.request,{cache:'no-cache'}).then(r=>{if(r.ok){const k=r.clone();e.waitUntil(caches.open(C).then(c=>c.put(e.request,k)))}return r}).catch(()=>caches.match(e.request,{ignoreSearch:true}).then(r=>r||(e.request.mode==='navigate'?caches.match('./'):Response.error()))))});
'''%v)

# A név az Android- és iOS-projektbe is innen kerül.
v=o/'android/res/values'
if v.exists():(v/'nev.xml').write_text('<resources><string name="app_name">%s</string></resources>\n'%HU)
x=o/'ios/KGKIranytu.xcodeproj/project.pbxproj'
if x.exists():x.write_text(re.sub(r'(CFBundleDisplayName = )"[^"]*"',lambda m:m[1]+'"'+HU+'"',x.read_text()));(o/'ios/KGKIranytu/index.html').write_text((o/'proba.html').read_text())
# A widget saját másolata: net nélkül is van mit mutatnia.
g=o/'ios/MyKGKWidget'
if g.exists():
    a=json.loads((w/'adatok.json').read_text())
    (g/'alap.json').write_text(json.dumps({'reszek':{'menetrend':a['reszek']['menetrend']}},ensure_ascii=False))
    (g/'forras.json').write_text(json.dumps({'nev':HU,'cim':cim+'adatok.json' if cim else ''},ensure_ascii=False))
