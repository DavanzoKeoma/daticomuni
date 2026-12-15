# DatiComuni.it — rilancio statico

Sito statico dei 7.896 comuni italiani, generato da dati ISTAT (elenco comuni
01/01/2026, popolazione POSAS 1/1/2025, CC BY 4.0). Nessun server, nessuna
dipendenza a pagamento: build Python stdlib, hosting Cloudflare Pages.

- `comuni.jsonl` — dataset master (una riga per comune)
- `engine.py` — motore template unico, URL canonico `/comuni/[slug]-[istat]/`
- `build.py` — genera `dist/` (pagine + API JSON statica `/api/v1/`)
- Tiering SEO: popolazione >=1000 indicizzato, <1000 `noindex,follow`

Build: `python3 build.py` · Output: `dist`
