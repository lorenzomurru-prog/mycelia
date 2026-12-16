"""Dopo addestra.py: aggiunge le specie nuove all'elenco delle classi e scarica per loro Wikidata e GBIF.
Scrive tools/work/classi_tutte.json e aggiorna wikidata.json e gbif.json."""
import json, subprocess, sys, time, urllib.parse, urllib.request
W = "tools/work/"
classi = json.load(open(W + "classi_ft.json")); nuove = json.load(open(W + "classi_nuove.json"))
UA = {"User-Agent": "species-notes-builder/0.1 (local script)"}
def get(u):
    for t in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
        except Exception: time.sleep(3 * (t + 1))
    return {}
agg = []
for k, n in enumerate(nuove):
    m = get("https://api.gbif.org/v1/species/match?kingdom=Fungi&name=" + urllib.parse.quote(n))
    agg.append({"id": len(classi) + k, "species": n, "specie": n, "genere": n.split()[0], "famiglia": m.get("family", ""),
                "velenoso": "", "n": 0, "substrato": {}, "habitat": {}, "mesi": {}, "aggiunta": True})
json.dump(classi + agg, open(W + "classi_tutte.json", "w"), ensure_ascii=False)
json.dump(agg, open(W + "classi_agg.json", "w"), ensure_ascii=False)
py = sys.executable
subprocess.run([py, "-u", "tools/scripts/wikidata.py", W + "classi_agg.json", W + "wikidata_agg.json"], check=True)
subprocess.run([py, "-u", "tools/scripts/gbif.py", W + "classi_agg.json", W + "gbif_agg.json"], check=True)
wd = json.load(open(W + "wikidata.json")); wd.update(json.load(open(W + "wikidata_agg.json"))); json.dump(wd, open(W + "wikidata.json", "w"), ensure_ascii=False, indent=1)
g = json.load(open(W + "gbif.json")); g.update(json.load(open(W + "gbif_agg.json"))); json.dump(g, open(W + "gbif.json", "w"))
print("classi totali:", len(classi) + len(agg))
