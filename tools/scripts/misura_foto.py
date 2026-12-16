"""Misura sulle osservazioni sarde quanto contano più foto dello stesso fungo (modello ONNX dell'app, media delle probabilità)."""
import csv, glob, gzip, json, numpy as np, onnxruntime as ort
from PIL import Image
cl = json.load(open("tools/work/colab/classi_modello.json"))["classi"]; idx = {n: i for i, n in enumerate(cl)}
s = ort.InferenceSession("public/models/mycelia-b3-colab.onnx", providers=["CPUExecutionProvider"])
oss = {}
for r in csv.DictReader(gzip.open("tools/colab/foto.csv.gz", "rt")):
    if r["insieme"] != "sarde" or r["specie"] not in idx: continue
    f = glob.glob("tools/work/foto/%s.*" % r["foto"])
    if f: oss.setdefault(r["oss"], (idx[r["specie"]], []))[1].append(f[0])
def prob(f):
    x = np.asarray(Image.open(f).convert("RGB").resize((384, 384), Image.BILINEAR), dtype=np.float32) / 127.5 - 1
    l = s.run(None, {"immagine": x.transpose(2, 0, 1)[None]})[0][0]; e = np.exp(l - l.max()); return e / e.sum()
ris = {}  # (foto disponibili, foto usate) -> [n, prima, prime tre]
for k, (y, fs) in enumerate(oss.values()):
    ps = [prob(f) for f in fs]
    for usate in range(1, len(ps) + 1):
        top = np.argsort(-np.mean(ps[:usate], 0))[:3]
        v = ris.setdefault((len(ps), usate), [0, 0, 0]); v[0] += 1; v[1] += top[0] == y; v[2] += y in top
    if k % 300 == 0: print(k, len(oss), flush=True)
for (d, u), v in sorted(ris.items()):
    print("osservazioni con %d foto, usandone %d: %4d casi, prima scelta %.1f%%, prime tre %.1f%%" % (d, u, v[0], 100 * v[1] / v[0], 100 * v[2] / v[0]))
