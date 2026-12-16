"use client";

import Image from "next/image";
import { useRef, useState } from "react";
import { Mirino } from "@/components/Mirino";
import { Risultato } from "@/components/Risultato";
import { BASE } from "@/lib/base";
import { analizza as classifica, prepara } from "@/lib/classificatore";
import type { Analisi, FotoId } from "@/lib/tipi";

type Fase = "home" | "foto" | "domande" | "analisi" | "risultato" | "errore";

const PASSI: { id: FotoId; titolo: string; guida: string; facoltativa?: boolean }[] = [
  {
    id: "cappello",
    titolo: "Il cappello dall'alto",
    guida: "Inquadra tutto il cappello, con luce naturale e senza flash.",
  },
  {
    id: "sotto",
    titolo: "Sotto il cappello",
    guida: "Capovolgi il fungo: servono lamelle, pori o aculei ben a fuoco.",
    facoltativa: true,
  },
  {
    id: "profilo",
    titolo: "Il profilo intero",
    guida: "Di lato, dal cappello alla base, con il gambo tutto visibile.",
    facoltativa: true,
  },
  {
    id: "base",
    titolo: "La base del gambo",
    guida: "Estrai il fungo intero, senza tagliarlo: la base distingue le Amanite mortali.",
    facoltativa: true,
  },
];

const DOMANDE: { id: "substrato" | "alberi"; titolo: string; opzioni: string[] }[] = [
  { id: "substrato", titolo: "Dove cresce?", opzioni: ["Terreno", "Legno", "Prato", "Lettiera di foglie"] },
  {
    id: "alberi",
    titolo: "Che ambiente c'è intorno?",
    opzioni: ["Latifoglie", "Conifere", "Macchia", "Prato aperto"],
  },
];

const REGIONI = [
  "Abruzzo", "Basilicata", "Calabria", "Campania", "Emilia-Romagna", "Friuli-Venezia Giulia", "Lazio",
  "Liguria", "Lombardia", "Marche", "Molise", "Piemonte", "Puglia", "Sardegna", "Sicilia", "Toscana",
  "Trentino-Alto Adige", "Umbria", "Valle d'Aosta", "Veneto",
];

const LATO_MAX = 1568;

async function comprimi(file: File): Promise<string> {
  const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  const scala = Math.min(1, LATO_MAX / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(bitmap.width * scala);
  canvas.height = Math.round(bitmap.height * scala);
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("canvas non disponibile");
  ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  bitmap.close();
  return canvas.toDataURL("image/jpeg", 0.85);
}

const bottone =
  "h-14 w-full rounded-full bg-ocra text-lg font-medium text-bosco transition-opacity active:opacity-80 disabled:opacity-30";
const bottoneSecondario =
  "h-14 w-full rounded-full border border-bosco-3 text-lg text-crema transition-opacity active:opacity-70";

export default function Home() {
  const [fase, setFase] = useState<Fase>("home");
  const [passo, setPasso] = useState(0);
  const [foto, setFoto] = useState<Partial<Record<FotoId, string>>>({});
  const [risposte, setRisposte] = useState<Record<string, string>>({});
  const [regione, setRegione] = useState("");
  const [avanzamento, setAvanzamento] = useState("");
  const [analisi, setAnalisi] = useState<Analisi | null>(null);
  const [errore, setErrore] = useState<{ codice: string; messaggio: string } | null>(null);
  const [caricamentoFoto, setCaricamentoFoto] = useState(false);
  const input = useRef<HTMLInputElement>(null);

  function ricomincia() {
    setFase("home");
    setPasso(0);
    setFoto({});
    setRisposte({});
    setAvanzamento("");
    setAnalisi(null);
    setErrore(null);
  }

  async function scegliFoto(file: File | undefined) {
    if (!file) return;
    setCaricamentoFoto(true);
    try {
      const dati = await comprimi(file);
      setFoto((f) => ({ ...f, [PASSI[passo].id]: dati }));
    } catch {
      setErrore({ codice: "foto", messaggio: "Non riesco a leggere questa immagine. Prova con un'altra foto." });
      setFase("errore");
    } finally {
      setCaricamentoFoto(false);
      if (input.current) input.current.value = "";
    }
  }

  function avanti() {
    if (passo < PASSI.length - 1) setPasso(passo + 1);
    else setFase("domande");
  }

  function indietro() {
    if (fase === "domande") setFase("foto");
    else if (passo > 0) setPasso(passo - 1);
    else setFase("home");
  }

  function inizia() {
    setFase("foto");
    // scarica modello e schede mentre l'utente scatta le foto
    prepara().catch(() => {});
  }

  async function analizza() {
    setFase("analisi");
    setErrore(null);
    setAvanzamento("Preparo il riconoscimento…");
    try {
      await prepara();
      const immagini = PASSI.map((p) => foto[p.id]).filter((d): d is string => Boolean(d));
      setAvanzamento(`Foto 1 di ${immagini.length}`);
      const esito = await classifica(
        immagini,
        { substrato: risposte.substrato, alberi: risposte.alberi, regione: regione || undefined },
        (fatte, totali) => setAvanzamento(fatte < totali ? `Foto ${fatte + 1} di ${totali}` : "Confronto i risultati…"),
      );
      setAnalisi(esito);
      setFase("risultato");
    } catch (e) {
      console.error(e);
      setErrore({
        codice: "modello",
        messaggio: navigator.onLine
          ? "Non riesco ad avviare il riconoscimento su questo dispositivo. Le foto sono ancora qui: riprova."
          : "Il riconoscimento va scaricato una prima volta con la rete. Le foto sono ancora qui: riprova quando hai connessione.",
      });
      setFase("errore");
    }
  }

  const corrente = PASSI[passo];
  const anteprima = foto[corrente.id];
  const obbligatorieFatte = PASSI.filter((p) => !p.facoltativa).every((p) => foto[p.id]);

  return (
    <main className="mx-auto flex min-h-dvh w-full max-w-md flex-col px-6 pb-[max(1.5rem,env(safe-area-inset-bottom))] pt-[max(1.25rem,env(safe-area-inset-top))]">
      {fase !== "home" && (
        <header className="mb-6 flex h-10 items-center justify-between">
          {fase === "foto" || fase === "domande" ? (
            <button type="button" onClick={indietro} className="-ml-2 h-10 px-2 text-crema-2">
              Indietro
            </button>
          ) : (
            <span />
          )}
          <span className="text-sm uppercase tracking-[0.3em] text-crema-2">Mycelia</span>
          {fase === "analisi" ? (
            <span className="w-14" />
          ) : (
            <button type="button" onClick={ricomincia} className="-mr-2 h-10 px-2 text-crema-2">
              Chiudi
            </button>
          )}
        </header>
      )}

      {fase === "home" && (
        <section className="flex flex-1 flex-col">
          <div className="flex flex-1 flex-col items-center justify-center">
            <Image
              src={`${BASE}/brand/logo-mycelia.svg`}
              alt="Mycelia"
              width={280}
              height={280}
              priority
              unoptimized
              className="h-64 w-64"
            />
            <p className="mt-2 max-w-[17rem] text-center text-lg leading-snug text-crema-2">
              Basta una foto per avere un suggerimento: più ne aggiungi, più è preciso. Gratis e anche senza rete.
            </p>
          </div>
          <button type="button" onClick={inizia} className={bottone}>
            Identifica un fungo
          </button>
          <p className="mt-4 text-center text-xs leading-relaxed text-crema-2">
            Mycelia dà suggerimenti, non certezze. Non mangiare mai un fungo senza il controllo di un
            micologo.
          </p>
        </section>
      )}

      {fase === "foto" && (
        <section className="flex flex-1 flex-col">
          <div className="flex gap-1.5" aria-hidden>
            {PASSI.map((p, i) => (
              <span
                key={p.id}
                className={`h-1 flex-1 rounded-full ${foto[p.id] ? "bg-ocra" : i === passo ? "bg-crema" : "bg-bosco-3"}`}
              />
            ))}
          </div>
          <p className="mt-5 text-xs uppercase tracking-[0.22em] text-ocra">
            Foto {passo + 1} di {PASSI.length}
            {corrente.facoltativa ? " · consigliata" : ""}
          </p>
          <h1 className="mt-2 text-3xl font-medium leading-tight">{corrente.titolo}</h1>
          <p className="mt-2 text-[17px] leading-snug text-crema-2">{corrente.guida}</p>

          <input
            ref={input}
            id="scatto"
            type="file"
            accept="image/*"
            capture="environment"
            className="sr-only"
            onChange={(e) => scegliFoto(e.target.files?.[0])}
          />
          <label htmlFor="scatto" className="mt-6 flex flex-1 cursor-pointer">
            <Mirino className="flex min-h-64 flex-1 items-center justify-center p-2">
              {anteprima ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={anteprima}
                  alt={`Anteprima: ${corrente.titolo}`}
                  className="h-full max-h-[46dvh] w-full rounded-xl object-cover"
                />
              ) : (
                <span className="flex flex-col items-center gap-3 text-crema-2">
                  <span className="flex h-16 w-16 items-center justify-center rounded-full bg-bosco-2 text-3xl font-light text-ocra">
                    +
                  </span>
                  <span>{caricamentoFoto ? "Carico la foto…" : "Tocca per scattare"}</span>
                </span>
              )}
            </Mirino>
          </label>

          <div className="mt-6 space-y-3">
            {anteprima ? (
              <>
                <button type="button" onClick={avanti} className={bottone}>
                  {passo < PASSI.length - 1 ? "Avanti" : "Continua"}
                </button>
                <label htmlFor="scatto" className={`${bottoneSecondario} flex cursor-pointer items-center justify-center`}>
                  Rifai la foto
                </label>
              </>
            ) : (
              corrente.facoltativa && (
                <>
                  <button type="button" onClick={avanti} disabled={!obbligatorieFatte} className={bottoneSecondario}>
                    {corrente.id === "base" ? "Salta, non posso estrarlo" : "Salta questa foto"}
                  </button>
                  {passo < PASSI.length - 1 && (
                    <button
                      type="button"
                      onClick={() => setFase("domande")}
                      disabled={!obbligatorieFatte}
                      className="w-full py-2 text-center text-sm text-crema-2 underline underline-offset-4"
                    >
                      Non ho altre foto, vai al risultato
                    </button>
                  )}
                </>
              )
            )}
          </div>
        </section>
      )}

      {fase === "domande" && (
        <section className="flex flex-1 flex-col">
          <h1 className="text-3xl font-medium leading-tight">Qualche indizio in più</h1>
          <p className="mt-2 text-[17px] leading-snug text-crema-2">
            Rispondi solo a quello che sai: sono dettagli che la foto non mostra.
          </p>

          <div className="mt-7 space-y-7">
            {DOMANDE.map((d) => (
              <fieldset key={d.id}>
                <legend className="text-[17px]">{d.titolo}</legend>
                <div className="mt-3 flex flex-wrap gap-2">
                  {d.opzioni.map((o) => {
                    const attiva = risposte[d.id] === o;
                    return (
                      <button
                        key={o}
                        type="button"
                        aria-pressed={attiva}
                        onClick={() =>
                          setRisposte((r) => {
                            const n = { ...r };
                            if (attiva) delete n[d.id];
                            else n[d.id] = o;
                            return n;
                          })
                        }
                        className={`h-11 rounded-full px-4 text-[15px] transition-colors ${
                          attiva ? "bg-crema text-bosco" : "bg-bosco-2 text-crema"
                        }`}
                      >
                        {o}
                      </button>
                    );
                  })}
                </div>
              </fieldset>
            ))}

            <div>
              <label htmlFor="regione" className="text-[17px]">
                In che regione sei?
              </label>
              <select
                id="regione"
                value={regione}
                onChange={(e) => setRegione(e.target.value)}
                className="mt-3 h-12 w-full appearance-none rounded-2xl bg-bosco-2 px-4 text-[16px]"
              >
                <option value="">Non indicata</option>
                {REGIONI.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
              <p className="mt-2 text-xs leading-relaxed text-crema-2">
                Le foto restano sul tuo telefono: il riconoscimento avviene qui, senza inviarle a nessuno.
              </p>
            </div>
          </div>

          <div className="mt-8 pb-2">
            <button type="button" onClick={analizza} className={bottone}>
              Analizza
            </button>
          </div>
        </section>
      )}

      {fase === "analisi" && (
        <section className="flex flex-1 flex-col items-center justify-center" aria-live="polite">
          <Mirino className="h-56 w-56 overflow-hidden p-2">
            {foto.cappello && (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={foto.cappello} alt="" className="h-full w-full rounded-xl object-cover opacity-60" />
            )}
            <span aria-hidden className="scansione absolute inset-x-2 top-0 h-full">
              <span className="block h-0.5 w-full bg-ocra shadow-[0_0_18px_2px_rgba(217,164,65,0.7)]" />
            </span>
          </Mirino>
          <h1 className="mt-8 text-2xl font-medium">Analizzo le foto…</h1>
          <p className="mt-2 text-center text-crema-2">{avanzamento}</p>
          <p className="mt-4 max-w-[17rem] text-center text-sm text-crema-2">
            La prima volta scarico il riconoscimento (circa 75 MB): poi funziona anche senza rete.
          </p>
        </section>
      )}

      {fase === "risultato" && analisi && <Risultato analisi={analisi} onNuova={ricomincia} />}

      {fase === "errore" && errore && (
        <section className="flex flex-1 flex-col justify-center">
          <p className="text-xs uppercase tracking-[0.22em] text-tossico">Analisi non riuscita</p>
          <h1 className="mt-3 text-2xl font-medium leading-snug">{errore.messaggio}</h1>
          <div className="mt-8 space-y-3">
            {errore.codice !== "foto" && (
              <button type="button" onClick={analizza} className={bottone}>
                Riprova
              </button>
            )}
            {errore.codice === "foto" && (
              <button type="button" onClick={() => setFase("foto")} className={bottone}>
                Torna alle foto
              </button>
            )}
          </div>
        </section>
      )}
    </main>
  );
}
