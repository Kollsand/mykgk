# App Store: adatlap és beküldési ellenőrzőlista

Az Apple szabályai szerint átnézve 2026. december 29-én: https://developer.apple.com/app-store/review/guidelines/

## Adatlap (magyar)
- **Név:** MyKGK
- **Alcím (30 karakter):** Iránytű a karhoz
- **Kategória:** Oktatás
- **Kulcsszavak:** egyetem,kar,félév,határidő,vizsga,felvételi,pontszámítás,szakdolgozat,konzulens,hallgató
- **Leírás:**

Minden fontos tudnivaló a karról egy helyen, felvételizőknek és hallgatóknak.

A félév határidői, a szünetek és a vizsgák időrendben. Kérhetsz értesítést egy nappal a határidő előtt, elmentheted a naptáradba, és kiteheted a következő időpontot a kezdőképernyőre.

Felvételizőknek: képzések, felvételi pontszámító, nyílt napok, útvonal a karhoz.
Hallgatóknak: díjkalkulátor, szakdolgozat, záróvizsga, szakmai gyakorlat, oktatók elérhetőségei, ügyintézés és nyitvatartás.

Net nélkül is használható. Magyarul és angolul. Nincs regisztráció, reklám és követés. Jelszót nem kér.

## Store listing (English)
- **Subtitle:** Your guide to the faculty
- **Keywords:** university,faculty,semester,deadline,exam,admission,thesis,student,campus,calculator
- **Description:**

Everything you need to know about the faculty in one place, for applicants and students.

Semester deadlines, breaks and exams in order. Get a reminder the day before a deadline, save it to your calendar, and keep the next date on your Home Screen.

For applicants: programmes, admission points calculator, open days and directions.
For students: fee calculator, thesis, final exam, internship, staff contacts, administration and opening hours.

Works offline. In Hungarian and English. No registration, ads or tracking. Never asks for a password.

## Megjegyzés az ellenőrnek (Notes for Review)
The app needs no account. All content is bundled and works offline; it only downloads one public JSON file with current dates. Native features: Students > Semester > "Notify me the day before a deadline" (local notifications), "Add to calendar" (EventKit editor) and "Share" on each date; a "Next deadline" widget for the Home Screen and Lock Screen. The admission points and fee calculators work entirely on the device. We attach the faculty's written permission to use its name and content.

## Adatvédelmi űrlap
Válasz: **Data Not Collected**. Adatvédelmi oldal: https://kollsand.github.io/mykgk/#adatvedelem

## Mi teljesül, és mi hiányzik

| Szabály | Mit kér | Állapot |
|---|---|---|
| 4.2 Minimális funkció | Több legyen egy becsomagolt weboldalnál | Megírva: teljes tartalom net nélkül, értesítés, naptár, megosztás, widget, két kalkulátor. Az elbírálás az Apple döntése. |
| 4.2.2 | Ne linkgyűjtemény legyen | A tudnivalók az appban olvashatók, a link csak kiegészítés |
| 5.1.1 Adatvédelem | Tájékoztató az appban és az adatlapon | Megvan, a láblécben. **Sándorra vár:** a kiadó neve és elérhetősége |
| 5.1.1 Adattakarékosság | Csak a szükséges engedély | Naptárhoz nem kér hozzáférést, értesítéshez csak a kapcsolónál |
| 5.2.1, 5.2.2 Mások neve és tartalma | A jogosult engedélye, kérésre bemutatva | **A Karra vár:** írásos engedély a KGK névhez, a kari adatokhoz és a képekhez. E nélkül nagy a visszadobás esélye. A legbiztosabb, ha az egyetem fejlesztői fiókjából megy ki. |
| 2.2 Próbaváltozat | Próbaverzió nem mehet az áruházba, csak TestFlightra | **Engedély után:** a „Nem hivatalos próbaverzió” sáv és a „próba” felirat kivétele, 1.0-s verziószám |
| 2.1 Teljesség | Végleges, hibátlan app, élő linkek | A linkeket naponta ellenőrizzük. **Hátravan:** próba igazi iPhone-on |
| 1.5 Elérhetőség | Támogatási oldal, ahol írni lehet | **Sándorra vár:** e-mail-cím a támogatáshoz |

## TestFlight lépésről lépésre
1. Apple Developer Program-tagság (Sándor vagy az egyetem). Egyetemi tagságnál a jogosultság is egyszerűbben igazolható.
2. App Store Connect > Apps > New App. Azonosítót a kiadó saját domainjéhez érdemes választani, mert később nem változtatható.
3. Users and Access > Integrations > App Store Connect API: kulcs App Manager jogkörrel. A kulcsfájl egyszer tölthető le.
4. A kulcs csak a GitHub-tároló titkos beállításaiba kerülhet (Settings > Secrets and variables > Actions), se a kódba, se üzenetbe.
5. Ezután elkészül az aláírt feltöltés a GitHub Mac gépén, és az app megjelenik a TestFlightban.
6. Belső tesztelőnek az App Store Connectben felvett emberek hívhatók meg. Külső tesztelőknél az első változatot az Apple átnézi.
