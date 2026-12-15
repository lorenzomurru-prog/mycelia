"""Prova il modello ONNX su foto research-grade di iNaturalist (Italia)."""
import io, json, sys, urllib.parse, urllib.request
import numpy as np, onnxruntime as ort
from PIL import Image

classi = json.load(open(sys.argv[1])); s = ort.InferenceSession(sys.argv[2], providers=["CPUExecutionProvider"])
nomi = [c["species"] for c in classi]
LATO = int(sys.argv[3]) if len(sys.argv) > 3 else 299
SPECIE = ["Boletus edulis", "Amanita phalloides", "Amanita muscaria", "Cantharellus cibarius", "Macrolepiota procera",
          "Amanita caesarea", "Pleurotus eryngii", "Armillaria mellea", "Lactarius deliciosus", "Omphalotus olearius",
          "Entoloma sinuatum", "Agaricus xanthodermus", "Amanita pantherina", "Boletus aereus", "Hypholoma fasciculare",
          "Russula emetica", "Coprinus comatus", "Galerina marginata", "Amanita verna", "Cortinarius orellanus",
          "Rubroboletus satanas", "Neoboletus erythropus", "Amanita rubescens", "Lepiota cristata", "Suillus granulatus"]
UA = {"User-Agent": "species-classifier-test/0.1 (local script)"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
def pre(b):
    im = Image.open(io.BytesIO(b)).convert("RGB").resize((LATO, LATO), Image.BILINEAR)
    a = (np.asarray(im, dtype=np.float32) / 255 - 0.5) / 0.5
    return a.transpose(2, 0, 1)[None]
def sm(x): e = np.exp(x - x.max()); return e / e.sum()
t1 = t3 = tot = m1 = m3 = oss = 0
for sp in SPECIE:
    if sp not in nomi: print(f"{sp:26s} NON nel modello"); continue
    q = urllib.parse.urlencode({"taxon_name": sp, "quality_grade": "research", "photos": "true", "per_page": 6,
                                "place_id": 6973, "order": "desc", "order_by": "created_at"})
    obs = json.loads(get("https://api.inaturalist.org/v1/observations?" + q))["results"]
    righe = []
    for o in obs:
        probs = []
        for ph in o["photos"][:4]:
            p = sm(s.run(None, {"immagine": pre(get(ph["url"].replace("square", "medium")))})[0][0]); probs.append(p)
            top = np.argsort(-p)[:3]; tot += 1; t1 += nomi[top[0]] == sp; t3 += sp in [nomi[i] for i in top]
        if not probs: continue
        p = np.mean(probs, axis=0); top = np.argsort(-p)[:3]; oss += 1
        m1 += nomi[top[0]] == sp; m3 += sp in [nomi[i] for i in top]
        righe.append(f"{len(probs)}f:" + nomi[top[0]].split()[0][:4] + "." + nomi[top[0]].split()[-1][:9] + f" {p[top[0]]*100:.0f}%")
    print(f"{sp:26s} " + " | ".join(righe))
print(f"\nfoto singole: {tot}, top1 {t1/tot:.0%}, top3 {t3/tot:.0%}")
print(f"osservazioni (media delle foto): {oss}, top1 {m1/oss:.0%}, top3 {m3/oss:.0%}")
