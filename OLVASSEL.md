# MyKGK 0.81

Az egyetem még nem hagyta jóvá. A MyKGK 0.9 továbbépítése. Adatok: kgk.uni-obuda.hu, 2026. december 29.

## Mi hol van
- `src/app.html`: az egyetlen szerkesztendő forrás. `src/map.json`: utcatérkép (© OpenStreetMap, Overture Maps).
- `proba.html`: egyfájlos próba. `web/`: tárhelyre tölthető, telepíthető változat.
- `android/`: APK és forrása. `ios/`: Xcode 16 projekt.


## Átlagszámoló (0.74)

`#atlagszamolo`, a Hallgatóknak oldalról nyílik. Súlyozott tanulmányi átlag, kreditindex, korrigált kreditindex, halmozott átlag, és az, hogy a hátralévő krediteken milyen átlag kell a célhoz. A képletek forrása a Hallgatói követelményrendszer (2026. május 21-től hatályos, 6. változat) 50. §-a, az állami ösztöndíjas határoké a 31. § és a 3. melléklet. Ez kézi adat: új szabályzatnál ellenőrizni kell (`src/app.html`, „0.74: átlagszámoló”). A korrigált kreditindexet egy félévre számoljuk (a 87/2015-ös kormányrendelet 57. § (4) bekezdése szerint, amelyet a szabályzat idéz). A beírt tárgyak és jegyek csak a készüléken maradnak (`mykgkAtlag`).

## Vizsgáim (0.75)

`#vizsgaim`, a Hallgatóknak oldalról nyílik. A hallgató maga veszi fel a vizsgáit (tárgy, nap, kezdés, hely, jelentkezett-e), csak a készüléken maradnak (`mykgkVizsgak`). A következő vizsga a kezdőlap „Most fontos” részében is látszik. Emlékeztető: a telepített appok a vizsga előtti nap 9-kor szólnak, és ha a hallgató még nem jelölte be a jelentkezést, annak lezárása előtti nap is. Böngészőben naptárfájl készül egynapos jelzéssel. A „Jó tudni” rész forrása a Tanulmányi Ügyrend 4.7. és 4.8. §-a, valamint a Hallgatói követelményrendszer 48. és 49. §-a (mindkettő 2026. május 21-i változat). Kézi adat, új szabályzatnál ellenőrizni kell.

## Félévkezdő lista, félévsáv, ütemterv, kihez forduljak, szakok összehasonlítása (0.76)

- **Félévkezdő lista** (`#felevkezdes` teteje): kipipálható teendők, a napok a honlap félévi menetrendjéből számolódnak. A pipák félévenként maguktól törlődnek. A regisztrációs hét előtt három héttel a kezdőlapon is megjelenik, az első oktatási hét végéig.
- **Hol tart a félév?** (kezdőlap és `#felev`): a regisztrációs hétig, az első óráig, illetve a vizsgaidőszakig hátralévő idő. A hetek az első óra hetétől számolódnak, a szünetekkel együtt. A vizsgaidőszak vége után eltűnik, amíg a honlap ki nem írja az új félévet.
- **Szakdolgozat-ütemterv** (`#szakdolgozat-terv`): a leadás napjától visszaszámolt kilenc lépés. A hetek a mi javaslatunk, nem hivatalos határidők, ez az oldalon is ott áll; a hivatalos rész a kari Szakdolgozat oldalról való. A leadás napját a honlapról ajánlja fel, ha már ki van írva.
- **Kihez forduljak?** (`#kihez`): 18 gyakori gond, kereshető. Kézi összefoglaló a kari oldalak és a Tanulmányi Ügyrend alapján, a dátumok és a koordinátor, pszichológus elérhetősége frissül.
- **Szakok összehasonlítása** (`#osszevetes`): bármely két képzés a 18-ból, a szakoldalak adataiból.
- A pipák és a terv csak a készüléken maradnak (`mykgkPipa`).

## Témakereső, mesterszak, Mai napom (0.80)

- Szakdolgozati témakereső (`#temak`): a három intézet hét témalistáját a frissítő olvassa (`frissit.py` `temak`), az oktató fogadóóráját az `elerheto` adja.
- „Mesterszakra készülsz?” (`#mesterszak`): kézi összefoglaló a kari Kreditelismerés oldalakból, a felveteli.uni-obuda.hu-ról és az HKR 38. §-ából. Évente ellenőrizendő. A beszámítás díja és kredithatárai (0.81) a kari validációs rendből, a honlapon nincsenek kint.
- „Mai napom” a kezdőlapon (`maiNap`): a mai órák, a következő vizsga, határidő és szakdolgozati lépés, csak a készüléken tárolt adatokból.
- Véleménygomb a kezdőlap alján: akkor jelenik meg, ha a `VELEMENY` állandóba bekerül az űrlap címe.
- A Hallgatói követelményrendszer 2027. január 1-jétől hatályos változatára hivatkozunk (`HKR27`).

## Teljes átnézés (0.79)

- Az oktatói oldalon és az oktatói kezdőlapon a Neptun gomb az oktatói belépést nyitja (`neptunOkt`), nem a hallgatóit.
- Az előadó neve az új hallgatói Neptun útvonalán, a Tanulmányi Iroda oldala szerint.
- Cegléd: a GM és a KM alapszak és FOSZK levelezőn ott is tanulható (`CEGLED`, forrás: kgk.uni-obuda.hu/cegled, figyelt oldal).
- A kari szövegekben maradt halott linkek máshová visznek vagy sima szöveggé válnak (`HALOTT`).
- A félév oldalán az elmúlt dátumok összecsukva, alul.

## Névváltás
A nevet egyetlen helyen kell átírni: `src/nev.json` (név és szlogen, magyarul és angolul). Az összeállítás innen viszi a webre, az ikonfeliratba, a QR-oldalra, az Androidba és az iOS-be. A webcím és a QR-kód nem változik. Az APK-t és az iOS-appot ilyenkor újra kell készíteni. A telepített webes ikon felirata a telefontól függően csak újbóli hozzáadás után változik.

## Módosítás után
1. `python3 src/build.py` újraírja a `proba.html`-t és a `web/` mappát.
2. Emeld a verziószámot: `android/AndroidManifest.xml`, a verziósorok az iOS `project.pbxproj`-ban, és a lábléc az `app.html`-ben.
3. Futtasd az `android/build.sh`-t (a szükséges eszközök a fájl elején).

A `data` tömbben a sorok sorszáma a mentett kedvencek kulcsa. Új sort csak a végére tegyél.

## Automatikus frissítés
A `frissito/frissit.py` a kari honlap nyilvános adataiból írja a `web/adatok.json` fájlt. Az app indításkor ezt tölti le, net nélkül a legutóbbit mutatja.

| Magától frissül | Forrás |
|---|---|
| Hírek magyarul és angolul | hírcsatorna (RSS) |
| Események | naptárexport (iCal) |
| Félévi menetrend, levelezős szombatok | Félévi menetrend oldal |
| Díjak | Térítési díjak oldal |
| Félfogadás | Tanulmányi Iroda oldal |
| Oktatók | az intézetek elérhetőségi oldalai |
| Igazgatási szünet | hírcsatorna |

- Hibás vagy gyanús adatnál a korábbi marad, és a futás jelentésében megjelenik. Már közölt díj megváltozását mindig embernek kell jóváhagynia: `--elfogad dijak`.
- A nyolc tudnivaló-oldalon rövid összefoglaló áll, alatta kinyitható a honlap teljes, friss szövege. Ha a forrásoldal változik, az app az összefoglaló helyett rögtön a friss eredetit mutatja. Az összefoglaló (`GUIDES` az `app.html`-ben) átírása után a `frissito/ellenorzott.json` ujjlenyomatát a `web/adatok.json` `oldalak` részéből kell frissíteni, ettől jelenik meg újra.
- Az egyedi határidők is a honlapról jönnek; ami onnan lekerül, az az appból is.
- Kézzel gondozott még: a képzések listája, Educatio, pontszámítás.
- A honlap WordPress API-ja zárt, nem használjuk.

A nyilvános oldal `noindex` jelzéssel készül, így a keresők nem veszik fel. Ezt a `src/build.py` teszi bele.

## GitHub: időzített futás és nyilvános cím
Tároló: `kollsand/mykgk`, cím: https://kollsand.github.io/mykgk/ (`src/cim.txt`).
1. Csak a `.gitignore` szerint engedett fájlok kerüljenek fel. Az aláírókulcs és az APK soha.
2. Settings > Pages > Source: GitHub Actions.
3. Actions > Adatfrissítés > Run workflow. A 2. lépés nélkül csak az adatfájl frissül. Utána magától fut, a cél az óránkénti olvasás. A GitHub az ütemezett indítások egy részét kihagyja vagy késve indítja, ezért óránként négy alkalom van kiírva, és a `kapu` lépés átugorja azt, amelyik előtt 50 percen belül már volt olvasás. Pontos óránkéntiséget így sem lehet ígérni. Kézi indításnál a `teljes` mezőbe írt 1 mindent újraolvas. Olvasáskor: ilyenkor csak azt az oldalt olvassa újra, amelyik a honlap szerint módosult, naponta egyszer mindet. Ha a honlap nem válaszol, minden adat a régi marad.

Ha valamit át kell nézni, a tárolóban hibajegy nyílik „Átnézendő adat a kari honlapon” címmel. Nyilvános tárolóban a GitHub 60 nap tétlenség után leállíthatja az időzítést, ezt az Actions oldalon lehet visszakapcsolni.

## Android
Az APK próbakulccsal van aláírva (`android/proba-kulcs/`). A telepített próba csak ugyanezzel a kulccsal frissíthető, ezért őrizd meg, de ne tedd nyilvánossá. A Google Playhez külön kiadói kulcs és AAB-csomag kell. Fizikai telefonon még nem lett kipróbálva.

## Linkek és menüpontok figyelése

- `frissito/linkek.json`: az app állandó linkjei. Appváltozás és `build.py` után frissítsd: `python3 eszkoz/linklista.py`.
- Ami a honlap oldaltérképén szerepel, az él. A többit naponta egyszer nézzük meg, és azonnal, ha egy használt oldal eltűnik.
- Ha a honlap véglegesen átirányít egy egyetemi címre, az app magától az újra visz. Ha egy oldal megszűnt, a legközelebbi meglévő főoldalra visz. Mindkettőről jelzés készül a tárolóban.
- Új oldalról vagy menüpontról csak jelzés készül (`frissito/ismert.json` tárolja a már ismerteket), az appba magától nem kerül be.
- Ha egyszerre sok link tűnik el, semmi nem változik, csak jelzés készül.

## KGK Karrier gomb

Az állásportál indulásáig a gomb „Hamarosan indul · tesztüzem” jelzéssel az appon belül nyit tájékoztatót, a portálra nem visz. Induláskor: `src/kapcsolok.json`, `"karrier": "el"`, utána `build.py`, `linklista.py`, új APK. A frissítő jelez, ha a tesztfelirat eltűnik a portálról. A partneri jelentkezés címét nem linkeljük.

## Hibajelzés címe

Az oldalak alján kiemelt rész kér észrevételt és ötletet („Észrevételed vagy ötleted van?”), koppintásra levelet nyit, a tárgyban a verzióval. A címe a `src/kapcsolok.json` `hibajelzes` sorában van: most a kari info@kgk.uni-obuda.hu (0.69, Sándor kérése). Ha elkészül az app saját címe, itt kell átírni, utána build és új kiadás.

## Oktatóknak és Óráim

- `#oktatoi`: Mai óráim, belépések, féléves dátumok, hallgatói kérdések, szabályok. Az oktató szerepnél a kezdőlapon is ott vannak az órák.
- `#oraim`: a Neptunból kimentett .ics fájlt olvassa be (`readIcs`), kizárólag a készüléken tárolja (`mykgkOrak`). A naptárlinket nem kérjük el, mert azzal bárki látná az órarendet, és egy weboldal nem is tudná beolvasni. A betöltött fájl nem frissül magától. Oktatóknak (`prefs.role===2`) az oldal elöl a naptár-feliratkozás lépéseit mutatja iPhone-ra, Google Naptárra és Outlookra (`hoursLink`, 0.43); a menüpontok az oktatói Neptun „Naptár export” füléről valók. A hallgatói Neptun menüje nincs ellenőrizve.
- Az óbudai Neptun pontos menüpontját nem tudtuk ellenőrizni, a leírás a Neptun általános útmutatóira épül.
- Óra előtti emlékeztető, alapból kikapcsolva. Telepített appokban helyi értesítés kb. fél órával előtte (Android: 35 perccel előtte nyíló tízperces ablak, takarékos módban késhet; iPhone: legfeljebb 64 előre beállított jelzés, megnyitáskor frissül). Böngészőben naptárfájl készül jelzéssel (`hoursIcs`), feltöltés nélkül.
- „Küldd el a hallgatónak”: minden nem személyes oldal alján link és QR-kód (`shareBox`, kivételek: `NOSHARE`).

## Kezdőlap és Felvételi oldal (0.64)

A felvételizőknek és a hallgatóknak közös kezdőlapja van (`homePage`): felül váltakozó felvételi banner (`felBanner`), alatta belépések, a következő hallgatói határidő, a legközelebbi esemény és a hírek. A banner és a Képzések oldal sárga gombja a Felvételi oldalra visz (`felPage`, `#felveteli`): határidő, pontszámítás, játék, nyílt napok, jelentkezés. Az oktatói és az alumni kezdőlap külön él.

A jelentkezési határidő kézi adat (`FELV_HAT`, forrás: https://felveteli.uni-obuda.hu/alapkepzes-alapszak-bsc/ ), minden évben át kell írni. A nap után a visszaszámláló magától lekerül. A banner fotói (`src/fel-1.jpg`, `src/fel-2.jpg`) a felveteli.uni-obuda.hu oldalról valók.

## Oktatók elérhetősége és fogadóórája (0.73, Sándor kérése)

A névre koppintva az appban látszik a fogadóóra, az e-mail és a telefon. A `frissit.py` `elerheto` része olvassa a három intézet elérhetőségi és fogadóóra-oldaláról, a többi adattal együtt frissül. Csak egyetemi e-mail-címet veszünk át, az óraadók magán- vagy céges címét nem. A nyilvános adatfájlban a cím `[kukac]` alakban áll. Ha a honlapon lévő időszak lejárt, az app ezt kiírja, és e-mailes egyeztetést kér.

## Ajánló a Képzések oldalon

A Képzések oldal tetején (0.62-ig a kezdőlapon) és 0.70 óta a Felvételi oldal alján, a Jelentkezés alatt keskeny csík (`adStrip`) ajánlja a 100 napon belül induló szakirányú képzéseket: 2,8 másodpercenként (0.72), oldalra csúszva vált, jelzővonal nélkül, koppintásra a képzés oldala nyílik. A háttér a képzés saját képe a kari honlapról (`AD_IMG`, `src/ad-*.jpg`). Az indulás hónapja a honlapról jön (`szakirany`), a csík a kezdő hónap első napján, vagy a `JELENTK` listában megadott nap után magától lekerül. A honlap nem közöl jelentkezési határidőt, ezért azt kézzel írjuk be a képzés oldalára (`JELENTK`). Külső hirdetés nem kerül ide.

## Szakoldalak

A képzésekre koppintva az appban nyílik egy rövid oldal (`SZAK`, `szakPage`, 0.48). A díj a kari díjtáblából jön, a szakirányú képzések adatai a honlapról (`szakirany` rész). A bevezetőt, a „Neked való, ha” és a „Mit tanulsz?” részt kézzel írtuk a kari képzési oldalak alapján. A „Miben mélyülhetsz el?” a specializációs oldalak táblázataiból való (0.78); a gazdaságinformatikusok a 3., a többiek az 5. félévben jelentkeznek (`SPFEL`). A frissítő a `szakok` részben figyeli ezeket az oldalakat; ha valamelyik változik, az app a szak oldalán jelzi, és hibajegy nyílik. Átírás után az új ujjlenyomatot a `frissito/ellenorzott.json` „szakok” részébe kell tenni.

## Játék

Belépő csak a Felvételi oldalon (`#felveteli`) van; a kezdőlapi bannerbe 0.65-ben bekerült, 0.66-ban Sándor kérésére kikerült.

„Indítsd el a céged!” (`#jatek`). A végén (0.68, Sándor jóváhagyta) a hozzád illő szak a nagy cím, alatta a felvételi határidő és a pontszámítás; a cég értéke csak lejjebb. Hét cég közül mindig másikat kapsz: okoskulacs (lépésenként négy helyzet, `GAME` és `GAME_MORE`) és hat további (`GAME_TALES`), összesen 80 kérdés. Az első hét játékban mind különböző, utána sem jön vissza ugyanaz a cég három játékon belül. A kezdőkép az éppen következő céget mutatja (`gamePeek`). A kérdések hétköznapi helyzetek (0.42, Sándor kérése): konkrét szereplő, összeg vagy határidő, és a válaszoknak ára is van, nem minden sikerül elsőre. Új kérdésnél is ez a minta. Félbehagyott játék után új cég vagy folytatás választható. A történet és a számok kitaláltak, a szakok leírása a kari honlap képzési céljaira épül.

**Mi a tudományos alapja?** Minden helyzetben négy szemlélet közül lehet választani. Ezek a szakmai érdeklődés Holland-féle modelljére (RIASEC) épülnek, az O*NET alapérdeklődés-listája szerint. A szakokhoz rendelés a mi döntésünk:

| Szak | Szemlélet a játékban | O*NET alapérdeklődés | Holland-típus |
|---|---|---|---|
| gm | tervezés, pénzügy, szervezés | Management, Finance | vállalkozó, konvencionális |
| gi | adatok, rendszerek | Information Technology, Mathematics/Statistics | konvencionális, kutató |
| km | vevők, kommunikáció, eladás | Marketing/Advertising, Sales | vállalkozó, művészi |
| mm | termék, technika, gyártás | Engineering | gyakorlati |

- Az érdeklődés és a szak illeszkedése a kutatások szerint kicsi, de pozitív előjelzője a tanulmányi eredménynek, a bennmaradásnak és az elégedettségnek ([23 kutatás összegzése](https://research.vu.nl/en/publications/does-interest-fit-between-student-and-study-program-lead-to-bette/)).
- Az O*NET legrövidebb érdeklődési kérdőíve 30 kérdéses, típusonként öttel ([Mini-IP](https://www.onetcenter.org/reports/Mini-IP.html)). Egy játék nyolc döntés, ezért a játék több menet eredményét összeadja.
- A típusok forrása: [O*NET, Voc_Interests](https://www.onetcenter.org/dl_files/Voc_Interests.pdf).

**Amit nem állíthatunk:** a játékot nem vizsgálták be, ezért nem pályaválasztási teszt. Ellenőrizni úgy lehet, hogy mind a négy szakról 20–30 hallgató végigjátssza, és megnézzük, a saját szakjukat kapják-e gyakrabban, mint a véletlen.

A négy stílus következetesen végigjátszva közel azonos pontot ad (4230 és 4246 között), a válaszok sorrendje véletlen, holtversenynél az app több szakot mutat.

## iOS
Mac nélkül is fordítható: Actions > iOS-próba > Run workflow. Ez aláírás nélkül lefordítja, elindítja a szimulátorban, és a képernyőképet az `ios-kep` ágra teszi. iOS 17 kell hozzá. Natív részek: értesítés a határidők előtt, naptárba mentés, megosztás, „Következő határidő” widget. Az áruházi szöveg, az ellenőrzőlista és a TestFlight lépései: `ios/ARUHAZ.md`.

## Eltérések a kari honlapon, amelyeket érdemes tisztázni
- Részletfizetési és díjcsökkentési kérelem határideje: a félévkezdési oldal szerint a regisztrációs hét első napja, a nyomtatványoknál a 2–12. oktatási hét.
- Kedvezményes tanrend: a regisztrációs hét 3. napja, illetve a hét vége. Az app a korábbit írja.
- Gazdaságinformatikus BSc nappali, 2023/24: az 5583 Ft kreditdíj nem adja ki a 350 000 Ft-os teljes díjat.
- A gazdálkodási és menedzsment, valamint kereskedelem és marketing alapszak levelező díjai a honlapon az angol képzések táblázata után állnak. Az app a magyar nyelvű levelező képzéshez sorolja őket.

## Engedély
Az egyetem nevének és arculatának nyilvános használatához a Kar jóváhagyása kell.

## Intézményi pontok
A pontszámító listája (`INST` az `src/app.html`-ben) az egyetem 2027-es táblázatából készült: https://felveteli.uni-obuda.hu/alapkepzes-alapszak-bsc/ . A frissítő figyeli a táblázat ujjlenyomatát (`pontszabaly`). Ha változik, az app figyelmeztet, és hibajegy nyílik. Ilyenkor javítsd a listát, majd írd át az ujjlenyomatot a `frissito/ellenorzott.json`-ban.

## Saját határidők és értesítések

- **Saját határidőim** (`#hataridoim`): szak, munkarend és záróvizsgáztató intézet szerint szűr. A szak és az intézet párosítása (`EXAM_INST`) a kari `zarovizsga` oldal tételsoraiból való, kézi lista. A dátumokat a frissítő olvassa (`menetrend`, `hataridok`, `szakdolgozat`).
- **Naptárfájlok:** `eszkoz/naptar.mjs` az app saját számításából írja a `web/naptar/*.ics` fájlokat minden összeállításkor (Node kell hozzá). A böngészős változat ezekre iratkozik fel.
- **Értesítések** (`#ertesitesek`): alapból minden ki van kapcsolva. Hírek és események: a böngészős változat megnyitáskor jelez. A telepített app a háttérben, szerver nélkül nézi meg az `adatok.json` fájlt (Android: `Ertesito.java`, iPhone: `NewsWatch` az `App.swift`-ben), és hét nap alatt legfeljebb kétszer szól.
- **Androidos próba telefon nélkül:** `eszkoz/proba/ErtesitoProba.java`. Valódi telefonon még nem futott.

## Esélyegyenlőség (`#eselyegyenloseg`, 0.51)

Kézi összefoglaló az egyetem fogyatékossággal élő hallgatókról szóló szabályzatából (2024. március 1-jei változat) és a mentálhigiénés tanácsadás oldaláról. A kari koordinátor és a Tavaszmező utcai pszichológus elérhetőségét a frissítő olvassa (`esely` rész: a kari Elérhetőségek és a mentálhigiénés oldal). A szabályzat változását semmi nem figyeli, évente kézzel érdemes átnézni. A liftek és a TA hátsó bejárata (`LIFT`) Sándor közlése, a honlapon nincs róla adat.
