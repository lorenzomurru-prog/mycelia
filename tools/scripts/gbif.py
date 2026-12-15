"""Per ogni specie: numero di segnalazioni GBIF in Italia, per regione e per mese."""
import json, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

classi = json.load(open(sys.argv[1])); out = sys.argv[2]
UA = {"User-Agent": "species-notes-builder/0.1 (local script)"}
def get(u):
    for t in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
        except Exception as e: time.sleep(3 * (t + 1))
    return None
def uno(c):
    m = get("https://api.gbif.org/v1/species/match?kingdom=Fungi&name=" + urllib.parse.quote(c["species"]))
    if not m or not m.get("usageKey") or m.get("matchType") == "NONE": return c["id"], None
    o = get("https://api.gbif.org/v1/occurrence/search?limit=0&country=IT&facet=gadmLevel1Gid&facet=month&facetLimit=30&taxonKey=%d" % m["usageKey"])
    if o is None: return c["id"], None
    f = {x["field"]: {y["name"]: y["count"] for y in x["counts"]} for x in o.get("facets", [])}
    return c["id"], {"chiave": m["usageKey"], "n": o["count"], "regioni": f.get("GADM_LEVEL_1_GID", {}), "mesi": f.get("MONTH", {})}
ris = {}
with ThreadPoolExecutor(6) as ex:
    for i, (cid, r) in enumerate(ex.map(uno, classi)):
        if r: ris[cid] = r
        if i % 200 == 0: print(i, len(ris), flush=True)
json.dump(ris, open(out, "w"))
print("fatto:", len(ris), "su", len(classi), "; con segnalazioni in Italia:", sum(1 for r in ris.values() if r["n"]))
