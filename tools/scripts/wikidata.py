"""Scarica da Wikidata QID, nomi italiani, pagina it.wikipedia e caratteri micologici per le specie del modello."""
import json, sys, time, urllib.parse, urllib.request

classi = json.load(open(sys.argv[1])); out = sys.argv[2]
nomi = sorted({c["species"] for c in classi if c["species"]})
PROPS = {"P789": "commestibilita", "P783": "imenoforo", "P784": "cappello", "P785": "attacco",
         "P786": "gambo", "P787": "sporata", "P788": "ecologia"}

def sparql(q):
    req = urllib.request.Request("https://query.wikidata.org/sparql", data=urllib.parse.urlencode({"query": q, "format": "json"}).encode(),
                                 headers={"User-Agent": "species-notes-builder/0.1 (local script)", "Accept": "application/sparql-results+json"})
    for t in range(5):
        try:
            return json.load(urllib.request.urlopen(req, timeout=120))["results"]["bindings"]
        except Exception as e:
            print("riprovo:", e, flush=True); time.sleep(8 * (t + 1))
    return []

def blocchi(l, n):
    for i in range(0, len(l), n): yield l[i:i + n]

ris = {}; qid2nome = {}
for b in blocchi(nomi, 150):
    vals = " ".join('"%s"' % n.replace('"', "") for n in b)
    for r in sparql("""SELECT ?nome ?i ?gbif ?itwiki WHERE { VALUES ?nome { %s } ?i wdt:P225 ?nome ; wdt:P105 ?rango .
        OPTIONAL { ?i wdt:P846 ?gbif } OPTIONAL { ?itwiki schema:about ?i ; schema:isPartOf <https://it.wikipedia.org/> } }""" % vals):
        n = r["nome"]["value"]; q = r["i"]["value"].rsplit("/", 1)[-1]
        d = ris.setdefault(n, {"qid": q})
        if d["qid"] != q: continue
        qid2nome[q] = n
        if "gbif" in r: d["gbif"] = r["gbif"]["value"]
        if "itwiki" in r: d["itwiki"] = urllib.parse.unquote(r["itwiki"]["value"])
    print("qid", len(ris), flush=True); time.sleep(1)

qids = sorted(qid2nome)
for b in blocchi(qids, 300):
    vals = " ".join("wd:" + q for q in b)
    for r in sparql("""SELECT ?i ?n WHERE { VALUES ?i { %s } ?i wdt:P1843 ?n . FILTER(LANG(?n)='it') }""" % vals):
        d = ris[qid2nome[r["i"]["value"].rsplit("/", 1)[-1]]]; d.setdefault("nomi_it", [])
        if r["n"]["value"] not in d["nomi_it"]: d["nomi_it"].append(r["n"]["value"])
    for p, k in PROPS.items():
        for r in sparql("""SELECT ?i ?v ?en ?it WHERE { VALUES ?i { %s } ?i wdt:%s ?v .
            OPTIONAL { ?v rdfs:label ?en . FILTER(LANG(?en)='en') } OPTIONAL { ?v rdfs:label ?it . FILTER(LANG(?it)='it') } }""" % (vals, p)):
            d = ris[qid2nome[r["i"]["value"].rsplit("/", 1)[-1]]]; d.setdefault(k, [])
            v = {"q": r["v"]["value"].rsplit("/", 1)[-1], "en": r.get("en", {}).get("value"), "it": r.get("it", {}).get("value")}
            if v not in d[k]: d[k].append(v)
    print("caratteri", b[0], flush=True); time.sleep(1)

json.dump(ris, open(out, "w"), ensure_ascii=False, indent=1)
print("specie trovate:", len(ris), "su", len(nomi))
for k in ["itwiki", "nomi_it"] + list(PROPS.values()):
    print(k, sum(1 for r in ris.values() if k in r))
