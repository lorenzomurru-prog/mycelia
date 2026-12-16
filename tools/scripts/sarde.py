"""Specie di funghi osservate in Sardegna (iNaturalist, research grade) confrontate con le classi del modello.
Scrive tools/work/sarde.json: specie già coperte, sinonimi, specie nuove da aggiungere."""
import json, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
W = "tools/work/"; SARDEGNA = 13071; FUNGHI = 47170
UA = {"User-Agent": "species-notes-builder/0.1 (local script)"}
def get(u):
    for t in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
        except Exception: time.sleep(3 * (t + 1))
    return None
INAT = "https://api.inaturalist.org/v1/"
# classi di licheni: l'app è per i funghi "a cappello" e simili
licheni = set()
for n in ["Lecanoromycetes", "Arthoniomycetes", "Lichinomycetes", "Eurotiomycetes", "Dothideomycetes"]:
    r = get(INAT + "taxa?rank=class&q=" + n)["results"]; licheni |= {t["id"] for t in r if t["name"] == n}; time.sleep(1)
oss = []
for p in (1, 2, 3):
    r = get(INAT + "observations/species_counts?per_page=500&page=%d&quality_grade=research&taxon_id=%d&place_id=%d" % (p, FUNGHI, SARDEGNA))["results"]
    oss += r; time.sleep(1)
    if len(r) < 500: break
oss = [(o["taxon"], o["count"]) for o in oss if o["taxon"]["rank"] == "species" and not (set(o["taxon"]["ancestor_ids"]) & licheni)]
print("specie sarde (senza licheni):", len(oss), "osservazioni:", sum(c for _, c in oss))
classi = json.load(open(W + "classi_ft.json")); nomi = {c["species"]: c["id"] for c in classi}
def chiave(nome):
    m = get("https://api.gbif.org/v1/species/match?kingdom=Fungi&name=" + urllib.parse.quote(nome))
    if not m or m.get("matchType") != "EXACT" or m.get("rank") not in ("SPECIES", "VARIETY", "SUBSPECIES", "FORM"): return None
    return m.get("acceptedUsageKey") or m.get("speciesKey") or m.get("usageKey")
with ThreadPoolExecutor(6) as ex:
    kc = dict(zip(nomi, ex.map(chiave, nomi)))
    fuori = [t["name"] for t, _ in oss if t["name"] not in nomi]
    kf = dict(zip(fuori, ex.map(chiave, fuori)))
per_chiave = {}
for n, k in kc.items():
    if k: per_chiave.setdefault(k, n)
OBBLIGATE = ["Amanita caesarea", "Amanita verna", "Boletus aereus", "Pleurotus eryngii", "Cortinarius orellanus",
             "Amanita ovoidea", "Amanita proxima", "Lepiota brunneoincarnata", "Omphalotus olearius", "Rubroboletus satanas",
             "Clitocybe rivulosa", "Inosperma erubescens", "Entoloma sinuatum", "Lactarius sanguifluus", "Amanita ponderosa",
             "Tricholoma equestre", "Morchella importuna", "Terfezia arenaria", "Lepiota subincarnata", "Galerina marginata"]
coperte, sinonimi, nuove = [], [], []
visti = set()
for t, c in oss:
    n = t["name"]; visti.add(n)
    v = {"nome": n, "inat": t["id"], "n": c, "it": t.get("preferred_common_name")}
    if n in nomi: v["classe"] = nomi[n]; coperte.append(v)
    elif kf.get(n) in per_chiave: v["classe"] = nomi[per_chiave[kf[n]]]; v["nel_modello"] = per_chiave[kf[n]]; sinonimi.append(v)
    else: nuove.append(v)
for n in OBBLIGATE:
    if n in visti or n in nomi: continue
    k = chiave(n)
    if k in per_chiave: print("obbligata già nel modello come", per_chiave[k], "<-", n); continue
    r = get(INAT + "taxa?rank=species&q=" + urllib.parse.quote(n))["results"]; time.sleep(1)
    r = [t for t in r if t["name"] == n]
    if r: nuove.append({"nome": n, "inat": r[0]["id"], "n": 0, "it": None, "obbligata": True})
    else: print("non trovata su iNaturalist:", n)
for v in nuove:
    if v["nome"] in OBBLIGATE: v["obbligata"] = True
json.dump({"coperte": coperte, "sinonimi": sinonimi, "nuove": nuove}, open(W + "sarde.json", "w"), ensure_ascii=False, indent=0)
s = lambda l: sum(v["n"] for v in l)
print("coperte: %d specie, %d oss | sinonimi: %d, %d | nuove: %d, %d" % (len(coperte), s(coperte), len(sinonimi), s(sinonimi), len(nuove), s(nuove)))
for soglia in (2, 3, 4, 5):
    l = [v for v in nuove if v["n"] >= soglia or v.get("obbligata")]; print("nuove con almeno", soglia, "oss:", len(l), "specie,", s(l), "oss")
print("sinonimi:", [(v["nome"], v["nel_modello"]) for v in sinonimi][:40])
