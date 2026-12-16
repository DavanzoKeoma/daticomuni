#!/usr/bin/env python3
"""Build Daticomuni static site from comuni.jsonl -> dist/ (Cloudflare Pages)."""
import json, os, sqlite3, pathlib
base = pathlib.Path(__file__).parent
rows = [json.loads(l) for p in sorted((base/"data").glob("*.jsonl")) for l in open(p)]
defaults = {"regione":None,"provincia":None,"fonte":"ISTAT","licenza":"CC BY 4.0",
"ultimo_aggiornamento":"2026-12-16","stato":"attivo","data_istituzione":None,
"data_cessazione":None,"altitudine_media":None,"codice_istat_regione":None,
"latitudine":None,"longitudine":None,"superficie":None,"popolazione_2025":None,"eta_media":None,"indice_vecchiaia":None,"reddito_medio":None,"contribuenti":None,"stranieri":None,"omi_min":None,"omi_max":None,"omi_medio":None,"ftth_pct":None,"ftth_20m_pct":None,"consumo_suolo_pct":None,"differenziata_pct":None,"rifiuti_kg":None,"farmacie":None,"scuole":None,"imprese_ul":None,"turismo_letti":None,"ev_punti":None,"data_elezione":None,"liste_sindaco":None,"storia_pop":None,"sindaco":None,"pec":None,"cap":None,"indirizzo_municipio":None,"sito_istituzionale":None,"codice_ipa":None,"codice_fiscale_ente":None}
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

# --- API documentation page + OpenAPI spec (static) ---
api_dir = pathlib.Path(os.environ["DIST"]) / "api"
api_dir.mkdir(parents=True, exist_ok=True)
openapi = {
  "openapi": "3.1.0",
  "info": {"title": "DatiComuni.it API", "version": "1.0.0",
           "description": "Static JSON API for all 7,896 Italian municipalities. ISTAT data, CC BY 4.0. No key required.",
           "license": {"name": "CC BY 4.0", "url": "https://creativecommons.org/licenses/by/4.0/"}},
  "servers": [{"url": "https://daticomuni.it"}],
  "paths": {
    "/api/v1/comuni.json": {"get": {"summary": "Index of all municipalities",
      "operationId": "listComuni",
      "responses": {"200": {"description": "Index with codice_istat, nome, provincia, regione, popolazione"}}}},
    "/api/v1/comuni/{codice_istat}.json": {"get": {"summary": "One municipality by ISTAT code",
      "operationId": "getComune",
      "parameters": [{"name": "codice_istat", "in": "path", "required": True,
                      "schema": {"type": "string", "pattern": "^[0-9]{6}$"},
                      "example": "058091"}],
      "responses": {"200": {"description": "Full municipality record: population, area, coordinates, cadastral code, NUTS, age structure"}}}}
  }
}
(api_dir / "openapi.json").write_text(json.dumps(openapi, ensure_ascii=False, indent=1))
(api_dir / "index.html").write_text("""<!doctype html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>API comuni italiani | DatiComuni.it</title>
<meta name="description" content="API JSON gratuita per tutti i 7.896 comuni italiani: codice ISTAT, popolazione, superficie, coordinate, codice catastale. Dati ISTAT CC BY 4.0, nessuna chiave richiesta.">
<link rel="canonical" href="https://daticomuni.it/api/">
<style>body{font-family:system-ui,sans-serif;max-width:860px;margin:40px auto;padding:0 20px;line-height:1.55;color:#1d2939}code{background:#eef4ff;padding:2px 6px;border-radius:6px}pre{background:#0b4a6f;color:#fff;padding:14px;border-radius:10px;overflow:auto}a{color:#1d4ed8}</style>
</head><body>
<h1>API DatiComuni.it</h1>
<p>API JSON statica e gratuita per tutti i <strong>7.896 comuni italiani</strong>. Dati ISTAT (elenco comuni 01/01/2026, popolazione POSAS 1/1/2025), licenza CC BY 4.0. Nessuna chiave, nessun rate limit applicativo: i file sono serviti da CDN.</p>
<h2>Endpoint</h2>
<p><code>GET /api/v1/comuni.json</code> — indice completo: codice ISTAT, nome, provincia, regione, popolazione.</p>
<p><code>GET /api/v1/comuni/{codice_istat}.json</code> — scheda completa di un comune.</p>
<pre>curl https://daticomuni.it/api/v1/comuni/058091.json</pre>
<h2>Esempio di risposta</h2>
<pre>{
  "codice_istat": "058091",
  "nome": "Roma",
  "nome_provincia": "Roma",
  "sigla_provincia": "RM",
  "nome_regione": "Lazio",
  "popolazione": 2747290,
  "superficie": 1288.19,
  "latitudine": 41.8853,
  "longitudine": 12.4608,
  "codice_catastale": "H501",
  "pop_0_14": 324917,
  "pop_15_64": 1763502,
  "pop_65_plus": 658871
}</pre>
<h2>Per agenti AI e pipeline</h2>
<p>Specifica OpenAPI: <a href="/api/openapi.json">/api/openapi.json</a>. Per ricerca per nome, filtri per regione/provincia/popolazione e output pronto per dataset, usa l'Actor Apify <strong>Italian Municipalities Data (ISTAT)</strong> di davanzo_keoma: paghi solo i risultati restituiti.</p>
<p><a href="/">← DatiComuni.it</a></p>
</body></html>""")
print("API DOCS OK")

# --- Legal pages (real content, replaces home-clone fallbacks) ---
dist = pathlib.Path(os.environ["DIST"])
def legal_page(filename, title, body):
    (dist / filename).write_text(f"""<!doctype html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | DatiComuni.it</title>
<link rel="canonical" href="https://daticomuni.it/{filename}">
<style>body{{font-family:system-ui,sans-serif;max-width:820px;margin:40px auto;padding:0 20px;line-height:1.6;color:#1d2939}}a{{color:#1d4ed8}}</style>
</head><body><h1>{title}</h1>{body}
<p><a href="/">← DatiComuni.it</a></p></body></html>""")

legal_page("privacy.html", "Privacy policy", """
<p>DatiComuni.it è un sito statico di dati aperti sui comuni italiani, gestito da Keoma Davanzo (Jesolo, VE). Contatto: <a href="mailto:keomadavanzo@gmail.com">keomadavanzo@gmail.com</a>.</p>
<p>Il sito non richiede registrazione e non raccoglie dati personali tramite moduli. L'hosting su Cloudflare Pages può registrare log tecnici (indirizzo IP, user agent, pagine richieste) per sicurezza e funzionamento, secondo le policy di Cloudflare.</p>
<p>Le pagine dei comuni caricano le previsioni meteo dal browser dell'utente verso Open-Meteo (api.open-meteo.com), che riceve l'indirizzo IP del visitatore e le coordinate del comune visualizzato.</p>
<p>Al momento non sono attivi strumenti di analytics né pubblicità di terze parti. Se verranno attivati, questa informativa e la cookie policy saranno aggiornate prima dell'attivazione.</p>
<p>Per esercitare i diritti previsti dal GDPR (accesso, cancellazione, opposizione) scrivi all'indirizzo di contatto.</p>""")
legal_page("cookie.html", "Cookie policy", """
<p>DatiComuni.it non utilizza cookie di profilazione o di terze parti. Eventuali cookie tecnici possono essere impostati dall'infrastruttura Cloudflare per sicurezza e distribuzione dei contenuti.</p>
<p>Se in futuro verranno introdotti analytics o pubblicità, saranno attivati solo previo consenso e questa pagina elencherà i cookie utilizzati.</p>""")
legal_page("terms.html", "Termini di utilizzo", """
<p>I dati pubblicati provengono da ISTAT (elenco comuni al 01/01/2026, popolazione POSAS al 1/1/2025) e sono distribuiti con licenza CC BY 4.0 con attribuzione della fonte.</p>
<p>Il sito e l'API statica sono forniti "così come sono", senza garanzia di accuratezza o continuità. Per usi ufficiali fai riferimento alle fonti ISTAT originali.</p>
<p>L'accesso automatizzato all'API statica è consentito entro limiti di uso corretto; per ricerca, filtri e output in blocco è disponibile l'Actor Apify "Italian Municipalities Data (ISTAT)".</p>""")
legal_page("contact.html", "Contatti", """
<p>Per segnalazioni su dati, API o collaborazioni: <a href="mailto:keomadavanzo@gmail.com">keomadavanzo@gmail.com</a>.</p>""")
legal_page("note-legali.html", "Note legali", """
<p>DatiComuni.it è un progetto indipendente di Keoma Davanzo e non è affiliato a ISTAT, ai comuni o ad altre amministrazioni pubbliche. I nomi e i codici dei comuni sono dati pubblici.</p>
<p>Fonte dati: ISTAT, licenza CC BY 4.0. Meteo: Open-Meteo.</p>""")
legal_page("licenza.html", "Licenza dati", """
<p>I dati ISTAT ripubblicati su DatiComuni.it e nella sua API sono disponibili con licenza <a href="https://creativecommons.org/licenses/by/4.0/deed.it">Creative Commons Attribuzione 4.0 (CC BY 4.0)</a>: puoi riutilizzarli citando la fonte ISTAT.</p>""")
legal_page("partner.html", "Partner", """
<p>Per integrazioni dati, spazi informativi o collaborazioni sul progetto DatiComuni.it scrivi a <a href="mailto:keomadavanzo@gmail.com">keomadavanzo@gmail.com</a>.</p>""")
(dist / "api.html").write_text('<!doctype html><html lang="it"><head><meta charset="utf-8"><title>API | DatiComuni.it</title><link rel="canonical" href="https://daticomuni.it/api/"><meta http-equiv="refresh" content="0; url=/api/"></head><body><p><a href="/api/">Documentazione API DatiComuni.it</a></p></body></html>')
conf = dist / "confronta"; conf.mkdir(exist_ok=True)
(conf / "index.html").write_text("""<!DOCTYPE html><html lang=it><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Confronta comuni italiani | DatiComuni.it</title></head><body style='font-family:system-ui;max-width:1000px;margin:2rem auto;padding:1rem'><h1>Confronta fino a quattro comuni</h1><p>Inserisci i codici ISTAT separati da virgola (es. 027019,058091).</p><input id=codes size=40><button onclick=go()>Confronta</button><div id=out></div><script>
const q=new URLSearchParams(location.search); if(q.get('a'))document.getElementById('codes').value=q.get('a');
async function go(){const codes=document.getElementById('codes').value.split(',').map(s=>s.trim()).filter(Boolean).slice(0,4);
const rows=await Promise.all(codes.map(async c=>{const r=await fetch('/api/v1/comuni/'+c+'.json');return r.ok?await r.json():null}));
const fields=[['nome','Comune'],['popolazione','Abitanti'],['reddito_medio','Reddito medio €'],['ftth_pct','FTTH %'],['omi_medio','OMI mediano €/m²'],['eta_media','Età media'],['stranieri','Stranieri'],['differenziata_pct','Differenziata %'],['sindaco','Sindaco']];
let h='<table border=1 cellpadding=8 style=border-collapse:collapse;margin-top:1rem>';
for(const [k,label] of fields){h+='<tr><th align=left>'+label+'</th>'+rows.map(r=>'<td>'+(r&&r[k]!=null?r[k]:'—')+'</td>').join('')+'</tr>'}
document.getElementById('out').innerHTML=h+'</table>'}
if(q.get('a'))go();
</script></body></html>""", encoding="utf-8")
mappa = dist / "mappa"; mappa.mkdir(exist_ok=True)
pts = [[r["codice_istat"], r["nome"], __import__("re").sub(r"[^a-z0-9]+","-",__import__("unicodedata").normalize("NFKD",r["nome"].lower()).encode("ascii","ignore").decode()).strip("-"), round(r["latitudine"],3), round(r["longitudine"],3), r.get("popolazione"), r.get("ftth_pct")] for r in rows if r.get("latitudine")]
(mappa / "punti.json").write_text(json.dumps(pts, ensure_ascii=False, separators=(",",":")), encoding="utf-8")
(mappa / "index.html").write_text("""<!DOCTYPE html><html lang=it><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Mappa dei comuni italiani | DatiComuni.it</title></head>
<body style='font-family:system-ui;max-width:1100px;margin:1rem auto;padding:1rem'><h1>Mappa dei 7.896 comuni italiani</h1>
<p>Ogni punto è un comune. Colore: copertura fibra FTTH AGCOM (verde alta, rosso bassa). Clicca un punto per aprire la scheda.</p>
<canvas id=m width=1000 height=900 style='width:100%;background:#f8fafc;border-radius:12px'></canvas><p id=info></p><script>
fetch('punti.json').then(r=>r.json()).then(pts=>{const c=document.getElementById('m'),x=c.getContext('2d');
const proj=p=>[30+(p[4]-6.5)*82,860-(p[3]-35.3)*74];
for(const p of pts){const [px,py]=proj(p);const f=p[6]==null?50:p[6];
x.fillStyle=f>80?'#0f766e':f>50?'#65a30d':f>25?'#d97706':'#dc2626';
x.beginPath();x.arc(px,py,Math.max(1.6,Math.sqrt(p[5]||100)/90),0,7);x.fill()}
c.onclick=e=>{const r=c.getBoundingClientRect(),mx=(e.clientX-r.left)*1000/r.width,my=(e.clientY-r.top)*900/r.height;
let best=null,bd=1e9;for(const p of pts){const [px,py]=proj(p),d=(px-mx)**2+(py-my)**2;if(d<bd){bd=d;best=p}}
if(best&&bd<900){document.getElementById('info').innerHTML='<a href="/comuni/'+best[2]+'-'+best[0]+'/">'+best[1]+'</a> — '+best[5]+' abitanti, FTTH '+best[6]+'% (codice '+best[0]+')'}}});
</script></body></html>""", encoding="utf-8")
print("LEGAL OK")
