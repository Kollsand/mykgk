// Naptárfájlok a Saját határidőim feliratkozásához: web/naptar/*.ics. A számítás maga az app kódja (NAPTAR-TOL … NAPTAR-IG).
import{readFileSync,writeFileSync,mkdirSync,rmSync}from'node:fs'
const ut=f=>new URL('../'+f,import.meta.url),s=readFileSync(ut('src/app.html'),'utf8')
const kod=s.split('/*NAPTAR-TOL*/')[1].split('/*NAPTAR-IG*/')[0]
const{applySemester,applyDue,DUE,AGENDA,buildAgenda,chosen,marks,calFile}=new Function('window','en','english','page','NAMES','SITE_URL',kod+';return{applySemester,applyDue,DUE,AGENDA,buildAgenda,chosen,marks,calFile}')({},{},false,0,[],'')
const D=JSON.parse(readFileSync(ut('web/adatok.json'))),nev=JSON.parse(readFileSync(ut('src/nev.json'))),cim=readFileSync(ut('src/cim.txt'),'utf8').trim()
applySemester(D.reszek.menetrend);DUE.a=applyDue(D.reszek.hataridok||[]);DUE.b=applyDue(D.reszek.szakdolgozat||[]);buildAgenda()
const nap=d=>d.replaceAll('-',''),utan=d=>nap(new Date(Date.parse(d+'T12:00:00Z')+864e5).toISOString().slice(0,10))
const esc=t=>t.replace(/[\\;,]/g,c=>'\\'+c).replace(/\n/g,'\\n')
// Egy sor legfeljebb 75 bájt lehet, a folytatás szóközzel kezdődik.
const sor=l=>{const o=[];let a='',n=0;for(const c of l){const k=Buffer.byteLength(c);if(n+k>73){o.push(a);a=' ';n=1}a+=c;n+=k}o.push(a);return o.join('\r\n')}
const belyeg=D.ellenorizve.slice(0,19).replace(/[-:]/g,'')+'Z',hash=t=>{let h=5381;for(const c of t)h=h*33+c.codePointAt(0)>>>0;return h.toString(36)}
const fajl=(p,cats,en)=>{const e=chosen(p,AGENDA,cats).flatMap(x=>marks(x,en))
return['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//MyKGK//Hataridok//HU','CALSCALE:GREGORIAN','METHOD:PUBLISH','X-WR-CALNAME:'+esc(nev[en?'en':'hu']+(en?' deadlines':' határidők')),'X-WR-TIMEZONE:Europe/Budapest','REFRESH-INTERVAL;VALUE=DURATION:PT12H','X-PUBLISHED-TTL:PT12H',
...e.flatMap(m=>['BEGIN:VEVENT','UID:'+m.a+'-'+hash(m.n)+'@mykgk','DTSTAMP:'+belyeg,'DTSTART;VALUE=DATE:'+nap(m.a),'DTEND;VALUE=DATE:'+utan(m.b),'SUMMARY:'+esc(m.n),...(m.t?['DESCRIPTION:'+esc(m.t)]:[]),...(cim?['URL:'+cim+'#hataridoim']:[]),'TRANSP:TRANSPARENT','BEGIN:VALARM','ACTION:DISPLAY','DESCRIPTION:'+esc(m.n),'TRIGGER:-PT15H','END:VALARM','END:VEVENT']),'END:VCALENDAR',''].map(sor).join('\r\n')}
rmSync(ut('web/naptar'),{recursive:true,force:true});mkdirSync(ut('web/naptar'),{recursive:true})
let n=0;const van=new Set
for(const k of['d','f','s'])for(const i of['','KPSZI','MMMI','DIGI','KPSZI-MMMI'])for(let b=1;b<32;b++){const cats=['r','e','t','z','k'].filter((_,j)=>b>>j&1),z=cats.includes('z'),t=cats.includes('t')
if(k==='s'&&(z||t)||k==='f'&&t||i&&!z)continue
for(const en of[false,true]){const f=calFile({k,i},cats,en);if(van.has(f))continue;van.add(f);writeFileSync(ut('web/naptar/'+f),fajl({k,i,t,z},cats,en));n++}}
console.log(n+' naptárfájl')
