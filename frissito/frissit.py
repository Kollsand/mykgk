#!/usr/bin/env python3
"""A kari honlap nyilvános adataiból elkészíti az app adatfájlját.

Használat: python3 frissito/frissit.py web/adatok.json [--elfogad resz,resz]

Források: hírcsatorna (RSS), nyilvános naptárexport (iCal), oldaltérkép és a kari oldalak.
Minden rész külön ellenőrzésen megy át. Ami hibás vagy gyanús, annál a korábbi adat marad,
és bekerül a jelentésbe. Ha egy visszatartott változás mégis jó, --elfogad resz engedi át.
Csak a Python alapkönyvtárát használja.
"""
import calendar, datetime as dt, email.utils, hashlib, html, json, os, pathlib, re, sys, time, urllib.request
import xml.etree.ElementTree as ET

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


class Hiba(Exception):
    pass


def need(ok, msg):
    if not ok:
        raise Hiba(msg)


def get(path, base=BASE):
    url = base + path
    for n in range(3):
        try:
            r = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; tajekoztato-frissito)'})
            with urllib.request.urlopen(r, timeout=30) as f:
                need(f.geturl().startswith(base), 'más címre irányít: ' + path)
                return f.read(8_000_000).decode('utf-8', 'replace')
        except OSError as e:
            err = e
            time.sleep(2 * (n + 1))
    raise Hiba('nem érhető el: %s (%s)' % (path, type(err).__name__))


def page(slug):
    time.sleep(.3)
    return get(slug + '/')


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


def pontszabaly(prev):
    """Az intézményi pontok szabályának ujjlenyomata. A pontlista az appban kézzel készült, ezért csak figyeljük."""
    h = get('alapkepzes-alapszak-bsc/', 'https://felveteli.uni-obuda.hu/')
    rows = [[r[0], r[1], r[2], r[3], r[5].lower()] for _, t in tables(h) for r in t if len(r) == 6 and r[3].replace('-', '').isdigit()]
    top = re.findall(r'maximum \d+ pont', clean(h))
    need(len(rows) > 90 and len(top) > 8, 'a ponttáblázatok nem olvashatók')
    return hashlib.sha256(json.dumps([rows, top], ensure_ascii=False).encode()).hexdigest()[:16]


PARTS = {'hirek': hirek, 'hirek_en': hirek_en, 'esemenyek': esemenyek, 'menetrend': menetrend, 'dijak': dijak,
         'felfogadas': felfogadas, 'oktatok': oktatok, 'zarva': zarva, 'hataridok': hataridok, 'pontszabaly': pontszabaly}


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


def oldalak():
    """Figyelt oldalak: a szöveg ujjlenyomata, a honlap szerinti módosítási dátum és a tagolt eredeti szöveg."""
    mod = dict(re.findall(r'<loc>([^<]+)</loc>\s*<lastmod>(\d{4}-\d\d-\d\d)', get('page-sitemap.xml')))
    out = {}
    for s in WATCH:
        h = page(s)
        L, B = lines(h), szoveg(h)
        need(len(L) > 8 and len(B) > 5, 'üres oldal: ' + s)
        out[s] = [hashlib.sha256('\n'.join(L).encode()).hexdigest()[:16], mod.get(BASE + s + '/', ''), B]
    return out


def main():
    f = pathlib.Path(sys.argv[1])
    ok = set(sys.argv[sys.argv.index('--elfogad') + 1].split(',')) if '--elfogad' in sys.argv else set()
    old = json.loads(f.read_text()) if f.exists() else {}
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    new = {'v': 1, 'ellenorizve': now.isoformat(), 'reszek': dict(old.get('reszek', {})), 'oldalak': old.get('oldalak', {}),
           'hibak': {}}
    rep = []
    for n, fn in PARTS.items():
        p = new['reszek'].get(n)
        try:
            v = fn(None if n in ok else p)
        except Exception as e:  # egy hibás rész nem állíthatja meg a többit
            new['hibak'][n] = str(e) if isinstance(e, Hiba) else 'nem olvasható (%s)' % type(e).__name__
            rep.append('MARAD A RÉGI  %s: %s' % (n, new['hibak'][n]))
            continue
        rep.append(('frissült      ' if v != p else 'változatlan   ') + n)
        new['reszek'][n] = v
    try:
        new['oldalak'] = oldalak()
    except Exception as e:
        new['hibak']['oldalak'] = str(e)[:200]
    # Az appban lévő kézi összefoglalók alapja
    seen = json.loads((pathlib.Path(__file__).parent / 'ellenorzott.json').read_text() or '{}') if (pathlib.Path(__file__).parent / 'ellenorzott.json').exists() else {}
    for s, (h, d, *_) in new['oldalak'].items():
        if s in seen and seen[s] != h: rep.append('ÁTNÉZENDŐ     %s (módosult: %s)' % (s, d))
    if seen.get('pontszabaly') and new['reszek'].get('pontszabaly', seen['pontszabaly']) != seen['pontszabaly']:
        rep.append('ÁTNÉZENDŐ     intézményi pontok (felveteli.uni-obuda.hu): a pontszámító listáját is frissíteni kell')
    same = {k: v for k, v in old.items() if k != 'ellenorizve'} == {k: v for k, v in new.items() if k != 'ellenorizve'}
    # Változás nélkül naponta egyszer írjuk újra, hogy látszódjon a legutóbbi ellenőrzés napja.
    if not same or old.get('ellenorizve', '')[:10] != now.date().isoformat():
        t = f.with_suffix('.tmp'); t.write_text(json.dumps(new, ensure_ascii=False, separators=(',', ':'))); os.replace(t, f)
    print('\n'.join(rep))
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as g: g.write('```\n' + '\n'.join(rep) + '\n```\n')
    # Ha semmi sem olvasható, a futás legyen piros, hogy értesítés menjen róla.
    sys.exit(1 if len([p for p in PARTS if p in new['hibak']]) == len(PARTS) else 0)


if __name__ == '__main__':
    main()
