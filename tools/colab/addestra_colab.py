"""Riaddestramento completo del modello di Mycelia (pensato per Google Colab con GPU).

Parte dal modello FungiTastic B3 (2829 specie), aggiunge le specie sarde mancanti e riaddestra tutta la rete
sulle foto elencate in foto.csv.gz. Per non dimenticare le specie di cui non abbiamo foto, il modello originale
fa da "insegnante": il nuovo modello deve continuare a rispondere come lui sulle vecchie classi (distillazione).
Le osservazioni sarde non entrano mai nell'addestramento: servono per la misura prima/dopo.

Uso:  python addestra_colab.py --foto /content/foto --uscita /content/uscita
"""
import argparse, csv, gzip, json, math, os, random, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import timm
import torch
import torch.nn.functional as F
from PIL import Image, ImageEnhance

QUI = os.path.dirname(os.path.abspath(__file__))
LATO = 384
HF = "https://huggingface.co/BVRA/tf_efficientnet_b3.in1k_ft_fungitastic_384/resolve/main/pytorch_model.bin"
S3 = "https://inaturalist-open-data.s3.amazonaws.com/photos/%s/medium.%s"


def argomenti():
    p = argparse.ArgumentParser()
    p.add_argument("--csv", default=os.path.join(QUI, "foto.csv.gz"))
    p.add_argument("--classi", default=os.path.join(QUI, "classi.json"))
    p.add_argument("--foto", default="foto")
    p.add_argument("--uscita", default="uscita")
    p.add_argument("--pesi", default="", help="pesi di partenza già scaricati (altrimenti li prende da Hugging Face)")
    p.add_argument("--parti-da", default="", help="cartella di un addestramento precedente (stato.pt + classi_modello.json) da cui continuare")
    p.add_argument("--epoche", type=int, default=4)
    p.add_argument("--batch", type=int, default=32)
    p.add_argument("--lr", type=float, default=4e-5, help="passo per la rete; l'ultimo strato usa 10 volte tanto")
    p.add_argument("--kd", type=float, default=1.0, help="peso della distillazione dal modello originale")
    p.add_argument("--lavoratori", type=int, default=2)
    p.add_argument("--limite", type=int, default=0, help="prova rapida: usa solo N foto già presenti in --foto")
    p.add_argument("--passi", type=int, default=0, help="prova rapida: ferma ogni epoca dopo N passi")
    return p.parse_args()


def scarica(righe, cartella):
    os.makedirs(cartella, exist_ok=True)

    def una(r):
        f = os.path.join(cartella, r["foto"] + ".jpg")
        if os.path.exists(f) and os.path.getsize(f) > 1000:
            return 1
        for t in range(3):
            try:
                b = urllib.request.urlopen(S3 % (r["foto"], r["est"]), timeout=30).read()
                with open(f + ".tmp", "wb") as o:
                    o.write(b)
                os.replace(f + ".tmp", f)
                return 1
            except Exception:
                time.sleep(1 + t)
        return 0

    ok = 0
    t0 = time.time()
    with ThreadPoolExecutor(48) as ex:
        for i, r in enumerate(ex.map(una, righe)):
            ok += r
            if i % 5000 == 0:
                print("  foto scaricate %d/%d (%.0f min)" % (i, len(righe), (time.time() - t0) / 60), flush=True)
    print("foto disponibili: %d su %d" % (ok, len(righe)), flush=True)


class Foto(torch.utils.data.Dataset):
    """Stesso trattamento dell'app: immagine stirata a 384x384, valori tra -1 e 1."""

    def __init__(self, righe, cartella, aumenta):
        self.righe, self.cartella, self.aumenta = righe, cartella, aumenta

    def __len__(self):
        return len(self.righe)

    def __getitem__(self, i):
        r = self.righe[i]
        try:
            im = Image.open(os.path.join(self.cartella, r["foto"] + ".jpg")).convert("RGB")
        except Exception:
            im = Image.new("RGB", (LATO, LATO), (127, 127, 127))
        if self.aumenta:
            w, h = im.size
            a = random.uniform(0.45, 1.0) * w * h
            rap = math.exp(random.uniform(math.log(3 / 4), math.log(4 / 3)))
            cw, ch = min(w, int(round(math.sqrt(a * rap)))), min(h, int(round(math.sqrt(a / rap))))
            x, y = random.randint(0, w - cw), random.randint(0, h - ch)
            im = im.crop((x, y, x + cw, y + ch))
            if random.random() < 0.5:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
            im = ImageEnhance.Brightness(im).enhance(random.uniform(0.8, 1.2))
            im = ImageEnhance.Contrast(im).enhance(random.uniform(0.8, 1.2))
            im = ImageEnhance.Color(im).enhance(random.uniform(0.8, 1.2))
        im = im.resize((LATO, LATO), Image.BILINEAR)
        x = torch.from_numpy(np.asarray(im, dtype=np.float32).transpose(2, 0, 1) / 127.5 - 1)
        return x, r["y"], i


def caricatore(righe, cartella, a, aumenta):
    return torch.utils.data.DataLoader(Foto(righe, cartella, aumenta), batch_size=a.batch, shuffle=aumenta, drop_last=aumenta,
                                       num_workers=a.lavoratori, pin_memory=torch.cuda.is_available(),
                                       persistent_workers=a.lavoratori > 0)


def impronte(m, x):
    return m.forward_head(m.forward_features(x), pre_logits=True)


@torch.no_grad()
def probabilita(m, righe, a, dev, ncl=None):
    """Probabilità per ogni foto (in ordine), con il modello in valutazione."""
    m.eval()
    out = torch.zeros(len(righe), ncl or m.num_classes)
    for x, _, i in caricatore(righe, a.foto, a, False):
        with torch.autocast(dev.type, enabled=dev.type == "cuda"):
            l = m(x.to(dev).contiguous(memory_format=torch.channels_last))
        out[i] = torch.softmax(l.float(), 1).cpu()
    return out


def misura(p, righe, etichetta):
    """Per osservazione: media delle probabilità delle sue foto, come fa l'app."""
    oss = {}
    for k, r in enumerate(righe):
        oss.setdefault(r["oss"], (r["y"], []))[1].append(k)
    n = a1 = a3 = 0
    for y, ks in oss.values():
        top = p[ks].mean(0).topk(3).indices.tolist()
        n += 1
        a1 += top[0] == y
        a3 += y in top
    ris = {"osservazioni": n, "prima": round(100 * a1 / max(1, n), 1), "prime_tre": round(100 * a3 / max(1, n), 1)}
    print("%-34s %5d osservazioni: prima scelta %.1f%%, tra le prime tre %.1f%%" % (etichetta, n, ris["prima"], ris["prime_tre"]), flush=True)
    return ris


def main():
    a = argomenti()
    random.seed(0)
    torch.manual_seed(0)
    os.makedirs(a.uscita, exist_ok=True)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("dispositivo:", dev, torch.cuda.get_device_name(0) if dev.type == "cuda" else "(senza GPU sarà lentissimo)", flush=True)

    cl = json.load(open(a.classi))
    classi = cl["vecchie"] + cl["nuove"]
    N0, N = len(cl["vecchie"]), len(classi)
    idx = {n: i for i, n in enumerate(classi)}
    with gzip.open(a.csv, "rt") as f:
        righe = list(csv.DictReader(f))
    for r in righe:
        r["y"] = idx.get(r["specie"], -1)
    if a.limite:  # prova rapida con le foto che ci sono già
        righe = [r for r in righe if os.path.exists(os.path.join(a.foto, r["foto"] + ".jpg"))]
        righe = [r for r in righe if r["insieme"] == "addestra"][: a.limite] + [r for r in righe if r["insieme"] == "sarde"][: a.limite // 2]
    else:
        scarica(righe, a.foto)
        righe = [r for r in righe if os.path.exists(os.path.join(a.foto, r["foto"] + ".jpg"))]
    sarde = [r for r in righe if r["insieme"] == "sarde"]
    tutte = [r for r in righe if r["insieme"] == "addestra" and r["y"] >= 0]
    val = [r for r in tutte if int(r["oss"]) % 20 == 0]
    tr = [r for r in tutte if int(r["oss"]) % 20 != 0]
    print("classi: %d (%d nuove) | foto: addestramento %d, validazione %d, sarde %d" % (N, N - N0, len(tr), len(val), len(sarde)), flush=True)

    # modello di partenza (insegnante) e modello nuovo (allievo) con l'ultimo strato allargato
    if not a.pesi:
        a.pesi = os.path.join(a.uscita, "b3-fungitastic.bin")
        if not os.path.exists(a.pesi):
            print("scarico il modello di partenza...", flush=True)
            urllib.request.urlretrieve(HF, a.pesi)
    sd = torch.load(a.pesi, map_location="cpu", weights_only=True)
    ins = timm.create_model("tf_efficientnet_b3.ap_in1k", pretrained=False, num_classes=N0)
    ins.load_state_dict(sd, strict=True)
    ins = ins.to(dev).to(memory_format=torch.channels_last).eval()
    for q in ins.parameters():
        q.requires_grad_(False)
    m = timm.create_model("tf_efficientnet_b3.ap_in1k", pretrained=False, num_classes=N0)
    m.load_state_dict(sd, strict=True)
    W0, b0 = m.classifier.weight.data.clone(), m.classifier.bias.data.clone()
    m.classifier = torch.nn.Linear(W0.shape[1], N)
    m.classifier.weight.data[:N0] = W0
    m.classifier.bias.data[:N0] = b0
    m.num_classes = N
    m = m.to(dev).to(memory_format=torch.channels_last)

    stato = os.path.join(a.uscita, "stato.pt")
    ripresa = torch.load(stato, map_location="cpu", weights_only=True) if os.path.exists(stato) else None
    da_iniziare = set(range(N0, N))
    if ripresa is None and a.parti_da:
        # continua da un addestramento precedente: stessa rete, righe dell'ultimo strato ritrovate per nome della specie
        prima = torch.load(os.path.join(a.parti_da, "stato.pt"), map_location="cpu", weights_only=True)["modello"]
        nomi = json.load(open(os.path.join(a.parti_da, "classi_modello.json")))["classi"]
        Wp, bp = prima.pop("classifier.weight"), prima.pop("classifier.bias")
        m.load_state_dict(prima, strict=False)
        for k, n in enumerate(nomi):
            if n in idx:
                m.classifier.weight.data[idx[n]] = Wp[k].to(dev)
                m.classifier.bias.data[idx[n]] = bp[k].to(dev)
                da_iniziare.discard(idx[n])
        print("continuo dall'addestramento precedente (%d specie ritrovate, %d da inizializzare)" % (len(nomi), len(da_iniziare)), flush=True)
    if ripresa is None and da_iniziare:
        # righe nuove dell'ultimo strato: media delle impronte delle foto di ogni specie, alla scala delle righe esistenti
        nuove = [r for r in tr if r["y"] in da_iniziare]
        somma, conta = torch.zeros(N, W0.shape[1]), torch.zeros(N)
        m.eval()
        with torch.no_grad():
            for k, (x, y, _) in enumerate(caricatore(nuove, a.foto, a, False)):
                with torch.autocast(dev.type, enabled=dev.type == "cuda"):
                    f = impronte(m, x.to(dev).contiguous(memory_format=torch.channels_last)).float().cpu()
                somma.index_add_(0, y, f)
                conta.index_add_(0, y, torch.ones(len(y)))
                if a.passi and k >= a.passi:
                    break
        medie = somma[N0:] / conta[N0:].clamp(min=1)[:, None]
        medie = medie / medie.norm(dim=1, keepdim=True).clamp(min=1e-6) * W0.norm(dim=1).mean()
        for i in sorted(da_iniziare):
            m.classifier.weight.data[i] = medie[i - N0].to(dev)
            m.classifier.bias.data[i] = b0.mean()
        print("ultimo strato inizializzato per %d specie nuove" % len(da_iniziare), flush=True)

    testa = [q for n, q in m.named_parameters() if n.startswith("classifier.")]
    rete = [q for n, q in m.named_parameters() if not n.startswith("classifier.")]
    opt = torch.optim.AdamW([{"params": rete, "lr": a.lr}, {"params": testa, "lr": a.lr * 10}], weight_decay=1e-2)
    per_epoca = a.passi or (len(tr) // a.batch)
    totale = max(1, a.epoche * per_epoca)
    riscaldo = min(300, totale // 10 + 1)
    piano = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / riscaldo) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / totale))))
    scala = torch.cuda.amp.GradScaler(enabled=dev.type == "cuda")
    inizio = 0
    if ripresa:
        m.load_state_dict(ripresa["modello"])
        opt.load_state_dict(ripresa["opt"])
        piano.load_state_dict(ripresa["piano"])
        inizio = ripresa["epoca"]
        print("riprendo dall'epoca", inizio + 1, flush=True)

    T = 2.0
    dati = caricatore(tr, a.foto, a, True) if inizio < a.epoche else []
    for ep in range(inizio, a.epoche):
        m.train()
        t0 = time.time()
        tot = tce = tkd = 0.0
        for k, (x, y, _) in enumerate(dati):
            x = x.to(dev, non_blocking=True).contiguous(memory_format=torch.channels_last)
            y = y.to(dev)
            with torch.autocast(dev.type, enabled=dev.type == "cuda"):
                with torch.no_grad():
                    li = ins(x)
                l = m(x)
            l, li = l.float(), li.float()
            ce = F.cross_entropy(l, y, label_smoothing=0.1)
            kd = F.kl_div(F.log_softmax(l[:, :N0] / T, 1), F.softmax(li / T, 1), reduction="batchmean") * T * T
            perdita = ce + a.kd * kd
            opt.zero_grad(set_to_none=True)
            scala.scale(perdita).backward()
            scala.step(opt)
            scala.update()
            piano.step()
            tot += 1
            tce += ce.item()
            tkd += kd.item()
            if k % 200 == 0:
                print("  epoca %d passo %d/%d  errore %.3f  distillazione %.3f  (%.0f min)" % (ep + 1, k, per_epoca, tce / tot, tkd / tot, (time.time() - t0) / 60), flush=True)
            if a.passi and k + 1 >= a.passi:
                break
        torch.save({"modello": m.state_dict(), "opt": opt.state_dict(), "piano": piano.state_dict(), "epoca": ep + 1}, stato + ".tmp")
        os.replace(stato + ".tmp", stato)
        if val:
            misura(probabilita(m, val, a, dev), val, "epoca %d, validazione" % (ep + 1))

    # misura finale sulle osservazioni sarde: modello originale e modello nuovo
    misure = {}
    if sarde:
        note = [r for r in sarde if 0 <= r["y"] < N0]
        agg = [r for r in sarde if r["y"] >= N0]
        pi, pn = probabilita(ins, sarde, a, dev, N0), probabilita(m, sarde, a, dev)
        pos = {id(r): k for k, r in enumerate(sarde)}
        for nome, gruppo in (("tutte", sarde), ("specie già note", note), ("specie aggiunte", agg)):
            ks = [pos[id(r)] for r in gruppo]
            if not ks:
                continue
            misure[nome] = {"prima": misura(pi[ks], gruppo, "PRIMA, sarde: " + nome), "dopo": misura(pn[ks], gruppo, "DOPO,  sarde: " + nome)}

    # esportazione per l'app
    m = m.cpu().float().eval()
    onnx_f = os.path.join(a.uscita, "mycelia-b3-colab.onnx")
    x = torch.randn(1, 3, LATO, LATO)
    arg = dict(input_names=["immagine"], output_names=["logit"], opset_version=17, dynamic_axes={"immagine": {0: "n"}, "logit": {0: "n"}})
    try:
        torch.onnx.export(m, x, onnx_f, dynamo=False, **arg)  # PyTorch recente: senza dynamo=False serve onnxscript
    except TypeError:
        torch.onnx.export(m, x, onnx_f, **arg)
    import onnxruntime as ort
    d = float(np.abs(ort.InferenceSession(onnx_f, providers=["CPUExecutionProvider"]).run(None, {"immagine": x.numpy()})[0] - m(x).detach().numpy()).max())
    print("modello esportato, differenza massima dall'originale: %.6f" % d, flush=True)
    json.dump({"classi": classi, "vecchie": N0, "misure": misure, "epoche": a.epoche, "foto": len(tr)},
              open(os.path.join(a.uscita, "classi_modello.json"), "w"), ensure_ascii=False, indent=1)
    z = os.path.join(a.uscita, "mycelia-colab.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as zf:
        zf.write(onnx_f, "mycelia-b3-colab.onnx")
        zf.write(os.path.join(a.uscita, "classi_modello.json"), "classi_modello.json")
    print("FINITO:", z, flush=True)


if __name__ == "__main__":
    main()
