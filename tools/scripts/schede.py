"""Costruisce public/data/specie-v2.json unendo: classi FungiTastic, tabella curata, Wikidata, it.wikipedia, GBIF."""
import json, os, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

W = "tools/work"
classi = json.load(open(f"{W}/classi_tutte.json" if os.path.exists(f"{W}/classi_tutte.json") else f"{W}/classi_ft.json"))
wd = json.load(open(f"{W}/wikidata.json"))
gbif = {int(k): v for k, v in json.load(open(f"{W}/gbif.json")).items()}
tabella = json.load(open("tools/dati/commestibilita.json"))
UA = {"User-Agent": "species-notes-builder/0.1 (local script)"}

def get(u):
    for t in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
        except Exception: time.sleep(3 * (t + 1))
    return None

def cache(nome, f):
    p = f"{W}/{nome}.json"
    if os.path.exists(p): return json.load(open(p))
    d = f(); json.dump(d, open(p, "w"), ensure_ascii=False); return d

# --- incipit di it.wikipedia
def estratti():
    titoli = {n: r["itwiki"].rsplit("/wiki/", 1)[-1].replace("_", " ") for n, r in wd.items() if "itwiki" in r}
    inv = {}; out = {}
    for n, t in titoli.items(): inv.setdefault(t, []).append(n)
    ts = sorted(inv)
    for i in range(0, len(ts), 20):
        b = ts[i:i + 20]
        d = get("https://it.wikipedia.org/w/api.php?action=query&format=json&prop=extracts&exintro=1&explaintext=1&exchars=600&redirects=1&titles=" + urllib.parse.quote("|".join(b)))
        if not d: continue
        mappa = {x["from"]: x["to"] for x in d["query"].get("normalized", []) + d["query"].get("redirects", [])}
        per_titolo = {p["title"]: p.get("extract", "") for p in d["query"]["pages"].values()}
        for t in b:
            fin = t
            while fin in mappa and mappa[fin] != fin: fin = mappa[fin]
            e = (per_titolo.get(fin) or "").strip()
            for n in inv[t]:
                if e: out[n] = e
        time.sleep(0.5)
    return out
def accorcia(t):
    """Tiene le prime frasi complete (parentesi chiuse), fino a circa 380 caratteri."""
    t = " ".join(t.replace("…", "").replace("...", "").split()); fine = 0; aperte = 0
    for i, ch in enumerate(t):
        if ch == "(": aperte += 1
        elif ch == ")": aperte = max(0, aperte - 1)
        elif ch == "." and aperte == 0 and (i + 1 == len(t) or (t[i + 1] == " " and i + 2 < len(t) and t[i + 2].isupper())):
            if i + 1 > 380 and fine: break
            fine = i + 1
            if fine >= 160: break
    return t[:fine]
estr = {k: accorcia(v) for k, v in cache("estratti_it", estratti).items()}
estr = {k: v for k, v in estr.items() if len(v) >= 40}
NOMI = {"Amanita caesarea": "Ovolo buono", "Boletus aereus": "Porcino nero", "Pleurotus eryngii": "Cardoncello",
        "Amanita ovoidea": "Farinaccio", "Amanita verna": "Tignosa di primavera", "Leccinellum lepidum": "Leccino",
        "Cyclocybe cylindracea": "Pioppino", "Lactarius sanguifluus": "Sanguinello", "Chlorophyllum molybdites": "Falsa mazza di tamburo",
        "Cortinarius orellanus": "Cortinario orellano", "Butyriboletus regius": "Boleto reale",
        "Boletus edulis": "Porcino", "Boletus pinophilus": "Porcino dei pini", "Boletus reticulatus": "Porcino estivo",
        "Amanita phalloides": "Tignosa verdognola", "Amanita virosa": "Tignosa bianca", "Amanita muscaria": "Ovolo malefico",
        "Amanita pantherina": "Tignosa bruna", "Amanita rubescens": "Tignosa vinata", "Amanita vaginata": "Bubbola",
        "Cantharellus cibarius": "Gallinaccio", "Macrolepiota procera": "Mazza di tamburo", "Armillaria mellea": "Chiodino",
        "Lactarius deliciosus": "Sanguinello", "Omphalotus olearius": "Fungo dell'olivo", "Entoloma sinuatum": "Entoloma livido",
        "Agaricus xanthodermus": "Prataiolo giallescente", "Agaricus campestris": "Prataiolo", "Hypholoma fasciculare": "Falso chiodino",
        "Russula emetica": "Colombina rossa", "Coprinus comatus": "Coprino chiomato", "Rubroboletus satanas": "Porcino malefico",
        "Pleurotus ostreatus": "Gelone", "Craterellus cornucopioides": "Trombetta dei morti", "Hydnum repandum": "Steccherino dorato",
        "Calocybe gambosa": "Prugnolo", "Morchella esculenta": "Spugnola", "Gyromitra esculenta": "Falsa spugnola",
        "Paxillus involutus": "Paxillo involuto", "Scleroderma citrinum": "Falsa vescia", "Tricholoma equestre": "Cavaliere",
        "Leccinum scabrum": "Porcinello grigio", "Lepista nuda": "Agarico violetto", "Suillus granulatus": "Pinarolo",
        "Suillus luteus": "Pinarolo", "Lycoperdon perlatum": "Vescia", "Fistulina hepatica": "Lingua di bue",
        "Laetiporus sulphureus": "Poliporo sulfureo", "Marasmius oreades": "Gambesecche", "Clitocybe nebularis": "Agarico nebbioso",
        "Lepiota cristata": "Lepiota crestata", "Tuber aestivum": "Tartufo estivo", "Cantharellus pallens": "Gallinaccio pallido"}

# --- nomi comuni italiani da GBIF
def volgari():
    def uno(c):
        g = gbif.get(c["id"])
        if not g: return c["id"], []
        d = get("https://api.gbif.org/v1/species/%d/vernacularNames?limit=200" % g["chiave"])
        nomi = []
        for v in (d or {}).get("results", []):
            if v.get("language") == "ita":
                n = v["vernacularName"].strip()
                if n and n.lower() not in [x.lower() for x in nomi]: nomi.append(n)
        return c["id"], nomi[:3]
    with ThreadPoolExecutor(6) as ex:
        return {str(k): v for k, v in ex.map(uno, classi) if v}
volg = cache("volgari_it", volgari)

REGIONI = {'ITA.10_1': 'Lombardia', 'ITA.11_1': 'Marche', 'ITA.12_1': 'Molise', 'ITA.13_1': 'Piemonte', 'ITA.14_1': 'Sardegna',
           'ITA.15_1': 'Sicilia', 'ITA.16_1': 'Toscana', 'ITA.17_1': 'Trentino-Alto Adige', 'ITA.18_1': 'Umbria',
           'ITA.19_1': "Valle d'Aosta", 'ITA.1_1': 'Abruzzo', 'ITA.20_1': 'Veneto', 'ITA.2_1': 'Puglia', 'ITA.3_1': 'Basilicata',
           'ITA.4_1': 'Calabria', 'ITA.5_1': 'Campania', 'ITA.6_1': 'Emilia-Romagna', 'ITA.7_1': 'Friuli-Venezia Giulia',
           'ITA.8_1': 'Lazio', 'ITA.9_1': 'Liguria'}
SUB = {"soil": "terreno", "dead wood (including bark)": "legno morto", "bark of living trees": "corteccia di alberi vivi",
       "leaf or needle litter": "lettiera di foglie o aghi", "wood and roots of living trees": "legno e radici di alberi vivi",
       "living leaves": "foglie vive", "mosses": "muschi", "stems of herbs, grass etc": "steli di erbe",
       "fungi": "altri funghi", "wood chips or mulch": "cippato o pacciame", "siliceous stone": "roccia silicea",
       "faeces": "sterco", "stone": "roccia", "dead stems of herbs, grass etc": "steli di erbe", "cones": "pigne",
       "other substrate": "altro", "fruits": "frutti", "living stems of herbs, grass etc": "steli di erbe",
       "building stone (e.g. bricks)": "muratura", "peat mosses": "sfagni", "lichens": "licheni",
       "calcareous stone": "roccia calcarea", "fire spot": "terreno bruciato", "insects": "insetti", "catkins": "amenti",
       "living flowers": "fiori", "liverworts": "epatiche"}
HAB = {"Deciduous woodland": "bosco di latifoglie", "Unmanaged deciduous woodland": "bosco di latifoglie",
       "Mixed woodland (with coniferous and deciduous trees)": "bosco misto", "coniferous woodland/plantation": "bosco di conifere",
       "Unmanaged coniferous woodland": "bosco di conifere", "park/churchyard": "parco o cimitero",
       "natural grassland": "prateria naturale", "garden": "giardino", "roadside": "bordo strada",
       "Thorny scrubland": "arbusteto spinoso", "lawn": "prato rasato", "hedgerow": "siepe", "Bog woodland": "bosco paludoso",
       "Willow scrubland": "saliceto", "Forest bog": "bosco paludoso", "heath": "brughiera", "dune": "duna", "bog": "torbiera",
       "other habitat": "altro", "wooded meadow, grazing forest": "pascolo alberato", "salt meadow": "prato salmastro",
       "gravel or clay pit": "cava", "meadow": "prato", "Acidic oak woodland": "querceto acidofilo", "rock": "roccia",
       "fallow field": "campo incolto", "improved grassland": "prato concimato", "ditch": "fosso",
       "fertilized field in rotation": "campo coltivato", "masonry": "muratura", "roof": "tetto"}
CAR = {"lamella": "lamelle", "pores": "pori", "smooth": "liscio", "gleba": "gleba interna", "ridges": "pieghe", "teeth": "aculei",
       "convex mushroom cap": "convesso", "flat mushroom cap": "piano", "umbonate mushroom cap": "umbonato",
       "semi-spherical mushroom cap": "emisferico", "no mushroom cap": "senza cappello distinto",
       "infundibuliform mushroom cap": "a imbuto", "depressed mushroom cap": "depresso al centro",
       "conical mushroom cap": "conico", "ovate mushroom cap": "ovoidale", "campanulate mushroom cap": "campanulato",
       "offset mushroom cap": "laterale, a mensola",
       "free hymenium attachment": "libere dal gambo", "decurrent hymenium attachment": "decorrenti sul gambo",
       "adnate hymenium attachment": "adnate", "adnexed hymenium attachment": "annesse",
       "no hymenium attachment": "non applicabile", "emarginate hymenium attachment": "smarginate",
       "subdecurrent hymenium attachment": "leggermente decorrenti", "sinuate hymenium attachment": "sinuate",
       "ring stipe": "con anello", "ring and volva stipe": "con anello e volva", "volva stipe": "con volva",
       "bare stipe": "nudo", "cortina stipe": "con cortina",
       "brown": "bruna", "white": "bianca", "blackish-brown": "bruno-nerastra", "olive brown": "bruno-olivastra",
       "yellow": "gialla", "ochre": "ocra", "olive": "olivastra", "purple-brown": "bruno-porpora", "cream": "crema",
       "pink": "rosa", "black": "nera", "bordeaux": "bordeaux", "salmon": "salmone", "buff": "camoscio",
       "red-orange": "rosso-arancio", "tan": "nocciola", "pinkish-brown": "bruno-rosata", "purple": "viola",
       "purple-black": "nero-porpora",
       "saprobiont": "saprofita", "saprotrophic fungi": "saprofita", "mycorrhiza": "micorrizico (simbionte degli alberi)",
       "parasitism": "parassita", "nematophagous fungus": "nematofago"}
GRAV = ["sconosciuta", "commestibile", "commestibile_dopo_cottura", "non_commestibile", "tossico", "mortale"]
WD_C = {"edible mushroom": "commestibile", "choice mushroom": "commestibile", "edible when cooked": "commestibile_dopo_cottura",
        "inedible mushroom": "non_commestibile", "caution mushroom": "non_commestibile", "psychoactive mushroom": "tossico",
        "poisonous mushroom": "tossico", "deadly mushroom": "mortale"}
NOTE_C = {"caution mushroom": "Da evitare: segnalati rischi.", "psychoactive mushroom": "Contiene sostanze psicoattive.",
          "edible when cooked": "Tossico da crudo: richiede cottura completa."}

def top(d):
    tot = sum(d.values()) or 1
    acc = {}
    for k, v in d.items(): acc[k] = acc.get(k, 0) + v
    return [[k, round(v / tot, 2)] for k, v in sorted(acc.items(), key=lambda x: -x[1])[:5] if v / tot >= 0.03]

out = []; stat = {"tabella": 0, "wikidata": 0, "fungitastic": 0, "": 0}
for c in classi:
    n = c["species"]; w = wd.get(n, {}); g = gbif.get(c["id"]); e = {"s": n, "fam": c["famiglia"] or ""}
    nomi = ([NOMI[n]] if n in NOMI else []) + list(w.get("nomi_it", []))
    for v in volg.get(str(c["id"]), []):
        if v.lower() not in [x.lower() for x in nomi]: nomi.append(v)
    if nomi: e["it"] = [x[0].upper() + x[1:] for x in nomi[:3]]
    t = tabella.get(n.lower())
    comm, fonte, nota = "sconosciuta", "", ""
    if t: comm, fonte, nota = t["c"], "tabella", t["nota"]
    else:
        vals = [v["en"] for v in w.get("commestibilita", []) if v["en"] in WD_C]
        if vals:
            peggio = max(vals, key=lambda v: GRAV.index(WD_C[v])); comm, fonte, nota = WD_C[peggio], "wikidata", NOTE_C.get(peggio, "")
        if c.get("velenoso") == "1" and GRAV.index(comm) < GRAV.index("tossico"):
            comm, fonte, nota = "tossico", "fungitastic", "Indicata come velenosa nel dataset FungiTastic."
    e["c"] = comm; e["fonte"] = fonte; stat[fonte] += 1
    if nota: e["nota"] = nota
    car = {}
    for k in ["cappello", "imenoforo", "attacco", "gambo", "sporata", "ecologia"]:
        vs = [CAR[v["en"]] for v in w.get(k, []) if v["en"] in CAR and CAR[v["en"]] != "non applicabile"]
        vs = list(dict.fromkeys(vs))
        if vs: car[k] = ", ".join(vs)
    if car: e["car"] = car
    if "itwiki" in w: e["wiki"] = w["itwiki"]
    if n in estr: e["desc"] = estr[n]
    acc = {}
    for k, v in c.get("substrato", {}).items(): acc[SUB.get(k, k)] = acc.get(SUB.get(k, k), 0) + v
    if acc: e["sub"] = top(acc)
    acc = {}
    for k, v in c.get("habitat", {}).items(): acc[HAB.get(k, k)] = acc.get(HAB.get(k, k), 0) + v
    if acc: e["hab"] = top(acc)
    e["nIt"] = g["n"] if g else 0
    if g and g["regioni"]:
        e["reg"] = {REGIONI[k]: v for k, v in sorted(g["regioni"].items(), key=lambda x: -x[1]) if k in REGIONI}
    if g and g["n"] >= 30 and g["mesi"]:
        e["mesi"] = [g["mesi"].get(str(m), 0) for m in range(1, 13)]; e["mesiFonte"] = "it"
    elif c.get("mesi"):
        e["mesi"] = [c["mesi"].get(str(m), 0) for m in range(1, 13)]; e["mesiFonte"] = "dk"
    if c.get("aggiunta"): e["agg"] = 1
    out.append(e)

os.makedirs("public/data", exist_ok=True)
json.dump(out, open("public/data/specie-v2.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(out), "schede;", os.path.getsize("public/data/specie-v2.json") // 1024, "KB")
print("commestibilità per fonte:", stat)
print("con nome italiano:", sum(1 for e in out if "it" in e), "| con descrizione:", sum(1 for e in out if "desc" in e),
      "| con segnalazioni in Italia:", sum(1 for e in out if e["nIt"] > 0))
manc = [n for n in tabella if n not in {e["s"].lower() for e in out}]
print("specie della tabella non coperte dal modello:", manc)
