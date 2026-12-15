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
