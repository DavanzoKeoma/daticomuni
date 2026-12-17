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
<meta name="description" content="API JSON gratuita per tutti i 7.894 comuni italiani: codice ISTAT, popolazione, superficie, coordinate, codice catastale. Dati ISTAT CC BY 4.0, nessuna chiave richiesta.">
<link rel="canonical" href="https://daticomuni.it/api/">
<style>body{font-family:system-ui,sans-serif;max-width:860px;margin:40px auto;padding:0 20px;line-height:1.55;color:#1d2939}code{background:#eef4ff;padding:2px 6px;border-radius:6px}pre{background:#0b4a6f;color:#fff;padding:14px;border-radius:10px;overflow:auto}a{color:#1d4ed8}</style>
</head><body>
<h1>API DatiComuni.it</h1>
<p>API JSON statica e gratuita per tutti i <strong>7.894 comuni italiani</strong>. Dati ISTAT (elenco comuni 01/01/2026, popolazione POSAS 1/1/2025), licenza CC BY 4.0. Nessuna chiave, nessun rate limit applicativo: i file sono serviti da CDN.</p>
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
(conf / "index.html").write_text("""<!DOCTYPE html><html lang=it><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Confronta comuni italiani | DatiComuni.it</title></head><body style='font-family:system-ui;max-width:1000px;margin:2rem auto;padding:1rem;line-height:1.6'><p><a href="/">DatiComuni.it</a> · <a href="/mappa/">Mappa</a> · <a href="/classifiche/">Classifiche</a> · <a href="/chiedi/">Chiedi ai dati</a></p><h1>Confronta fino a quattro comuni</h1><p>Inserisci i codici ISTAT separati da virgola (es. 027019,058091).</p><input id=codes size=40><button onclick=go()>Confronta</button><div id=out></div><script>
const q=new URLSearchParams(location.search); if(q.get('a'))document.getElementById('codes').value=q.get('a');
async function go(){const codes=document.getElementById('codes').value.split(',').map(s=>s.trim()).filter(Boolean).slice(0,4);
const rows=await Promise.all(codes.map(async c=>{const r=await fetch('/api/v1/comuni/'+c+'.json');return r.ok?await r.json():null}));
const fields=[['nome','Comune'],['popolazione','Abitanti'],['reddito_medio','Reddito medio €'],['ftth_pct','FTTH %'],['omi_medio','OMI mediano €/m²'],['eta_media','Età media'],['stranieri','Stranieri'],['differenziata_pct','Differenziata %'],['sindaco','Sindaco']];
let h='<table border=1 cellpadding=8 style=border-collapse:collapse;margin-top:1rem>';
for(const [k,label] of fields){h+='<tr><th align=left>'+label+'</th>'+rows.map(r=>'<td>'+(r&&r[k]!=null?(typeof r[k]==='number'?r[k].toLocaleString('it-IT'):r[k]):'—')+'</td>').join('')+'</tr>'}
document.getElementById('out').innerHTML=h+'</table>'}
if(q.get('a'))go();
</script></body></html>""", encoding="utf-8")
mappa = dist / "mappa"; mappa.mkdir(exist_ok=True)
pts = [[r["codice_istat"], r["nome"], __import__("re").sub(r"[^a-z0-9]+","-",__import__("unicodedata").normalize("NFKD",r["nome"].lower()).encode("ascii","ignore").decode()).strip("-"), round(r["latitudine"],3), round(r["longitudine"],3), r.get("popolazione"), r.get("ftth_pct"), r.get("reddito_medio"), r.get("eta_media"), r.get("omi_medio"), r.get("sigla_provincia")] for r in rows if r.get("latitudine")]
(mappa / "punti.json").write_text(json.dumps(pts, ensure_ascii=False, separators=(",",":")), encoding="utf-8")
(mappa / "index.html").write_text('<!DOCTYPE html><html lang=it><head><meta charset=utf-8><meta name=viewport content=\'width=device-width,initial-scale=1\'>\n<title>Mappa dei comuni italiani: reddito, fibra, popolazione | DatiComuni.it</title>\n<style>body{font-family:system-ui;margin:0;background:#0b1f3a;color:#e2e8f0}header{padding:1rem}h1{margin:.2rem 0}\n.bar{display:flex;gap:.5rem;flex-wrap:wrap;padding:0 1rem 1rem}button,input{padding:.6rem 1rem;border-radius:999px;border:1px solid #334155;background:#13294b;color:#e2e8f0;font-size:1rem}\nbutton.on{background:#5eead4;color:#0b1f3a;font-weight:700}canvas{width:100%;display:block;background:#f8fafc}\n#info{padding:1rem;font-size:1.05rem}#info a{color:#5eead4}ol{padding:0 2rem 2rem}ol a{color:#5eead4}</style></head>\n<body><header><h1>Esplora i 7.894 comuni</h1><p>Confini ISTAT 2026. Scegli il dato, cerca un comune, tocca un\'area per aprire la scheda.</p></header>\n<div class=bar>\n<button data-m=7 class=on>Reddito medio</button><button data-m=6>Fibra FTTH</button><button data-m=5>Abitanti</button><button data-m=8>Età media</button><button data-m=9>Prezzi case OMI</button>\n<input id=q placeholder="Cerca comune…" list=dl><datalist id=dl></datalist>\n</div>\n<p id=legenda style="padding:0 1rem">Legenda: verde scuro = valore alto · verde pallido = valore basso · grigio = dato mancante</p><canvas id=m width=1100 height=950></canvas><div id=info></div><h2 style="padding:0 1rem">Classifica</h2><ol id=rank></ol>\n<script src="topojson-client.min.js"></script><script>\nlet pts=[],feats=[],metric=7,byCode={};\nconst labels={5:\'abitanti\',6:\'% FTTH\',7:\'€ reddito medio\',8:\'anni età media\',9:\'€/m² OMI\'};\nPromise.all([fetch(\'punti.json\').then(r=>r.json()),fetch(\'confini.topo.json\').then(r=>r.json())]).then(([p,t])=>{\npts=p;pts.forEach(x=>byCode[x[0]]=x);\ndocument.getElementById(\'dl\').innerHTML=pts.map(x=>`<option value="${x[1]}">`).join(\'\');\nconst obj=Object.values(t.objects)[0];feats=topojson.feature(t,obj).features;draw();rank();const cc=new URLSearchParams(location.search).get(\'c\');\nif(cc&&byCode[cc]){const p=byCode[cc];\ndocument.getElementById(\'info\').innerHTML=\'<strong>\'+p[1]+\'</strong> evidenziato — \'+Number(p[5]).toLocaleString(\'it-IT\')+\' abitanti\';\nconst c=document.getElementById(\'m\'),x=c.getContext(\'2d\');const [px,py]=proj(p[4],p[3]);\nx.strokeStyle=\'#dc2626\';x.lineWidth=4;x.beginPath();x.arc(px,py,26,0,7);x.stroke();\nx.fillStyle=\'#dc2626\';x.font=\'bold 30px system-ui\';x.fillText(p[1],Math.min(px+34,900),py-20);\nc.scrollIntoView()}});\nfunction proj(lon,lat){return [10+(lon-6.5)*84,930-(lat-35.2)*76]}\nfunction color(v,vals){if(v==null)return \'#cbd5e1\';const s=[...vals].sort((a,b)=>a-b);\nconst q=s[Math.floor(s.length*.9)],lo=s[Math.floor(s.length*.1)];\nlet t=Math.max(0,Math.min(1,(v-lo)/(q-lo||1)));\nreturn `rgb(${Math.round(220-190*t)},${Math.round(240-110*t)},${Math.round(220-160*t)})`}\nfunction draw(){const c=document.getElementById(\'m\'),x=c.getContext(\'2d\');x.clearRect(0,0,1100,950);\nconst vals=pts.map(p=>p[metric]).filter(v=>v!=null);const _s=[...vals].sort((a,b)=>a-b);document.getElementById(\'legenda\').textContent=\'Legenda (verde pallido→scuro): da \'+Number(_s[Math.floor(_s.length*.1)]).toLocaleString(\'it-IT\')+\' a \'+Number(_s[Math.floor(_s.length*.9)]).toLocaleString(\'it-IT\')+\' \'+labels[metric]+\' (10-90 percentile) · grigio = dato mancante\';\nfor(const f of feats){const p=byCode[f.properties.c];x.fillStyle=color(p?p[metric]:null,vals);\nx.strokeStyle=\'rgba(255,255,255,.5)\';x.lineWidth=.4;\nconst polys=f.geometry.type===\'Polygon\'?[f.geometry.coordinates]:f.geometry.coordinates;\nfor(const poly of polys)for(const ring of poly){x.beginPath();\nring.forEach((pt,i)=>{const [px,py]=proj(pt[0],pt[1]);i?x.lineTo(px,py):x.moveTo(px,py)});\nx.closePath();x.fill();x.stroke()}}}\nfunction rank(){const top=[...pts].filter(p=>p[metric]!=null).sort((a,b)=>b[metric]-a[metric]).slice(0,10);\ndocument.getElementById(\'rank\').innerHTML=top.map(p=>`<li><a href="/comuni/${p[2]}-${p[0]}/">${p[1]}</a> — ${Number(p[metric]).toLocaleString(\'it-IT\')} ${labels[metric]}</li>`).join(\'\')}\ndocument.querySelectorAll(\'button[data-m]\').forEach(b=>b.onclick=()=>{metric=+b.dataset.m;\ndocument.querySelectorAll(\'button\').forEach(x=>x.classList.remove(\'on\'));b.classList.add(\'on\');draw();rank()});\ndocument.getElementById(\'q\').onchange=e=>{const p=pts.find(x=>x[1].toLowerCase()===e.target.value.toLowerCase());\nif(p)location.href=`/comuni/${p[2]}-${p[0]}/`};\ndocument.getElementById(\'m\').onclick=e=>{const r=e.target.getBoundingClientRect();\nconst mx=(e.clientX-r.left)*1100/r.width,my=(e.clientY-r.top)*950/r.height;\nlet best=null,bd=1e18;for(const p of pts){const [px,py]=proj(p[4],p[3]),d=(px-mx)**2+(py-my)**2;if(d<bd){bd=d;best=p}}\nif(best)document.getElementById(\'info\').innerHTML=`<a href="/comuni/${best[2]}-${best[0]}/"><strong>${best[1]}</strong></a> — ${Number(best[metric]).toLocaleString(\'it-IT\')} ${labels[metric]} · ${Number(best[5]).toLocaleString(\'it-IT\')} abitanti`};\n</script></body></html>\n', encoding="utf-8")
import shutil
shutil.copy(base/"data"/"confini.topo.json", mappa/"confini.topo.json")
shutil.copy(base/"data"/"topojson-client.min.js", mappa/"topojson-client.min.js")

# --- Rivoluzione: classifiche statiche, fonti, chiedi ---
import re as _re, unicodedata as _ud
def _slug(n): return _re.sub(r"[^a-z0-9]+","-",_ud.normalize("NFKD",n.lower()).encode("ascii","ignore").decode()).strip("-")
def _fmt(v): return f"{v:,.0f}".replace(",",".") if isinstance(v,(int,float)) else str(v)
IND=[("reddito-medio","Reddito medio dichiarato","reddito_medio","€","MEF, anno d'imposta 2024"),
("fibra-ftth","Copertura fibra FTTH","ftth_pct","%","AGCOM Broadband Map, 30/09/2026"),
("abitanti","Abitanti","popolazione","","ISTAT POSAS 1/1/2026 (stima)"),
("eta-media","Età media","eta_media","anni","ISTAT POSAS 1/1/2026 (stima)"),
("prezzi-case-omi","Prezzi case OMI (mediano)","omi_medio","€/m²","Agenzia Entrate OMI, 1° semestre 2026"),
("raccolta-differenziata","Raccolta differenziata","differenziata_pct","%","ISPRA via Cruscotto Italia AgID"),
("stranieri","Cittadini stranieri residenti","stranieri","","ISTAT STRASA 1/1/2026 (stima)")]
cls=dist/"classifiche"; cls.mkdir(exist_ok=True)
links=""
for slug,nome,key,unit,fonte in IND:
    vals=sorted([r for r in rows if r.get(key) is not None],key=lambda r:-r[key])
    def table(part):
        return "<ol>"+"".join(f'<li><a href="/comuni/{_slug(r["nome"])}-{r["codice_istat"]}/">{r["nome"]}</a> ({r["sigla_provincia"]}) — {_fmt(r[key])} {unit}</li>' for r in part)+"</ol>"
    d=cls/slug; d.mkdir(exist_ok=True)
    (d/"index.html").write_text(f"""<!DOCTYPE html><html lang=it><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>
<title>{nome}: classifica dei comuni italiani | DatiComuni.it</title>
<meta name=description content="Classifica {nome.lower()} dei 7.894 comuni italiani. Fonte: {fonte}.">
<style>body{{font-family:system-ui;max-width:900px;margin:2rem auto;padding:1rem;line-height:1.6}}a{{color:#0f766e}}</style></head>
<body><p><a href="/">DatiComuni.it</a> · <a href="/classifiche/">Classifiche</a> · <a href="/mappa/">Mappa</a></p>
<h1>{nome}: i comuni italiani in classifica</h1><p>Fonte: {fonte}. Dati aperti ufficiali, elaborazione DatiComuni.it. Attenzione: nei comuni piccolissimi le medie sono volatili.</p>
<h2>I primi 100</h2>{table(vals[:100])}<h2>Gli ultimi 20</h2>{table(vals[-20:][::-1])}
<p><a href="/api/v1/comuni.json">Dataset completo JSON</a> · <a href="/fonti/">Fonti e licenze</a></p></body></html>""",encoding="utf-8")
    links+=f'<li><a href="/classifiche/{slug}/">{nome}</a> — {fonte}</li>'
(cls/"index.html").write_text(f"""<!DOCTYPE html><html lang=it><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>
<title>Classifiche dei comuni italiani | DatiComuni.it</title><style>body{{font-family:system-ui;max-width:900px;margin:2rem auto;padding:1rem;line-height:1.7}}a{{color:#0f766e}}</style></head>
<body><p><a href="/">DatiComuni.it</a> · <a href="/mappa/">Mappa</a> · <a href="/confronta/">Confronta</a> · <a href="/chiedi/">Chiedi ai dati</a></p>
<h1>Classifiche dei comuni italiani</h1><ul>{links}</ul></body></html>""",encoding="utf-8")
fonti=dist/"fonti"; fonti.mkdir(exist_ok=True)
(fonti/"index.html").write_text("""<!DOCTYPE html><html lang=it><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>
<title>Fonti e licenze | DatiComuni.it</title><style>body{font-family:system-ui;max-width:900px;margin:2rem auto;padding:1rem;line-height:1.7}a{color:#0f766e}</style></head>
<body><p><a href="/">DatiComuni.it</a></p><h1>Fonti e licenze</h1>
<p>Ogni numero ha fonte, periodo e licenza. Sito indipendente, non affiliato agli enti citati.</p><ul>
<li><strong>ISTAT</strong> — popolazione POSAS/STRASA 1/1/2026 (stima), elenco comuni, confini 2026. CC BY 4.0.</li>
<li><strong>MEF Dipartimento delle Finanze</strong> — redditi IRPEF comunali, anno d'imposta 2024. Open data.</li>
<li><strong>Agenzia delle Entrate – OMI</strong> — quotazioni immobiliari 1° semestre 2026. CC BY 4.0.</li>
<li><strong>AGCOM Broadband Map</strong> — copertura FTTH 30/09/2026, via Cruscotto Italia AgID. CC BY 4.0.</li>
<li><strong>IndicePA / AgID</strong> — sindaco, PEC, CAP, sito istituzionale. CC BY 4.0.</li>
<li><strong>Ministero dell'Interno DAIT</strong> — sindaci in carica, data elezione, liste (24/08/2026).</li>
<li><strong>ISPRA, MIUR, ASIA, Ministero Salute</strong> via Cruscotto Italia AgID — suolo, rifiuti, scuole, imprese, farmacie.</li>
<li><strong>Open-Meteo</strong> — meteo e altitudine da modello digitale del terreno.</li></ul>
<p>Elaborazioni nostre: percentili, comuni simili/vicini, classifiche, cartoline. Citare DatiComuni.it e la fonte originale.</p></body></html>""",encoding="utf-8")
chiedi=dist/"chiedi"; chiedi.mkdir(exist_ok=True)
(chiedi/"index.html").write_text("""<!DOCTYPE html><html lang=it><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>
<title>Chiedi ai dati | DatiComuni.it</title><style>body{font-family:system-ui;max-width:900px;margin:2rem auto;padding:1rem;line-height:1.7}a{color:#0f766e}input,button{padding:.7rem 1rem;font-size:1rem;border-radius:999px}</style></head>
<body><p><a href="/">DatiComuni.it</a> · <a href="/mappa/">Mappa</a> · <a href="/classifiche/">Classifiche</a></p>
<h1>Chiedi ai dati</h1><p>Esempi: «comuni con reddito sopra 30000», «fibra sopra 90», «abitanti sopra 100000», oppure il nome di un comune.</p>
<input id=q size=42 placeholder="La tua domanda"><button onclick=go()>Chiedi</button><div id=out aria-live=polite></div>
<script>
let pts=[];fetch('/mappa/punti.json').then(r=>r.json()).then(p=>pts=p);
const IND={reddito:[7,'€ reddito medio','MEF, anno d’imposta 2024'],fibra:[6,'% FTTH','AGCOM 30/09/2026'],ftth:[6,'% FTTH','AGCOM 30/09/2026'],abitanti:[5,'abitanti','ISTAT POSAS 1/1/2026'],popolazione:[5,'abitanti','ISTAT POSAS 1/1/2026'],eta:[8,'anni età media','ISTAT POSAS 1/1/2026'],case:[9,'€/m² OMI','OMI 1° semestre 2026'],omi:[9,'€/m² OMI','OMI 1° semestre 2026']};
function go(){const q=document.getElementById('q').value.toLowerCase();const out=document.getElementById('out');
const num=q.match(/(\d[\d.]*)/);const key=Object.keys(IND).find(k=>q.includes(k));
if(key&&num){const [i,label,fonte]=IND[key],th=+num[1].replace(/\./g,'');
const res=pts.filter(p=>p[i]!=null&&p[i]>=th).sort((a,b)=>b[i]-a[i]).slice(0,20);
out.innerHTML='<p>'+res.length+' comuni · Fonte: '+fonte+'</p><ol>'+res.map(p=>'<li><a href="/comuni/'+p[2]+'-'+p[0]+'/">'+p[1]+'</a> ('+(p[10]||'')+') — '+Number(p[i]).toLocaleString('it-IT')+' '+label+'</li>').join('')+'</ol>';return}
const p=pts.find(x=>x[1].toLowerCase()===q.trim());
out.innerHTML=p?'<p><a href="/comuni/'+p[2]+'-'+p[0]+'/">'+p[1]+'</a> ('+(p[10]||'')+') — '+Number(p[5]).toLocaleString('it-IT')+' abitanti, FTTH '+p[6]+'%, reddito '+Number(p[7]).toLocaleString('it-IT')+' €</p>':'<p>Non ho capito. Prova con un indicatore e una soglia, o un nome di comune.</p>'}
</script></body></html>""",encoding="utf-8")
print("RIVOLUZIONE OK")


# sitemap extra pages
_sm=dist/"sitemap-extra.xml"
_urls=["/mappa/","/classifiche/","/confronta/","/chiedi/","/fonti/","/dataset/"]+[f"/classifiche/{s}/" for s,_,_,_,_ in IND]
_sm.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f"<url><loc>https://daticomuni.it{u}</loc></url>" for u in _urls)+"</urlset>",encoding="utf-8")
print("SITEMAP EXTRA OK")


# dataset CSV scaricabile
import csv as _csv, io as _io
_buf=_io.StringIO(); _w=_csv.writer(_buf,delimiter=";")
_cols=["codice_istat","nome","sigla_provincia","nome_regione","popolazione","reddito_medio","ftth_pct","omi_medio","eta_media","stranieri","differenziata_pct","sindaco"]
_w.writerow(_cols)
for r in rows: _w.writerow([r.get(c) for c in _cols])
(dist/"dataset-comuni.csv").write_text("\ufeff"+_buf.getvalue(),encoding="utf-8")
print("CSV OK")


_ds=dist/"dataset"; _ds.mkdir(exist_ok=True)
(_ds/"index.html").write_text("""<!DOCTYPE html><html lang=it><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>
<title>Dataset comuni italiani CSV | DatiComuni.it</title>
<meta name=description content="Dataset aperto dei 7.894 comuni italiani in CSV: popolazione, reddito, fibra FTTH, prezzi case OMI, età, stranieri, differenziata, sindaco. Fonti ufficiali, CC BY 4.0.">
<link rel=canonical href="https://daticomuni.it/dataset/">
<style>body{font-family:system-ui;max-width:900px;margin:2rem auto;padding:1rem;line-height:1.7}a{color:#0f766e}.btn{display:inline-block;background:#0f766e;color:#fff;padding:.8rem 1.4rem;border-radius:999px;text-decoration:none;font-weight:700}</style></head>
<body><p><a href="/">DatiComuni.it</a> · <a href="/api/">API</a> · <a href="/fonti/">Fonti</a> · <a href="/classifiche/">Classifiche</a></p>
<h1>Dataset dei comuni italiani</h1>
<p>7.894 comuni, 12 colonne, fonti ufficiali aperte. Licenza CC BY 4.0: citare DatiComuni.it e la fonte originale.</p>
<p><a class=btn href="/dataset-comuni.csv">Scarica il CSV</a> 652 KB, separatore punto e virgola, UTF-8. Colonne: codice_istat, nome, sigla_provincia, nome_regione, popolazione, reddito_medio, ftth_pct, omi_medio, eta_media, stranieri, differenziata_pct, sindaco.</p>
<ul><li>Popolazione, età media, stranieri — ISTAT POSAS/STRASA 1/1/2026, copertura 7.894</li>
<li>Reddito medio — MEF anno d'imposta 2024, copertura 7.894</li>
<li>Fibra FTTH — AGCOM 30/09/2026, copertura 7.895</li>
<li>Prezzi case OMI — Agenzia Entrate 1° semestre 2026, copertura 7.867</li>
<li>Raccolta differenziata — ISPRA 2024, copertura 7.825 su 7.894</li>
<li>Sindaco — IndicePA aggiornato 2026, copertura 7.892 su 7.894</li></ul>
<p>Per integrazioni: <a href="/api/">API JSON</a> e <a href="/api/openapi.json">OpenAPI</a>.</p></body></html>""",encoding="utf-8")
print("DATASET PAGE OK")

print("LEGAL OK")
