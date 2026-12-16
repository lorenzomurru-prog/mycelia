"""Costruisce tools/colab/foto.csv.gz: l'elenco delle foto iNaturalist (licenze aperte) per il riaddestramento su Colab.
Per ogni specie osservata in Sardegna (già nel modello o nuova): fino a MAX foto da tutto il mondo tranne la Sardegna.
Le osservazioni sarde restano fuori dall'addestramento e servono solo per la misura finale."""
import csv, gzip, json, os, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
W = "tools/work/"; CACHE = W + "elenco_cache/"; os.makedirs(CACHE, exist_ok=True)
SARDEGNA, ITALIA, MAX, PAGINE = 13071, 6973, 500, 2  # PAGINE: pagine in più (200 osservazioni l'una) oltre la prima
LIC = "cc0,cc-by,cc-by-nc,cc-by-sa,cc-by-nc-sa"
CAMPI = "(id:!t,taxon:(name:!t,rank:!t),photos:(id:!t,url:!t,license_code:!t,attribution:!t))"
UA = {"User-Agent": "species-notes-builder/0.1 (local script)"}
# stessi funghi con due nomi: la specie "nuova" confluisce nella classe che il modello ha già
DOPPIONI = {"Collybia odora": "Clitocybe odora", "Collybia nuda": "Lepista nuda", "Pruinomycena acicula": "Mycena acicula",
            "Leucocoprinus leucothites": "Leucoagaricus leucothites"}
def oss(**q):
    q = {**dict(quality_grade="research", photos="true", photo_license=LIC, per_page=200, order="desc", order_by="id", fields=CAMPI), **q}
    for t in range(5):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request("https://api.inaturalist.org/v2/observations?" + urllib.parse.urlencode(q), headers=UA), timeout=45))
            time.sleep(1); return r["results"]
        except Exception as e: print("riprovo:", str(e)[:80], flush=True); time.sleep(5 * (t + 1))
    return []
s = json.load(open(W + "sarde.json")); vecchie = {c["species"] for c in json.load(open(W + "classi_ft.json"))}
specie = []  # (taxon iNaturalist, nome della classe, è nuova)
for v in s["coperte"]: specie.append((v["inat"], v["nome"], False))
for v in s["sinonimi"]: specie.append((v["inat"], v["nel_modello"], False))
for v in s["nuove"]:
    if v["n"] >= 2 or v.get("obbligata"):
        n = DOPPIONI.get(v["nome"], v["nome"]); specie.append((v["inat"], n, n not in vecchie))
print("specie da cercare:", len(specie), "di cui nuove:", sum(1 for x in specie if x[2]), flush=True)
def cerca(sp):
    f = CACHE + "%d.json" % sp[0]
    if os.path.exists(f): return json.load(open(f))
    r = oss(taxon_id=sp[0], not_in_place=SARDEGNA, place_id=ITALIA) + oss(taxon_id=sp[0], not_in_place=SARDEGNA)
    json.dump(r, open(f, "w")); return r
def cerca_tutto(sp):
    """Prima pagina (Italia + mondo) e poi altre pagine dal mondo, andando indietro per id."""
    r = cerca(sp)
    for pag in range(2, 2 + PAGINE):
        if not r: break
        f = CACHE + "%d_p%d.json" % (sp[0], pag)
        if os.path.exists(f): piu = json.load(open(f))
        else:
            piu = oss(taxon_id=sp[0], not_in_place=SARDEGNA, id_below=min(o["id"] for o in r)); json.dump(piu, open(f, "w"))
        r = r + piu
        if len(piu) < 200: break
    return r
righe = {}; per_classe = {}
with ThreadPoolExecutor(1) as ex:
    for i, (sp, ris) in enumerate(zip(specie, ex.map(cerca_tutto, specie))):
        visti = set()
        for o in ris:
            if o["id"] in visti or per_classe.get(sp[1], 0) >= MAX: continue
            visti.add(o["id"]); k = 0
            for ph in o["photos"]:
                if not ph.get("license_code") or k >= 2 or str(ph["id"]) in righe or "open-data" not in ph["url"]: continue
                righe[str(ph["id"])] = [ph["id"], ph["url"].rsplit(".", 1)[-1].split("?")[0], o["id"], sp[1], "addestra", ph["license_code"], ph.get("attribution", "")]
                k += 1; per_classe[sp[1]] = per_classe.get(sp[1], 0) + 1
        if i % 50 == 0: print(i, len(specie), len(righe), flush=True)
# osservazioni sarde già raccolte da foto.py: solo misura
for fid, v in json.load(open(W + "foto.json")).items():
    if v["insieme"] == "sarde" and fid not in righe and "open-data" in v["url"]:
        righe[fid] = [int(fid), v["url"].rsplit(".", 1)[-1].split("?")[0], v["oss"], DOPPIONI.get(v["nome"], v["nome"]), "sarde", v["licenza"], v["autore"]]
nuove = sorted(n for _, n, nuova in specie if nuova and per_classe.get(n, 0) >= 20)
poche = sorted((n, per_classe.get(n, 0)) for _, n, nuova in specie if nuova and per_classe.get(n, 0) < 20)
tenute = vecchie | set(nuove)
with gzip.open("tools/colab/foto.csv.gz", "wt", newline="") as f:
    w = csv.writer(f); w.writerow(["foto", "est", "oss", "specie", "insieme", "licenza", "autore"])
    for r in righe.values():
        if r[4] == "sarde" or r[3] in tenute: w.writerow(r)
json.dump({"vecchie": [c["species"] for c in json.load(open(W + "classi_ft.json"))], "nuove": nuove}, open("tools/colab/classi.json", "w"), ensure_ascii=False)
print("foto addestramento:", sum(1 for r in righe.values() if r[4] == "addestra" and r[3] in tenute), "| sarde:", sum(1 for r in righe.values() if r[4] == "sarde"))
print("classi nuove:", len(nuove), "| scartate per poche foto:", len(poche), poche[:60])
print("FINE")
