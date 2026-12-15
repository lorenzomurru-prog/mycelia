"""Estrae da FungiTastic-Train.csv classi, specie e statistiche di substrato/habitat/mese."""
import csv, io, json, sys, zipfile, collections
csv.field_size_limit(10**9)
z = zipfile.ZipFile(sys.argv[1]); out = sys.argv[2]
classi = {}; sub = collections.defaultdict(collections.Counter); hab = collections.defaultdict(collections.Counter)
mesi = collections.defaultdict(collections.Counter)
with z.open("FungiTastic/FungiTastic-Train.csv") as f:
    r = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"))
    print("colonne:", r.fieldnames, file=sys.stderr)
    for row in r:
        cid = int(float(row["category_id"]))
        c = classi.setdefault(cid, {"id": cid, "species": row.get("species"), "specie": row.get("scientificName"),
                                    "genere": row.get("genus"), "famiglia": row.get("family"),
                                    "velenoso": row.get("poisonous"), "n": 0})
        c["n"] += 1
        if row.get("substrate"): sub[cid][row["substrate"]] += 1
        if row.get("habitat"): hab[cid][row["habitat"]] += 1
        if row.get("month"): mesi[cid][str(int(float(row["month"])))] += 1
for cid, c in classi.items():
    c["substrato"] = dict(sub[cid].most_common(6)); c["habitat"] = dict(hab[cid].most_common(6)); c["mesi"] = dict(mesi[cid])
lista = [classi[i] for i in sorted(classi)]
json.dump(lista, open(out, "w"), ensure_ascii=False)
print(len(lista), "classi; id max", max(classi), "righe", sum(c["n"] for c in lista), file=sys.stderr)
tot = collections.Counter(); toth = collections.Counter()
for c in sub.values(): tot.update(c)
for c in hab.values(): toth.update(c)
print("substrati:", tot.most_common(40), file=sys.stderr); print("habitat:", toth.most_common(40), file=sys.stderr)
print("velenoso:", collections.Counter(c["velenoso"] for c in lista), file=sys.stderr)
print(lista[4], file=sys.stderr)
