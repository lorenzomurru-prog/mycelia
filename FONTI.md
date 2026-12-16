# Fonti e licenze di Mycelia

Mycelia non usa servizi a pagamento: il riconoscimento gira sul dispositivo e le schede sono
costruite da fonti aperte. Ogni fonte ha la sua licenza, riportata qui sotto.

## Riconoscimento

| Cosa | Fonte | Licenza |
|---|---|---|
| Modello `public/models/mycelia-b3.onnx` | [BVRA/tf_efficientnet_b3.in1k_ft_fungitastic_384](https://huggingface.co/BVRA/tf_efficientnet_b3.in1k_ft_fungitastic_384), convertito in ONNX senza modifiche ai pesi | CC BY-NC 4.0 |
| Dati di addestramento | [FungiTastic](https://github.com/BohemianVRA/FungiTastic) (Picek et al., 2024), dall'Atlante dei funghi danesi | vedi sito del progetto |
| Motore `public/ort/` | [ONNX Runtime Web](https://github.com/microsoft/onnxruntime) | MIT |

**CC BY-NC significa uso non commerciale.** Mycelia può essere usata e condivisa gratis, ma non
venduta né monetizzata finché usa questo modello.

Citazione richiesta dagli autori:

> Picek L., Janoušková K., Šulc M., Matas J. *FungiTastic: A multi-modal dataset and benchmark for
> image categorization.* 2024.

## Schede delle specie (`public/data/specie.json`)

| Campo | Fonte | Licenza |
|---|---|---|
| Nomi scientifici, famiglia, substrato, habitat, stagione in Danimarca, indicazione "velenosa" | metadati FungiTastic | vedi sito del progetto |
| Caratteri morfologici, commestibilità, alcuni nomi italiani | [Wikidata](https://www.wikidata.org) | CC0 |
| Descrizioni | [Wikipedia in italiano](https://it.wikipedia.org) (incipit della voce, con link) | CC BY-SA 4.0 |
| Segnalazioni in Italia per regione e mese, nomi comuni italiani | [GBIF](https://www.gbif.org) | CC0 / CC BY / CC BY-NC secondo il dataset d'origine |
| Commestibilità delle specie più comuni e pericolose | tabella interna `tools/dati/commestibilita.json` | compilata a mano, **da far validare a un micologo** |
| Sosia pericolosi | tabella interna `lib/confusioni.ts` | compilata a mano, **da far validare a un micologo** |

## Limiti noti

- Il modello è stato addestrato su osservazioni danesi: conosce 2829 specie, ma non alcune specie
  mediterranee importanti (Amanita caesarea, Amanita verna, Boletus aereus, Pleurotus eryngii,
  Cortinarius orellanus).
- In una prova su 118 osservazioni italiane verificate di 20 specie comuni (iNaturalist), la specie
  giusta era la prima proposta nel 79% dei casi e tra le prime tre nel 92%.
- Il modello può sbagliare anche con percentuali molto alte.
- La commestibilità presa da Wikidata non è verificata.

## Rigenerare i dati

Gli script sono in `tools/scripts/` e lavorano in `tools/work/` (non versionata):

1. `classi_ft.py` — classi e statistiche dai metadati FungiTastic
2. `esporta.py` — conversione del modello in ONNX
3. `wikidata.py`, `gbif.py` — raccolta dalle fonti aperte
4. `schede.py` — unione in `public/data/specie.json`
5. `prova.py` — prova del modello su osservazioni italiane di iNaturalist

## Estensione sarda (dicembre 2026)

Il modello FungiTastic nasce da dati danesi e non conosceva molte specie mediterranee. È stato riaddestrato per intero sulle
specie osservate in Sardegna, con 144 specie aggiunte (tra cui Amanita caesarea, A. ovoidea, A. proxima, Boletus aereus,
Pleurotus eryngii): in tutto 2973 specie.

- **Foto**: iNaturalist, osservazioni "research grade", solo foto con licenza aperta (CC0, CC BY, CC BY-NC, CC BY-SA, CC BY-NC-SA).
  Le foto servono solo per l'addestramento e non sono distribuite con l'app; autore e licenza di ognuna sono in `tools/colab/foto.csv.gz`.
- **Metodo**: riaddestramento di tutta la rete per 4 epoche su 91.000 foto di 701 specie sarde (fino a 200 per specie, da tutto
  il mondo tranne la Sardegna). Il modello originale fa da insegnante (distillazione) per non perdere le specie senza foto nuove.
  Eseguito su Google Colab (GPU T4) con `tools/colab/mycelia_sardegna.ipynb`.
- **Misura**: 2.842 osservazioni sarde mai usate per addestrare. Prima scelta giusta dal 36,6% al 60,0%; tra le prime tre dal 46,5% al 72,3%.
  Sulle specie aggiunte: 75,9% / 93,2%. Sulle specie già note: dal 64,3% al 73,8% (prime tre dall'81,7% all'88,1%).
- **Versione precedente**: una prima estensione addestrava solo l'ultimo strato (113 specie): 51,5% / 65,9% sulle stesse osservazioni.
- **Limiti**: 549 osservazioni sarde (19%) riguardano specie ancora assenti, soprattutto russule, cortinari e specie dei cisti con
  meno di 20 foto pubbliche. La misura riguarda foto di iNaturalist, non foto scattate con l'app.
- **Rigenerare**: `tools/colab/elenco.py` → notebook Colab → `estendi.py` → `schede.py`.

Libri di riferimento per validare le schede (protetti da copyright, non copiati): R. Brotzu, *Funghi della Sardegna* (Il Maestrale, 1998).
