"""Scarica da iNaturalist le foto (licenze aperte) per estendere e misurare il modello.
  nuove: specie sarde non coperte, da tutto il mondo tranne la Sardegna (addestramento)
  neg:   specie già coperte, dall'Italia tranne la Sardegna (per non far "rubare" le vecchie classi)
  sarde: tutte le osservazioni sarde (solo per la misura finale)"""
import json, os, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
W = "tools/work/"; D = W + "foto/"; os.makedirs(D, exist_ok=True)
SARDEGNA, ITALIA, FUNGHI = 13071, 6973, 47170
LIC = "cc0,cc-by,cc-by-nc,cc-by-sa,cc-by-nc-sa"
UA = {"User-Agent": "species-notes-builder/0.1 (local script)"}
def get(u, grezzo=False):
    for t in range(5):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=45).read()
            return r if grezzo else json.loads(r)
        except Exception as e: print("riprovo:", str(e)[:80], flush=True); time.sleep(5 * (t + 1))
    return None
def oss(**q):
    q = {**dict(quality_grade="research", photos="true", photo_license=LIC, per_page=200, order="desc", order_by="id"), **q}
    r = get("https://api.inaturalist.org/v1/observations?" + urllib.parse.urlencode(q)); time.sleep(1.1)
    return (r or {}).get("results", [])
GIA = os.path.exists(W + "foto.json")
s = json.load(open(W + "sarde.json"))
nuove = [v for v in s["nuove"] if v["n"] >= 3 or v.get("obbligata")]
indice = {}  # id foto -> voce
def aggiungi(o, insieme, nome, maxfoto):
    k = 0
    for ph in o["photos"]:
        if ph.get("license_code") is None or k >= maxfoto: continue
        fid = str(ph["id"])
        if fid in indice: continue
        indice[fid] = {"oss": o["id"], "nome": nome, "insieme": insieme, "url": ph["url"].replace("square", "medium"),
                       "licenza": ph["license_code"], "autore": ph.get("attribution", "")}
        k += 1
    return k
# 1. sarde (misura): tutte
ida = 0
while not GIA:
    r = oss(taxon_id=FUNGHI, place_id=SARDEGNA, order="asc", id_above=ida)
    if not r: break
    for o in r:
        if o["taxon"]["rank"] in ("species", "variety", "form", "subspecies"):
            nome = " ".join(o["taxon"]["name"].split()[:2]); aggiungi(o, "sarde", nome, 3)
    ida = r[-1]["id"]
print("sarde:", len(indice), flush=True)
# 2. nuove: prima Italia (non Sardegna), poi resto del mondo
CACHE = W + "foto_cache/"; os.makedirs(CACHE, exist_ok=True)
def snella(o): return {"id": o["id"], "taxon": {"name": o["taxon"]["name"], "rank": o["taxon"]["rank"]},
                       "photos": [{k: ph.get(k) for k in ("id", "url", "license_code", "attribution")} for ph in o["photos"]]}
def cerca(v):
    f = CACHE + "%d.json" % v["inat"]
    if os.path.exists(f): return json.load(open(f))
    r = [snella(o) for o in oss(taxon_id=v["inat"], not_in_place=SARDEGNA, place_id=ITALIA, per_page=100) + oss(taxon_id=v["inat"], not_in_place=SARDEGNA, per_page=120)]
    json.dump(r, open(f, "w")); return r
with ThreadPoolExecutor(3) as ex:
    for i, (v, ris) in enumerate(zip(nuove, ex.map(cerca, [] if GIA else nuove))):
        n = 0; visti = set()
        for o in ris:
            if o["id"] in visti or n >= 130: continue
            visti.add(o["id"]); n += aggiungi(o, "nuove", v["nome"], 2)
        v["foto"] = n
        if i % 20 == 0: print("nuove", i, len(nuove), len(indice), flush=True)
# 3. negativi: Italia non Sardegna, specie coperte
classi = {c["species"] for c in json.load(open(W + "classi_ft.json"))} | {v["nome"] for v in s["sinonimi"]}
ida = 0; nneg = 0
if GIA: indice = json.load(open(W + "foto.json"))
FATTI = any(v["insieme"] == "neg" for v in indice.values())
for p in range(0 if FATTI else 30):
    r = oss(taxon_id=FUNGHI, place_id=ITALIA, not_in_place=SARDEGNA, **({"id_below": ida} if ida else {}))
    if not r: break
    for o in r:
        nome = " ".join(o["taxon"]["name"].split()[:2])
        if nome in classi: nneg += aggiungi(o, "neg", nome, 1)
    ida = r[-1]["id"]
if not FATTI:
    print("negativi:", nneg, "totale foto:", len(indice), flush=True)
    json.dump(indice, open(W + "foto.json", "w"), ensure_ascii=False)
    if not GIA: json.dump(nuove, open(W + "nuove.json", "w"), ensure_ascii=False, indent=0)
def scarica(kv):
    fid, v = kv; f = D + fid + ".jpg"
    if os.path.exists(f) and os.path.getsize(f) > 1000: return 1
    b = get(v["url"], grezzo=True)
    if not b: return 0
    open(f, "wb").write(b); return 1
ok = 0
with ThreadPoolExecutor(8) as ex:
    for i, r in enumerate(ex.map(scarica, indice.items())):
        ok += r
        if i % 1000 == 0: print("scaricate", i, ok, flush=True)
print("fatto:", ok, "su", len(indice))
