"""Az app állandó linkjeinek és a kari honlap menüjének figyelése. A frissit.py hívja.

- Ami szerepel a honlap oldaltérképén, az él, azt nem kérjük le külön.
- A többi linket naponta egyszer nézzük meg, illetve azonnal, ha egy használt oldal eltűnik az oldaltérképről.
- Végleges átirányítás az egyetemen belül: az app magától az új címre visz.
- Kétszer is hiányzó (404, 410) oldal: jelzés, és az app a legközelebbi meglévő főoldalra visz.
- Minden más hiba (időtúllépés, tiltás, bejelentkezés) bizonytalan: marad, ami volt.
"""
import hashlib, html, http.client, json, pathlib, re, time, urllib.error, urllib.parse, urllib.request

BASE = 'https://kgk.uni-obuda.hu/'
HOL = pathlib.Path(__file__).parent
SZUNET = 1.0
UJRA = 5


class Megall(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


NYITO = urllib.request.build_opener(Megall)


def ker(u):
    """Egyetlen lépés: (válaszkód vagy 0, átirányítás célja)."""
    r = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (compatible; tajekoztato-frissito)'})
    try:
        with NYITO.open(r, timeout=10) as f:
            return f.status, ''
    except urllib.error.HTTPError as e:
        return e.code, urllib.parse.urljoin(u, e.headers.get('Location') or '') if 300 <= e.code < 400 else ''
    except (OSError, ValueError, http.client.HTTPException):
        return 0, ''


def host(u): return urllib.parse.urlsplit(u).hostname or ''
def egyetemi(u): return u.startswith('https://') and (host(u) == 'uni-obuda.hu' or host(u).endswith('.uni-obuda.hu'))
def alak(u):
    s = urllib.parse.urlsplit(u)
    return s.netloc.lower(), urllib.parse.unquote(s.path).rstrip('/'), s.query


def allapot(u, szam):
    """('ok'|'uj'|'nincs'|'?', cél)"""
    for proba in 0, 1:
        cim, vegleges = u, True
        for _ in range(6):
            time.sleep(SZUNET); szam[0] += 1
            kod, cel = ker(cim)
            if not cel: break
            vegleges &= kod in (301, 308)
            cim = cel
        if kod not in (404, 410): break
        if not proba: time.sleep(UJRA)
    if kod in (404, 410): return 'nincs', ''
    if kod != 200 or cel: return '?', ''
    if alak(cim) == alak(u) or not vegleges or not egyetemi(u): return 'ok', ''
    if not egyetemi(cim): return '?', ''
    if alak(cim)[1] in ('', '/en/home-english') : return 'nincs', ''  # a főoldalra irányít: a tartalom megszűnt
    return 'uj', cim


def fooldal(u, terkep):
    if not u.startswith(BASE): return 'https://%s/' % host(u)
    s = u[len(BASE):].strip('/')
    while '/' in s:
        s = s.rsplit('/', 1)[0]
        if s in terkep: return BASE + s + '/'
    return BASE + ('en/home-english/' if u.startswith(BASE + 'en/') and 'en/home-english' in terkep else '')


def menu(h):
    out = {}
    for a, t in re.findall(r'<a\b([^>]*class="(?:dropdown-item|nav-link)[^"]*"[^>]*)>([\s\S]*?)</a>', h):
        u = re.search(r'href="(https?://[^"]+)"', a)
        t = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', t)).split())[:90]
        if u and t: out[html.unescape(u[1]).split('#')[0]] = t
    return out


def tiszta(s): return re.sub(r'[^\w\s:/.,()–&%?=+-]', '', s)[:200]


def linkek(regi, mod, get, ma, muszaj, rep, szam):
    """Visszaadja az app linkcseréit: {'csere': {régi: új}, 'nincs': [megszűnt linkek], …}"""
    lista = json.loads((HOL / 'linkek.json').read_text())
    jel = hashlib.sha256(json.dumps(lista).encode()).hexdigest()[:12]
    van = lambda u: u.startswith(BASE) and u[len(BASE):].strip('/') in mod
    kulon = [u for u in lista if not van(u)]
    kj = hashlib.sha256(json.dumps(kulon).encode()).hexdigest()[:12]
    if not muszaj and [regi.get(k) for k in ('nap', 'lista', 'kulon')] == [ma, jel, kj]:
        return regi
    csere, nincs, biz, r_cs, r_n = {}, [], [], regi.get('csere', {}), regi.get('nincs', [])
    for u in kulon:
        a, cel = allapot(u, szam)
        if a == '?':  # bizonytalan: marad a korábbi állapot
            biz.append(u)
            if u in r_cs: csere[u] = r_cs[u]
            if u in r_n: nincs.append(u)
        elif a == 'uj': csere[u] = cel
        elif a == 'nincs': nincs.append(u); csere[u] = fooldal(u, mod)
    if len(set(nincs) - set(r_n)) > max(4, len(lista) // 10):
        rep.append('ÁTNÉZENDŐ     egyszerre %d link tűnt el, ezért az app linkjei nem változtak' % len(nincs))
        return regi
    for u in nincs:
        rep.append('ÁTNÉZENDŐ     megszűnt link: %s (az app ide visz helyette: %s)' % (tiszta(u), tiszta(csere[u])))
    for u, c in csere.items():
        if u not in nincs: rep.append('%s %s, új címe: %s' % ('ÁTNÉZENDŐ     elköltözött link, az app már az újra visz:' if r_cs.get(u) != c else 'elköltözött  ', tiszta(u), tiszta(c)))
    if biz: rep.append('bizonytalan   %d link: %s' % (len(biz), ', '.join(sorted({host(u) for u in biz}))))
    rep.append('linkek        %d ellenőrizve, ebből %d külön lekérve' % (len(lista), len(kulon)))
    return {'nap': ma, 'lista': jel, 'kulon': kj, 'csere': csere, 'nincs': nincs}


def ujdonsag(mod, get, teljes, rep):
    """Új oldalak és menüpontok. Csak jelzünk, az appba maguktól nem kerülnek be."""
    f = HOL / 'ismert.json'
    regi = json.loads(f.read_text()) if f.exists() else {}
    oldal = {s for s in mod if not s.startswith('http')}
    uj = {'oldalak': sorted(set(regi.get('oldalak', [])) | oldal), 'menu': dict(regi.get('menu', {}))}
    if regi:
        lap = sorted(oldal - set(regi['oldalak']))
        rep += ['ÁTNÉZENDŐ     új oldal a honlapon: %s%s/' % (BASE, tiszta(s)) for s in lap[:15]]
        if len(lap) > 15: rep.append('ÁTNÉZENDŐ     és még %d új oldal' % (len(lap) - 15))
    if teljes or not regi:
        for ut in '', 'en/home-english/':
            for u, t in menu(get(ut)).items():
                if u not in uj['menu']:
                    hol = [k for k, v in regi.get('menu', {}).items() if v == t]
                    if regi: rep.append('ÁTNÉZENDŐ     %s: %s, %s' % ('menüpont új címen' if hol else 'új menüpont', tiszta(t), tiszta(u)))
                    uj['menu'][u] = t
    # Az állásportál gombja „Hamarosan indul” jelzéssel vár, amíg az oldal tesztfelület. Ha a felirat eltűnik, egyszer jelzünk.
    uj['karrier_teszt'] = regi.get('karrier_teszt', True)
    if teljes and json.loads((HOL.parent / 'src/kapcsolok.json').read_text()).get('karrier') == 'hamarosan':
        try:
            h = get('karrier/')
            if 'Karrier' in h:
                teszt = bool(re.search(r'fejlesztés alatt|teszt\s*felület', h, re.I))
                if uj['karrier_teszt'] and not teszt:
                    rep.append('ÁTNÉZENDŐ     a KGK Karrier oldaláról eltűnt a tesztfelirat, élesíthető a gomb: %skarrier/' % BASE)
                uj['karrier_teszt'] = teszt
        except Exception as e:
            rep.append('NEM ELÉRHETŐ  karrier: %s' % str(e)[:120])
    if uj != regi: f.write_text(json.dumps(uj, ensure_ascii=False, indent=0, sort_keys=True) + '\n')
