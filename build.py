#!/usr/bin/env python3
"""Build Daticomuni static site from comuni.jsonl -> dist/ (Cloudflare Pages)."""
import json, os, sqlite3, pathlib
base = pathlib.Path(__file__).parent
rows = [json.loads(l) for p in sorted((base/"data").glob("*.jsonl")) for l in open(p)]
defaults = {"regione":None,"provincia":None,"fonte":"ISTAT","licenza":"CC BY 4.0",
"ultimo_aggiornamento":"2026-12-15","stato":"attivo","data_istituzione":None,
"data_cessazione":None,"altitudine_media":None,"codice_istat_regione":None,
"latitudine":None,"longitudine":None,"superficie":None}
for r in rows:
    for k,v in defaults.items(): r.setdefault(k,v)
    r["regione"]=r["nome_regione"]; r["provincia"]=r["sigla_provincia"]
    r["codice_istat_regione"]=r["codice_regione"]
cols = list(rows[0].keys())
db = base/"daticomuni.sqlite"; db.unlink(missing_ok=True)
conn = sqlite3.connect(db)
conn.execute(f"CREATE TABLE comuni ({','.join(cols)}, PRIMARY KEY (codice_istat))")
conn.executemany(f"INSERT INTO comuni ({','.join(cols)}) VALUES ({','.join('?'*len(cols))})",
                 [[r[k] for k in cols] for r in rows]); conn.commit(); conn.close()
os.environ.setdefault("DIST", str(base/"dist"))
os.environ.setdefault("PILOT", "0")
os.environ.setdefault("PREVIEW", "1")
import engine
engine.generate(force=True)
out = pathlib.Path(os.environ["DIST"])/"api/v1/comuni"; out.mkdir(parents=True, exist_ok=True)
idx = []
for r in rows:
    (out/f"{r['codice_istat']}.json").write_text(json.dumps(r, ensure_ascii=False))
    idx.append({"codice_istat":r["codice_istat"],"nome":r["nome"],"provincia":r["nome_provincia"],
                "regione":r["nome_regione"],"popolazione":r["popolazione"]})
(pathlib.Path(os.environ["DIST"])/"api/v1/comuni.json").write_text(
    json.dumps({"fonte":"ISTAT","licenza":"CC BY 4.0","comuni":idx}, ensure_ascii=False))
print("BUILD OK", len(rows))
