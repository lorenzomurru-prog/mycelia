"""Calcola l'impronta (1536 numeri) di ogni foto scaricata, con lo stesso trattamento usato nell'app.
Riprendibile: salva a blocchi in tools/work/impronte/."""
import json, os, numpy as np, onnxruntime as ort
from PIL import Image
W = "tools/work/"; D = W + "foto/"; O = W + "impronte/"; os.makedirs(O, exist_ok=True)
ids = sorted(json.load(open(W + "foto.json")), key=int)
opt = ort.SessionOptions(); opt.intra_op_num_threads = 4
s = ort.InferenceSession(W + "ft/b3-impronte.onnx", opt, providers=["CPUExecutionProvider"])
def pre(f):
    im = Image.open(f).convert("RGB").resize((384, 384), Image.BILINEAR)
    return (np.asarray(im, dtype=np.float32) / 127.5 - 1).transpose(2, 0, 1)
BLOCCO = 512
for b in range(0, len(ids), BLOCCO):
    out = O + "%05d.npz" % (b // BLOCCO)
    if os.path.exists(out): continue
    buoni, xs = [], []
    for i in ids[b:b + BLOCCO]:
        try: xs.append(pre(D + i + ".jpg")); buoni.append(i)
        except Exception: pass
    fs = []
    for k in range(0, len(xs), 16):
        fs.append(s.run(["impronta"], {"immagine": np.stack(xs[k:k + 16])})[0])
    np.savez(out + ".tmp.npz", ids=np.array(buoni), f=np.concatenate(fs).astype(np.float16) if fs else np.zeros((0, 1536), np.float16))
    os.replace(out + ".tmp.npz", out)
    print(b + len(buoni), "/", len(ids), flush=True)
print("FINE")
