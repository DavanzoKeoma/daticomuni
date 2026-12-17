#!/usr/bin/env python3
import argparse
import html
import json
import os
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

import sqlite3

PUBLIC_BASE = os.getenv("DIST", str(Path(__file__).parent / "dist"))
SITE_URL = os.getenv("SITE_URL", "https://daticomuni.it")
PREVIEW = os.getenv("PREVIEW", "1") == "1"
GA_MEASUREMENT_ID = os.getenv("GA_MEASUREMENT_ID", "")
CONSENT_STORAGE_KEY = "dc_consent_v2"

# Monetizzazione AdSense - configura le variabili in /etc/daticomuni/api.env
ADSENSE_CLIENT = os.getenv("ADSENSE_CLIENT", "")
ADSENSE_SLOT_UTILITY = os.getenv("ADSENSE_SLOT_UTILITY", "")
ADSENSE_SLOT_TELECOM = os.getenv("ADSENSE_SLOT_TELECOM", "")
ADSENSE_SLOT_INLINE_METEO = os.getenv("ADSENSE_SLOT_INLINE_METEO", "")
ADSENSE_SLOT_FOOTER = os.getenv("ADSENSE_SLOT_FOOTER", "")


def slugify(name: str) -> str:
    normalized = unicodedata.normalize("NFKD", (name or "").strip().lower())
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9\s-]", "", ascii_text)
    slug = re.sub(r"[\s-]+", "-", slug).strip("-")
    return slug or "comune"


def format_int(value) -> str:
    if value is None:
        return "N/D"
    return f"{int(value):,}".replace(",", ".")


def format_float(value, decimals: int = 2) -> str:
    if value is None:
        return "N/D"
    return f"{float(value):.{decimals}f}".replace(".", ",")


def format_date_it(value) -> str:
    try:
        return datetime.fromisoformat(str(value)).strftime("%d/%m/%Y")
    except Exception:
        return str(value)[:10]


def esc(value) -> str:
    return html.escape(str(value if value is not None else "N/D"))


def city_slug(c: Dict) -> str:
    return f"{slugify(c['nome'])}-{c['codice_istat']}"


def comune_rel_url(slug: str) -> str:
    return f"/comuni/{slug}/"


def comune_abs_url(slug: str) -> str:
    return f"{SITE_URL}{comune_rel_url(slug)}"


def score_badge(score: float) -> str:
    if score >= 80:
        return "eccellente"
    if score >= 60:
        return "buono"
    if score >= 40:
        return "sufficiente"
    return "parziale"


def adsense_slot(slot_id: str) -> str:
    if not ADSENSE_CLIENT or not slot_id:
        return ""
    return (
        '<div class="ad-slot ad-active">'
        f'<ins class="adsbygoogle" style="display:block" data-ad-client="{ADSENSE_CLIENT}" '
        f'data-ad-slot="{slot_id}" data-ad-format="auto" data-full-width-responsive="true"></ins>'
        "</div>"
    )


def get_db():
    conn = sqlite3.connect(Path(__file__).parent / "daticomuni.sqlite")
    conn.row_factory = sqlite3.Row
    return conn


def render_tracking_head() -> str:
    return f"""
  <meta name=\"google-adsense-account\" content=\"{ADSENSE_CLIENT}\">\n""" if ADSENSE_CLIENT else ""


def render_head_contract(title: str, description: str, canonical: str, og_type: str, json_ld_payload: Dict) -> str:
    json_ld = json.dumps(json_ld_payload, ensure_ascii=False, separators=(",", ":"))
    return f"""  <meta charset=\"utf-8\">
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">
  <title>{esc(title)}</title>
  <meta name=\"description\" content=\"{esc(description)}\">
  <link rel=\"canonical\" href=\"{esc(canonical)}\">
  <meta name=\"robots\" content=\"{'noindex,nofollow' if PREVIEW else 'index,follow'}\">
  <meta property=\"og:title\" content=\"{esc(title)}\">
  <meta property=\"og:description\" content=\"{esc(description)}\">
  <meta property=\"og:type\" content=\"{esc(og_type)}\">
  <meta property=\"og:url\" content=\"{esc(canonical)}\">
  <meta name=\"twitter:card\" content=\"summary_large_image\">
  <meta name=\"twitter:title\" content=\"{esc(title)}\">
  <meta name=\"twitter:description\" content=\"{esc(description)}\">
  {render_tracking_head()}{('<script async src=\"https://www.googletagmanager.com/gtag/js?id=' + GA_MEASUREMENT_ID + '\"></script>') if GA_MEASUREMENT_ID else ''}
  <script type=\"application/ld+json\">{json_ld}</script>
"""


def render_footer(update_fallback: str) -> str:
    return f"""
<div class=\"api-strip\">
  <p class=\"api-strip-text\"><strong>API daticomuni.it</strong> - accesso programmativo ai comuni italiani con dati istituzionali, demografici, geografici e fiscali.</p>
  <a href=\"/api/v1/comuni.json\" class=\"api-strip-cta\">API comuni</a>
</div>
<footer class=\"dc-footer\">
  <div class=\"footer-grid\">
    <div class=\"footer-brand\">
      <a href=\"/\" class=\"footer-logo\">daticomuni<span class=\"dot\">.it</span></a>
      <p class=\"footer-brand-desc\">Dati pubblici su tutti i comuni italiani: popolazione, territorio, servizi, elezioni e prezzi, con le fonti sempre indicate.</p>
      <div class=\"transparency\">
        <div class=\"transparency-row\">Aggiornamento: <span data-dc-updated>{esc(update_fallback)}</span></div>
        <div class=\"transparency-row\">Fonti: <a href=\"/fonti/\">dati pubblici ufficiali</a></div>
        <div class=\"transparency-row\">Licenza: <a href=\"/licenza.html\">CC BY 4.0</a></div>
      </div>
    </div>

    <div class=\"footer-col\">
      <p class=\"footer-col-title\">Esplora</p>
      <ul class=\"footer-links\">
        <li><a href=\"/comuni/\">Tutti i comuni</a></li>
        <li><a href=\"/regioni/\">Regioni</a></li>
        <li><a href=\"/province/\">Province</a></li>
        <li><a href=\"/mappa/\">Mappa coropletica</a></li><li><a href=\"/classifiche/\">Classifiche</a></li><li><a href=\"/confronta/\">Confronta comuni</a></li><li><a href=\"/chiedi/\">Chiedi ai dati</a></li><li><a href=\"/fonti/\">Fonti e licenze</a></li>
        <li><a href=\"/sitemap.xml\">Sitemap</a></li>
      </ul>
    </div>

    <div class=\"footer-col\">
      <p class=\"footer-col-title\">Risorse</p>
      <ul class=\"footer-links\">
        <li><a href=\"/api/\">API pubblica</a></li>
        <li><a href=\"/api/\">Documentazione API</a></li>
        <li><a href=\"/api/openapi.json\">OpenAPI spec</a></li>
        <li><a href=\"/api/v1/comuni.json\">Indice API comuni</a></li>
      </ul>
    </div>

    <div class=\"footer-col\">
      <p class=\"footer-col-title\">Note legali</p>
      <ul class=\"footer-links\">
        <li><a href=\"/privacy.html\">Privacy policy</a></li>
        <li><a href=\"/cookie.html\">Cookie policy</a></li>
        <li><a href=\"/terms.html\">Termini di utilizzo</a></li>
        <li><a href=\"/note-legali.html\">Note legali</a></li>
        <li><a href=\"/licenza.html\">Licenza dati</a></li>
        <li><a href=\"/partner.html\">Partner</a></li>
      </ul>
      <a href=\"mailto:keomadavanzo@gmail.com?subject=Richiesta%20spazio%20pubblicitario%20su%20daticomuni.it&body=Ciao%2C%0A%0ASono%20interessato%20ad%20uno%20spazio%20pubblicitario%20su%20daticomuni.it.%0A%0ADettagli%3A%0A-%20Tipo%20di%20spazio%20(home%20%2F%20pagine%20comuni%20%2F%20altro)%3A%20%0A-%20Periodo%20desiderato%3A%20%0A-%20Budget%20indicativo%3A%20%0A%0AGrazie\" class=\"adv-link\">Pubblicità su DatiComuni</a>
    </div>
  </div>

  <div class=\"footer-bottom\">
    <div class=\"footer-copy\">© 2024-2026 daticomuni.it - Tutti i diritti riservati.</div>
    <div class=\"footer-powered\">DatiComuni.it · Jesolo (VE)</div>
    <div class=\"footer-contacts\">
      <a href=\"mailto:keomadavanzo@gmail.com?subject=daticomuni.it\" class=\"contact-icon\" aria-label=\"Invia email\">Mail</a>
      <a href=\"https://wa.me/393335340885\" class=\"contact-icon\" target=\"_blank\" rel=\"noopener noreferrer\" aria-label=\"WhatsApp\">WhatsApp</a>
    </div>
  </div>
</footer>
"""


def render_shared_css() -> str:
    return """
  :root {
    --ink: #1d2939;
    --muted: #475467;
    --card: #ffffff;
    --line: #d0d5dd;
    --bg: #f8fafc;
    --brand: #155eef;
    --footer-bg: #0c1520;
    --footer-bg-mid: #111d2e;
    --footer-card: #162032;
    --footer-border: rgba(255,255,255,0.07);
    --footer-text: #c8d8e8;
    --footer-dim: #6b849e;
    --footer-head: #f0f6ff;
    --footer-accent: #38bdf8;
    --footer-accent2: #0ea5e9;
  }
  * { box-sizing:border-box; }
  svg,img,canvas { max-width:100%; height:auto; }
  body { overflow-x:hidden; }
  .section { overflow-wrap:break-word; }
  /* Design system 2026 */
  /* P0 mobile */
  [id]{scroll-margin-top:80px}
  a{text-decoration:none}a:hover{text-decoration:underline}
  .api-strip{background:#0b1f3a}.api-strip-text{color:#e2e8f0}.api-strip-text strong{color:#5eead4}
  .footer-links li{margin:.15rem 0}.footer-grid{gap:.8rem;padding:1.2rem 1rem}
  @media(max-width:640px){
   .site-header .inner{flex-wrap:nowrap;overflow-x:auto;padding:.5rem .8rem;scrollbar-width:none}
   .site-header .brand{font-size:1.05rem;white-space:nowrap}
   .site-header nav{flex-wrap:nowrap}.site-header nav a{white-space:nowrap;padding:.35rem .55rem;font-size:.88rem}
   .footer-grid{grid-template-columns:1fr 1fr}
  }

  body{font-size:17px;line-height:1.65;background:#f1f5f9}
  .site-header{position:sticky;top:0;z-index:50;background:#0b1f3a;color:#fff;box-shadow:0 2px 12px rgba(0,0,0,.25)}
  .site-header .inner{max-width:1100px;margin:auto;display:flex;flex-wrap:wrap;align-items:center;gap:.4rem 1rem;padding:.7rem 1rem}
  .site-header .brand{color:#5eead4;font-weight:800;font-size:1.25rem;text-decoration:none;margin-right:auto}
  .site-header nav{display:flex;flex-wrap:wrap;gap:.3rem}
  .site-header nav a{color:#e2e8f0;text-decoration:none;padding:.45rem .8rem;border-radius:999px;font-size:.95rem}
  .site-header nav a:hover{background:#164e63;color:#fff}
  main,.wrap,.container{max-width:1100px;margin:auto;padding:1rem}
  .section{background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:1.2rem;margin:1rem 0;box-shadow:0 1px 4px rgba(15,23,42,.06)}
  .section h2{color:#0b1f3a;margin-top:0;font-size:1.35rem}
  .section h3{color:#0f766e}
  a{color:#0f766e}
  button,.btn{display:inline-block;background:#0f766e;color:#fff;border:0;border-radius:999px;padding:.65rem 1.2rem;font-size:1rem;cursor:pointer;text-decoration:none;min-height:44px}
  button:hover,.btn:hover{background:#115e59}
  input,select{padding:.65rem 1rem;border:1px solid #cbd5e1;border-radius:999px;font-size:1rem;max-width:100%}
  table{width:100%;border-collapse:collapse}td,th{padding:.5rem;border-bottom:1px solid #e2e8f0;text-align:left}
  .dc-footer{background:#0b1f3a;color:#cbd5e1;margin-top:2rem}
  .dc-footer a{color:#5eead4}
  .footer-grid{max-width:1100px;margin:auto;display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:1.5rem;padding:2rem 1rem}
  .footer-links{list-style:none;padding:0}.footer-links li{margin:.4rem 0}
  .footer-bottom{max-width:1100px;margin:auto;padding:1rem;border-top:1px solid #1e3a5f;display:flex;flex-wrap:wrap;gap:1rem;justify-content:space-between}
  @media(max-width:640px){body{font-size:16px}.site-header nav a{padding:.35rem .6rem;font-size:.9rem}.section{padding:1rem;border-radius:12px}}

  body { margin:0; font-family:"Source Sans 3","Segoe UI",sans-serif; color:var(--ink); background:var(--bg); }
  a { color: var(--brand); }
  .ad-slot { margin: 14px 0; min-height: 0; }
  .ad-slot.ad-active { min-height: 90px; }
  .ad-slot.ad-empty { display: none; }

  .api-strip {
    background: rgba(56,189,248,0.08);
    border-top: 1px solid rgba(56,189,248,0.22);
    border-bottom: 1px solid rgba(56,189,248,0.22);
    padding: 14px 24px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
  }
  .api-strip-text { margin: 0; color: var(--footer-text); }
  .api-strip-text strong { color: var(--footer-accent); }
  .api-strip-cta {
    display: inline-flex;
    align-items: center;
    padding: 8px 16px;
    border-radius: 4px;
    text-decoration: none;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #ffffff;
    background: var(--footer-accent2);
    font-weight: 700;
    font-size: 12px;
  }

  .dc-footer { background: var(--footer-bg); padding: 48px 24px 0; color: var(--footer-text); }
  .footer-grid {
    max-width: 1120px;
    margin: 0 auto;
    display: grid;
    grid-template-columns: 1.6fr 1fr 1fr 1fr;
    gap: 32px;
    padding-bottom: 38px;
    border-bottom: 1px solid var(--footer-border);
  }
  .footer-logo { color: var(--footer-head); text-decoration:none; font-weight: 800; font-size: 22px; }
  .footer-logo .dot { color: var(--footer-accent); }
  .footer-brand-desc { color: var(--footer-dim); font-size: 13px; line-height: 1.7; max-width: 280px; }
  .transparency {
    background: var(--footer-card);
    border: 1px solid var(--footer-border);
    border-radius: 6px;
    padding: 12px 14px;
    margin-top: 14px;
    display: grid;
    gap: 6px;
  }
  .transparency-row { color: var(--footer-dim); font-size: 12px; }
  .transparency-row a { color: var(--footer-dim); text-decoration: none; }
  .transparency-row a:hover { color: var(--footer-accent); }

  .footer-col-title {
    margin: 0 0 16px;
    color: var(--footer-head);
    font-size: 11px;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    border-bottom: 1px solid var(--footer-border);
    padding-bottom: 8px;
  }
  .footer-links { list-style:none; margin:0; padding:0; display:grid; gap:9px; }
  .footer-links a { color: var(--footer-dim); text-decoration:none; font-size:13px; }
  .footer-links a:hover { color: var(--footer-text); }

  .adv-link {
    display:inline-flex;
    margin-top:14px;
    text-decoration:none;
    color: var(--footer-dim);
    border: 1px dashed var(--footer-border);
    border-radius: 5px;
    padding: 7px 11px;
    font-size: 12px;
  }

  .footer-bottom {
    max-width: 1120px;
    margin: 0 auto;
    padding: 20px 0 28px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
    flex-wrap: wrap;
  }
  .footer-copy, .footer-powered { color: var(--footer-dim); font-size: 12px; }
  .footer-contacts { display:flex; gap:10px; }
  .contact-icon {
    border: 1px solid var(--footer-border);
    border-radius: 6px;
    text-decoration:none;
    color: var(--footer-dim);
    padding: 8px 10px;
    font-size: 12px;
  }
  .contact-icon:hover { color: var(--footer-accent); border-color: var(--footer-accent); }

  .dc-consent {
    position: fixed;
    left: 16px;
    right: 16px;
    bottom: 16px;
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 12px;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.15);
    padding: 14px;
    z-index: 2000;
    display: none;
  }
  .dc-consent.show { display: block; }
  .dc-consent p { margin: 0 0 10px; color: #334155; font-size: 14px; }
  .dc-consent-actions { display: flex; gap: 8px; flex-wrap: wrap; }
  .dc-btn {
    border: 1px solid #155eef;
    background: #155eef;
    color: #ffffff;
    padding: 8px 12px;
    border-radius: 8px;
    cursor: pointer;
    font-size: 13px;
    font-weight: 600;
  }
  .dc-btn.secondary {
    background: #ffffff;
    color: #155eef;
  }

  @media (max-width: 980px) {
    .footer-grid { grid-template-columns: 1fr 1fr; }
  }
  @media (max-width: 680px) {
    .footer-grid { grid-template-columns: 1fr; }
  }
  /* P1 mobile: chip azioni/categorie, griglia schede, link correlati toccabili */
  body .action-row{display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.5rem}
  body .action-chip,body .cat-chip{display:inline-flex;align-items:center;min-height:44px;padding:.55rem 1rem;border-radius:999px;text-decoration:none;font-weight:600}
  body .action-chip{background:#0f766e;color:#fff;border:0;font-size:1rem;cursor:pointer}
  body .action-chip:hover{background:#115e59;text-decoration:none}
  body .cat-chip{background:#e7f0f8;color:#0b4a6f;border:1px solid #bdd7ea}
  body .cat-chip:hover{background:#d3e6f5;text-decoration:none}
  @media(max-width:640px){
   body .grid{grid-template-columns:1fr 1fr;gap:8px}
   body .stats{grid-template-columns:1fr 1fr;gap:8px}
   body .box,body .stat{padding:10px}
   body .action-chip{flex:1 1 44%;justify-content:center;text-align:center}
   body .link-cluster ul{list-style:none;margin:8px 0 0;padding:0;display:grid;gap:6px}
   body .link-cluster li a{display:block;padding:.6rem .8rem;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;text-decoration:none}
   body .footer-grid{grid-template-columns:1fr 1fr;gap:1rem;padding:1.2rem 1rem}
   body .footer-brand{grid-column:1/-1}
  }
  [id]{scroll-margin-top:150px!important}
  #cartolina svg{width:100%!important;height:auto!important}
  @media(max-width:700px){
   .site-header .inner{flex-wrap:nowrap!important;overflow-x:auto!important;padding:.45rem .7rem!important}
   .site-header nav{flex-wrap:nowrap!important}
   .site-header nav a{white-space:nowrap!important}
   .footer-grid{grid-template-columns:1fr 1fr!important}
  }

"""


def render_runtime_script() -> str:
    ads_client = ADSENSE_CLIENT
    return f"""
<script>
(function() {{
  window.dataLayer = window.dataLayer || [];
  function gtag() {{ dataLayer.push(arguments); }}
  window.gtag = gtag;

  gtag('consent', 'default', {{
    ad_storage: 'denied',
    analytics_storage: 'denied',
    ad_user_data: 'denied',
    ad_personalization: 'denied',
    wait_for_update: 500
  }});
  gtag('js', new Date());
  gtag('config', '{GA_MEASUREMENT_ID}', {{ anonymize_ip: true }});

  function initAdsSlots() {{
    if (!window.adsbygoogle) return;
    document.querySelectorAll('ins.adsbygoogle[data-ad-slot]').forEach(function(el) {{
      if (el.getAttribute('data-dc-init') === '1') return;

      var attempts = parseInt(el.getAttribute('data-dc-attempt') || '0', 10);
      if (attempts >= 5) return;
      if (el.offsetWidth < 140) return;

      el.setAttribute('data-dc-attempt', String(attempts + 1));
      try {{
        (adsbygoogle = window.adsbygoogle || []).push({{}});
        el.setAttribute('data-dc-init', '1');
      }} catch (err) {{}}
    }});
  }}

  function scheduleAdsRetries() {{
    [800, 2200, 5000, 9000].forEach(function(ms) {{
      window.setTimeout(initAdsSlots, ms);
    }});
  }}

  function markProbablyEmptySlots() {{
    document.querySelectorAll('.ad-slot.ad-active').forEach(function(slotWrap) {{
      var ins = slotWrap.querySelector('ins.adsbygoogle[data-ad-slot]');
      if (!ins) return;

      var status = ins.getAttribute('data-ad-status');
      if (status === 'unfilled') {{
        slotWrap.classList.add('ad-empty');
      }}
    }});
  }}

  function loadAdsenseScript() {{
    if (!('{ads_client}') || window.__dcAdsenseLoaded) return;
    var s = document.createElement('script');
    s.async = true;
    s.crossOrigin = 'anonymous';
    s.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ads_client}';
    s.onload = function() {{
      window.__dcAdsenseLoaded = true;
      initAdsSlots();
      scheduleAdsRetries();
      window.setTimeout(markProbablyEmptySlots, 12000);
    }};
    document.head.appendChild(s);
  }}

  function applyConsent(state, persist) {{
    var granted = state === 'granted';
    gtag('consent', 'update', {{
      ad_storage: granted ? 'granted' : 'denied',
      analytics_storage: granted ? 'granted' : 'denied',
      ad_user_data: granted ? 'granted' : 'denied',
      ad_personalization: granted ? 'granted' : 'denied'
    }});

    if (granted) {{
      loadAdsenseScript();
    }}

    if (persist) {{
      localStorage.setItem('{CONSENT_STORAGE_KEY}', state);
    }}

    var banner = document.getElementById('dc-consent');
    if (banner) banner.classList.remove('show');
  }}

  window.dcApplyConsent = applyConsent;

  document.addEventListener('DOMContentLoaded', function() {{
    document.querySelectorAll('[data-dc-updated]').forEach(function(node) {{
      node.textContent = new Date().toLocaleString('it-IT', {{
        month: 'long',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        timeZone: 'Europe/Rome'
      }});
    }});

    var saved = localStorage.getItem('{CONSENT_STORAGE_KEY}');
    if (saved === 'granted' || saved === 'denied') {{
      applyConsent(saved, false);
    }} else {{
      var banner = document.getElementById('dc-consent');
      if (banner) banner.classList.add('show');
    }}

    window.addEventListener('load', function() {{
      initAdsSlots();
      scheduleAdsRetries();
      window.setTimeout(markProbablyEmptySlots, 12000);
    }});

    var retryOnResize;
    window.addEventListener('resize', function() {{
      window.clearTimeout(retryOnResize);
      retryOnResize = window.setTimeout(initAdsSlots, 400);
    }});
  }});
}})();
</script>
"""


def render_consent_banner() -> str:
    if not GA_MEASUREMENT_ID and not ADSENSE_CLIENT:
        return ""
    return """
<div id=\"dc-consent\" class=\"dc-consent\" role=\"dialog\" aria-live=\"polite\" aria-label=\"Gestione consenso cookie\">
  <p>Usiamo cookie tecnici, analytics e advertising. In assenza di consenso, analytics e ads restano disattivati.</p>
  <div class=\"dc-consent-actions\">
    <button type=\"button\" class=\"dc-btn\" onclick=\"dcApplyConsent('granted', true)\">Accetta</button>
    <button type=\"button\" class=\"dc-btn secondary\" onclick=\"dcApplyConsent('denied', true)\">Rifiuta</button>
  </div>
</div>
"""


def render_header_nav() -> str:
    return """
<header class=\"site-header\">
  <div class=\"inner\">
    <a class=\"brand\" href=\"/\">DatiComuni.it</a>
    <nav aria-label=\"Navigazione\">
      <a href=\"/\">Home</a>
      <a href=\"/comuni/\">Comuni</a>
      <a href=\"/regioni/\">Regioni</a>
      <a href=\"/province/\">Province</a>
      <a href=\"/mappa/\">Mappa</a><a href=\"/classifiche/\">Classifiche</a><a href=\"/confronta/\">Confronta</a><a href=\"/chiedi/\">Chiedi ai dati</a><a href=\"/api/\">API</a>
    </nav>
  </div>
</header>
"""


def validate_jsonld_from_html(content: str) -> None:
    match = re.search(r"<script type=\"application/ld\+json\">(.*?)</script>", content, flags=re.DOTALL)
    if not match:
        raise RuntimeError("JSON-LD mancante")
    payload = match.group(1).strip()
    parsed = json.loads(payload)

    # Se è presente Schema.org Dataset, richiedi description valorizzata per evitare errori Search Console.
    nodes = []
    if isinstance(parsed, dict):
        graph_nodes = parsed.get("@graph")
        if isinstance(graph_nodes, list):
            nodes.extend([n for n in graph_nodes if isinstance(n, dict)])
        else:
            nodes.append(parsed)

    for node in nodes:
        node_type = node.get("@type")
        is_dataset = node_type == "Dataset" or (isinstance(node_type, list) and "Dataset" in node_type)
        if not is_dataset:
            continue
        description = str(node.get("description") or "").strip()
        if not description:
            raise RuntimeError("JSON-LD Dataset senza campo description")


def validate_head_contract(content: str, page_type: str) -> None:
    required = [
        "<title>",
        "<meta name=\"description\"",
        "<link rel=\"canonical\"",
        "<meta property=\"og:title\"",
        "<meta name=\"twitter:card\"",
        "<script type=\"application/ld+json\">",
    ]
    missing = [token for token in required if token not in content]
    if missing:
        raise RuntimeError(f"Head contract incompleto su {page_type}: {', '.join(missing)}")
    validate_jsonld_from_html(content)


def write_text(path: Path, content: str, page_type: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    validate_head_contract(content, page_type)
    path.write_text(content, encoding="utf-8")


def build_home_html(comuni: List[Dict], generated_at: str) -> str:
    total = len(comuni)
    regioni = len({c.get("regione") for c in comuni if c.get("regione")})
    province = len({c.get("provincia") for c in comuni if c.get("provincia")})
    top = sorted(comuni, key=lambda x: (x.get("popolazione") or 0), reverse=True)[:12]

    search_index = [
        {
            "nome": c.get("nome") or "",
            "slug": city_slug(c),
            "provincia": c.get("provincia") or "",
            "regione": c.get("regione") or "",
            "codice_istat": c.get("codice_istat") or "",
        }
        for c in sorted(comuni, key=lambda x: (x.get("nome") or ""))
    ]
    search_index_json = json.dumps(search_index, ensure_ascii=False)

    cards = []
    for c in top:
        slug = city_slug(c)
        cards.append(
            f"""
            <article class=\"card\">
              <h3><a href=\"{comune_rel_url(slug)}\">{esc(c['nome'])}</a></h3>
              <p>{esc(c.get('provincia'))} · {esc(c.get('regione'))}</p>
              <p>Popolazione: <strong>{format_int(c.get('popolazione'))}</strong></p>
              <p><a href=\"/api/v1/comuni/{esc(c['codice_istat'])}\">JSON</a></p>
            </article>
            """
        )

    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "name": "DatiComuni.it",
                "url": f"{SITE_URL}/",
                "potentialAction": {
                    "@type": "SearchAction",
                    "target": f"{SITE_URL}/comuni/?q={{search_term_string}}",
                    "query-input": "required name=search_term_string",
                },
            }
        ],
    }

    head_contract = render_head_contract(
        title="Dati Comuni Italiani | Archivio nazionale con API pubbliche",
        description="Archivio dei comuni italiani con dati anagrafici, endpoint API e moduli contestuali integrati.",
        canonical=f"{SITE_URL}/",
        og_type="website",
        json_ld_payload=json_ld,
    )

    slot_home_hero = adsense_slot(ADSENSE_SLOT_UTILITY)
    slot_home_mid = adsense_slot(ADSENSE_SLOT_TELECOM)
    slot_home_footer = adsense_slot(ADSENSE_SLOT_FOOTER)

    return f"""<!doctype html>
<html lang=\"it\">
<head>
{head_contract}  <style>
{render_shared_css()}
  .site-header {{ position: sticky; top: 0; z-index: 30; background: rgba(255,255,255,.94); border-bottom:1px solid var(--line); backdrop-filter: blur(8px); }}
  .site-header .inner {{ max-width:1120px; margin:0 auto; padding: 12px 24px; display:flex; justify-content:space-between; align-items:center; gap:14px; }}
  .brand {{ font-weight:700; color:#0b4a6f; text-decoration:none; font-size:1.1rem; }}
  .site-header nav {{ display:flex; gap:10px; flex-wrap:wrap; }}
  .site-header nav a {{ color:#344054; text-decoration:none; padding:6px 10px; border-radius:8px; }}
  .site-header nav a:hover {{ background:#eef4ff; }}
  .wrap {{ max-width: 1120px; margin: 0 auto; padding: 24px; }}
  .hero {{ padding: 22px 0 8px; }}
  h1 {{ margin: 0 0 8px; font-size: clamp(1.8rem, 3vw, 2.8rem); }}
  .lead {{ color: var(--muted); max-width: 70ch; }}
  .stats {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin: 20px 0; }}
  .stat {{ background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 14px; }}
  .stat strong {{ display:block; font-size:1.4rem; color: var(--brand); }}
  .links {{ display:flex; flex-wrap:wrap; gap:10px; margin: 8px 0 16px; }}
  .links a {{ text-decoration:none; color:#0b4a6f; background:#e7f0f8; padding:8px 12px; border-radius:999px; border:1px solid #bdd7ea; }}
  .search {{ margin: 0 0 24px; }}
  .search label {{ display:block; font-weight:600; margin-bottom:8px; font-size:1.05rem; }}
  .search input {{ width: 100%; max-width: 680px; border:2px solid var(--brand); border-radius:12px; padding:14px 18px; font-size:1.05rem; outline:none; }}
  .search input:focus {{ border-color: #0b4a6f; box-shadow: 0 0 0 3px rgba(15,118,110,.15); }}
  .search-results {{ margin-top: 12px; display:grid; gap:8px; max-width:680px; }}
  .search-hit {{ background:#fff; border:1px solid var(--line); border-radius:10px; padding:10px 12px; }}
  .search-hit a {{ color:#0b4a6f; text-decoration:none; font-weight:600; }}
  .search-hit small {{ display:block; color:var(--muted); margin-top:4px; }}
  .grid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }}
  .card {{ background: var(--card); border:1px solid var(--line); border-radius: 12px; padding: 14px; }}
  .card h3 {{ margin: 0 0 6px; font-size:1.1rem; }}
  .card p {{ margin: 4px 0; color: var(--muted); }}
  </style>
</head>
<body>
{render_header_nav()}
<main class=\"wrap\">
  <section class=\"hero\">
    <h1>Dati Comuni Italiani</h1>
    <p class=\"lead\">Popolazione, territorio, casa, elezioni e servizi di tutti i {format_int(total)} comuni italiani, da fonti pubbliche ufficiali.</p>
    <nav class=\"links\" aria-label=\"Scorciatoie\" style=\"margin-top:14px\"><a href=\"/mappa/\">🗺️ Mappa</a><a href=\"/classifiche/\">🏆 Classifiche</a><a href=\"/confronta/\">⚖️ Confronta</a><a href=\"/chiedi/\">💬 Chiedi ai dati</a><a href=\"/dataset/\">⬇️ Dataset CSV</a><a href=\"/fonti/\">📚 Fonti</a></nav>
  </section>

  {slot_home_hero}

  <section class=\"search\">
    <label for=\"cerca\">Cerca tra tutti i {format_int(total)} comuni italiani</label>
    <input id=\"cerca\" type=\"search\" placeholder=\"Es: Roma, Milano, Napoli, o inserisci codice ISTAT ...\" oninput=\"handleSearch(this.value)\" autocomplete=\"off\">
    <div id=\"search-results\" class=\"search-results\" aria-live=\"polite\"></div>
  </section>

  <section class=\"stats\">
    <div class=\"stat\"><span>Comuni pubblicati</span><strong>{format_int(total)}</strong></div>
    <div class=\"stat\"><span>Regioni coperte</span><strong>{format_int(regioni)}</strong></div>
    <div class=\"stat\"><span>Province coperte</span><strong>{format_int(province)}</strong></div>
    <div class=\"stat\"><span>Aggiornato il</span><strong>{esc(format_date_it(generated_at))}</strong></div>
  </section>

  {slot_home_mid}

  <nav class=\"links\" aria-label=\"Link API\">
    <a href=\"/api/\">Documentazione API</a>
    <a href=\"/redoc\">ReDoc</a>
    <a href=\"/openapi.json\">OpenAPI JSON</a>
    <a href=\"/api/v1/comuni.json\">API V1 Comuni</a>
    <a href=\"/api/v1/comuni/058091.json\">Esempio Roma JSON</a>
    <a href=\"/sitemap.xml\">Sitemap</a>
  </nav>

  <section id=\"top-comuni\">
    <h2>Comuni principali per popolazione</h2>
    <div id=\"cards\" class=\"grid\">{''.join(cards)}</div>
  </section>

  {slot_home_footer}
</main>

{render_footer(esc(format_date_it(generated_at)))}
{render_consent_banner()}
{render_runtime_script()}
<script>
const COMUNI_INDEX = {search_index_json};

function normalizeQuery(text) {{
  return (text || '')
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9\s]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}}

function handleSearch(q) {{
  const value = normalizeQuery(q);
  const topSection = document.getElementById('top-comuni');
  const root = document.getElementById('search-results');

  if (!value) {{
    root.innerHTML = '';
    topSection.style.display = '';
    return;
  }}

  const hits = [];
  for (const item of COMUNI_INDEX) {{
    const hay = normalizeQuery(`${{item.nome}} ${{item.provincia}} ${{item.regione}} ${{item.codice_istat}}`);
    if (hay.includes(value)) {{
      hits.push(item);
      if (hits.length >= 50) break;
    }}
  }}

  topSection.style.display = 'none';

  if (!hits.length) {{
    root.innerHTML = '<div class="search-hit"><small style="color:var(--muted)">Nessun comune trovato. Prova con nome, provincia o codice ISTAT.</small></div>';
    return;
  }}

  const totalHits = hits.length;
  const note = totalHits >= 50
    ? '<p style="color:var(--muted);font-size:.9rem;margin:4px 0 8px">Mostrati i primi 50 risultati.</p>'
    : `<p style="color:var(--muted);font-size:.9rem;margin:4px 0 8px">${{totalHits}} ${{totalHits===1?'comune trovato':'comuni trovati'}}.</p>`;

  root.innerHTML = note + hits.map(item => `
    <div class="search-hit">
      <a href="/comuni/${{item.slug}}/">${{item.nome}}</a>
      <small>${{item.provincia}} · ${{item.regione}} · ISTAT ${{item.codice_istat}}</small>
    </div>
  `).join('');
}}
</script>
</body>
</html>
"""


def build_comune_html(
    c: Dict,
    generated_at: str,
    related_by_region: List[Dict],
    related_by_province: List[Dict],
) -> str:
    slug = city_slug(c)
    density = None
    if c.get("popolazione") and c.get("superficie"):
        density = float(c["popolazione"]) / float(c["superficie"])

    data_points = 8
    available_points = 0
    for key in ("codice_istat", "regione", "provincia", "popolazione", "superficie", "latitudine", "longitudine"):
        if c.get(key) is not None:
            available_points += 1
    if density is not None:
        available_points += 1
    quality = round((available_points / data_points) * 100, 1)
    badge = score_badge(quality)

    missing = []
    if c.get("superficie") is None:
        missing.append("superficie")
    if c.get("latitudine") is None or c.get("longitudine") is None:
        missing.append("coordinate")

    missing_notice = ""
    if missing:
        missing_notice = (
            "<div class=\"notice\"><strong>Dati parziali:</strong> "
            + esc(", ".join(missing))
            + " non ancora disponibili nel dataset pubblico corrente.</div>"
        )

    comune_name = esc(c["nome"])
    provincia = esc(c.get("provincia"))
    istat = esc(c["codice_istat"])
    catastale = esc(c.get("codice_catastale") or "")
    sigla_prov = esc(c.get("sigla_provincia") or "")
    nome_prov = esc(c.get("nome_provincia") or c.get("provincia") or "")
    cod_prov = esc(c.get("codice_istat_provincia") or "")
    _tipo_map = {"1.0":"Provincia","2.0":"Provincia autonoma","3.0":"Città metropolitana","4.0":"Libero consorzio comunale","5.0":"Ente di decentramento regionale"}
    tipo_prov = esc(_tipo_map.get(str(c.get("tipo_provincia") or ""), c.get("tipo_provincia") or ""))
    nome_reg = esc(c.get("nome_regione") or c.get("regione") or "")
    cod_reg = esc(c.get("codice_istat_regione") or "")
    nome_ripartizione = esc(c.get("nome_ripartizione") or "")
    altitudine = c.get("altitudine_media")
    nuts1 = esc(c.get("nuts_1") or "")
    nuts2 = esc(c.get("nuts_2") or "")
    nuts3 = esc(c.get("nuts_3") or "")
    denom_ufficiale = esc(c.get("denominazione_ufficiale") or c["nome"])
    stato_comune = esc(c.get("stato") or "attivo")
    data_istituzione = esc(c.get("data_istituzione") or "")
    data_cessazione = esc(c.get("data_cessazione") or "")
    lat_js = c.get("latitudine") or ""
    lon_js = c.get("longitudine") or ""
    nome_js = c["nome"].replace('"', '\\"')

    slot_meteo = adsense_slot(ADSENSE_SLOT_INLINE_METEO)
    slot_utility = adsense_slot(ADSENSE_SLOT_UTILITY)
    slot_telecom = adsense_slot(ADSENSE_SLOT_TELECOM)
    slot_footer = adsense_slot(ADSENSE_SLOT_FOOTER)

    region_links = "".join(
        f'<li><a href="{comune_rel_url(city_slug(x))}">{esc(x["nome"])}</a></li>'
        for x in related_by_region[:8]
    ) or "<li>Nessun comune correlato disponibile.</li>"
    province_links = "".join(
        f'<li><a href="{comune_rel_url(city_slug(x))}">{esc(x["nome"])}</a></li>'
        for x in related_by_province[:8]
    ) or "<li>Nessun comune correlato disponibile.</li>"

    pop = c.get("popolazione") or 0
    def pct(v): return f"{100*v/pop:.1f}".replace(".", ",") if pop and v is not None else "N/D"
    age_block = ""
    if c.get("pop_0_14") is not None:
        age_block = (f"<p>Struttura per età (ISTAT 1/1/2026, stima): 0-14 anni <strong>{format_int(c['pop_0_14'])}</strong> ({pct(c['pop_0_14'])}%), "
                     f"15-64 anni <strong>{format_int(c['pop_15_64'])}</strong> ({pct(c['pop_15_64'])}%), "
                     f"65 anni e più <strong>{format_int(c['pop_65_plus'])}</strong> ({pct(c['pop_65_plus'])}%). "
                     f"Maschi {format_int(c.get('pop_maschi'))}, femmine {format_int(c.get('pop_femmine'))}.</p>")
    rank_block = ""
    if c.get("_rank_pop"):
        rank_block = (f"<p>Posizione nazionale per popolazione: <strong>{format_int(c['_rank_pop'])}°</strong> su 7.896 comuni "
                      f"(percentile {str(c['_percentile']).replace('.', ',')}).</p>")
    trend_block = ""
    if c.get("popolazione_2025") and pop:
        delta = pop - c["popolazione_2025"]
        segno = "+" if delta > 0 else ""
        trend_block = (f"<p>Popolazione al 1/1/2026 (stima ISTAT): <strong>{format_int(pop)}</strong> abitanti, "
                       f"{segno}{format_int(delta)} rispetto al 1/1/2025 ({format_int(c['popolazione_2025'])}).</p>")
    if c.get("eta_media") is not None:
        trend_block += f"<p>Età media: <strong>{str(c['eta_media']).replace('.', ',')} anni</strong>"
        if c.get("indice_vecchiaia") is not None:
            trend_block += f" · Indice di vecchiaia: <strong>{str(c['indice_vecchiaia']).replace('.', ',')}</strong> over 65 ogni 100 under 15"
        trend_block += ".</p>"
    eco_block = ""
    if c.get("reddito_medio"):
        eco_block += f"<p>Reddito medio dichiarato: <strong>{format_int(c['reddito_medio'])} €</strong> (MEF, anno d'imposta 2024"
        if c.get("_pct_reddito") is not None: eco_block += f", percentile nazionale {c['_pct_reddito']}"
        eco_block += f"). Contribuenti: {format_int(c.get('contribuenti'))}.</p>"
    if c.get("stranieri") is not None and pop:
        eco_block += f"<p>Cittadini stranieri residenti: <strong>{format_int(c['stranieri'])}</strong> ({str(round(100*c['stranieri']/pop,1)).replace('.', ',')}% della popolazione, ISTAT 1/1/2026 stima).</p>"
    vicini_block = ""
    if c.get("_vicini"):
        items = "".join(f'<li><a href="{comune_rel_url(city_slug(o))}">{esc(o["nome"])}</a> ({str(km).replace(".", ",")} km)</li>' for km,o in c["_vicini"])
        vicini_block = f'<section class="section" id="vicini"><h2>Comuni vicini e simili</h2><ul>{items}</ul></section>'
    if c.get("omi_medio"):
        eco_block += f"<p>Quotazioni immobiliari residenziali OMI (Agenzia Entrate, 1° semestre 2026): da <strong>{format_int(c['omi_min'])} €/m²</strong> a <strong>{format_int(c['omi_max'])} €/m²</strong>, valore mediano {format_int(c['omi_medio'])} €/m².</p>"
    terr_rows = []
    def _n(v): return str(v).replace(".", ",")
    if c.get("ftth_pct") is not None:
        terr_rows.append(f"<p>Copertura fibra FTTH: <strong>{_n(c['ftth_pct'])}%</strong> delle famiglie (AGCOM Broadband Map, 30/09/2026).</p>")
    if c.get("differenziata_pct") is not None:
        terr_rows.append(f"<p>Raccolta differenziata: <strong>{_n(c['differenziata_pct'])}%</strong> (ISPRA).</p>")
    if c.get("consumo_suolo_pct") is not None:
        terr_rows.append(f"<p>Suolo consumato: <strong>{_n(c['consumo_suolo_pct'])}%</strong> del territorio (ISPRA).</p>")
    if c.get("farmacie") is not None:
        terr_rows.append(f"<div id=\"salute\"><h3>Salute e sicurezza</h3></div><div id=\"istruzione\"><h3>Istruzione</h3></div><p>Farmacie: <strong>{format_int(c['farmacie'])}</strong> · Scuole (plessi MIUR): <strong>{format_int(c.get('scuole'))}</strong> · Unità locali di imprese: <strong>{format_int(c.get('imprese_ul'))}</strong> · Posti letto turistici: <strong>{format_int(c.get('turismo_letti'))}</strong> · Punti di ricarica EV: <strong>{format_int(c.get('ev_punti'))}</strong>.</p>")
    cta_fibra = ""
    if c.get("ftth_pct") is not None:
        cta_fibra = f"""<section class="section"><h2>Verifica l'attivabilità della Fibra a {esc(c['nome'])} al tuo civico</h2>
        <p>Copertura su rete Open Fiber e FiberCop con Pianeta Fibra (Gruppo Aruba): da 23,90 €/mese, prezzo bloccato e zero vincoli di durata.</p>
        <p><a href="https://www.pianetafibra.it/?utm_source=daticomuni&amp;utm_medium=affiliazione&amp;utm_campaign=comune_{esc(c['codice_istat'])}" rel="sponsored noopener noreferrer" target="_blank"><strong>Verifica Copertura al Civico →</strong></a></p>
        <p><small>Attivazione online in 2 minuti • Nessun vincolo • Assistenza tecnica italiana. Link di affiliazione: se attivi una linea potremmo ricevere una commissione, senza costi aggiuntivi per te.</small></p></section>"""
    terr_block = ('<section class="section" id="servizi-cat"><h2>Servizi, trasporti e cultura</h2>' + "".join(terr_rows) + "</section>") if terr_rows else ""
    age_svg = ""
    if c.get("pop_0_14") is not None and pop:
        bands = [("0-14", c["pop_0_14"]), ("15-64", c["pop_15_64"]), ("65+", c["pop_65_plus"])]
        bars = ""
        for i,(label,v) in enumerate(bands):
            w = round(260*v/pop)
            bars += f'<rect x="70" y="{i*26+4}" width="{w}" height="18" fill="#2e7d6b"/><text x="0" y="{i*26+18}" font-size="12">{label}</text><text x="{76+w}" y="{i*26+18}" font-size="12">{round(100*v/pop,1)}%</text>'
        age_svg = f'<svg width="380" height="82" role="img" aria-label="Struttura per età">{bars}</svg>'
    simili_block = ""
    if c.get("_simili"):
        items = "".join(f'<li><a href="{comune_rel_url(city_slug(o))}">{esc(o["nome"])}</a> ({esc(o.get("sigla_provincia") or "")})</li>' for o in c["_simili"])
        simili_block = f'<section class="section"><h2>Comuni simili</h2><p>Per popolazione, reddito medio, età media e copertura FTTH.</p><ul>{items}</ul></section>'
    storia_block = ""
    if c.get("storia_pop"):
        try:
            series = {int(k): v for k, v in json.loads(c["storia_pop"]).items()}
            years = sorted(series); vals = [series[y] for y in years]
            mn, mx = min(vals), max(vals); rng = max(mx-mn, 1)
            pts = " ".join(f"{20+i*48},{95-round(75*(v-mn)/rng)}" for i, v in enumerate(vals))
            labels = "".join(f'<text x="{14+i*48}" y="112" font-size="10">{y}</text>' for i, y in enumerate(years))
            storia_block = f'<p>Popolazione residente 2019-2026 (ISTAT): da <strong>{format_int(vals[0])}</strong> a <strong>{format_int(vals[-1])}</strong> abitanti.</p><svg width="380" height="118" role="img" aria-label="Andamento popolazione"><polyline points="{pts}" fill="none" stroke="#2e7d6b" stroke-width="2.5"/>{labels}</svg>'
        except Exception:
            storia_block = ""

    def _bar(label,val,pct,unit,fonte=""):
        if val is None or pct is None: return ""
        v=str(val).replace(".",",") if isinstance(val,float) else str(val)
        return f'<div style="margin:.6rem 0"><strong>{label}: {v}{unit if unit=="%" else " "+unit}</strong> · percentile nazionale {pct}<br><small style="color:#64748b">{fonte}</small><div style="background:#e2e8f0;border-radius:999px;height:10px"><div style="background:#0f766e;height:10px;border-radius:999px;width:{pct}%"></div></div></div>'
    ind_block = '<section class="section"><h2>Indicatori a colpo d\'occhio</h2>' + _bar("Reddito medio", format_int(c.get("reddito_medio")) if c.get("reddito_medio") else None, c.get("_pct_reddito"), "€", "MEF, anno d\u0027imposta 2024") + _bar("Fibra FTTH", c.get("ftth_pct"), c.get("_pct_ftth"), "%", "AGCOM Broadband Map, 30/09/2026") + _bar("Prezzo case OMI mediano", format_int(c.get("omi_medio")) if c.get("omi_medio") else None, c.get("_pct_omi"), "€/m²", "Agenzia Entrate OMI, 1° semestre 2026") + _bar("Età media", c.get("eta_media"), c.get("_pct_eta"), "anni", "ISTAT POSAS 1/1/2026 (stima)") + _bar("Raccolta differenziata", c.get("differenziata_pct"), c.get("_pct_diff"), "%", "ISPRA via Cruscotto Italia AgID") + '<p><a href="/classifiche/">Classifiche nazionali</a> · <a href="/fonti/">Fonti e licenze</a></p></section>'
    nav_cat = ind_block + f'<section class="section"><div class="action-row"><a class="action-chip" href="/mappa/?c={esc(c["codice_istat"])}">Mostra sulla mappa</a><a class="action-chip" href="/confronta/?a={esc(c["codice_istat"])}">Confronta con altri comuni</a><a class="action-chip" href="#cartolina">Crea la cartolina</a><button class="action-chip" onclick="navigator.clipboard.writeText(location.href);this.textContent=\'Link copiato\'">Copia il link</button></div></section><nav class="section"><strong>Categorie</strong><div class="action-row">' + "".join(f'<a class="cat-chip" href="#{i}">{t}</a>' for i,t in [("amministrazione","Amministrazione"),("casa","Casa e immobili"),("vicini","Comuni vicini e simili"),("economia","Economia"),("elezioni","Elezioni"),("istruzione","Istruzione"),("popolazione","Popolazione"),("salute","Salute e sicurezza"),("servizi-cat","Servizi, trasporti e cultura"),("territorio","Territorio e ambiente")]) + '</div></nav>'
    mappa_block = ""
    if c.get("latitudine") and c.get("_vicini"):
        pts = ""
        for km,o in c["_vicini"]:
            if o.get("latitudine"):
                x = 190 + (o["longitudine"]-c["longitudine"])*900
                y = 110 - (o["latitudine"]-c["latitudine"])*1100
                pts += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="5" fill="#94a3b8"/><text x="{x+8:.0f}" y="{y+4:.0f}" font-size="11">{esc(o["nome"])}</text>'
        mappa_block = f'<section class="section"><h2>Mappa dei comuni vicini</h2><svg width="380" height="220" style="background:#f1f5f9;border-radius:12px" role="img" aria-label="Mappa comuni vicini">{pts}<circle cx="190" cy="110" r="8" fill="#2e7d6b"/><text x="202" y="114" font-size="12" font-weight="bold">{esc(c["nome"])}</text></svg></section>'
    cartolina = f'<section class="section" id="cartolina"><h2>Cartolina del comune</h2><svg viewBox="0 0 380 200" width="380" height="200" style="border-radius:12px" role="img" aria-label="Cartolina {esc(c["nome"])}"><rect width="380" height="200" fill="#0f766e"/><text x="24" y="52" font-size="30" fill="#fff" font-weight="bold">{esc(c["nome"])}</text><text x="24" y="82" font-size="15" fill="#ccfbf1">{esc(c.get("nome_provincia") or "")} · {esc(c.get("nome_regione") or "")}</text><text x="24" y="122" font-size="16" fill="#fff">{format_int(c.get("popolazione"))} abitanti · FTTH {str(c.get("ftth_pct") or "N/D").replace(".", ",")}% · Reddito {format_int(c.get("reddito_medio"))} €</text><text x="24" y="168" font-size="13" fill="#99f6e4">daticomuni.it — dati ufficiali aperti</text></svg><p><button onclick="const s=this.closest(\'section\').querySelector(\'svg\');const b=new Blob([new XMLSerializer().serializeToString(s)],{{type:\'image/svg+xml\'}});const a=document.createElement(\'a\');a.href=URL.createObjectURL(b);a.download=\'cartolina.svg\';a.click()">Scarica la cartolina</button></p></section>'
    ist_rows = []
    if c.get("sindaco"):
        extra = f", eletto il {esc(c['data_elezione'])}" if c.get("data_elezione") else ""
        ist_rows.append(f"<p>Sindaco: <strong>{esc(c['sindaco'])}</strong>{extra} (IndicePA / Ministero dell'Interno)</p>")
    if c.get("liste_sindaco"): ist_rows.append(f"<p>Liste collegate: {esc(c['liste_sindaco'])}</p>")
    if c.get("indirizzo_municipio") or c.get("cap"):
        ist_rows.append(f"<p>Municipio: {esc(c.get('indirizzo_municipio') or '')}{(', ' + esc(c['cap'])) if c.get('cap') else ''} {esc(c['nome'])}</p>")
    if c.get("pec"): ist_rows.append(f'<p>PEC: <a href="mailto:{esc(c["pec"])}">{esc(c["pec"])}</a></p>')
    if c.get("sito_istituzionale"):
        sito = c["sito_istituzionale"]
        href = sito if sito.startswith("http") else "https://" + sito
        ist_rows.append(f'<p>Sito istituzionale: <a href="{esc(href)}" rel="noopener noreferrer" target="_blank">{esc(sito)}</a></p>')
    if c.get("codice_fiscale_ente"): ist_rows.append(f"<p>Codice fiscale ente: {esc(c['codice_fiscale_ente'])} · Codice IPA: {esc(c.get('codice_ipa') or 'N/D')}</p>")
    ist_block = ('<section class="section" id="elezioni"><h2>Elezioni e istituzioni</h2>' + "".join(ist_rows) + "</section>") if ist_rows else ""
    faq_block = f"""<section class="section"><h2>Domande frequenti</h2>
        <p><strong>Quanti abitanti ha {esc(c['nome'])}?</strong> {format_int(pop)} abitanti al 1/1/2026 (stima ISTAT).</p>
        <p><strong>In che provincia si trova {esc(c['nome'])}?</strong> In provincia di {esc(c.get('nome_provincia') or '')}, regione {esc(c.get('nome_regione') or '')}.</p>
        <p><strong>Qual è il codice ISTAT di {esc(c['nome'])}?</strong> {esc(c['codice_istat'])}; codice catastale {esc(c.get('codice_catastale') or 'N/D')}.</p>
        {f"<p><strong>Chi è il sindaco di {esc(c['nome'])}?</strong> {esc(c['sindaco'])} (IndicePA).</p>" if c.get('sindaco') else ""}
      </section>"""
    pop_tier = c.get("popolazione") or 0
    c["_tier"] = "A" if pop_tier >= 5000 else ("B" if pop_tier >= 1000 else "C")
    canonical = comune_abs_url(slug)

    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "City",
                "name": c.get("denominazione_ufficiale") or c["nome"],
                "identifier": c["codice_istat"],
                "url": canonical,
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": c["nome"],
                    "addressRegion": c.get("nome_regione") or c.get("regione"),
                    "addressCountry": "IT",
                },
                "geo": {
                    "@type": "GeoCoordinates",
                    "latitude": c.get("latitudine"),
                    "longitude": c.get("longitudine"),
                },
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE_URL}/"},
                    {"@type": "ListItem", "position": 2, "name": "Comuni", "item": f"{SITE_URL}/comuni/"},
                    {"@type": "ListItem", "position": 3, "name": c["nome"], "item": canonical},
                ],
            },
            {
                "@type": "Dataset",
                "name": f"Dataset comune di {c['nome']}",
                "description": (
                    f"Dataset territoriale del comune di {c['nome']} "
                    f"(codice ISTAT {c['codice_istat']}), con dati amministrativi, "
                    "demografici e geografici aggiornati."
                ),
                "license": "https://creativecommons.org/licenses/by/4.0/",
                "url": canonical,
                "creator": {"@type": "Organization", "name": "DatiComuni.it"},
            },
        ],
    }

    head_contract = render_head_contract(
        title=f"{c['nome']} ({c.get('provincia')}) - Dati Comune, API e Statistiche",
        description=f"Dati territoriali del comune di {c['nome']}: codice ISTAT, provincia, regione, popolazione, coordinate e dataset API aggiornato.",
        canonical=canonical,
        og_type="article",
        json_ld_payload=json_ld,
    )
    if not PREVIEW and (c.get("popolazione") or 0) < 1000:
        head_contract = head_contract.replace("index,follow", "noindex,follow")

    return f"""<!doctype html>
<html lang=\"it\">
<head>
{head_contract}  <style>
{render_shared_css()}
  .site-header {{ position: sticky; top: 0; z-index: 30; background: rgba(255,255,255,.94); border-bottom:1px solid var(--line); backdrop-filter: blur(8px); }}
  .site-header .inner {{ max-width: 1100px; margin: 0 auto; padding: 12px 24px; display:flex; justify-content:space-between; align-items:center; gap:12px; }}
  .site-header .brand {{ color:#0b4a6f; text-decoration:none; font-weight:700; }}
  .site-header nav {{ display:flex; gap:10px; flex-wrap:wrap; }}
  .site-header nav a {{ text-decoration:none; color:#344054; padding:6px 9px; border-radius:8px; }}
  .site-header nav a:hover {{ background:#eef4ff; }}
  .wrap {{ max-width: 1100px; margin: 0 auto; padding: 24px; }}
  .hero {{ border-radius: 14px; background: linear-gradient(135deg,#0b4a6f,#1d4ed8); color:#fff; padding: 20px; margin-bottom: 14px; }}
  .hero p {{ margin: 6px 0; color:#dbeafe; }}
  .hero .chips {{ display:flex; gap:8px; flex-wrap:wrap; margin-top:10px; }}
  .chip {{ background: rgba(255,255,255,.18); border:1px solid rgba(255,255,255,.3); border-radius:999px; padding:4px 10px; font-size:.86rem; }}
  .crumb {{ color: var(--muted); margin-bottom: 10px; }}
  h1 {{ margin: 0 0 14px; }}
  .notice {{ background:#fff4e5; border:1px solid #facc9b; color:#92400e; border-radius:10px; padding:10px 12px; margin: 0 0 12px; }}
  .grid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(180px,1fr)); gap: 10px; margin: 14px 0 18px; }}
  .box {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px; }}
  .box span {{ display:block; color:var(--muted); font-size:.92rem; margin-bottom:4px; }}
  .content {{ display:grid; grid-template-columns: 1.8fr 1fr; gap: 14px; align-items:start; }}
  .section {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px; margin-bottom:12px; }}
  .section h2 {{ margin:0 0 10px; font-size:1.2rem; }}
  .section p {{ margin:6px 0; color:#344054; }}
  .api {{ display:flex; flex-wrap:wrap; gap:10px; margin: 12px 0 8px; }}
  .api a {{ text-decoration:none; background:#eef4ff; border:1px solid #c7d7fe; padding:7px 10px; border-radius:999px; }}
  .badge {{ display:inline-flex; padding:4px 9px; border-radius:999px; font-size:.83rem; font-weight:700; text-transform:capitalize; }}
  .badge.eccellente {{ background:#dcfce7; color:#166534; }}
  .badge.buono {{ background:#dbeafe; color:#1d4ed8; }}
  .badge.sufficiente {{ background:#fef9c3; color:#854d0e; }}
  .badge.parziale {{ background:#fee2e2; color:#991b1b; }}
  .small {{ color: var(--muted); font-size: .95rem; }}
  .weather-widget {{ background: #eff6ff; border-left: 4px solid #3b82f6; border-radius: 0 10px 10px 0; padding: 14px; margin-bottom: 12px; }}
  .weather-widget h2 {{ margin: 0 0 8px; font-size:1.15rem; color:#1d4ed8; }}
  .weather-temp {{ font-size: 2.2rem; font-weight: 700; color: #1d4ed8; }}
  .weather-details {{ display:flex; gap:16px; flex-wrap:wrap; margin-top:8px; color:#475467; font-size:.92rem; }}
  .forecast-grid {{ display:grid; grid-template-columns: repeat(auto-fill, minmax(70px,1fr)); gap:8px; margin-top:10px; }}
  .fc-day {{ background:#fff; border:1px solid #dbeafe; border-radius:8px; padding:6px; text-align:center; font-size:.82rem; }}
  .fc-day strong {{ display:block; color:#1d4ed8; font-size:.95rem; }}
  .wiki-widget {{ background:#f8f9fa; border:1px solid #d0d5dd; border-radius:10px; padding:14px; margin-bottom:12px; }}
  .wiki-widget h2 {{ margin:0 0 8px; font-size:1.1rem; color:#1d2939; }}
  .wiki-extract {{ font-size:.9rem; color:#344054; line-height:1.5; max-height:160px; overflow:hidden; position:relative; }}
  .wiki-extract::after {{ content:''; position:absolute; bottom:0; left:0; right:0; height:40px; background:linear-gradient(transparent,#f8f9fa); }}
  .wiki-thumb {{ width:100%; max-height:120px; object-fit:cover; border-radius:8px; margin-bottom:8px; }}
  .link-cluster {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
  .link-cluster ul {{ margin:8px 0 0 18px; padding:0; }}
  @media (max-width: 900px) {{ .content {{ grid-template-columns: 1fr; }} .link-cluster {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
{render_header_nav()}
<main class=\"wrap\">
  <p class=\"crumb\"><a href=\"/\">DatiComuni.it</a> / <a href=\"/regioni/\">{nome_reg}</a> / <a href=\"/province/\">{(nome_prov + ' (' + sigla_prov + ')') if sigla_prov else nome_prov}</a> / {comune_name}</p>

  <section class=\"hero\">
    <h1>{denom_ufficiale}</h1>
    <p>{(nome_prov + ' (' + sigla_prov + ')') if sigla_prov else nome_prov}, {nome_reg} · ISTAT {istat}{(' · Codice catastale ' + catastale) if catastale else ''}</p>
    <div class=\"chips\">
      <span class=\"chip\">Popolazione {format_int(c.get('popolazione'))}</span>
      <span class=\"chip\">Superficie {format_float(c.get('superficie'))} km²</span>
      <span class=\"chip\">Densità {format_float(density) if density else 'N/D'} ab/km²</span>
      {('<span class="chip">' + tipo_prov + '</span>') if tipo_prov else ''}
      {('<span class="chip">' + nome_ripartizione + '</span>') if nome_ripartizione else ''}
      <span class=\"badge {badge}\">{badge}</span>
    </div>
  </section>

  {missing_notice}
  {slot_meteo}

  <section class=\"weather-widget\" id=\"meteo\">
    <h2>Meteo attuale</h2>
    <div id=\"meteo-body\"><p style=\"color:#94a3b8\">Caricamento meteo in corso...</p></div>
  </section>

  <section class=\"grid\">
    <article class=\"box\"><span>Codice ISTAT</span><strong>{istat}</strong></article>
    {('<article class="box"><span>Codice catastale</span><strong>' + catastale + '</strong></article>') if catastale else ''}
    <article class=\"box\"><span>Stato</span><strong>{stato_comune}</strong></article>
    {('<article class="box"><span>Istituzione</span><strong>' + data_istituzione + '</strong></article>') if data_istituzione else ''}
    {('<article class="box"><span>Cessazione</span><strong>' + data_cessazione + '</strong></article>') if data_cessazione else ''}
    <article class=\"box\"><span>Provincia</span><strong>{(nome_prov + ' (' + sigla_prov + ')') if sigla_prov else nome_prov}</strong></article>
    <article class=\"box\"><span>Tipo ente</span><strong>{tipo_prov if tipo_prov else 'N/D'}</strong></article>
    <article class=\"box\"><span>Regione</span><strong>{nome_reg}</strong></article>
    <article class=\"box\"><span>Ripartizione</span><strong>{nome_ripartizione if nome_ripartizione else 'N/D'}</strong></article>
    <article class=\"box\"><span>Popolazione</span><strong>{format_int(c.get('popolazione'))}</strong></article>
    <article class=\"box\"><span>Superficie (km²)</span><strong>{format_float(c.get('superficie'))}</strong></article>
    <article class=\"box\"><span>Densità (ab/km²)</span><strong>{format_float(density) if density else 'N/D'}</strong></article>
    <article class=\"box\"><span>Altitudine media (m)</span><strong>{format_int(altitudine) if altitudine is not None else 'N/D'}</strong></article>
    <article class=\"box\"><span>Latitudine</span><strong>{format_float(c.get('latitudine'), 4)}</strong></article>
    <article class=\"box\"><span>Longitudine</span><strong>{format_float(c.get('longitudine'), 4)}</strong></article>
  </section>

  <div class=\"content\">
    <div>
      <section class=\"section\" id=\"amministrazione\">
        <h2>Amministrazione</h2>
        <p>Il comune di <strong>{denom_ufficiale}</strong> appartiene a una unità territoriale di tipo <strong>{tipo_prov if tipo_prov else 'N/D'}</strong>, nella provincia di <strong>{nome_prov}</strong>{(' (' + sigla_prov + ')') if sigla_prov else ''}, regione <strong>{nome_reg}</strong>.</p>
        <p>Ripartizione geografica: <strong>{nome_ripartizione if nome_ripartizione else 'N/D'}</strong>.</p>
        {('<p>Codice ISTAT provincia: <strong>' + cod_prov + '</strong> · Codice ISTAT regione: <strong>' + cod_reg + '</strong>.</p>') if cod_prov else ''}
        {('<p>Codici NUTS: <strong>' + nuts1 + '</strong> (NUTS 1) · <strong>' + nuts2 + '</strong> (NUTS 2) · <strong>' + nuts3 + '</strong> (NUTS 3).</p>') if nuts3 else ''}
      </section>

      <section class=\"section\" id=\"territorio\">
        <h2>Territorio e ambiente</h2>
        <p>Coordinate geografiche: latitudine <strong>{format_float(c.get('latitudine'), 4)}</strong> e longitudine <strong>{format_float(c.get('longitudine'), 4)}</strong>.</p>
        <p>Superficie amministrativa: <strong>{format_float(c.get('superficie'))} km²</strong>.</p>
        {('<p>Altitudine media: <strong>' + format_int(altitudine) + ' m</strong> s.l.m.</p>') if altitudine is not None else ''}
      </section>

      <section class=\"section\" id=\"popolazione\">
        <h2>Popolazione</h2>
        <p>Popolazione residente: <strong>{format_int(c.get('popolazione'))}</strong> abitanti.</p>
        <p>Densità abitativa: <strong>{format_float(density) if density else 'N/D'}</strong> abitanti/km².</p>
        <p>Codice ISTAT: <strong>{istat}</strong>{(' · Codice catastale: <strong>' + catastale + '</strong>') if catastale else ''}.</p>
        {age_block}
        {rank_block}
        {storia_block}
        {age_svg}
        {trend_block}
        <div id="economia"><h3>Economia</h3><div id="casa"><h3>Casa e immobili</h3>{eco_block}</div></div>
      </section>

      {nav_cat}
      {mappa_block}
      {cartolina}
      {terr_block}
      {cta_fibra}
      {simili_block}
      {vicini_block}
      {ist_block}
      {faq_block}
      <section class=\"section\" id=\"servizi\">
        <h2>Servizi e API</h2>
        <p>I dati di questa scheda provengono da fonti pubbliche ufficiali: <a href="/fonti/">fonti e licenze</a>.</p>
        <div class=\"api\">
          <a href=\"/api/v1/comuni/{istat}.json\">JSON comune</a>
          </div>
      </section>
    </div>

    <aside>
      <section class=\"wiki-widget\" id=\"wikipedia\">
        <h2>Approfondimento locale</h2>
        <div id=\"wiki-body\"><p style=\"color:#94a3b8;font-size:.9rem\">Caricamento...</p></div>
      </section>

      {slot_telecom}

      <section class=\"section\">
        <h2>Qualità del dato</h2>
        <p>Punteggio completezza campi principali: <strong>{quality}%</strong>.</p>
        <p>Stato: <span class=\"badge {badge}\">{badge}</span></p>
      </section>

      <section class=\"section\" id=\"cluster\">
        <h2>Comuni correlati</h2>
        <div class=\"link-cluster\">
          <div>
            <strong>Stessa provincia</strong>
            <ul>{province_links}</ul>
          </div>
          <div>
            <strong>Stessa regione</strong>
            <ul>{region_links}</ul>
          </div>
        </div>
      </section>
    </aside>
  </div>

  <section class=\"section\">
    <h2>Documentazione e navigazione</h2>
    <div class=\"api\">
      <a href=\"/api/v1/comuni.json\">Indice API comuni</a>
      <a href=\"/sitemap.xml\">Sitemap</a>
    </div>
  </section>

  {slot_footer}
  <p class=\"small\">Aggiornata il {esc(format_date_it(generated_at))} · Licenza dati: CC BY 4.0</p>
</main>

{render_footer(esc(format_date_it(generated_at)))}
{render_consent_banner()}
{render_runtime_script()}
<script>
(function() {{
  const lat = {lat_js if lat_js != '' else 'null'};
  const lon = {lon_js if lon_js != '' else 'null'};
  const nomeComune = "{nome_js}";

  if (lat && lon) {{
    fetch(`https://api.open-meteo.com/v1/forecast?latitude=${{lat}}&longitude=${{lon}}&current_weather=true&daily=weathercode,temperature_2m_max,temperature_2m_min&timezone=Europe%2FRome&forecast_days=7`)
      .then(r => r.ok ? r.json() : null)
      .then(data => {{
        if (!data) return;
        const cw = data.current_weather || {{}};
        const daily = data.daily || {{}};
        const wdirs = ['N','NE','E','SE','S','SO','O','NO'];
        const wdir = wdirs[Math.round((cw.winddirection||0)/45)%8];
        const wcode = cw.weathercode || 0;
        const icon = wcode===0?(cw.is_day?'Sole':'Sereno'):wcode<=3?'Nuvoloso':wcode<=48?'Foschia':wcode<=67?'Pioggia':wcode<=77?'Neve':wcode<=82?'Pioggia':'Temporale';
        const itNum = v => v==null?'N/D':Number(v).toLocaleString('it-IT',{{maximumFractionDigits:1}});
        let fcHtml = '';
        const dates = (daily.time||[]).slice(0,7);
        const tmax = daily.temperature_2m_max||[];
        const tmin = daily.temperature_2m_min||[];
        dates.forEach((d,i) => {{
          const label = new Date(d).toLocaleDateString('it-IT',{{weekday:'short'}});
          fcHtml += `<div class="fc-day"><span>${{label}}</span><strong>${{tmax[i]!=null?itNum(tmax[i])+'°':'--'}}</strong><span style="color:#94a3b8">${{tmin[i]!=null?itNum(tmin[i])+'°':'--'}}</span></div>`;
        }});
        document.getElementById('meteo-body').innerHTML = `
          <div class="weather-temp">${{icon}} ${{cw.temperature!=null?itNum(cw.temperature)+' °C':'N/D'}}</div>
          <div class="weather-details">
            <span>Vento: ${{cw.windspeed!=null?itNum(cw.windspeed)+' km/h':'N/D'}} ${{wdir}}</span>
            <span>${{cw.time?'Aggiornato alle '+cw.time.slice(11,16):''}}</span>
          </div>
          ${{fcHtml?'<div class="forecast-grid">'+fcHtml+'</div>':''}}
          <p style="font-size:.78rem;color:#94a3b8;margin-top:6px">Meteo Open-Meteo, aggiornato in tempo reale</p>`;
      }})
      .catch(() => {{
        document.getElementById('meteo-body').innerHTML = '<p style="color:#94a3b8;font-size:.9rem">Dati meteo temporaneamente non disponibili.</p>';
      }});
  }} else {{
    document.getElementById('meteo-body').innerHTML = '<p style="color:#94a3b8;font-size:.9rem">Coordinate non disponibili per il meteo.</p>';
  }}

  fetch(`https://it.wikipedia.org/api/rest_v1/page/summary/${{encodeURIComponent(nomeComune)}}`)
    .then(r => r.ok ? r.json() : null)
    .then(data => {{
      if (!data || !data.extract) {{
        document.getElementById('wiki-body').innerHTML = '<p style="color:#94a3b8;font-size:.9rem">Approfondimento non disponibile.</p>';
        return;
      }}
      const thumb = data.thumbnail && data.thumbnail.source ? `<img src="${{data.thumbnail.source}}" alt="${{data.title}}" class="wiki-thumb" loading="lazy">` : '';
      const extract = data.extract.slice(0,350);
      const url = (data.content_urls&&data.content_urls.desktop&&data.content_urls.desktop.page)||'';
      document.getElementById('wiki-body').innerHTML = `
        ${{thumb}}
        <div class="wiki-extract">${{extract}}</div>
        ${{url?'<a href="'+url+'" target="_blank" rel="noopener noreferrer" style="font-size:.85rem;display:block;margin-top:8px">Apri approfondimento completo -></a>':''}}`;
    }})
    .catch(() => {{
      document.getElementById('wiki-body').innerHTML = '<p style="color:#94a3b8;font-size:.9rem">Approfondimento temporaneamente non disponibile.</p>';
    }});
}})();
</script>
</body>
</html>"""


def build_redirect_page(slug: str) -> str:
    target = comune_rel_url(slug)
    json_ld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": "Redirect comune",
        "url": f"{SITE_URL}/{slug}/",
    }
    head_contract = render_head_contract(
        title="Redirect comune - DatiComuni.it",
        description="Redirect verso il percorso canonico del comune.",
        canonical=f"{SITE_URL}{target}",
        og_type="website",
        json_ld_payload=json_ld,
    )
    return f"""<!doctype html>
<html lang=\"it\"><head>
{head_contract}  <meta http-equiv=\"refresh\" content=\"0; url={target}\">
</head><body>
<p>Reindirizzamento a <a href=\"{target}\">{target}</a>...</p>
</body></html>"""


def build_simple_listing_page(title: str, description: str, canonical: str, content_html: str, generated_at: str) -> str:
    json_ld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": title,
        "description": description,
        "url": canonical,
    }
    head_contract = render_head_contract(
        title=title,
        description=description,
        canonical=canonical,
        og_type="website",
        json_ld_payload=json_ld,
    )

    slot_listing_top = adsense_slot(ADSENSE_SLOT_UTILITY)
    slot_listing_bottom = adsense_slot(ADSENSE_SLOT_FOOTER)

    return f"""<!doctype html>
<html lang=\"it\">
<head>
{head_contract}  <style>
{render_shared_css()}
  .site-header {{ position: sticky; top: 0; z-index: 30; background: rgba(255,255,255,.94); border-bottom:1px solid var(--line); backdrop-filter: blur(8px); }}
  .site-header .inner {{ max-width: 1120px; margin: 0 auto; padding: 12px 24px; display:flex; justify-content:space-between; align-items:center; gap:12px; }}
  .site-header .brand {{ color:#0b4a6f; text-decoration:none; font-weight:700; }}
  .site-header nav {{ display:flex; gap:10px; flex-wrap:wrap; }}
  .site-header nav a {{ text-decoration:none; color:#344054; padding:6px 9px; border-radius:8px; }}
  .site-header nav a:hover {{ background:#eef4ff; }}
  .wrap {{ max-width: 1120px; margin: 0 auto; padding: 24px; }}
  .cards {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }}
  .card {{ background:#fff; border:1px solid var(--line); border-radius:10px; padding:12px; }}
  .small {{ color: var(--muted); font-size: .95rem; }}
  </style>
</head>
<body>
{render_header_nav()}
<main class=\"wrap\">
  {slot_listing_top}
  {content_html}
  {slot_listing_bottom}
  <p class=\"small\">Aggiornato: {esc(format_date_it(generated_at))}</p>
</main>
{render_footer(esc(format_date_it(generated_at)))}
{render_consent_banner()}
{render_runtime_script()}
</body>
</html>
"""


def build_comuni_index_page(comuni: List[Dict], generated_at: str) -> str:
    ordered = sorted(comuni, key=lambda x: (x.get("nome") or ""))
    cards = []
    for c in ordered[:300]:
        slug = city_slug(c)
        cards.append(
            f'<article class="card"><h3><a href="{comune_rel_url(slug)}">{esc(c["nome"])}</a></h3><p>{esc(c.get("provincia"))} · {esc(c.get("regione"))}</p></article>'
        )
    content = f"""
  <h1>Tutti i Comuni Italiani</h1>
  <p>Indice dei comuni pubblicati. Per ricerche complete usa il campo in home.</p>
  <div class=\"cards\">{''.join(cards)}</div>
"""
    return build_simple_listing_page(
        "Comuni italiani - Elenco e dati pubblici | DatiComuni.it",
        "Indice dei comuni italiani con accesso a dati territoriali e API pubbliche.",
        f"{SITE_URL}/comuni/",
        content,
        generated_at,
    )


def build_regioni_page(comuni: List[Dict], generated_at: str) -> str:
    grouped = {}
    for c in comuni:
        key = c.get("nome_regione") or c.get("regione") or "N/D"
        grouped.setdefault(key, {"count": 0, "pop": 0})
        grouped[key]["count"] += 1
        grouped[key]["pop"] += int(c.get("popolazione") or 0)
    cards = []
    for name, payload in sorted(grouped.items(), key=lambda x: x[0]):
        cards.append(
            f'<article class="card"><h3>{esc(name)}</h3><p>Comuni: {format_int(payload["count"])}</p><p>Popolazione: {format_int(payload["pop"])}</p></article>'
        )
    content = f"""
  <h1>Regioni italiane</h1>
  <p>Panoramica regioni con numero comuni e popolazione aggregata.</p>
  <div class=\"cards\">{''.join(cards)}</div>
"""
    return build_simple_listing_page(
        "Regioni italiane - Dati aggregati | DatiComuni.it",
        "Statistiche aggregate per regione su comuni e popolazione.",
        f"{SITE_URL}/regioni/",
        content,
        generated_at,
    )


def build_province_page(comuni: List[Dict], generated_at: str) -> str:
    grouped = {}
    for c in comuni:
        province_key = c.get("nome_provincia") or c.get("provincia") or "N/D"
        sigla = c.get("sigla_provincia") or ""
        key = f"{province_key} ({sigla})" if sigla else province_key
        grouped.setdefault(key, {"count": 0, "pop": 0})
        grouped[key]["count"] += 1
        grouped[key]["pop"] += int(c.get("popolazione") or 0)
    cards = []
    for name, payload in sorted(grouped.items(), key=lambda x: x[0]):
        cards.append(
            f'<article class="card"><h3>{esc(name)}</h3><p>Comuni: {format_int(payload["count"])}</p><p>Popolazione: {format_int(payload["pop"])}</p></article>'
        )
    content = f"""
  <h1>Province italiane</h1>
  <p>Distribuzione provinciale dei comuni e della popolazione.</p>
  <div class=\"cards\">{''.join(cards)}</div>
"""
    return build_simple_listing_page(
        "Province italiane - Dati aggregati | DatiComuni.it",
        "Statistiche aggregate per provincia italiana.",
        f"{SITE_URL}/province/",
        content,
        generated_at,
    )


def build_statistiche_page(comuni: List[Dict], generated_at: str) -> str:
    popolazione = sum(int(c.get("popolazione") or 0) for c in comuni)
    superficie = sum(float(c.get("superficie") or 0) for c in comuni)
    density = (popolazione / superficie) if superficie > 0 else 0
    content = f"""
  <h1>Statistiche nazionali</h1>
  <div class=\"cards\">
    <article class=\"card\"><h3>Comuni censiti</h3><p>{format_int(len(comuni))}</p></article>
    <article class=\"card\"><h3>Popolazione aggregata</h3><p>{format_int(popolazione)}</p></article>
    <article class=\"card\"><h3>Superficie aggregata (km²)</h3><p>{format_float(superficie)}</p></article>
    <article class=\"card\"><h3>Densità media (ab/km²)</h3><p>{format_float(density)}</p></article>
  </div>
"""
    return build_simple_listing_page(
        "Statistiche nazionali comuni italiani | DatiComuni.it",
        "Statistiche aggregate nazionali su comuni, popolazione e territorio.",
        f"{SITE_URL}/statistiche/",
        content,
        generated_at,
    )


def write_sitemap(path: Path, urls: List[str], lastmod: str) -> None:
    with path.open("w", encoding="utf-8") as f:
        f.write("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n")
        f.write('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u in urls:
            f.write("  <url>\n")
            f.write(f"    <loc>{u}</loc>\n")
            f.write(f"    <lastmod>{lastmod}</lastmod>\n")
            f.write("    <changefreq>weekly</changefreq>\n")
            f.write("    <priority>0.8</priority>\n")
            f.write("  </url>\n")
        f.write("</urlset>\n")


def write_sitemap_index(path: Path, sitemap_paths: List[str], lastmod: str) -> None:
    with path.open("w", encoding="utf-8") as f:
        f.write("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n")
        f.write('<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for rel in sitemap_paths:
            f.write("  <sitemap>\n")
            f.write(f"    <loc>{SITE_URL}/{rel}</loc>\n")
            f.write(f"    <lastmod>{lastmod}</lastmod>\n")
            f.write("  </sitemap>\n")
        f.write("</sitemapindex>\n")


def generate_related_maps(comuni: List[Dict]) -> Tuple[Dict[str, List[Dict]], Dict[str, List[Dict]]]:
    by_region: Dict[str, List[Dict]] = {}
    by_province: Dict[str, List[Dict]] = {}
    for c in comuni:
        reg = (c.get("nome_regione") or c.get("regione") or "").strip().lower()
        prov = (c.get("nome_provincia") or c.get("provincia") or "").strip().lower()
        by_region.setdefault(reg, []).append(c)
        by_province.setdefault(prov, []).append(c)

    for key, items in by_region.items():
        by_region[key] = sorted(items, key=lambda x: (x.get("popolazione") or 0), reverse=True)
    for key, items in by_province.items():
        by_province[key] = sorted(items, key=lambda x: (x.get("popolazione") or 0), reverse=True)

    return by_region, by_province


def upgrade_existing_top_page(
    file_path: Path,
    title: str,
    description: str,
    canonical: str,
    generated_at: str,
 ) -> bool:
    if not file_path.exists():
        return False

    content = file_path.read_text(encoding="utf-8", errors="ignore")

    # Uniforma il contratto head minimo senza stravolgere il contenuto esistente.
    head_additions = []
    if "<meta name=\"description\"" not in content:
        head_additions.append(f'<meta name="description" content="{esc(description)}">')
    if "<link rel=\"canonical\"" not in content:
        head_additions.append(f'<link rel="canonical" href="{esc(canonical)}">')
    if "<meta property=\"og:title\"" not in content:
        head_additions.append(f'<meta property="og:title" content="{esc(title)}">')
    if "<meta property=\"og:description\"" not in content:
        head_additions.append(f'<meta property="og:description" content="{esc(description)}">')
    if "<meta name=\"twitter:card\"" not in content:
        head_additions.append('<meta name="twitter:card" content="summary_large_image">')
    if "application/ld+json" not in content:
        fallback_ld = {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": title,
            "description": description,
            "url": canonical,
        }
        head_additions.append(
            '<script type="application/ld+json">'
            + json.dumps(fallback_ld, ensure_ascii=False, separators=(",", ":"))
            + "</script>"
        )

    if "googletagmanager.com/gtag/js" not in content:
        head_additions.append(f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"></script>')

    if head_additions and "</head>" in content:
        content = content.replace("</head>", "\n" + "\n".join(head_additions) + "\n</head>", 1)

    if "<style>" not in content and "</head>" in content:
        content = content.replace("</head>", "\n<style>\n" + render_shared_css() + "\n</style>\n</head>", 1)

    # Rimuove footer legacy e inietta footer unico + consent.
    content = re.sub(r"(?is)<footer[^>]*>.*?</footer>", "", content)
    content = re.sub(r"(?is)<div id=\"dc-consent\".*?</script>\s*", "", content)

    append_block = "\n" + render_footer(esc(format_date_it(generated_at))) + "\n"
    append_block += render_consent_banner() + "\n" + render_runtime_script() + "\n"

    if "</body>" in content:
        content = content.replace("</body>", append_block + "</body>", 1)
    else:
        content += append_block

    file_path.write_text(content, encoding="utf-8")
    return True


def generate(force: bool = False):
    base = Path(PUBLIC_BASE)
    base.mkdir(parents=True, exist_ok=True)

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT codice_istat, nome, provincia, regione, popolazione, superficie, latitudine, longitudine,
               codice_catastale, denominazione_ufficiale, sigla_provincia, nome_provincia,
               codice_istat_provincia, tipo_provincia, nome_regione, codice_istat_regione,
               nome_ripartizione, codice_ripartizione, altitudine_media,
               nuts_1, nuts_2, nuts_3, stato, data_istituzione, data_cessazione,
               fonte, licenza, ultimo_aggiornamento, pop_maschi, pop_femmine, pop_0_14, pop_15_64, pop_65_plus, capoluogo,
               popolazione_2025, eta_media, indice_vecchiaia, reddito_medio, contribuenti, stranieri, omi_min, omi_max, omi_medio, ftth_pct, ftth_20m_pct, consumo_suolo_pct, differenziata_pct, rifiuti_kg, farmacie, scuole, imprese_ul, turismo_letti, ev_punti, data_elezione, liste_sindaco, storia_pop, sindaco, pec, cap, indirizzo_municipio, sito_istituzionale, codice_ipa, codice_fiscale_ente
        FROM comuni
        ORDER BY nome
        """
    )
    comuni = [dict(r) for r in cur.fetchall()]
    conn.close()

    # ranking nazionale su tutti i comuni, poi filtro pilota
    for field, key in [("reddito_medio","_pct_reddito"),("eta_media","_pct_eta"),("ftth_pct","_pct_ftth"),("omi_medio","_pct_omi"),("differenziata_pct","_pct_diff")]:
        vals = sorted(c[field] for c in comuni if c.get(field) is not None)
        import bisect
        for c in comuni:
            if c.get(field) is not None:
                c[key] = round(100*bisect.bisect_left(vals, c[field])/len(vals))
    ranked = sorted([c for c in comuni if c.get("popolazione")], key=lambda x: -x["popolazione"])
    for i, c in enumerate(ranked, 1):
        c["_rank_pop"] = i
        c["_percentile"] = round(100 * (1 - i / len(ranked)), 1)
    # comuni vicini: 5 piu' prossimi per distanza tra centroidi
    import math
    geo = [c for c in comuni if c.get("latitudine") and c.get("longitudine")]
    for c in geo:
        cand = []
        for o in geo:
            if o is c: continue
            dlat = o["latitudine"]-c["latitudine"]; dlon = o["longitudine"]-c["longitudine"]
            if abs(dlat) > 0.6 or abs(dlon) > 0.8: continue
            km = 111.32*math.hypot(dlat, dlon*math.cos(math.radians(c["latitudine"])))
            cand.append((km, o))
        cand.sort(key=lambda x: x[0])
        c["_vicini"] = [(round(km,1), o) for km,o in cand[:5]]
    # comuni simili: finestra per popolazione, vicini per reddito/eta/ftth
    import math as _m, bisect as _b
    pool = sorted([c for c in comuni if c.get("popolazione") and c.get("reddito_medio")], key=lambda x: x["popolazione"])
    pops = [c["popolazione"] for c in pool]
    for c in pool:
        i = _b.bisect_left(pops, c["popolazione"])
        cand = []
        for o in pool[max(0,i-250):i+250]:
            if o is c: continue
            d = abs(o["reddito_medio"]-c["reddito_medio"])/5000 + abs((o.get("eta_media") or 45)-(c.get("eta_media") or 45))/5 + abs((o.get("ftth_pct") or 50)-(c.get("ftth_pct") or 50))/25
            cand.append((d,o))
        cand.sort(key=lambda x:x[0])
        c["_simili"] = [o for _,o in cand[:5]]
    pilot_file = Path(__file__).parent / "pilot100.json"
    if os.getenv("PILOT", "1") == "1" and pilot_file.exists():
        codes = {x["codice_istat"] for x in json.loads(pilot_file.read_text())}
        comuni = [c for c in comuni if c["codice_istat"] in codes]
    generated_at = datetime.now().isoformat()
    lastmod = generated_at.split("T")[0]

    by_region, by_province = generate_related_maps(comuni)

    # Home
    write_text(base / "index.html", build_home_html(comuni, generated_at), "home")

    # Listing pages
    write_text(base / "comuni" / "index.html", build_comuni_index_page(comuni, generated_at), "comuni-index")
    write_text(base / "regioni" / "index.html", build_regioni_page(comuni, generated_at), "regioni-index")
    write_text(base / "province" / "index.html", build_province_page(comuni, generated_at), "province-index")
    write_text(base / "statistiche" / "index.html", build_statistiche_page(comuni, generated_at), "statistiche-index")

    # Pagine statiche top-level: applica footer/consent/head contract minimo in modo uniforme.
    top_pages = [
      ("api.html", "API pubblica comuni italiani | DatiComuni.it", "Documentazione API pubblica con endpoint versionati per i dati comunali italiani."),
      ("privacy.html", "Privacy policy | DatiComuni.it", "Informativa privacy del progetto DatiComuni.it."),
      ("cookie.html", "Cookie policy | DatiComuni.it", "Informativa cookie e gestione consenso per DatiComuni.it."),
      ("terms.html", "Termini di utilizzo | DatiComuni.it", "Termini e condizioni d'uso del servizio DatiComuni.it."),
      ("contact.html", "Contatti | DatiComuni.it", "Contatti ufficiali del progetto DatiComuni.it."),
      ("note-legali.html", "Note legali | DatiComuni.it", "Note legali e riferimenti normativi del progetto DatiComuni.it."),
      ("licenza.html", "Licenza dati | DatiComuni.it", "Licenza dei dati pubblicati su DatiComuni.it."),
      ("partner.html", "Partner | DatiComuni.it", "Programma partner e sponsorship del progetto DatiComuni.it."),
    ]

    for filename, page_title, page_desc in top_pages:
      upgrade_existing_top_page(
        file_path=base / filename,
        title=page_title,
        description=page_desc,
        canonical=f"{SITE_URL}/{filename}",
        generated_at=generated_at,
      )

    comuni_urls = []
    generated = 0

    for c in comuni:
        slug = city_slug(c)
        rel_url = comune_rel_url(slug)
        abs_url = f"{SITE_URL}{rel_url}"
        if PREVIEW or (c.get("popolazione") or 0) >= 1000:
            comuni_urls.append(abs_url)

        reg_key = (c.get("nome_regione") or c.get("regione") or "").strip().lower()
        prov_key = (c.get("nome_provincia") or c.get("provincia") or "").strip().lower()
        related_region = [x for x in by_region.get(reg_key, []) if x["codice_istat"] != c["codice_istat"]]
        related_province = [x for x in by_province.get(prov_key, []) if x["codice_istat"] != c["codice_istat"]]

        target_path = base / "comuni" / slug / "index.html"
        legacy_path = base / slug / "index.html"

        if force or (not target_path.exists()):
            html_content = build_comune_html(c, generated_at, related_region, related_province)
            write_text(target_path, html_content, "comune")
            generated += 1


    home_urls = [
        f"{SITE_URL}/",
        f"{SITE_URL}/comuni/",
        f"{SITE_URL}/regioni/",
        f"{SITE_URL}/province/",
        f"{SITE_URL}/statistiche/",
    ]

    legal_urls = []
    for page in [
        "privacy.html",
        "cookie.html",
        "terms.html",
        "contact.html",
        "note-legali.html",
        "licenza.html",
        "partner.html",
    ]:
        page_path = base / page
        if page_path.exists():
            legal_urls.append(f"{SITE_URL}/{page}")

    api_urls = [f"{SITE_URL}/api/v1/comuni.json"]

    write_sitemap(base / "sitemap-home.xml", home_urls, lastmod)
    write_sitemap(base / "sitemap-comuni.xml", comuni_urls, lastmod)
    write_sitemap(base / "sitemap-legal.xml", legal_urls, lastmod)
    write_sitemap(base / "sitemap-api.xml", api_urls, lastmod)

    write_sitemap_index(
        base / "sitemap.xml",
        ["sitemap-home.xml", "sitemap-comuni.xml", "sitemap-legal.xml", "sitemap-api.xml"],
        lastmod,
    )

    robots = "\n".join(
        [
            "User-agent: *",
            "Disallow: /" if PREVIEW else "Allow: /",
            "Allow: /privacy.html",
            "Allow: /cookie.html",
            "Allow: /terms.html",
            "Allow: /contact.html",
            "Allow: /note-legali.html",
            "Allow: /licenza.html",
            "Allow: /partner.html",
            f"Sitemap: {SITE_URL}/sitemap.xml",
            "",
        ]
    )
    (base / "robots.txt").write_text(robots, encoding="utf-8")

    print(f"GENERATED {generated} / TOTAL {len(comuni)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    generate(force=args.force)
