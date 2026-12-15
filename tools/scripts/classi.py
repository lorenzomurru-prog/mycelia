"""Estrae dal CSV DF20 la corrispondenza class_id -> specie e alcune statistiche."""
import csv, io, json, sys, zipfile, collections

zpath, out = sys.argv[1], sys.argv[2]
z = zipfile.ZipFile(zpath)
classi = {}
conteggi = collections.Counter()
with z.open("DF20-train_metadata_PROD-2.csv") as f:
    r = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"))
    print("colonne:", r.fieldnames, file=sys.stderr)
    for row in r:
        cid = int(row["class_id"])
        conteggi[cid] += 1
        if cid not in classi:
            classi[cid] = {
                "id": cid,
                "specie": row.get("scientificName") or row.get("species"),
                "species": row.get("species"),
                "genere": row.get("genus"),
                "famiglia": row.get("family"),
            }
for cid, n in conteggi.items():
    classi[cid]["n"] = n
lista = [classi[i] for i in sorted(classi)]
json.dump(lista, open(out, "w"), ensure_ascii=False, indent=0)
print(len(lista), "classi; id max", max(classi), file=sys.stderr)
for c in lista[:5]: print(c, file=sys.stderr)
