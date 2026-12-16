export const COMMESTIBILITA = [
  "commestibile",
  "commestibile_dopo_cottura",
  "non_commestibile",
  "tossico",
  "mortale",
  "sconosciuta",
] as const;

export type Commestibilita = (typeof COMMESTIBILITA)[number];

export const FOTO_IDS = ["cappello", "sotto", "profilo", "base"] as const;
export type FotoId = (typeof FOTO_IDS)[number];

/** Scheda di una specie, come salvata in public/data/specie.json (indice = classe del modello). */
export type Specie = {
  /** nome scientifico */
  s: string;
  /** famiglia */
  fam: string;
  /** nomi comuni italiani */
  it?: string[];
  /** commestibilità */
  c: Commestibilita;
  /** fonte della commestibilità */
  fonte: "tabella" | "wikidata" | "fungitastic" | "";
  nota?: string;
  /** caratteri morfologici (Wikidata) */
  car?: Partial<Record<"cappello" | "imenoforo" | "attacco" | "gambo" | "sporata" | "ecologia", string>>;
  /** indirizzo della pagina di it.wikipedia */
  wiki?: string;
  /** incipit della pagina di it.wikipedia */
  desc?: string;
  /** substrati più frequenti nelle osservazioni del dataset: [nome, quota 0-1] */
  sub?: [string, number][];
  /** habitat più frequenti nelle osservazioni del dataset: [nome, quota 0-1] */
  hab?: [string, number][];
  /** segnalazioni GBIF in Italia */
  nIt: number;
  /** 1 se la specie è stata aggiunta al modello con l'estensione sarda */
  agg?: 1;
  /** segnalazioni GBIF per regione (nome regione -> conteggio) */
  reg?: Record<string, number>;
  /** segnalazioni per mese, 12 valori; da GBIF Italia se bastano, altrimenti dal dataset danese */
  mesi?: number[];
  mesiFonte?: "it" | "dk";
};

export type Candidato = {
  indice: number;
  specie: Specie;
  /** probabilità 0-100 dopo i correttivi */
  confidenza: number;
  /** note sul contesto (regione, substrato) */
  note: string[];
};

export type Sosia = {
  nome: string;
  nomeComune?: string;
  pericolosita: "tossico" | "mortale";
  motivo: string;
};

export type Analisi = {
  livello: "alta" | "media" | "bassa";
  candidati: Candidato[];
  sosia: Sosia[];
  avvisi: string[];
  /** quanto le singole foto concordano sul primo candidato */
  fotoConcordi: number;
  fotoTotali: number;
};

export type Contesto = {
  substrato?: string;
  alberi?: string;
  regione?: string;
};
