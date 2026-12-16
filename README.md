# Mycelia

App web (installabile sul telefono) che suggerisce che fungo potrebbe essere a partire da 3-4 foto.
Gratis e senza servizi esterni: il riconoscimento gira sul dispositivo, anche senza rete dopo il primo avvio.

**Mycelia dà suggerimenti, non certezze. Non mangiare mai un fungo senza il controllo di un micologo.**

## Avvio

```bash
npm install
npm run dev
```

Poi apri http://localhost:3000.

## Come funziona

- `app/page.tsx` — schermate: scatto guidato, domande, analisi, risultato
- `lib/classificatore.ts` — riconoscimento nel browser (ONNX Runtime Web) e correttivi da substrato, ambiente e regione
- `lib/confusioni.ts` — sosia pericolosi e specie non coperte dal modello
- `public/models/` — modello di riconoscimento (2973 specie)
- `public/data/specie.json` — schede delle specie
- `public/sw.js` — funzionamento offline (attivo solo nell'app pubblicata)
- `tools/` — script Python per rigenerare modello e schede

Fonti, licenze e limiti sono in [FONTI.md](FONTI.md). Il modello è CC BY-NC: uso non commerciale.
