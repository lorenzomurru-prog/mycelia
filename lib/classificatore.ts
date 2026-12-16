import type { Analisi, Candidato, Contesto, Sosia, Specie } from "./tipi";
import { BASE } from "./base";
import { CONFUSIONI, NON_COPERTE } from "./confusioni";

const LATO = 384;
const MODELLO = `${BASE}/models/mycelia-b3-colab.onnx`;
const SCHEDE = `${BASE}/data/specie-v3.json`;

/* eslint-disable @typescript-eslint/no-explicit-any */
let sessione: Promise<any> | null = null;
let ortMod: any = null;
let schede: Promise<Specie[]> | null = null;

async function caricaOrt() {
  if (!ortMod) {
    const url = `${BASE}/ort/ort.wasm.min.mjs`;
    ortMod = await import(/* webpackIgnore: true */ /* turbopackIgnore: true */ url);
    ortMod.env.wasm.wasmPaths = `${BASE}/ort/`;
    ortMod.env.wasm.numThreads = self.crossOriginIsolated
      ? Math.min(4, navigator.hardwareConcurrency || 1)
      : 1;
  }
  return ortMod;
}

/** Scarica (la prima volta) modello e schede. Si può chiamare in anticipo per non far aspettare dopo. */
export function prepara(): Promise<unknown> {
  if (!sessione) {
    sessione = caricaOrt()
      .then((ort) => ort.InferenceSession.create(MODELLO, { executionProviders: ["wasm"] }))
      .catch((e) => {
        sessione = null;
        throw e;
      });
  }
  if (!schede) {
    schede = fetch(SCHEDE)
      .then((r) => {
        if (!r.ok) throw new Error("schede non disponibili");
        return r.json() as Promise<Specie[]>;
      })
      .catch((e) => {
        schede = null;
        throw e;
      });
  }
  return Promise.all([sessione, schede]);
}

function caricaImmagine(dati: string): Promise<HTMLImageElement> {
  return new Promise((ok, ko) => {
    const img = new Image();
    img.onload = () => ok(img);
    img.onerror = () => ko(new Error("immagine non leggibile"));
    img.src = dati;
  });
}

async function tensore(dati: string): Promise<Float32Array> {
  const img = await caricaImmagine(dati);
  const canvas = document.createElement("canvas");
  canvas.width = LATO;
  canvas.height = LATO;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  if (!ctx) throw new Error("canvas non disponibile");
  ctx.imageSmoothingQuality = "high";
  // Il modello è stato addestrato su immagini ridimensionate a quadrato, senza ritaglio.
  ctx.drawImage(img, 0, 0, LATO, LATO);
  const px = ctx.getImageData(0, 0, LATO, LATO).data;
  const n = LATO * LATO;
  const out = new Float32Array(3 * n);
  for (let i = 0; i < n; i++) {
    out[i] = px[i * 4] / 127.5 - 1;
    out[n + i] = px[i * 4 + 1] / 127.5 - 1;
    out[2 * n + i] = px[i * 4 + 2] / 127.5 - 1;
  }
  return out;
}

function softmax(logit: Float32Array): Float32Array {
  let max = -Infinity;
  for (const v of logit) if (v > max) max = v;
  const p = new Float32Array(logit.length);
  let somma = 0;
  for (let i = 0; i < logit.length; i++) {
    p[i] = Math.exp(logit[i] - max);
    somma += p[i];
  }
  for (let i = 0; i < p.length; i++) p[i] /= somma;
  return p;
}

function migliore(p: Float32Array): number {
  let k = 0;
  for (let i = 1; i < p.length; i++) if (p[i] > p[k]) k = i;
  return k;
}

const SUBSTRATI: Record<string, string[]> = {
  Terreno: ["terreno"],
  Legno: ["legno morto", "corteccia di alberi vivi", "legno e radici di alberi vivi", "cippato o pacciame", "pigne"],
  Prato: ["terreno", "steli di erbe"],
  "Lettiera di foglie": ["lettiera di foglie o aghi", "terreno"],
};

const HABITAT: Record<string, string[]> = {
  Latifoglie: ["bosco di latifoglie", "bosco misto", "querceto acidofilo", "pascolo alberato"],
  Conifere: ["bosco di conifere", "bosco misto"],
  Macchia: ["arbusteto spinoso", "siepe", "brughiera"],
  "Prato aperto": ["prateria naturale", "prato", "prato rasato", "parco o cimitero", "giardino", "duna"],
};

function quota(voci: [string, number][] | undefined, chiavi: string[]): number | null {
  if (!voci || !voci.length) return null;
  let q = 0;
  for (const [nome, v] of voci) if (chiavi.includes(nome)) q += v;
  return q;
}

export async function analizza(
  foto: string[],
  contesto: Contesto,
  suAvanzamento?: (fatte: number, totali: number) => void,
): Promise<Analisi> {
  const [sess, db] = (await prepara()) as [any, Specie[]];
  const ort = await caricaOrt();

  const perFoto: Float32Array[] = [];
  for (let i = 0; i < foto.length; i++) {
    const dati = await tensore(foto[i]);
    const ingresso = new ort.Tensor("float32", dati, [1, 3, LATO, LATO]);
    const uscita = await sess.run({ immagine: ingresso });
    perFoto.push(softmax(uscita.logit.data as Float32Array));
    suAvanzamento?.(i + 1, foto.length);
    // lascia respirare l'interfaccia tra una foto e l'altra
    await new Promise((r) => setTimeout(r, 0));
  }

  const n = db.length;
  const media = new Float32Array(n);
  for (const p of perFoto) for (let i = 0; i < n; i++) media[i] += p[i] / perFoto.length;

  // Correttivi leggeri dal contesto: non azzerano mai un candidato, lo spostano soltanto.
  const pesata = new Float32Array(n);
  const noteDi = new Map<number, string[]>();
  let somma = 0;
  for (let i = 0; i < n; i++) {
    if (media[i] < 1e-4) continue;
    const sp = db[i];
    let w = 1;
    const note: string[] = [];
    if (contesto.substrato) {
      const q = quota(sp.sub, SUBSTRATI[contesto.substrato] ?? []);
      if (q !== null) {
        w *= 0.25 + q;
        if (q < 0.1) note.push(`Di solito non cresce su: ${contesto.substrato.toLowerCase()}`);
      }
    }
    if (contesto.alberi) {
      const q = quota(sp.hab, HABITAT[contesto.alberi] ?? []);
      if (q !== null) w *= 0.5 + q;
    }
    if (sp.agg) note.push("Specie aggiunta per la Sardegna, imparata da meno foto delle altre");
    if (sp.nIt === 0) {
      w *= 0.5;
      note.push("Nessuna segnalazione in Italia su GBIF");
    } else if (contesto.regione) {
      const r = sp.reg?.[contesto.regione] ?? 0;
      if (r > 0) note.push(`Segnalata in ${contesto.regione} (${r} osservazioni GBIF)`);
      else {
        w *= 0.8;
        note.push(`Nessuna segnalazione GBIF in ${contesto.regione}`);
      }
    }
    pesata[i] = media[i] * w;
    somma += pesata[i];
    noteDi.set(i, note);
  }
  if (somma > 0) for (let i = 0; i < n; i++) pesata[i] /= somma;

  const ordine = Array.from(noteDi.keys()).sort((a, b) => pesata[b] - pesata[a]);
  const primi = ordine.slice(0, 8);
  const candidati: Candidato[] = primi
    .slice(0, 3)
    .filter((i, k) => k === 0 || pesata[i] >= 0.05)
    .map((i) => ({
      indice: i,
      specie: db[i],
      confidenza: Math.round(pesata[i] * 100),
      note: noteDi.get(i) ?? [],
    }));

  const primo = candidati[0];
  const fotoConcordi = perFoto.filter((p) => migliore(p) === primo.indice).length;
  const pTop = pesata[primo.indice];
  let livello: Analisi["livello"] = pTop >= 0.75 ? "alta" : pTop >= 0.45 ? "media" : "bassa";
  if (livello === "alta" && foto.length > 1 && fotoConcordi < Math.ceil(foto.length / 2)) livello = "media";
  // con una sola foto non si dichiara mai affidabilità alta
  if (livello === "alta" && foto.length === 1) livello = "media";

  // Sosia pericolosi: confusioni note per specie o genere, più le specie tossiche tra le ipotesi scartate.
  const sosia: Sosia[] = [];
  const visti = new Set(candidati.map((c) => c.specie.s));
  const aggiungi = (s: Sosia) => {
    if (visti.has(s.nome)) return;
    visti.add(s.nome);
    sosia.push(s);
  };
  for (const c of candidati) {
    const genere = c.specie.s.split(" ")[0];
    for (const v of [...(CONFUSIONI[c.specie.s] ?? []), ...(CONFUSIONI[genere] ?? [])]) aggiungi(v);
  }
  for (const i of primi) {
    const sp = db[i];
    if ((sp.c === "tossico" || sp.c === "mortale") && pesata[i] >= 0.01) {
      aggiungi({
        nome: sp.s,
        nomeComune: sp.it?.[0],
        pericolosita: sp.c,
        motivo: `Il modello la considera un'alternativa possibile (${Math.max(1, Math.round(pesata[i] * 100))}%).`,
      });
    }
  }

  const avvisi: string[] = [];
  const generi = new Set(candidati.map((c) => c.specie.s.split(" ")[0]));
  for (const g of generi) if (NON_COPERTE[g]) avvisi.push(NON_COPERTE[g]);
  if (foto.length === 1) {
    avvisi.unshift(
      "Hai usato una sola foto: il risultato è meno affidabile. Aggiungi il sotto del cappello, il profilo e la base del gambo per migliorarlo.",
    );
  }
  if (foto.length > 1 && fotoConcordi < foto.length) {
    avvisi.push(
      `Solo ${fotoConcordi} foto su ${foto.length} indicano da sole il primo candidato: le altre puntano a specie diverse.`,
    );
  }

  return { livello, candidati, sosia, avvisi, fotoConcordi, fotoTotali: foto.length };
}
