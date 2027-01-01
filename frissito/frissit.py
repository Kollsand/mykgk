#!/usr/bin/env python3
"""A kari honlap nyilvános adataiból elkészíti az app adatfájlját.

Használat: python3 frissito/frissit.py web/adatok.json [--elfogad resz,resz]

Források: hírcsatorna (RSS), nyilvános naptárexport (iCal), oldaltérkép és a kari oldalak.
Minden rész külön ellenőrzésen megy át. Ami hibás vagy gyanús, annál a korábbi adat marad,
és bekerül a jelentésbe. Ha egy visszatartott változás mégis jó, --elfogad resz engedi át.
Kíméletes: óránként csak az oldaltérképet, a hírcsatornákat és a naptárt kéri le. Egy oldalt akkor olvas
újra, ha az oldaltérkép szerint módosult, illetve naponta egyszer mindet. A kérések között szünetet tart.
A TELJES=1 környezeti változó mindent újraolvastat. Csak a Python alapkönyvtárát használja.
"""
import calendar, datetime as dt, email.utils, hashlib, html, json, os, pathlib, re, sys, time, urllib.request, unicodedata
import xml.etree.ElementTree as ET
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import linkfigyelo

BASE = 'https://kgk.uni-obuda.hu/'
INT = 'intezetek/'
TEACH = [INT + 'kozgazdasagtudomanyi-penzugyi-es-szamviteli-intezet/kozgazdasagtudomanyi-penzugyi-es-szamviteli-intezet-oktatoinak-elerhetosegei-es-fogadoorak',
         INT + 'marketing-menedzsment-es-modszertani-intezet/mui-elerhetosegek',
         INT + 'uzleti-tudomanyok-es-digitalis-ismeretek-intezet/digi-elerhetosegek']
# Ezekről kézzel írt összefoglaló van az appban: csak figyeljük, változott-e az eredeti.
WATCH = ['szakdolgozat-diplomamunka', 'zarovizsga', 'szakmai-gyakorlat', 'specializacio-valasztas', 'projektmunka',
         'tanulmanyi-iroda/felevkezdes', 'tanulmanyi-iroda/formanyomtatvanyok']
MON = {k: i + 1 for i, k in enumerate('jan febr márc ápr máj jún júl aug szept okt nov dec'.split())}
MON_LONG = {k: i + 1 for i, k in enumerate('január február március április május június július augusztus szeptember október november december'.split())}
DAYS = ['hétfő', 'kedd', 'szerda', 'csütörtök', 'péntek', 'szombat', 'vasárnap']


FELV = 'https://felveteli.uni-obuda.hu/'
TOVABB = ['termek-es-agilis-projektmenedzsment-szakiranyu-tovabbkepzes', 'executiv-mba-turnaround-menedzsment-szakiranyu-tovabbkepzes',
          'innovativ-kkv-vezetes-szakiranyu-tovabbkepzes', 'vezetes-es-szervezetfejlesztesi-szaktanacsado-szakkozgazdasz-szakiranyu-tovabbkepzesi-szak']
# Melyik rész melyik oldalakból készül. Ami itt nincs (hírek, események, szünet), az minden futáskor frissül.
OLDALAI = {'menetrend': ['felevi-menetrend'], 'dijak': ['teritesi-dijak'], 'felfogadas': ['tanulmanyi-iroda'], 'oktatok': TEACH,
           'hataridok': ['szakmai-gyakorlat', 'zarovizsga', 'tanulmanyi-iroda/formanyomtatvanyok'],
           'szakdolgozat': ['szakdolgozat-diplomamunka-zarovizsga'],
           'tovabbkepzes': ['tovabbkepzesek-es-mikrotanusitvanyok'] + TOVABB,
           'pontszabaly': [FELV + 'alapkepzes-alapszak-bsc']}
# Szakoldalak az appban: a rövid leírás kézzel készült, ezért az eredeti oldalaknak az ujjlenyomatát figyeljük.
SPEC = 'specializacio-valasztas/specializaciok-%s-szakon-e-tanterv'
SZAKOK = ['gm', 'gi', 'km', 'mm', 'marketing', 'vf', 'gm-foszk', 'km-foszk', 'gi-foszk', 'dualis-kepzes', 'cegled',
          'en/ba', 'en/cm-2', 'en/em', 'en/bd-2', 'en/marketing-master',
          SPEC % 'gazdalkodasi-es-menedzsment', SPEC % 'kereskedelem-es-marketing', SPEC % 'muszaki-menedzser',
          'specializaciok-gazdasaginformatikus-szakon-e-tanterv']
OLDALAI['szakok'] = SZAKOK
OLDALAI['szakirany'] = TOVABB
FOGADO = [None, INT + 'marketing-menedzsment-es-modszertani-intezet/mui-oktatoinak-fogadoorai',
          INT + 'uzleti-tudomanyok-es-digitalis-ismeretek-intezet/digi-fogadoorak']
OLDALAI['elerheto'] = TEACH + FOGADO[1:]
# Szakdolgozati témák: (oldal, intézet, 0 szakdolgozat / 1 diplomamunka)
TEMAK = [(INT + 'kozgazdasagtudomanyi-penzugyi-es-szamviteli-intezet/kpi-szakdolgozat-temak', 0, 0),
         (INT + 'kozgazdasagtudomanyi-penzugyi-es-szamviteli-intezet/kpi-diplomamunka-temak', 0, 1),
         (INT + 'marketing-menedzsment-es-modszertani-intezet/mui-elerhetosegek-2/mui-szakdolgozat-valaszthato-temak', 1, 0),
         (INT + 'marketing-menedzsment-es-modszertani-intezet/mui-diplomamunka-temak', 1, 1),
         (INT + 'uzleti-tudomanyok-es-digitalis-ismeretek-intezet/digi-szakdolgozat-temai', 2, 0),
         (INT + 'uzleti-tudomanyok-es-digitalis-ismeretek-intezet/digi-angol-nyelvu-szakdolgozat-temai', 2, 0),
         (INT + 'uzleti-tudomanyok-es-digitalis-ismeretek-intezet/digi-diplomamunka-temak-vallalkozasfejlesztes-mesterszakon', 2, 1)]
ANGOL = r'\b(of|the|and|in|on|for|to|role|studies|security|rating|valuation|management)\b'
OLDALAI['temak'] = [t[0] for t in TEMAK]
# Esélyegyenlőség: a kari koordinátor és a Tavaszmező utcai pszichológus elérhetősége. A mentálhigiénés oldalt csak ezzel együtt, naponta olvassuk.
OLDALAI['esely'] = ['elerhetosegek']
MENTAL = 'https://uni-obuda.hu/mentalhigienes-tanacsadas-treningek'
SZUNET = 1.0  # másodperc két kérés között
KEZ, KERES = {}, [0]
NEVEK = set()  # az oktatói lista nevei, a témalista neveinek felismeréséhez


class Hiba(Exception):
    pass


class Elerhetetlen(Hiba):
    pass


def need(ok, msg):
    if not ok:
        raise Hiba(msg)


def get(path, base=BASE):
    url = base + path
    if url in KEZ:  # egy futáson belül semmit nem kérünk le kétszer
        return KEZ[url]
    for n in range(3):
        if KERES[0]:
            time.sleep(SZUNET if n == 0 else 5 * n)
        KERES[0] += 1
        try:
            r = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; tajekoztato-frissito)'})
            with urllib.request.urlopen(r, timeout=30) as f:
                need(f.geturl().startswith(base), 'más címre irányít: ' + path)
                KEZ[url] = f.read(8_000_000).decode('utf-8', 'replace')
                return KEZ[url]
        except OSError as e:
            err = e
            if getattr(e, 'code', 500) in (404, 410):
                raise Hiba('megszűnt vagy elköltözött az oldal: ' + path)
            if getattr(e, 'code', 500) < 500:  # 403, 404, 429: nem próbálkozunk tovább
                break
    raise Elerhetetlen('nem érhető el: %s (%s)' % (path, getattr(err, 'code', type(err).__name__)))


def page(slug):
    return get(slug + '/')


def modositva(base=BASE):
    """Az oldaltérkép szerinti módosítási idők."""
    m = dict(re.findall(r'<loc>([^<]+)/</loc>\s*<lastmod>([^<]+)</lastmod>', get('page-sitemap.xml', base)))
    need(m, 'üres oldaltérkép')
    return {(k[len(BASE):] if k.startswith(BASE) else k): v for k, v in m.items()}


def clean(s):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', s)).replace('\u00ad', '').split())


def lines(s):
    m = re.search(r'<main[\s\S]*?</main>', s)
    s = m[0] if m else s
    s = re.sub(r'<(script|style|nav|header|svg)\b[\s\S]*?</\1>', '', s)
    s = re.sub(r'<br[^>]*>|</(?:p|div|li|h\d|tr|figure|title)>', '\n', s)
    out = [clean(x) for x in s.split('\n')]
    out = [x for x in out if x]
    for i, x in enumerate(out):
        if x == 'Elérhetőség' and i + 1 < len(out) and out[i + 1].startswith('Óbudai Egyetem'):
            return out[:i]
    return out


def tables(s):
    """(előző címsor, sorok) párok. A honlapon néhol hiányzik a sorzáró </tr>, ezért a nyitókat nézzük."""
    out = []
    for m in re.finditer(r'<table[\s\S]*?</table>', s):
        h = re.findall(r'<h[2-5][^>]*>([\s\S]*?)</h[2-5]>', s[:m.start()])
        out.append((clean(h[-1]) if h else '', [[clean(c) for c in re.findall(r'<t[dh]\b[^>]*>([\s\S]*?)</t[dh]>', r)]
                                               for r in re.split(r'<tr\b[^>]*>', m[0])[1:]]))
    return out


def slug_of(u):
    need(u.startswith(BASE), 'idegen cím: ' + u[:80])
    u = u[len(BASE):].strip('/')
    need(re.fullmatch(r'[a-z0-9/_%-]{1,240}', u), 'szokatlan cím: ' + u[:80])
    return u


# ---- részek ----
def hirek(prev, path='feed/'):
    out = []
    for i in ET.fromstring(get(path)).iter('item'):
        t = clean(i.findtext('title') or '')
        d = email.utils.parsedate_to_datetime(i.findtext('pubDate'))
        need(3 < len(t) < 300, 'hibás hírcím')
        out.append([t, slug_of(i.findtext('link')), d.date().isoformat()])
    need(len(out) >= 5, 'kevés hír: %d' % len(out))
    need(not prev or out[0][2] >= prev[0][2] or out[0][1] in [x[1] for x in prev], 'a hírek régebbiek a mentettnél')
    return out


def hirek_en(prev):
    return hirek(prev, 'en/feed/')


def esemenyek(prev):
    s = get('esemenyek/lista/?ical=1').replace('\r', '')
    need(s.startswith('BEGIN:VCALENDAR') and s.rstrip().endswith('END:VCALENDAR'), 'csonka naptár')
    s = re.sub(r'\n[ \t]', '', s)
    out = []
    for e in re.findall(r'BEGIN:VEVENT\n([\s\S]*?)END:VEVENT', s):
        f = {}
        for l in e.split('\n'):
            k, _, v = l.partition(':')
            f[k.split(';')[0]] = v
        un = lambda v: clean(re.sub(r'\\([,;\\])', r'\1', v.replace('\\n', ' ')))
        # A naptár időzónája „UTC” feliratú, de a honlapon is ugyanez az óra áll: helyi idő.
        a, b = f['DTSTART'], f.get('DTEND') or f['DTSTART']
        D = lambda v: dt.datetime.strptime(v[:8], '%Y%m%d').date()
        H = lambda v: '%d:%s' % (int(v[9:11]), v[11:13]) if 'T' in v else ''
        last = D(b) - dt.timedelta(1) if 'T' not in b and D(b) > D(a) else D(b)
        need(D(a) <= last, 'fordított időpont')
        out.append({'n': un(f['SUMMARY']), 'u': slug_of(f['URL']), 'a': D(a).isoformat(), 'b': last.isoformat(),
                    'ta': H(a), 'tb': H(b), 'h': un(f.get('LOCATION', ''))[:160]})
        need(out[-1]['n'], 'névtelen esemény')
    need('BEGIN:VEVENT' not in s or out, 'nem olvasható naptár')
    return sorted(out, key=lambda x: (x['a'], x['ta']))


def menetrend(prev):
    s = page('felevi-menetrend')
    L = lines(s)
    m = re.search(r'Félévi menetrend, (\d{4})/(\d\d)/([12]) \((őszi|tavaszi) félév\)', clean(re.search(r'<title>(.*?)</title>', s, re.S)[1]))
    need(m, 'nincs félév a címben')
    y, half = int(m[1]), int(m[3])
    need((half == 1) == (m[4] == 'őszi'), 'ellentmondó félév')
    # Egy félév hónapjai: őszi szept–febr., tavaszi jan–aug.
    year = lambda mo: y + 1 if half == 2 or mo < 7 else y
    DT = r'(%s)\. (\d{1,2})\.?' % '|'.join(MON)

    def date(mo, d):
        return dt.date(year(MON[mo]), MON[mo], int(d))
    items, sats = [], []
    for l in L:
        if l.startswith('Levelezős szombatok:'):
            sats = [date(*x) for x in re.findall(DT, l)]
            continue
        k = re.match(r'([A-ZÁÉÍÓÖŐÚÜŰ][^:]{2,40}): (?:(előzetes): )?(?:%s)' % DT.replace('(', '(?:'), l)
        if not k or len(l) > 140:
            continue
        name, rest = k[1], l[len(k[1]) + 2:].replace('előzetes: ', '')
        r = re.match(DT + r'(?: (\d\d:\d\d))? – ' + DT + r'(.*)', rest)
        if r:
            a, t, b, tail = date(r[1], r[2]), r[3], date(r[4], r[5]), r[6]
        else:
            r = re.match(r'(%s)\. (\d{1,2})–(\d{1,2})\.(.*)' % '|'.join(MON), rest)
            if r:
                a, b, t, tail = date(r[1], r[2]), date(r[1], r[3]), None, r[4]
            else:
                r = re.match(DT + '(.*)', rest)
                a = b = date(r[1], r[2]); t, tail = None, r[3]
        need(a <= b and (b - a).days < 70, 'hibás időszak: ' + name)
        for w in DAYS:
            if re.search(r'\b%s\b' % w, tail):
                need(a.weekday() == DAYS.index(w), 'a nap neve nem egyezik: ' + l)
        x = {'n': name, 'a': a.isoformat(), 'b': b.isoformat()}
        if k[2]: x['elo'] = 1
        if t: x['t'] = t.lstrip('0')
        if 'nincs óra' in tail: x['off'] = 1
        q = re.search(r'(\d\d:\d\d)-t[őo]l', tail)
        if q: x['tol'] = q[1].lstrip('0')
        q = re.search(r'tárgyfelvétel (\d{1,2})-ig', tail)
        if q: x['ig'] = a.replace(day=int(q[1])).isoformat()
        if x not in items: items.append(x)
    names = [x['n'] for x in items]
    for w in ('Tárgyfelvétel', 'Regisztrációs hét', 'Első óra', 'Vizsgák', 'Záróvizsgák'):
        need(names.count(w) == 1, 'hiányzó vagy kétszeres sor: ' + w)
    g = {x['n']: x for x in items}
    need(g['Regisztrációs hét']['a'] <= g['Első óra']['a'] < g['Vizsgák']['a'], 'rossz sorrend a félévben')
    need(len(sats) >= 5 and all(d.weekday() == 5 for d in sats), 'hibás levelezős szombatok')
    return {'felev': '%d/%s' % (y, m[2]), 'fel': half, 'sorok': sorted(items, key=lambda x: (x['a'], x['b'])),
            'szombat': [d.isoformat() for d in sats]}


LV = {'nappali': 'full-time', 'levelező': 'correspondence', 'esti': 'evening'}
NM = {'Gazdálkodási és menedzsment': 'Business Administration', 'Kereskedelem és marketing': 'Commerce and Marketing',
      'Gazdaságinformatikus': 'Business Informatics', 'Műszaki menedzser': 'Engineering Management',
      'Vállalkozásfejlesztés': 'Business Development', 'Marketing': 'Marketing'}


def dijak(prev):
    prog, tag, last, cur, raw = [], '', None, None, []
    num = lambda v: int(re.sub(r'\D', '', v))
    for l in lines(page('teritesi-dijak')):
        l = l.replace('Gazdaságinfomatikus', 'Gazdaságinformatikus')
        m = re.match(r'(NAPPALI|LEVELEZŐ|ESTI|TÁVOKTATÁSI) TAGOZAT', l)
        if m:
            tag, cur, last = m[1].lower(), None, 'tag'
            continue
        m = re.match(r'(20\d\d)/(\d{2,4}) (\d{2,3} \d{3})(?: Ft)? (\d{2,3} \d{3})(?: Ft)? (\d{1,2} \d{3})(?: Ft)?$', l)
        if m:
            if cur is None:
                cur = [list(prog), tag, {}]
                raw.append(cur)
            if int(m[1]) >= 2023:
                full, b, c = map(num, m.groups()[2:])
                need(100_000 <= full <= 1_500_000 and b * 2 == full, 'hibás díjsor: ' + l)
                need(abs(c / (b / 30) - 1) < .06, 'hibás kreditdíj: ' + l)
                cur[2][m[1]] = [b, c]
            last = 'row'
        elif re.search(r'BSc|BA$|MSc|FOSZK$|\(angol nyelven\)$', l) and len(l) < 80 and 'Szerződés' not in l:
            if last != 'prog': prog = []
            prog.append(l); last, cur = 'prog', None
    out, eng_before = [], False
    for p, t, y in raw:
        if not y: continue
        if t not in LV: continue
        eng = any('angol' in x for x in p)
        # Az alapszak levelező táblázata az angol nyelvűek után áll; a magyar képzéshez tartozik.
        if p == ['Gazdálkodási és menedzsment (angol nyelven)'] and t == 'levelező':
            p, eng = ['Gazdálkodási és menedzsment BA', 'Kereskedelem és marketing BA'], False
        if eng and t != 'nappali': continue  # nem lesz angol levelező képzés; a honlap régi díjsorai kimaradnak
        try: n = [next(k for k in NM if x.startswith(k)) for x in p]
        except StopIteration: raise Hiba('ismeretlen képzés: ' + '; '.join(p))
        need(n, 'képzés nélküli díjtábla')
        deg = next((d for d in ('FOSZK', 'BSc', 'BA', 'MSc') if any(d in x.split() for x in p)), 'BA')
        out.append([' / '.join(n) + ' %s, ' % deg + ('angolul, ' if eng else '') + t,
                    ' / '.join(NM[x] for x in n) + ' %s, ' % deg + ('in English, ' if eng else '') + LV[t], y])
    key = [x[0] for x in out]
    need(len(out) >= 15 and len(set(key)) == len(key), 'hiányos díjtábla: %d képzés' % len(out))
    if prev:
        new = {x[0]: x[2] for x in out}
        for n, _, y in prev:
            if 'angolul' in n and not n.endswith('nappali'): continue
            need(n in new, 'eltűnt képzés: ' + n)
            for k, v in y.items():
                need(k in new[n], 'eltűnt díjév: %s %s' % (n, k))
                need(new[n][k] == v, 'egy már közölt díj megváltozott: %s %s: %s helyett %s' % (n, k, v, new[n][k]))
            top = max(y)
            for k, v in new[n].items():
                if k > top: need(.8 <= v[0] / y[top][0] <= 1.4, 'szokatlan díjugrás: %s %s' % (n, k))
    return out


def felfogadas(prev):
    L = lines(page('tanulmanyi-iroda'))
    need('Félfogadási rend:' in L, 'nincs félfogadási rend')
    out = {}
    for l in L[L.index('Félfogadási rend:'):]:
        m = re.match(r'(Hétfő|Kedd|Szerda|Csütörtök|Péntek|Szombat):? (.+)', l)
        if not m or m[1] in out: continue
        iv = [[int(a) * 60 + int(b), int(c) * 60 + int(d)] for a, b, c, d in re.findall(r'(\d\d?):(\d\d) ?[-–] ?(\d\d?):(\d\d)', m[2])]
        need(iv or 'ZÁRVA' in m[2].upper(), 'olvashatatlan nap: ' + l)
        need(all(360 <= a < b <= 1260 for a, b in iv), 'furcsa időpont: ' + l)
        out[m[1]] = iv
    need(len(out) == 6 and any(out.values()), 'hiányos félfogadás')
    return [out[d] for d in ('Hétfő', 'Kedd', 'Szerda', 'Csütörtök', 'Péntek', 'Szombat')]


ROLE = r'(Egyetemi tanár|Egyetemi docens|Főiskolai docens|Adjunktus|Tanársegéd|Mestertanár|Mesteroktató|Egyetemi gyakornok|Egyetemi tanársegéd|Egyetemi adjunktus|Címzetes [a-záéíóöőúüű ]+?)'
NAME = r"(?:dr\. )?[A-ZÁÉÍÓÖŐÚÜŰ][\w.'’ -]{4,60}"


def oktatok(prev):
    res = []
    for k, slug in enumerate(TEACH):
        s = page(slug); got = []
        if k == 0:
            L = lines(s)
            for i, l in enumerate(L[:-2]):
                m = re.match(ROLE + r' ?[–-]', L[i + 1])
                if m and re.fullmatch(NAME, l):
                    r = next((q[1] for q in (re.search(r'Room ?: ?(T[A-Z]\.[\d.]+)', x) for x in L[i + 2:i + 4]) if q), '')
                    got.append([l, 0, m[1], r])
        for head, t in tables(s):
            if not t or t[0][:1] != ['Név']: continue
            h = [x.lower() for x in t[0]]
            if 'beosztás' in h:
                if len(t) < 4: continue  # titkárság
                for r in t[1:]:
                    if len(r) >= 3: got.append([r[0], k, r[1], re.sub(r'\s*,\s*', ', ', r[2])])
            elif 'e-mail cím' in h or len(h) == 2:
                got += [[r[0], k, 'Doktorandusz' if 'oktorandusz' in head else 'Óraadó', ''] for r in t[1:] if r and r[0]]
        for g in got:
            need(re.fullmatch(NAME, g[0]) and len(g[2]) < 80 and len(g[3]) < 40, 'hibás oktatói sor: ' + str(g)[:90])
        for g in got: g[0] = re.sub(r'^dr\.', 'Dr.', g[0])
        seen = set(); got = [g for g in got if not (g[0] in seen or seen.add(g[0]))]
        need(len(got) >= 10, 'kevés oktató (%d. intézet): %d' % (k + 1, len(got)))
        n = sum(p[1] == k for p in prev or [])
        need(not n or .75 <= len(got) / n <= 1.5, 'az oktatók száma ugrott (%d. intézet): %d helyett %d' % (k + 1, n, len(got)))
        res += got
    return res


def nevkulcs(n):
    n = unicodedata.normalize('NFD', n.lower())
    n = re.sub(r'[^a-z -]', '', n)
    return ' '.join(w for w in n.replace('-', ' ').split() if w not in ('dr', 'prof', 'habil', 'phd'))


def datum(ho, nap, ev):
    return dt.date(ev, ho, nap).isoformat()


def elerheto(prev):
    """Oktatók e-mail-címe, telefonja és fogadóórája az intézeti oldalakról. Az e-mail [kukac] alakban marad, hogy a nyilvános adatfájlból ne lehessen könnyen gyűjteni. Csak egyetemi címet veszünk át; az óraadók magáncímét nem."""
    lista, ido = {}, []
    ma = dt.date.today()

    def mail(x):
        m = re.search(r'([\w-]+(?:\.[\w-]+)+)\s*(?:@|\[kukac\]|\(kukac\))\s*((?:[\w-]+\.)*uni-obuda\.hu)', x)
        return m[1] + '[kukac]' + m[2] if m else ''

    def tel(x):
        d = re.sub(r'\D', '', re.split(r'mell', x)[0])
        if len(d) == 7: d = '361' + d
        return '+' + d if re.fullmatch(r'36\d{8,9}', d) else ''

    def szep(x):
        x = re.sub(r'\s*·\s*(?:·\s*)*', ' · ', x).strip(' ·,')
        return re.sub(r'(\d)\s*[-–]\s*(\d)', r'\1–\2', x)

    def ember(n):
        n = nevkulcs(n.replace('·', ' '))
        return lista.setdefault(n, ['', '', '', ''])

    # 1. intézet: folyó szöveg, oktatónként egy blokk
    s = page(TEACH[0]); L = lines(s)
    fej = [i for i in range(len(L) - 1) if re.match(ROLE + r' ?[–-]', L[i + 1]) and re.fullmatch(NAME, L[i])]
    need(len(fej) >= 10, 'kevés elérhetőség az 1. intézetnél: %d' % len(fej))
    for a, b in zip(fej, fej[1:] + [len(L)]):
        B = L[a + 2:b]; e = ember(L[a])
        for l in B:
            if re.match('E-?mail', l) and not e[0]: e[0] = mail(l)
            if l.startswith('Telefon') and not e[1]: e[1] = tel(l)
        f = next((i for i, l in enumerate(B) if l.startswith('Fogadóóra')), None)
        if f is None: continue
        ora = []
        for l in B[f + 1:]:
            m = re.match(r'(%s) ?\([A-Za-z]+\) ?([\d:., –-]+)? ?(.*)$' % '|'.join(d.capitalize() for d in DAYS), l)
            if m: ora.append([m[1] + ' ' + (m[2] or '').strip(), m[3]])
            elif ora and not l.startswith('Nap') and re.search(r'T[A-Z]\.|Teams|Személyes|In person|online', l): ora[-1][1] += ' ' + l
            elif l.startswith('Előre egyeztetett'): ora.append(['', 'Előre egyeztetett időpontban, e-mailben'])
        for o in ora: o[1] = szep(re.sub(r'\((?:In person|Online)[^)]*?(T[A-Z][\d.]*)?[^)]*\)', lambda m: m[1] or '', o[1]))
        e[2] = ' · '.join(szep(o[0]) for o in ora if o[0]); e[3] = ' · '.join(dict.fromkeys(o[1] for o in ora if o[1]))
        if ora and any(o[0] for o in ora) and 'egyeztetés szükséges' in B[f]: e[3] = szep(e[3] + ' · előzetes egyeztetés e-mailben')
    m = re.search(r'\((\d\d)\.(\d\d)\.? ?[-–] ?(\d\d)\.(\d\d)\.?\)', clean(s))
    if m:
        a, b, c, d = map(int, m.groups()); ev = ma.year if (a, b) <= (ma.month, ma.day) else ma.year - 1
        if (c, d) < (a, b): ev2 = ev + 1
        else: ev2 = ev
        ido.append([datum(a, b, ev), datum(c, d, ev2)])
    else: ido.append(['', ''])
    # 2–3. intézet: táblázatok
    for k in (1, 2):
        for cim, t in tables(page(TEACH[k])):
            if not t or t[0][:1] != ['Név'] or 'itkárság' in cim: continue
            h = [x.lower() for x in t[0]]
            im = next((i for i, x in enumerate(h) if 'mail' in x), None); it = next((i for i, x in enumerate(h) if 'telefon' in x), None)
            for r in t[1:]:
                if not r or not re.fullmatch(NAME, r[0]): continue
                e = ember(r[0])
                if im is not None and im < len(r): e[0] = e[0] or mail(r[im])
                if it is not None and it < len(r): e[1] = e[1] or tel(r[it])
        s = page(FOGADO[k]); n = 0
        for _, t in tables(re.sub(r'<br[^>]*>|</p>\s*<p[^>]*>', ' · ', s)):
            if not t or 'Név' not in t[0][0] or 'dőpont' not in ''.join(t[0]): continue
            jegy = next((r[0].lstrip('*') for r in t[1:] if len(r) == 1 and r[0].startswith('*')), '')
            for r in t[1:]:
                if len(r) < 2 or not nevkulcs(r[0].replace('·', ' ')): continue
                e = ember(r[0]); e[2] = szep(jegy if r[1].strip() == '*' else r[1].replace('*', '')); e[3] = szep(r[2]) if len(r) > 2 else ''; n += 1
        need(n >= 8, 'kevés fogadóóra (%d. intézet): %d' % (k + 1, n))
        D = r'(\d{4})\. (%s) (\d{1,2})\.' % '|'.join(MON_LONG)
        m = re.search(D + r' ?[–-] ?' + D, ' '.join(lines(s)))
        ido.append([datum(MON_LONG[m[2]], int(m[3]), int(m[1])), datum(MON_LONG[m[5]], int(m[6]), int(m[4]))] if m else ['', ''])
    # Ugyanaz az ember néha rövidebb névvel szerepel a fogadóóráknál (Nagy Fruzsina, Hoványi-Nagy Fruzsina).
    for n in [n for n, e in lista.items() if not e[0]]:
        t = [m for m, e in lista.items() if e[0] and not e[2] and set(n.split()) < set(m.split())]
        if len(t) == 1: lista[t[0]][2:] = lista.pop(n)[2:]
    for n, e in lista.items():
        need(all(len(x) < 420 and not re.search('[<>]', x) for x in e), 'hibás elérhetőség: ' + n)
    lista = {n: e for n, e in lista.items() if any(e)}
    regi = len((prev or {}).get('lista', {}))
    need(len(lista) >= 40 and sum(bool(e[0]) for e in lista.values()) >= .7 * len(lista), 'kevés elérhetőség: %d' % len(lista))
    need(not regi or .75 <= len(lista) / regi <= 1.5, 'az elérhetőségek száma ugrott: %d helyett %d' % (regi, len(lista)))
    return {'ido': ido, 'lista': lista}


def zarva(prev):
    """Igazgatási szünet a hírcsatornából. Ha nincs ilyen hír, a korábbi marad."""
    for i in ET.fromstring(get('feed/')).iter('item'):
        t = clean(i.findtext('{http://purl.org/rss/1.0/modules/content/}encoded') or '')
        D = r'(\d{4})\. (%s) (\d{1,2})\.?' % '|'.join(MON_LONG)
        m = re.search(D + r' (?:és|–|-) ' + D + r' között igazgatási szünet', t)
        if m:
            a, b = (dt.date(int(m[i]), MON_LONG[m[i + 1]], int(m[i + 2])) for i in (1, 4))
            need(0 < (b - a).days < 60, 'hibás szünet')
            return [a.isoformat(), b.isoformat()]
    return prev or []


def hataridok(prev):
    """Egyedi határidők a kari oldalakról: [kezdet, vég, fajta, intézet, óra]. Ami lekerült a honlapról, innen is kimarad."""
    out = []
    LD = r'(\d{4})\. ?(%s) (\d{1,2})\.' % '|'.join(MON_LONG)

    def add(m, i, kind, extra='', time=''):
        d = dt.date(int(m[i]), MON_LONG[m[i + 1]], int(m[i + 2]))
        w = re.match(r',? ?\(?(%s)' % '|'.join(DAYS), m.string[m.end():])
        need(not w or d.weekday() == DAYS.index(w[1]), 'a nap neve nem egyezik: ' + m[0])
        out.append([d.isoformat(), d.isoformat(), kind, extra, time])

    t = '\n'.join(lines(page('szakmai-gyakorlat')))
    m = re.search(r'záródolgozat feltöltési határidő\n' + LD, t)
    if m:
        q = re.match(r'[^\n]*?(\d\d:\d\d)', t[m.end():])
        add(m, 1, 'foszk', '', q[1] if q else '')
    s = page('zarovizsga')
    for _, rows in tables(s):
        for c in rows:
            m = len(c) > 1 and re.search(r'\((KPSZI|MMMI|DIGI)\)', c[0])
            d = m and re.search(LD, c[1])
            if d and re.search(r'(\d\d)[.:](\d\d)', c[1][d.end():]):
                q = re.search(r'(\d\d)[.:](\d\d)', c[1][d.end():])
                add(d, 1, 'zvtaj', m[1], q[1] + ':' + q[2])
    m = re.search(r'Záróvizsga időszak:\n(\d{4})\. (%s) (\d{1,2})\.[^–\n]*– (%s) (\d{1,2})\.' % (('|'.join(MON_LONG),) * 2), '\n'.join(lines(s)))
    if m:
        a, b = dt.date(int(m[1]), MON_LONG[m[2]], int(m[3])), dt.date(int(m[1]), MON_LONG[m[4]], int(m[5]))
        need(0 < (b - a).days < 40, 'hibás záróvizsga-időszak')
        out.append([a.isoformat(), b.isoformat(), 'zv', '', ''])
    kind = ''
    for _, rows in tables(page('tanulmanyi-iroda/formanyomtatvanyok')):
        for c in rows:
            x = ' '.join(c).lower()
            if 'tagozatváltási kérelem' in x: kind = 'tagozat'
            elif 'befogadtatási' in x and 'erasmus' in x: kind = 'erasmus'
            elif len(c) > 1: kind = ''
            for y, h, d in re.findall(r'(\d{4}/\d\d/[12]) félévre: (\d{4}\.\d\d)\.(\d\d)', ' '.join(c)):
                if kind:
                    d = dt.date(int(h[:4]), int(h[5:]), int(d)).isoformat()
                    out.append([d, d, kind, y, ''])
    need(out, 'egyetlen határidő sem olvasható')
    return sorted(out)


def szakdolgozat(prev):
    """A szakdolgozat és a záróvizsga határidői: [kezdet, vég, fajta, intézet, óra]. Ami lekerült a honlapról, innen is kimarad."""
    L = lines(page('szakdolgozat-diplomamunka-zarovizsga'))
    HO, out = '|'.join(MON_LONG), []
    D = r'(\d{4})\. (%s) (\d{1,2})' % HO

    def nap(y, h, n, het=None):
        d = dt.date(int(y), MON_LONG[h], int(n))
        need(not het or d.weekday() == DAYS.index(het), 'a nap neve nem egyezik: %s' % d)
        return d

    def add(a, b, *t):
        need(0 <= (b - a).days < 200, 'hibás időszak: ' + t[0])
        out.append([a.isoformat(), b.isoformat(), *t])
    # A bekötött példány leadásának órája; ha nincs a honlapon, üres marad
    m = re.search(r'(\d\d)[.:](\d\d) óráig fogadják be a dolgozat nyomtatott', ' '.join(L))
    kotott = m[1] + ':' + m[2] if m else ''
    szelek = {}
    for l in L:
        m = re.match(r'(Pót témaválasztási|Témaválasztási) időszak .*?: ' + D + r'\S* (?:(\d{4})\. )?(%s) (\d{1,2})-ig' % HO, l)
        if m: add(nap(m[2], m[3], m[4]), nap(m[5] or m[2], m[6], m[7]), 'pottema' if m[1][0] == 'P' else 'tema', '', '')
        m = re.search(r'szakdolgozat/diplomamunka feltöltési határideje: ' + D + r'\. \((\w+)\) (\d\d)[.:](\d\d)', l)
        if m: d = nap(*m.groups()[:4]); add(d, d, 'feltolt', kotott, m[5] + ':' + m[6])
        m = re.match(r'Záróvizsga (le)?jelentkezési időszak (kezdete|vége): ' + D + r'\. \((\w+)\) (\d\d)[.:](\d\d)', l)
        if m: szelek[m[1] or '', m[2]] = (nap(*m.groups()[2:6]), m[7] + ':' + m[8])
        m = re.match(r'.*\((KPSZI|MMMI|DIGI)\): (\d{4})\. (%s) ([\d-]+)\. \(([^)]+)\) (\d{1,2}) óra' % HO, l)
        if m:
            n, w = m[4].split('-'), m[5].split(', ')
            need(len(n) == len(w), 'nem egyezik a napok száma: ' + l)
            n = [nap(m[2], m[3], x, y) for x, y in zip(n, w)]
            add(n[0], n[-1], 'zvnap', m[1], m[6])
    for k, nev in (('', 'zvjel'), ('le', 'zvle')):
        a, b = szelek.get((k, 'kezdete')), szelek.get((k, 'vége'))
        need(bool(a) == bool(b), 'hiányos záróvizsga-jelentkezési időszak')
        if a: add(a[0], b[0], nev, '', b[1])
    need(out, 'egyetlen határidő sem olvasható')
    return sorted(out)


def tovabbkepzes(prev):
    """A szakirányú továbbképzések munkarendje. Új képzésnél megáll, mert a listát az appban is bővíteni kell."""
    van = set(re.findall(r'href="%s([a-z0-9-]*szakiranyu-tovabbkepz[a-z0-9-]*)/?"' % re.escape(BASE), page('tovabbkepzesek-es-mikrotanusitvanyok')))
    need(len(van) > 2, 'nem olvasható a szakirányú továbbképzések listája')
    need(van <= set(TOVABB), 'új szakirányú továbbképzés: ' + ', '.join(sorted(van - set(TOVABB))))
    out = {}
    for s in TOVABB:
        m = next((m for m in (re.match(r'Munkarend (Levelező|Nappali)( – szombati oktatási napok)?$', l) for l in lines(page(s))) if m), None)
        need(m, 'nincs vagy ismeretlen munkarend: ' + s)
        out[s] = m[1] + (', szombati oktatás' if m[2] else '')
    return out


def szakok(prev):
    """A képzési oldalak ujjlenyomata: ha változik, az app a szak oldalán jelzi, és jelentés készül."""
    out = {}
    for s in SZAKOK:
        L = [x for x in lines(page(s)) if not x.startswith('A jelenlegi oldal frissítve')]
        need(len(L) > 4, 'üres képzési oldal: ' + s)
        out[s] = hashlib.sha256('\n'.join(L).encode()).hexdigest()[:16]
    return out


def esely(prev):
    L = lines(page('elerhetosegek'))
    i = next((i for i, x in enumerate(L) if 'Esélyegyenlőségi Bizottság kari koordinátor' in x), None)
    need(i, 'nem található a kari esélyegyenlőségi koordinátor')
    # A név a beosztás fölött áll: a legközelebbi sor, amelynek minden szava nagybetűs.
    nev = next((x for x in reversed(L[max(0, i - 4):i]) if re.fullmatch(r'(?:[A-ZÁÉÍÓÖŐÚÜŰ][^\W\d_]*[.-]?(?:[A-ZÁÉÍÓÖŐÚÜŰ][^\W\d_]*)?(?: |$)){2,5}', x)), None)
    m = re.match(r'szoba: ?(T[^\n]+?)\s+tel: ?(\+36[\d-]+)\s+e-mail: ?(\S+@\S+)', '\n'.join(L[i + 1:i + 5]))
    need(nev and m, 'hiányos a kari esélyegyenlőségi koordinátor elérhetősége')
    p = re.search(r'([^\n]+)\n1084 Budapest, (Tavaszmező[^\n]+)\n(\S+@uni-obuda\.hu)', '\n'.join(lines(get('/', MENTAL))))
    need(p, 'nem található a Tavaszmező utcai pszichológus')
    return {'nev': nev, 'szoba': m[1], 'tel': m[2], 'mail': m[3], 'pnev': p[1].title(), 'phely': p[2], 'pmail': p[3]}


def szakirany(prev):
    """A szakirányú továbbképzések adatai: indulás, idő, óraszám, kredit, jelleg, önköltség félévente."""
    out = {}
    for s in TOVABB:
        t = '\n'.join(lines(page(s)))
        g = lambda r: (re.search(r, t, re.M) or need(False, 'nem olvasható adat: %s (%s)' % (s, r[:30])))
        i = g(r'^Képzési idő (\d) félév · (\d+) óra · (\d+) kredit$')
        dij = int(re.sub(r'\D', '', g(r'^Önköltség (\d[\d. ]+) ?Ft ?/')[1]))
        need(100_000 <= dij <= 2_000_000, 'szokatlan önköltség: %s %d' % (s, dij))
        out[s] = {'indul': g(r'^Tervezett indulás:? (.{4,30})$')[1], 'felev': int(i[1]), 'ora': int(i[2]), 'kredit': int(i[3]),
                  'jelleg': g(r'^Oktatás jellege (.{4,60})$')[1].lower(), 'dij': dij}
    return out


def pontszabaly(prev):
    """Az intézményi pontok szabályának ujjlenyomata. A pontlista az appban kézzel készült, ezért csak figyeljük."""
    h = get('alapkepzes-alapszak-bsc/', FELV)
    rows = [[r[0], r[1], r[2], r[3], r[5].lower()] for _, t in tables(h) for r in t if len(r) == 6 and r[3].replace('-', '').isdigit()]
    top = re.findall(r'maximum \d+ pont', clean(h))
    need(len(rows) > 90 and len(top) > 8, 'a ponttáblázatok nem olvashatók')
    return hashlib.sha256(json.dumps([rows, top], ensure_ascii=False).encode()).hexdigest()[:16]


def temak(prev):
    """Választható szakdolgozat- és diplomamunka-témák: [oktató, intézet, [[téma, 0/1 diplomamunka, 0/1 angol], ...], saját téma is lehet]."""
    res = {}
    for slug, k, dipl in TEMAK:
        nev, db, uj = None, 0, True
        for l in lines(page(slug)):
            l = l.replace('\u200b', '').strip()
            if l.startswith('Megjegyzés') or nev and re.fullmatch(r'[\w ,-]+ Intézet', l): break
            m = re.fullmatch(r'((?:Prof\. )?(?:Dr\. )?(?:habil\.? )?[A-ZÁÉÍÓÖŐÚÜŰ][\wáéíóöőúüű-]+(?: [A-ZÁÉÍÓÖŐÚÜŰ][\wáéíóöőúüű-]+){1,2}(?: PhD)?)(, [a-záéíóöőúüű ]+| (?:egyetemi|főiskolai|adjunktus|tanársegéd|mestertanár|mesteroktató)[a-záéíóöőúüű ]*)?', l)
            if m and (m[2] or re.match(r'(Prof|Dr)\. ', l) or nevkulcs(m[1]) in NEVEK):
                nev = nevkulcs(m[1]); uj = True
                res.setdefault((nev, k), [m[1], k, [], 0])
                continue
            if not nev or '@' in l or re.fullmatch(r'[A-ZÜ]{2,5}', l): continue
            T = res[nev, k][2]
            if l.startswith('*'):
                res[nev, k][3] = 1
                continue
            l = re.sub(r'^\d{1,2}\. *', '', l)
            if T and not uj and l[:1].islower():  # a honlapon két sorba tört cím
                T[-1][0] += ' ' + l
                continue
            T.append([l, dipl, int('angol-nyelvu' in slug)]); uj = False; db += 1
        need(db >= 20, 'kevés téma: %s (%d)' % (slug, db))
    for r in res.values():
        seen = {}
        for t in r[2]:
            need(2 < len(t[0]) < 600 and '<' not in t[0], 'hibás téma: ' + t[0][:80])
            t[2] = int(t[2] or not re.search('[íóöőúüű]', t[0].lower()) and not re.search('[áé]', t[0].replace('János', '')) and bool(re.search(ANGOL, t[0], re.I)))
            seen.setdefault((t[0], t[1]), t)
        r[2] = list(seen.values())
    res = [r for r in res.values() if r[2]]
    n, o = sum(len(r[2]) for r in res), sum(len(r[2]) for r in prev or [])
    need(len(res) >= 25, 'kevés oktató a témáknál: %d' % len(res))
    need(not o or .7 <= n / o <= 1.6, 'a témák száma ugrott: %d helyett %d' % (o, n))
    return sorted(res, key=lambda r: nevkulcs(r[0]))


PARTS = {'hirek': hirek, 'hirek_en': hirek_en, 'esemenyek': esemenyek, 'menetrend': menetrend, 'dijak': dijak,
         'felfogadas': felfogadas, 'oktatok': oktatok, 'zarva': zarva, 'hataridok': hataridok, 'szakdolgozat': szakdolgozat, 'tovabbkepzes': tovabbkepzes, 'pontszabaly': pontszabaly,
         'szakok': szakok, 'szakirany': szakirany, 'esely': esely, 'elerheto': elerheto, 'temak': temak}


def inline(s):
    """Szöveg és biztonságos linkek listája; más HTML nem marad benne."""
    out = []
    for x in re.split(r'(<a\b[^>]*>[\s\S]*?</a>)', s):
        t = clean(x)
        if not t: continue
        h = re.match(r'<a\b[^>]*?href="([^"]+)"', x)
        u = html.unescape(h[1]).strip() if h else ''
        if u.startswith('/') and not u.startswith('//'): u = BASE + u[1:]
        u = re.sub(r'^http://(?=[a-z.]*uni-obuda\.hu)', 'https://', u).replace(' ', '%20')
        if re.fullmatch(r'(https://|mailto:|tel:)[^\s<>"\'`]{3,1500}', u): out.append([t[:300], u])
        elif out and isinstance(out[-1], str): out[-1] += ' ' + t
        else: out.append(t)
    return [x[:4000] if isinstance(x, str) else x for x in out]


def szoveg(s):
    """Az eredeti oldal tagolt szövege: ['h', …] cím, ['p', …] bekezdés, ['l', …] felsorolás, ['t', cellák…] táblázatsor."""
    m = re.search(r'<main[\s\S]*?</main>', s); s = m[0] if m else s
    s = re.sub(r'<(script|style|nav|svg|form|aside)\b[\s\S]*?</\1>|<h1[\s\S]*?</h1>|<!--[\s\S]*?-->', '', s)
    out = []

    def text(x):
        for m in re.finditer(r'<(h[2-6]|li)\b[^>]*>([\s\S]*?)(?=</\1>|<li\b|<[uo]l\b)|((?:(?!<h[2-6]\b|<li\b)[\s\S])+)', x):
            if m[1]:
                i = inline(m[2])
                if i: out.append(['l' if m[1] == 'li' else 'h'] + i)
            else:
                for q in re.split(r'<br[^>]*>|</?(?:p|div|figure|section|h\d|ul|ol|hr)\b[^>]*>', m[3]):
                    i = inline(q)
                    if i: out.append(['p'] + i)
    pos = 0
    for t in re.finditer(r'<table[\s\S]*?</table>', s):
        text(s[pos:t.start()]); pos = t.end()
        span = 0
        for r in re.split(r'<tr\b[^>]*>', t[0])[1:]:
            c = re.findall(r'<t[dh]\b([^>]*)>([\s\S]*?)</t[dh]>', r)
            cells = [x for x in (inline(re.sub(r'<br[^>]*>', ' ', b)) for _, b in c) if x]
            if span > 0 and out and out[-1][0] == 't':  # az előző sor összevont cellájához tartozik
                out[-1] += cells
            elif cells: out.append(['t'] + cells)
            k = re.search(r'rowspan="(\d+)"', c[0][0]) if c else None
            span = int(k[1]) - 1 if k else span - 1
    text(s[pos:])
    for i, b in enumerate(out):
        if b[:2] == ['h', 'Elérhetőség'] or (b[0] != 't' and isinstance(b[1], str) and b[1].startswith('Óbudai Egyetem | Keleti')): return out[:i]
    return out


def oldalak(old, mod, regi, teljes):
    """Figyelt oldalak: a szöveg ujjlenyomata, a honlap szerinti módosítási dátum és a tagolt eredeti szöveg."""
    out = {}
    for s in WATCH:
        if not teljes and s in old and mod.get(s) and regi.get(s) == mod[s]:
            out[s] = old[s]
            continue
        h = page(s)
        L, B = lines(h), szoveg(h)
        need(len(L) > 8 and len(B) > 5, 'üres oldal: ' + s)
        out[s] = [hashlib.sha256('\n'.join(L).encode()).hexdigest()[:16], mod.get(s, '')[:10], B]
    return out


def main():
    f = pathlib.Path(sys.argv[1])
    ok = set(sys.argv[sys.argv.index('--elfogad') + 1].split(',')) if '--elfogad' in sys.argv else set()
    old = json.loads(f.read_text()) if f.exists() else {}
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    # olvasva: melyik rész és oldal milyen módosítási idővel lett sikeresen beolvasva
    olv = old.get('olvasva', {})
    new = {'v': 1, 'ellenorizve': now.isoformat(), 'reszek': dict(old.get('reszek', {})), 'oldalak': old.get('oldalak', {}),
           'olvasva': {}, 'hibak': {}}
    rep = []
    try:
        mod = modositva()
    except Exception as e:
        # A honlap nem válaszol: nem próbálkozunk a többi oldallal, minden adat a régi marad.
        print('NEM ELÉRHETŐ  a kari honlap, minden adat a régi marad (%s)' % e)
        # Csak akkor legyen piros a futás, ha ez már másfél napja tart, és akkor is naponta egyszer.
        t = dt.datetime.fromisoformat(old['ellenorizve']) if old.get('ellenorizve') else None
        sys.exit(1 if not t or (now - t > dt.timedelta(hours=36) and now.hour == 8) else 0)
    try:
        mod.update(modositva(FELV))
    except Exception:
        mod[OLDALAI['pontszabaly'][0]] = olv.get('pontszabaly', [''])[0]
    teljes = os.environ.get('TELJES') == '1' or olv.get('nap') != now.date().isoformat()
    NEVEK.update(nevkulcs(x[0]) for x in new['reszek'].get('oktatok') or [])
    for n, fn in PARTS.items():
        p = new['reszek'].get(n)
        ido = [mod.get(s, '') for s in OLDALAI.get(n, [])]
        if p is not None and n not in ok and not teljes and ido and all(ido) and olv.get(n) == ido:
            new['olvasva'][n] = ido
            continue
        try:
            v = fn(None if n in ok else p)
        except Exception as e:  # egy hibás rész nem állíthatja meg a többit
            if isinstance(e, Elerhetetlen):
                rep.append('NEM ELÉRHETŐ  %s: %s' % (n, e))
                if n in old.get('hibak', {}): new['hibak'][n] = old['hibak'][n]
                continue
            new['hibak'][n] = str(e) if isinstance(e, Hiba) else 'nem olvasható (%s)' % type(e).__name__
            rep.append('MARAD A RÉGI  %s: %s' % (n, new['hibak'][n]))
            continue
        rep.append(('frissült      ' if v != p else 'változatlan   ') + n)
        new['reszek'][n] = v
        if ido: new['olvasva'][n] = ido
    try:
        new['oldalak'] = oldalak(old.get('oldalak', {}), mod, olv.get('oldalak', {}), teljes)
        new['olvasva']['oldalak'] = {s: mod.get(s, '') for s in WATCH}
    except Exception as e:
        new['olvasva']['oldalak'] = olv.get('oldalak', {})
        if not isinstance(e, Elerhetetlen): new['hibak']['oldalak'] = str(e)[:200]
        rep.append('%s  figyelt oldalak: %s' % ('NEM ELÉRHETŐ' if isinstance(e, Elerhetetlen) else 'MARAD A RÉGI', str(e)[:200]))
    try:
        new['linkek'] = linkfigyelo.linkek(old.get('linkek', {}), mod, get, now.date().isoformat(), os.environ.get('LINKEK') == '1', rep, KERES)
    except Exception as e:
        new['linkek'] = old.get('linkek', {})
        rep.append('NEM ELÉRHETŐ  linkek: %s' % str(e)[:200])
    try:
        linkfigyelo.ujdonsag(mod, get, teljes, rep)
    except Exception as e:
        rep.append('NEM ELÉRHETŐ  menü: %s' % str(e)[:200])
    new['olvasva']['nap'] = now.date().isoformat()
    # Az appban lévő kézi összefoglalók alapja
    seen = json.loads((pathlib.Path(__file__).parent / 'ellenorzott.json').read_text() or '{}') if (pathlib.Path(__file__).parent / 'ellenorzott.json').exists() else {}
    for s, (h, d, *_) in new['oldalak'].items():
        if s in seen and seen[s] != h: rep.append('ÁTNÉZENDŐ     %s (módosult: %s)' % (s, d))
    for s, h in new['reszek'].get('szakok', {}).items():
        if seen.get('szakok', {}).get(s, h) != h: rep.append('ÁTNÉZENDŐ     %s: megváltozott a képzés oldala, az app rövid leírását is nézd át' % s)
    if seen.get('pontszabaly') and new['reszek'].get('pontszabaly', seen['pontszabaly']) != seen['pontszabaly']:
        rep.append('ÁTNÉZENDŐ     intézményi pontok (felveteli.uni-obuda.hu): a pontszámító listáját is frissíteni kell')
    same = {k: v for k, v in old.items() if k != 'ellenorizve'} == {k: v for k, v in new.items() if k != 'ellenorizve'}
    # Változás nélkül naponta egyszer írjuk újra, hogy látszódjon a legutóbbi ellenőrzés napja.
    if not same or old.get('ellenorizve', '')[:10] != now.date().isoformat():
        t = f.with_suffix('.tmp'); t.write_text(json.dumps(new, ensure_ascii=False, separators=(',', ':'))); os.replace(t, f)
    rep.append('%d kérés, %s' % (KERES[0], 'teljes olvasás' if teljes else 'csak a változások'))
    print('\n'.join(rep))
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as g: g.write('```\n' + '\n'.join(rep) + '\n```\n')


if __name__ == '__main__':
    main()
