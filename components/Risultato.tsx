"use client";

import { useState } from "react";
import type { Analisi, Candidato, Commestibilita, Specie } from "@/lib/tipi";

const SEMAFORO: Record<Commestibilita, { etichetta: string; colore: string; testo: string }> = {
  commestibile: { etichetta: "Commestibile", colore: "bg-ok", testo: "text-ok" },
  commestibile_dopo_cottura: {
    etichetta: "Commestibile solo dopo cottura",
    colore: "bg-cottura",
    testo: "text-cottura",
  },
  non_commestibile: { etichetta: "Non commestibile", colore: "bg-neutro", testo: "text-neutro" },
  tossico: { etichetta: "Tossico", colore: "bg-tossico", testo: "text-tossico" },
  mortale: { etichetta: "Mortale", colore: "bg-mortale", testo: "text-mortale" },
  sconosciuta: { etichetta: "Commestibilità non nota", colore: "bg-neutro", testo: "text-neutro" },
};

const FONTE: Record<Specie["fonte"], string> = {
  tabella: "Fonte: tabella interna di Mycelia, da far validare a un micologo.",
  wikidata: "Fonte: Wikidata, non verificata.",
  fungitastic: "Fonte: dataset FungiTastic, non verificata.",
  "": "Nessuna fonte disponibile: considerala non commestibile.",
};

const CERTEZZA = {
  alta: "Identificazione probabile",
  media: "Identificazione incerta",
  bassa: "Identificazione molto incerta",
} as const;

const CARATTERI: [keyof NonNullable<Specie["car"]>, string][] = [
  ["cappello", "Cappello"],
  ["imenoforo", "Sotto il cappello"],
  ["attacco", "Lamelle"],
  ["gambo", "Gambo"],
  ["sporata", "Sporata"],
  ["ecologia", "Ecologia"],
];

const MESI = ["G", "F", "M", "A", "M", "G", "L", "A", "S", "O", "N", "D"];

function Titolo({ children }: { children: React.ReactNode }) {
  return <h4 className="text-xs uppercase tracking-[0.18em] text-crema-2">{children}</h4>;
}

function Elenco({ titolo, voci }: { titolo: string; voci: string[] }) {
  if (!voci.length) return null;
  return (
    <div>
      <Titolo>{titolo}</Titolo>
      <ul className="mt-2 space-y-1.5">
        {voci.map((v) => (
          <li key={v} className="flex gap-2 text-[15px] leading-snug">
            <span aria-hidden className="mt-2 h-1 w-1 shrink-0 rounded-full bg-ocra" />
            <span>{v}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Stagione({ sp }: { sp: Specie }) {
  if (!sp.mesi) return null;
  const max = Math.max(...sp.mesi, 1);
  return (
    <div>
      <Titolo>Stagione</Titolo>
      <div className="mt-3 flex items-end gap-1" role="img" aria-label="Osservazioni per mese">
        {sp.mesi.map((v, i) => (
          <div key={i} className="flex flex-1 flex-col items-center gap-1">
            <div className="flex h-10 w-full items-end">
              <div
                className={`w-full rounded-sm ${v > 0 ? "bg-ocra" : "bg-bosco-3"}`}
                style={{ height: `${Math.max(6, (v / max) * 100)}%`, opacity: v > 0 ? 0.35 + 0.65 * (v / max) : 1 }}
              />
            </div>
            <span className="text-[10px] text-crema-2">{MESI[i]}</span>
          </div>
        ))}
      </div>
      <p className="mt-2 text-xs text-crema-2">
        {sp.mesiFonte === "it"
          ? "Osservazioni per mese in Italia (GBIF)."
          : "Osservazioni per mese in Danimarca: in Italia, e soprattutto al Sud, la stagione può essere più tardiva."}
      </p>
    </div>
  );
}

function Zone({ sp }: { sp: Specie }) {
  const regioni = Object.entries(sp.reg ?? {}).slice(0, 6);
  return (
    <div>
      <Titolo>Zone in Italia</Titolo>
      {sp.nIt === 0 ? (
        <p className="mt-1 text-[15px] leading-snug">Nessuna segnalazione in Italia su GBIF.</p>
      ) : (
        <>
          <p className="mt-1 text-[15px] leading-snug">
            {sp.nIt.toLocaleString("it-IT")} segnalazioni su GBIF
            {regioni.length > 0 && ", soprattutto in:"}
          </p>
          {regioni.length > 0 && (
            <ul className="mt-2 flex flex-wrap gap-1.5">
              {regioni.map(([r, n]) => (
                <li key={r} className="rounded-full bg-bosco-3 px-3 py-1 text-sm">
                  {r} <span className="text-crema-2">{n}</span>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </div>
  );
}

function SchedaCandidato({ c, aperta, onToggle }: { c: Candidato; aperta: boolean; onToggle: () => void }) {
  const sp = c.specie;
  const s = SEMAFORO[sp.c];
  const nomeComune = sp.it?.[0];
  const caratteri = CARATTERI.filter(([k]) => sp.car?.[k]);
  const ambiente = [
    sp.sub?.length ? `Cresce su: ${sp.sub.map(([n]) => n).join(", ")}` : "",
    sp.hab?.length ? `Ambienti: ${sp.hab.map(([n]) => n).join(", ")}` : "",
  ].filter(Boolean);

  return (
    <article className="overflow-hidden rounded-3xl bg-bosco-2">
      <button type="button" onClick={onToggle} aria-expanded={aperta} className="block w-full p-5 text-left">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <h3 className="text-2xl font-medium leading-tight">{nomeComune ?? sp.s}</h3>
            <p className="mt-0.5 text-sm italic text-crema-2">
              {nomeComune ? sp.s : sp.fam}
            </p>
          </div>
          <div className="shrink-0 text-right">
            <div className="text-2xl font-light tabular-nums text-ocra">{c.confidenza}%</div>
            <div className="text-[11px] uppercase tracking-[0.14em] text-crema-2">compatibilità</div>
          </div>
        </div>
        <div className="mt-4 h-1 overflow-hidden rounded-full bg-bosco-3">
          <div className="h-full rounded-full bg-ocra" style={{ width: `${c.confidenza}%` }} />
        </div>
        <div className="mt-4 flex items-center gap-2.5">
          <span aria-hidden className={`h-3 w-3 shrink-0 rounded-full ${s.colore}`} />
          <span className={`text-sm font-medium ${s.testo}`}>{s.etichetta}</span>
          <span className="ml-auto text-sm text-crema-2">{aperta ? "Chiudi" : "Dettagli"}</span>
        </div>
      </button>

      {aperta && (
        <div className="space-y-5 border-t border-bosco-3 p-5">
          {sp.desc && (
            <div>
              <p className="text-[15px] leading-snug">{sp.desc}</p>
              {sp.wiki && (
                <a
                  href={sp.wiki}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-1.5 inline-block text-xs text-crema-2 underline underline-offset-2"
                >
                  Da Wikipedia in italiano (CC BY-SA)
                </a>
              )}
            </div>
          )}

          <div className="rounded-2xl bg-bosco-3 p-4">
            {sp.nota && <p className="text-[15px] leading-snug">{sp.nota}</p>}
            <p className={`text-xs text-crema-2 ${sp.nota ? "mt-2" : ""}`}>{FONTE[sp.fonte]}</p>
          </div>

          {c.note.length > 0 && <Elenco titolo="Rispetto a quello che mi hai detto" voci={c.note} />}

          {caratteri.length > 0 && (
            <div>
              <Titolo>Caratteri da verificare sull&apos;esemplare</Titolo>
              <dl className="mt-2 space-y-1.5">
                {caratteri.map(([k, etichetta]) => (
                  <div key={k} className="flex gap-3 text-[15px] leading-snug">
                    <dt className="w-32 shrink-0 text-crema-2">{etichetta}</dt>
                    <dd>{sp.car?.[k]}</dd>
                  </div>
                ))}
              </dl>
            </div>
          )}

          <Elenco titolo="Habitat (dal dataset danese)" voci={ambiente} />
          <Stagione sp={sp} />
          <Zone sp={sp} />
        </div>
      )}
    </article>
  );
}

export function Risultato({ analisi, onNuova }: { analisi: Analisi; onNuova: () => void }) {
  const [aperta, setAperta] = useState(0);
  const primo = analisi.candidati[0];

  return (
    <div className="space-y-6 pb-10">
      <header>
        <p className="text-xs uppercase tracking-[0.22em] text-ocra">{CERTEZZA[analisi.livello]}</p>
        <p className="mt-3 text-lg leading-snug">
          {analisi.livello === "alta"
            ? `Le foto sono compatibili con ${primo.specie.s}.`
            : analisi.candidati.length > 1
              ? `Le foto non bastano a decidere: l'ipotesi più vicina è ${primo.specie.s}, ma ci sono alternative.`
              : `L'ipotesi più vicina è ${primo.specie.s}, con poca sicurezza.`}
        </p>
        <p className="mt-2 text-sm leading-snug text-crema-2">
          Il riconoscimento confronta le foto con 2942 specie. Sbaglia anche quando è molto sicuro:
          controlla sempre i caratteri nella scheda.
        </p>
      </header>

      {analisi.avvisi.length > 0 && (
        <section className="rounded-3xl border border-ocra/70 p-5">
          <Elenco titolo="Attenzione" voci={analisi.avvisi} />
        </section>
      )}

      <section className="space-y-3">
        <h2 className="text-xs uppercase tracking-[0.22em] text-crema-2">
          {analisi.candidati.length === 1 ? "Candidato" : "Candidati"}
        </h2>
        {analisi.candidati.map((c, i) => (
          <SchedaCandidato
            key={c.indice}
            c={c}
            aperta={aperta === i}
            onToggle={() => setAperta(aperta === i ? -1 : i)}
          />
        ))}
      </section>

      {analisi.sosia.length > 0 && (
        <section className="rounded-3xl border border-mortale/60 p-5">
          <h2 className="text-xs uppercase tracking-[0.22em] text-mortale">Sosia pericolosi da escludere</h2>
          <ul className="mt-4 space-y-4">
            {analisi.sosia.map((s) => (
              <li key={s.nome}>
                <div className="flex items-start gap-2.5">
                  <span
                    aria-hidden
                    className={`mt-1.5 h-3 w-3 shrink-0 rounded-full ${s.pericolosita === "mortale" ? "bg-mortale" : "bg-tossico"}`}
                  />
                  <span className="font-medium leading-snug">{s.nomeComune ?? s.nome}</span>
                  <span
                    className={`ml-auto shrink-0 pt-0.5 text-xs uppercase tracking-[0.14em] ${s.pericolosita === "mortale" ? "text-mortale" : "text-tossico"}`}
                  >
                    {s.pericolosita}
                  </span>
                </div>
                {s.nomeComune && <p className="mt-0.5 pl-[22px] text-sm italic text-crema-2">{s.nome}</p>}
                <p className="mt-1.5 pl-[22px] text-[15px] leading-snug">{s.motivo}</p>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="rounded-3xl bg-crema p-5 text-bosco">
        <h2 className="text-lg font-medium">Non mangiarlo sulla base di questa app</h2>
        <p className="mt-2 text-[15px] leading-snug">
          Una foto non basta per riconoscere un fungo con certezza. Prima di consumarlo fallo
          controllare all&apos;Ispettorato micologico della tua ASL: il controllo è gratuito.
        </p>
        <p className="mt-3 text-[15px] leading-snug">
          In caso di malessere dopo aver mangiato funghi chiama subito il 118 o un Centro Antiveleni.
        </p>
      </section>

      <button
        type="button"
        onClick={onNuova}
        className="h-14 w-full rounded-full bg-ocra text-lg font-medium text-bosco active:opacity-80"
      >
        Nuova identificazione
      </button>
    </div>
  );
}
