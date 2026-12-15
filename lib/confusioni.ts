import type { Sosia } from "./tipi";

/**
 * Confusioni classiche con specie tossiche o mortali, per specie o per genere.
 * Compilata a mano dalle confusioni riportate nella letteratura micologica divulgativa:
 * va fatta validare da un micologo.
 */
const phalloides: Sosia = {
  nome: "Amanita phalloides",
  nomeComune: "Tignosa verdognola",
  pericolosita: "mortale",
  motivo: "Lamelle sempre bianche, anello a gonnellino e volva a sacco alla base del gambo.",
};
const amaniteBianche: Sosia = {
  nome: "Amanita verna / Amanita virosa",
  nomeComune: "Tignose bianche",
  pericolosita: "mortale",
  motivo: "Interamente bianche, lamelle bianche che non scuriscono, volva a sacco alla base.",
};
const galerina: Sosia = {
  nome: "Galerina marginata",
  pericolosita: "mortale",
  motivo: "Piccola, su legno, sporata bruno-ruggine, gambo scuro verso la base con anello sottile.",
};
const falsoChiodino: Sosia = {
  nome: "Hypholoma fasciculare",
  nomeComune: "Falso chiodino",
  pericolosita: "tossico",
  motivo: "Lamelle giallo-verdastre, senza anello vero, sapore amaro.",
};
const olivo: Sosia = {
  nome: "Omphalotus olearius",
  nomeComune: "Fungo dell'olivo",
  pericolosita: "tossico",
  motivo: "Cresce cespitoso su legno (olivo, quercia) e ha lamelle vere, fitte, non pieghe.",
};
const entoloma: Sosia = {
  nome: "Entoloma sinuatum",
  nomeComune: "Entoloma livido",
  pericolosita: "tossico",
  motivo: "Lamelle che da giallastre diventano rosa salmone, sporata rosa.",
};
const piccoleLepiote: Sosia = {
  nome: "Lepiota brunneoincarnata e piccole lepiote",
  pericolosita: "mortale",
  motivo: "Cappello sotto i 10 cm, anello fugace o assente: tutte le lepiote piccole vanno scartate.",
};
const satanas: Sosia = {
  nome: "Rubroboletus satanas",
  nomeComune: "Porcino malefico",
  pericolosita: "tossico",
  motivo: "Cappello biancastro, pori rossi, gambo rosso: la carne vira all'azzurro.",
};
const pantherina: Sosia = {
  nome: "Amanita pantherina",
  nomeComune: "Tignosa bruna",
  pericolosita: "tossico",
  motivo: "Verruche bianche pure, carne che non arrossa, bulbo con margine netto a cercine.",
};
const muscaria: Sosia = {
  nome: "Amanita muscaria",
  nomeComune: "Ovolo malefico",
  pericolosita: "tossico",
  motivo: "Lamelle e gambo bianchi (gialli nell'ovolo buono), verruche bianche sul cappello.",
};
const orellanus: Sosia = {
  nome: "Cortinarius orellanus / Cortinarius rubellus",
  pericolosita: "mortale",
  motivo: "Colori fulvo-aranciati, lamelle rade color ruggine, cortina al posto dell'anello.",
};
const gyromitra: Sosia = {
  nome: "Gyromitra esculenta",
  nomeComune: "Falsa spugnola",
  pericolosita: "mortale",
  motivo: "Cappello a forma di cervello, non alveolato; interno a camere irregolari, non cavo unico.",
};
const xanthodermus: Sosia = {
  nome: "Agaricus xanthodermus",
  nomeComune: "Prataiolo giallescente",
  pericolosita: "tossico",
  motivo: "Ingiallisce subito alla base del gambo, odore di inchiostro o fenolo.",
};
const clitocybeBianche: Sosia = {
  nome: "Clitocybe rivulosa / Clitocybe dealbata",
  pericolosita: "tossico",
  motivo: "Piccole, bianche e pruinose, nei prati: lamelle leggermente decorrenti.",
};
const torminosus: Sosia = {
  nome: "Lactarius torminosus",
  nomeComune: "Peveraccio delle coliche",
  pericolosita: "tossico",
  motivo: "Latice bianco e acre, margine del cappello lanoso.",
};
const scleroderma: Sosia = {
  nome: "Scleroderma citrinum",
  nomeComune: "Falsa vescia",
  pericolosita: "tossico",
  motivo: "Scorza spessa e dura, interno presto nero-violaceo.",
};
const atramentaria: Sosia = {
  nome: "Coprinopsis atramentaria",
  pericolosita: "tossico",
  motivo: "Tossico se consumato con alcol nei giorni vicini; cappello grigio e liscio, non squamoso.",
};
const equestre: Sosia = {
  nome: "Tricholoma equestre",
  pericolosita: "tossico",
  motivo: "Giallo vivo anche nelle lamelle; casi di rabdomiolisi, vendita vietata in Italia.",
};
const paxillus: Sosia = {
  nome: "Paxillus involutus",
  pericolosita: "tossico",
  motivo: "Margine del cappello arrotolato, lamelle decorrenti che imbruniscono al tocco.",
};

export const CONFUSIONI: Record<string, Sosia[]> = {
  // Generi
  Agaricus: [amaniteBianche, phalloides, xanthodermus],
  Amanita: [phalloides, amaniteBianche, pantherina],
  Armillaria: [galerina, falsoChiodino],
  Kuehneromyces: [galerina, falsoChiodino],
  Flammulina: [galerina],
  Cantharellus: [olivo],
  Hygrophoropsis: [olivo],
  Calocybe: [entoloma, clitocybeBianche],
  Clitopilus: [clitocybeBianche, entoloma],
  Marasmius: [clitocybeBianche],
  Macrolepiota: [piccoleLepiote, phalloides],
  Chlorophyllum: [piccoleLepiote],
  Lepiota: [piccoleLepiote],
  Leucoagaricus: [amaniteBianche, piccoleLepiote],
  Volvopluteus: [amaniteBianche, phalloides],
  Russula: [phalloides],
  Tricholoma: [phalloides, equestre, entoloma],
  Boletus: [satanas],
  Neoboletus: [satanas],
  Suillellus: [satanas],
  Caloboletus: [satanas],
  Cortinarius: [orellanus],
  Morchella: [gyromitra],
  Lactarius: [torminosus],
  Lycoperdon: [scleroderma, amaniteBianche],
  Calvatia: [scleroderma, amaniteBianche],
  Bovista: [scleroderma],
  Coprinus: [atramentaria],
  Lepista: [entoloma],
  Clitocybe: [entoloma, clitocybeBianche],
  Entoloma: [entoloma],
  Pholiota: [galerina],
  Gymnopilus: [galerina],
  Psathyrella: [galerina],
  // Specie
  "Amanita caesarea": [muscaria, phalloides],
  "Amanita rubescens": [pantherina],
  "Amanita excelsa": [pantherina],
  "Amanita muscaria": [pantherina],
  "Tapinella atrotomentosa": [paxillus],
};

/** Specie importanti in Italia che il modello non conosce: avviso mostrato per genere. */
export const NON_COPERTE: Record<string, string> = {
  Amanita:
    "Il modello non conosce Amanita caesarea (ovolo buono) né Amanita verna (mortale): se le somiglia, non fidarti del risultato.",
  Boletus: "Il modello non conosce Boletus aereus (porcino nero), comune nei boschi mediterranei.",
  Pleurotus: "Il modello non conosce Pleurotus eryngii (cardoncello).",
  Cortinarius:
    "Il modello non conosce Cortinarius orellanus (mortale): tutti i cortinari fulvo-aranciati vanno scartati.",
};
