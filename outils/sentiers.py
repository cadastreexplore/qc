# Sentiers de randonnée balisés du Québec (relations OpenStreetMap route=hiking|foot), pour l'affichage à petite échelle de Cadastre explore.
# Données : contributeurs d'OpenStreetMap, licence ODbL. Lancé chaque semaine par GitHub Actions; résultat : sentiers.json
import json, math, sys, time, urllib.request, urllib.parse, datetime
Q = """[out:json][timeout:900][maxsize:2000000000];
area["ISO3166-2"="CA-QC"]["admin_level"="4"]->.a;
rel(area.a)["route"~"^(hiking|foot)$"]->.r;
.r out body;
way(r.r);
out geom qt;"""
SERV = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter", "https://overpass.openstreetmap.fr/api/interpreter"]
def get():
    err = None
    for k in range(3):
        for u in SERV:
            try:
                req = urllib.request.Request(u, data=urllib.parse.urlencode({"data": Q}).encode(), headers={"User-Agent": "cadastreexplore.ca sentiers (cadastre.explore@outlook.com)"})
                with urllib.request.urlopen(req, timeout=1000) as r:
                    j = json.loads(r.read())
                if j.get("elements"): return j
                err = "vide " + u
            except Exception as e:
                err = f"{u} : {e}"
            print("essai raté", err, file=sys.stderr)
        time.sleep(60)
    sys.exit(f"Overpass indisponible : {err}")
def dp(pts, tol):   # Douglas-Peucker en mètres (projection locale)
    if len(pts) < 3: return pts
    k0 = math.cos(math.radians(pts[0][0])) * 111320
    xy = [(p[1] * k0, p[0] * 110574) for p in pts]
    keep = [False] * len(pts); keep[0] = keep[-1] = True; st = [(0, len(pts) - 1)]
    while st:
        i, j = st.pop(); x1, y1 = xy[i]; x2, y2 = xy[j]; dx, dy = x2 - x1, y2 - y1; L2 = dx * dx + dy * dy; m, md = -1, tol
        for k in range(i + 1, j):
            x, y = xy[k]; t = ((x - x1) * dx + (y - y1) * dy) / L2 if L2 else 0; t = max(0, min(1, t))
            d = math.hypot(x - x1 - t * dx, y - y1 - t * dy)
            if d > md: md, m = d, k
        if m > 0: keep[m] = True; st += [(i, m), (m, j)]
    return [p for p, k in zip(pts, keep) if k]
def enc(pts):   # entiers au 1e-5 degré, différences
    out, pa, po = [], 0, 0
    for la, lo in pts:
        a, o = round(la * 1e5), round(lo * 1e5); out += [a - pa, o - po]; pa, po = a, o
    return out
j = get()
rels = [e for e in j["elements"] if e["type"] == "relation"]
ways = {e["id"]: e for e in j["elements"] if e["type"] == "way" and e.get("geometry")}
R, wrel = [], {}
for e in rels:
    t = e.get("tags", {}); ri = len(R)
    R.append([e["id"], t.get("name") or t.get("ref") or "", t.get("network", "")])
    for m in e.get("members", []):
        if m["type"] == "way" and m["ref"] in ways: wrel.setdefault(m["ref"], []).append(ri)
W = []
for wid, rs in wrel.items():
    g = [(p["lat"], p["lon"]) for p in ways[wid]["geometry"] if p]
    if len(g) < 2: continue
    W.append([wid, rs, enc(dp(g, 12))])
out = {"date": datetime.date.today().isoformat(), "licence": "Données des contributeurs d'OpenStreetMap, ODbL (openstreetmap.org/copyright)", "r": R, "w": W}
s = json.dumps(out, separators=(",", ":"), ensure_ascii=False)
if len(R) < 50 or len(W) < 500: sys.exit(f"Résultat trop petit ({len(R)} relations, {len(W)} chemins) : fichier gardé tel quel")
open("sentiers.json", "w", encoding="utf-8").write(s)
print(f"{len(R)} sentiers, {len(W)} chemins, {len(s)/1e6:.1f} Mo")
