"""Aggiunge al modello le specie sarde mancanti: addestra solo le righe nuove dell'ultimo strato
sulle impronte delle foto, poi misura prima/dopo sulle osservazioni sarde (mai usate per addestrare)."""
import glob, json, sys, numpy as np, torch
torch.manual_seed(0); np.random.seed(0)
W = "tools/work/"; MINFOTO = 20
foto = json.load(open(W + "foto.json")); sarde = json.load(open(W + "sarde.json"))
classi = json.load(open(W + "classi_ft.json")); N0 = len(classi)
idx = {c["species"]: c["id"] for c in classi}
for v in sarde["sinonimi"]: idx[v["nome"]] = v["classe"]
ids, F = [], []
for f in sorted(glob.glob(W + "impronte/*.npz")):
    z = np.load(f); ids += list(z["ids"]); F.append(z["f"].astype(np.float32))
F = torch.tensor(np.concatenate(F)); pos = {i: k for k, i in enumerate(ids)}
print("impronte:", F.shape)
testa = torch.load(W + "ft/b3-impronte-testa.pt", weights_only=True); W0, b0 = testa["w"], testa["b"]
# specie nuove con abbastanza foto
conta = {}
for i, v in foto.items():
    if v["insieme"] == "nuove" and i in pos: conta[v["nome"]] = conta.get(v["nome"], 0) + 1
nuove = sorted(n for n, c in conta.items() if c >= MINFOTO)
scartate = sorted((n, c) for n, c in conta.items() if c < MINFOTO)
print("specie nuove:", len(nuove), "| scartate per poche foto:", scartate)
for k, n in enumerate(nuove): idx[n] = N0 + k
K = len(nuove)
# addestramento / validazione, divisi per osservazione
X, y, o = [], [], []
for i, v in foto.items():
    if v["insieme"] in ("nuove", "neg") and i in pos and v["nome"] in idx:
        X.append(pos[i]); y.append(idx[v["nome"]]); o.append(v["oss"])
X = F[X]; y = torch.tensor(y); o = np.array(o)
val = torch.tensor(np.array([hash(str(a)) % 100 < 15 for a in o])) if False else torch.tensor((o % 100) < 15)
print("foto addestramento:", int((~val).sum()), "validazione:", int(val.sum()), "| nuove:", int((y >= N0).sum()), "vecchie:", int((y < N0).sum()))
Xt, yt, Xv, yv = X[~val], y[~val], X[val], y[val]
# inizio: media delle impronte di ogni specie, portata alla scala delle righe esistenti
norma = W0.norm(dim=1).mean()
Wn = torch.stack([Xt[yt == N0 + k].mean(0) for k in range(K)]); Wn = Wn / Wn.norm(dim=1, keepdim=True) * norma
Wn = Wn.clone().requires_grad_(True); bn = torch.full((K,), float(b0.mean())).requires_grad_(True)
def logit(x): return torch.cat([x @ W0.T + b0, x @ Wn.T + bn], 1)
def acc(x, t):
    with torch.no_grad():
        p = logit(x).argmax(1); n = t >= N0
        return float((p[n] == t[n]).float().mean()), float((p[~n] == t[~n]).float().mean())
with torch.no_grad(): print("vecchio modello, vecchie classi in validazione: %.3f" % float(((Xv @ W0.T + b0).argmax(1)[yv < N0] == yv[yv < N0]).float().mean()))
# le classi nuove hanno molte più foto per specie dei negativi: peso uguale ai due gruppi
peso = torch.where(yt >= N0, 1.0, float((yt >= N0).sum()) / max(1, int((yt < N0).sum())))
opt = torch.optim.AdamW([Wn, bn], lr=2e-3, weight_decay=float(sys.argv[1]) if len(sys.argv) > 1 else 1e-2)
EPOCHE = int(sys.argv[2]) if len(sys.argv) > 2 else 60
for ep in range(EPOCHE):
    perm = torch.randperm(len(Xt))
    for k in range(0, len(Xt), 256):
        j = perm[k:k + 256]
        l = (torch.nn.functional.cross_entropy(logit(Xt[j]), yt[j], reduction="none", label_smoothing=0.1) * peso[j]).sum() / peso[j].sum()
        opt.zero_grad(); l.backward(); opt.step()
    if ep % 10 == 9 or ep == EPOCHE - 1: print("epoca", ep + 1, "validazione nuove/vecchie: %.3f %.3f" % acc(Xv, yv), flush=True)
Wn, bn = Wn.detach(), bn.detach()
# misura sulle osservazioni sarde: media delle probabilità delle foto di ogni osservazione
oss = {}
for i, v in foto.items():
    if v["insieme"] == "sarde" and i in pos: oss.setdefault(v["oss"], (v["nome"], []))[1].append(pos[i])
def misura(nome_modello, fl):
    r = {"coperte prima": [0, 0, 0], "aggiunte ora": [0, 0, 0], "ancora fuori": [0, 0, 0]}
    for nome, ps in oss.values():
        t = idx.get(nome, -1); g = "ancora fuori" if t < 0 else ("aggiunte ora" if t >= N0 else "coperte prima")
        p = torch.softmax(fl(F[ps]), 1).mean(0); top = p.topk(3).indices.tolist()
        r[g][0] += 1; r[g][1] += top[0] == t; r[g][2] += t in top
    n = sum(v[0] for v in r.values()); a1 = sum(v[1] for v in r.values()); a3 = sum(v[2] for v in r.values())
    print("%s | tutte le %d osservazioni sarde: prima scelta %.1f%%, tra le prime tre %.1f%%" % (nome_modello, n, 100 * a1 / n, 100 * a3 / n))
    for g, v in r.items(): print("    %-14s %4d oss: %.1f%% / %.1f%%" % (g, v[0], 100 * v[1] / max(1, v[0]), 100 * v[2] / max(1, v[0])))
    return r
with torch.no_grad():
    misura("PRIMA", lambda x: x @ W0.T + b0); misura("DOPO ", logit)
    for n in ["Amanita caesarea", "Boletus aereus", "Pleurotus eryngii", "Amanita ovoidea", "Leccinellum lepidum"]:
        if n not in idx: continue
        ris = [(torch.softmax(logit(F[ps]), 1).mean(0).argmax().item() == idx[n]) for nome, ps in oss.values() if nome == n]
        print("   ", n, sum(ris), "su", len(ris))
sd = torch.load(W + "ft/b3.bin", map_location="cpu", weights_only=True)
sd["classifier.weight"] = torch.cat([W0, Wn]); sd["classifier.bias"] = torch.cat([b0, bn])
torch.save(sd, W + "ft/b3-sarda.bin")
json.dump(nuove, open(W + "classi_nuove.json", "w"), ensure_ascii=False)
print("salvato: %d classi" % (N0 + K))
