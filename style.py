"""
style.py — Le thème visuel de StudyBuddy (mêmes couleurs et polices que le chatbot).

Palette : vert #1fc48a / #0c9b69, lavande #8a8ff0, orange #ef8a3e, or #dba52c,
encre #10241c, fond #f5faf8.
"""
import streamlit as st

from i18n import is_rtl, t

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600;9..40,700;9..40,800&family=Tajawal:wght@400;500;700;800&display=swap');

:root {
  --g1:#1fc48a; --g2:#0c9b69; --lav:#8a8ff0; --org:#ef8a3e; --gold:#dba52c;
  --ink:#10241c; --muted:#5f7b70; --bg:#f5faf8; --soft:#eaf4f0; --line:#dce8e3;
  --card:rgba(255,255,255,.78);
  --shadow:0 1px 2px rgba(16,60,44,.04), 0 12px 32px -8px rgba(16,60,44,.12);
  --shadow-lg:0 2px 4px rgba(16,60,44,.04), 0 24px 60px -12px rgba(16,60,44,.22);
}

html, body, [class*="css"], .stMarkdown, .stButton button, input, textarea, select, label, p, li {
  font-family:'DM Sans','Tajawal', system-ui, sans-serif;
}

/* ---------- Fond : grille estompée + halos colorés animés ---------- */
.stApp {
  background-color:var(--bg);
  background-image:
    linear-gradient(rgba(16,60,44,.04) 1px, transparent 1px),
    linear-gradient(90deg, rgba(16,60,44,.04) 1px, transparent 1px);
  background-size:44px 44px;
}
.stApp::before, .stApp::after {
  content:""; position:fixed; z-index:0; pointer-events:none; border-radius:50%;
  filter:blur(90px); opacity:.45;
}
.stApp::before {
  width:520px; height:520px; top:-160px; right:-120px;
  background:radial-gradient(circle, rgba(31,196,138,.55), transparent 65%);
  animation:sbFloat 18s ease-in-out infinite alternate;
}
.stApp::after {
  width:480px; height:480px; bottom:-180px; left:10%;
  background:radial-gradient(circle, rgba(138,143,240,.45), transparent 65%);
  animation:sbFloat 22s ease-in-out infinite alternate-reverse;
}
@keyframes sbFloat { from { transform:translate(0,0) scale(1); } to { transform:translate(-60px,50px) scale(1.15); } }
@keyframes sbUp { from { opacity:0; transform:translateY(14px); } to { opacity:1; transform:none; } }
@keyframes sbBob { 0%,100% { transform:translateY(0); } 50% { transform:translateY(-10px); } }
@keyframes sbPulse { 0%,100% { box-shadow:0 0 0 0 rgba(31,196,138,.45); } 70% { box-shadow:0 0 0 14px rgba(31,196,138,0); } }
@keyframes sbShine { from { background-position:0% 50%; } to { background-position:200% 50%; } }
@keyframes sbFlip { from { transform:rotateY(90deg); opacity:.3; } to { transform:rotateY(0); opacity:1; } }

header[data-testid="stHeader"] { background:transparent; }
.stAppDeployButton, #MainMenu, footer { display:none !important; }
[data-testid="stMainBlockContainer"], .block-container { padding-top:2.2rem; max-width:1280px; position:relative; z-index:1; }

h1, h2, h3 { font-family:'DM Serif Display','Tajawal', Georgia, serif !important; font-weight:400 !important; color:var(--ink); letter-spacing:-.01em; }

/* ---------- Boutons ---------- */
.stButton button, .stFormSubmitButton button, .stDownloadButton button {
  border-radius:999px; font-weight:600; padding:.5rem 1.25rem; border:1px solid var(--line);
  background:#fff; color:var(--ink); transition:all .2s ease;
}
.stButton button:hover, .stFormSubmitButton button:hover, .stDownloadButton button:hover {
  border-color:var(--g1); color:var(--g2); transform:translateY(-1px); box-shadow:0 6px 16px rgba(16,60,44,.08);
}
.stButton button[kind^="primary"], .stFormSubmitButton button[kind^="primary"],
.stButton button[data-testid^="stBaseButton-primary"], .stFormSubmitButton button[data-testid^="stBaseButton-primary"] {
  background:linear-gradient(135deg, var(--g1), var(--g2)); border:0; color:#fff !important;
  box-shadow:0 8px 22px rgba(31,196,138,.28);
}
.stButton button[kind^="primary"]:hover, .stButton button[data-testid^="stBaseButton-primary"]:hover,
.stFormSubmitButton button[data-testid^="stBaseButton-primary"]:hover {
  box-shadow:0 12px 28px rgba(31,196,138,.4); transform:translateY(-2px); filter:brightness(1.05);
}
.stButton button[kind="tertiary"] { border:0; background:transparent; box-shadow:none; color:var(--muted); }

/* ---------- Champs de saisie ---------- */
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"], .stNumberInput > div > div,
[data-testid="stDateInput"] [data-baseweb="input"], [data-testid="stTimeInput"] [data-baseweb="select"] > div {
  border-radius:14px !important; border-color:var(--line) !important; background:#fff !important;
}
[data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within, [data-baseweb="select"] > div:focus-within {
  border-color:var(--g1) !important; box-shadow:0 0 0 3px rgba(31,196,138,.15) !important;
}
[data-testid="stFileUploaderDropzone"] {
  border-radius:18px; border:2px dashed #bfe0d3; background:linear-gradient(135deg,#f3fbf8,#f4f4fe);
}
[data-testid="stForm"] {
  border:1px solid var(--line); border-radius:24px; background:var(--card); backdrop-filter:blur(12px);
  box-shadow:var(--shadow); padding:1.4rem 1.4rem 1rem;
}

/* ---------- Onglets façon segmented control ---------- */
[role="tablist"] {
  gap:6px; background:rgba(255,255,255,.75); border:1px solid var(--line); padding:6px; border-radius:999px;
  width:fit-content; max-width:100%; overflow-x:auto; backdrop-filter:blur(10px); box-shadow:var(--shadow);
  border-bottom:1px solid var(--line) !important;
}
[data-testid="stTab"], button[data-baseweb="tab"] {
  border-radius:999px !important; padding:8px 18px !important; height:auto !important; color:var(--muted);
  transition:all .2s ease; border:0 !important; margin:0 !important;
}
[data-testid="stTab"]:hover { background:var(--soft); }
[data-testid="stTab"][aria-selected="true"], button[data-baseweb="tab"][aria-selected="true"] {
  background:linear-gradient(135deg, var(--g1), var(--g2)); box-shadow:0 6px 16px rgba(31,196,138,.3);
}
[data-testid="stTab"][aria-selected="true"] p { color:#fff !important; }
[data-testid="stTab"] p { font-size:14px; font-weight:600; margin:0; }
.react-aria-SelectionIndicator, [data-baseweb="tab-highlight"], [data-baseweb="tab-border"] { display:none !important; }
[role="tabpanel"] { padding-top:1rem; }

/* Expanders, alertes, barres de progression */
[data-testid="stExpander"] details { border-radius:18px; border:1px solid var(--line); background:var(--card); }
[data-testid="stExpander"] summary:hover { color:var(--g2); }
[data-testid="stAlert"] { border-radius:16px; }
.stProgress > div > div > div > div { background:linear-gradient(90deg, var(--g1), var(--lav)); }

/* Conteneurs nommés « card… » → carte blanche en verre */
[class*="st-key-card"] {
  background:var(--card); border:1px solid var(--line); border-radius:24px; padding:20px 22px;
  box-shadow:var(--shadow); backdrop-filter:blur(12px); animation:sbUp .5s ease both;
}
[class*="st-key-course_"] {
  background:#fff; border:1px solid var(--line); border-radius:22px; padding:0 16px 16px; overflow:hidden;
  box-shadow:var(--shadow); transition:transform .25s ease, box-shadow .25s ease; animation:sbUp .5s ease both;
}
[class*="st-key-course_"]:hover { transform:translateY(-4px); box-shadow:var(--shadow-lg); }


/* ---------- Cartes de même taille : chaque rangée de colonnes s'étire sur la même hauteur ---------- */
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:only-child:has(> [class*="st-key-card"]),
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:only-child:has(.sb-card, .sb-stat) {
  flex:1 1 auto; display:flex; flex-direction:column; }
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [class*="st-key-card"] { flex:1 1 auto; box-sizing:border-box; }
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:has(.sb-card, .sb-stat) > [data-testid="stMarkdown"],
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:has(.sb-card, .sb-stat) > [data-testid="stMarkdown"] > div,
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:has(.sb-card, .sb-stat) [data-testid="stMarkdownContainer"] {
  flex:1 1 auto; height:100%; align-items:stretch; }
[data-testid="stColumn"] .sb-card { height:100%; box-sizing:border-box; }

/* ---------- Sidebar sombre ---------- */
section[data-testid="stSidebar"] {
  background:linear-gradient(180deg, #0f2a20 0%, #10241c 55%, #0b1b15 100%);
  border-right:0;
  width:clamp(250px, 19vw, 270px) !important; min-width:250px !important; max-width:270px !important;  /* barre latérale plus étroite */
}
section[data-testid="stSidebar"] * { color:#d6e8e0; }
section[data-testid="stSidebar"] hr { border-color:rgba(255,255,255,.08); margin:10px 0; }
section[data-testid="stSidebar"] .stButton button {
  background:transparent; border:0; justify-content:flex-start; text-align:left; padding:.55rem .9rem;
  border-radius:14px; color:#b9d3c8; font-weight:500; box-shadow:none;
}
section[data-testid="stSidebar"] .stButton button:hover { background:rgba(255,255,255,.06); color:#fff; transform:none; }
section[data-testid="stSidebar"] .stButton button[kind="primary"],
section[data-testid="stSidebar"] [data-testid^="stBaseButton-primary"] {
  background:linear-gradient(135deg, rgba(31,196,138,.95), rgba(12,155,105,.95)); color:#fff;
  box-shadow:0 8px 20px rgba(31,196,138,.25); font-weight:700;
}
section[data-testid="stSidebar"] .stButton button p { font-size:14.5px; }
section[data-testid="stSidebar"] .stButton button > div { justify-content:flex-start; width:100%; text-align:left; align-items:center; }
section[data-testid="stSidebar"] .stButton [data-testid="stMarkdownContainer"] { text-align:left; flex:1; min-width:0; }
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap:.35rem !important; }
section[data-testid="stSidebar"] .sb-logo { margin-bottom:14px; }
section[data-testid="stSidebar"] .sb-logo { color:#fff; }
section[data-testid="stSidebar"] .sb-logo b { color:var(--g1); }
.sb-navlabel { font-size:11px; line-height:1.2; letter-spacing:.12em; text-transform:uppercase; color:#6f9686 !important; font-weight:700; margin:0; padding:22px 0 4px 6px; }
/* Streamlit retire 1rem sous chaque bloc markdown : on l'annule pour les blocs de la sidebar qui contiennent du HTML */
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"]:has(.sb-navlabel),
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"]:has(.sb-me) { margin-bottom:0 !important; }
/* icônes des boutons : largeur fixe => tous les textes alignés (aucune taille modifiée) */
section[data-testid="stSidebar"] .stButton [data-testid="stIconEmoji"],
section[data-testid="stSidebar"] .stButton [data-testid="stIconMaterial"] { flex:0 0 1.5rem; width:1.5rem; text-align:center; margin-inline:0 .5rem; }
.sb-me { display:flex; align-items:center; gap:12px; padding:12px; border-radius:18px;
         background:rgba(255,255,255,.05); border:1px solid rgba(255,255,255,.07); }
.sb-me .av { width:44px; height:44px; border-radius:14px; display:grid; place-items:center; font-size:24px;
             background:linear-gradient(135deg, var(--g1), var(--lav)); }
.sb-me b { color:#fff !important; font-size:15px; display:block; }
.sb-me span { font-size:12.5px; color:#8fb3a4 !important; }
.sb-mini { display:flex; gap:8px; margin-top:10px; }
.sb-mini div { flex:1; text-align:center; padding:8px 4px; border-radius:12px; background:rgba(255,255,255,.04);
               border:1px solid rgba(255,255,255,.06); font-size:11px; color:#8fb3a4 !important; }
.sb-mini div b { display:block; font-size:16px; color:#fff !important; }

/* ---------- Logo ---------- */
.sb-logo { display:flex; align-items:center; gap:10px; font-family:'DM Serif Display','Tajawal',serif; font-size:25px; color:var(--ink); }
.sb-logo .mark { width:38px; height:38px; border-radius:12px; display:grid; place-items:center;
                 background:linear-gradient(135deg, var(--g1), var(--g2)); font-size:19px;
                 box-shadow:0 6px 16px rgba(31,196,138,.35); }
.sb-logo b { font-weight:400; color:var(--g2); }

/* ---------- Composants communs ---------- */
.sb-muted { color:var(--muted); font-size:13px; }
.sb-grad { background:linear-gradient(90deg, var(--lav), var(--g1), var(--lav)); background-size:200% auto;
           -webkit-background-clip:text; background-clip:text; color:transparent; animation:sbShine 6s linear infinite; }
.sb-pill { display:inline-flex; align-items:center; gap:8px; padding:6px 14px; border-radius:999px;
           background:rgba(255,255,255,.8); border:1px solid var(--line); font-size:13px; font-weight:600; color:var(--g2);
           box-shadow:0 4px 14px rgba(16,60,44,.06); }
.sb-pill .dot { width:8px; height:8px; border-radius:50%; background:var(--g1); animation:sbPulse 2s infinite; }
.sb-tag { display:inline-block; font-size:11.5px; font-weight:700; padding:3px 10px; border-radius:999px;
          background:var(--soft); color:var(--g2); }

.sb-head { display:flex; align-items:center; gap:16px; margin-bottom:22px; animation:sbUp .45s ease both; }
.sb-head .ico { width:56px; height:56px; border-radius:18px; display:grid; place-items:center; font-size:28px;
                background:#fff; border:1px solid var(--line); box-shadow:var(--shadow); flex-shrink:0; }
.sb-head h1 { margin:0 !important; padding:0 !important; font-size:38px !important; line-height:1.1 !important; }
.sb-head p { margin:4px 0 0; color:var(--muted); font-size:15px; }

.sb-stat { position:relative; overflow:hidden; background:var(--card); border:1px solid var(--line); border-radius:22px;
           padding:18px 20px; box-shadow:var(--shadow); backdrop-filter:blur(12px); animation:sbUp .5s ease both;
           transition:transform .25s ease, box-shadow .25s ease; height:176px; box-sizing:border-box; display:flex; flex-direction:column; }
.sb-stat .sb-bar { margin-top:auto; }
.sb-stat:hover { transform:translateY(-3px); box-shadow:var(--shadow-lg); }
.sb-stat::after { content:""; position:absolute; right:-30px; top:-30px; width:110px; height:110px; border-radius:50%;
                  background:var(--c); opacity:.10; }
.sb-stat .top { display:flex; align-items:center; justify-content:space-between; }
.sb-stat .ic { width:42px; height:42px; border-radius:14px; display:grid; place-items:center; font-size:21px;
               background:color-mix(in srgb, var(--c) 16%, white); }
.sb-stat .n { font-family:'DM Serif Display','Tajawal',serif; font-size:36px; line-height:1; color:var(--ink); margin-top:14px; }
.sb-stat .l { color:var(--muted); font-size:13px; margin-top:6px; font-weight:500; }
.sb-stat .s { font-size:12px; font-weight:700; color:var(--c); }
.sb-bar { height:6px; border-radius:99px; background:var(--soft); margin-top:12px; overflow:hidden; }
.sb-bar > i { display:block; height:100%; border-radius:99px; background:linear-gradient(90deg, var(--g1), var(--lav)); }

.sb-card { background:var(--card); border:1px solid var(--line); border-radius:24px; padding:22px;
           box-shadow:var(--shadow); height:100%; backdrop-filter:blur(12px); animation:sbUp .5s ease both;
           transition:transform .25s ease, box-shadow .25s ease; }
.sb-card:hover { transform:translateY(-4px); box-shadow:var(--shadow-lg); }
.sb-card .ic { width:50px; height:50px; border-radius:16px; display:grid; place-items:center; font-size:25px;
               background:color-mix(in srgb, var(--c, #1fc48a) 15%, white); }
.sb-card h4 { font-family:'DM Sans','Tajawal',sans-serif !important; font-size:16.5px; font-weight:700 !important; margin:14px 0 6px; color:var(--ink); }
.sb-card p { margin:0; color:var(--muted); font-size:14px; line-height:1.55; }

.sb-empty { text-align:center; padding:34px 20px; border:2px dashed var(--line); border-radius:24px; background:rgba(255,255,255,.55); }
.sb-empty .e { font-size:42px; animation:sbBob 3s ease-in-out infinite; }
.sb-empty h4 { font-family:'DM Sans','Tajawal',sans-serif !important; font-weight:700 !important; margin:8px 0 4px; }
.sb-empty p { color:var(--muted); margin:0; font-size:14px; }

.sb-ring { --p:0; --c:#1fc48a; width:150px; height:150px; border-radius:50%; margin:6px auto; display:grid; place-items:center;
           background:conic-gradient(var(--c) calc(var(--p) * 1%), var(--soft) 0); position:relative; }
.sb-ring::before { content:""; position:absolute; inset:14px; border-radius:50%; background:#fff; }
.sb-ring div { position:relative; text-align:center; }
.sb-ring b { font-family:'DM Serif Display','Tajawal',serif; font-size:32px; font-weight:400; display:block; line-height:1; }
.sb-ring span { font-size:12px; color:var(--muted); }

/* Bannière d'accueil du tableau de bord */
.sb-banner { position:relative; overflow:hidden; border-radius:28px; padding:30px 34px; color:#fff;
  background:linear-gradient(120deg, #0c9b69 0%, #1fc48a 55%, #8a8ff0 130%); box-shadow:0 22px 50px -16px rgba(12,155,105,.55);
  animation:sbUp .5s ease both; margin-bottom:20px; }
.sb-banner::before { content:""; position:absolute; inset:0;
  background-image:linear-gradient(rgba(255,255,255,.08) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.08) 1px, transparent 1px);
  background-size:32px 32px; mask-image:linear-gradient(90deg, transparent, #000); }
.sb-banner .blob { position:absolute; right:-40px; bottom:-80px; width:280px; height:280px; border-radius:50%; background:rgba(255,255,255,.12); }
.sb-banner .in { position:relative; display:flex; justify-content:space-between; gap:24px; flex-wrap:wrap; align-items:center; }
.sb-banner h1 { color:#fff !important; font-size:40px !important; margin:0 !important; padding:0 !important; }
.sb-banner .date { opacity:.85; font-size:14px; font-weight:600; text-transform:capitalize; }
.sb-banner q { display:block; margin-top:10px; max-width:560px; font-size:15px; opacity:.95; font-style:italic; }
.sb-banner small { opacity:.75; font-size:12.5px; }
.sb-flame { background:rgba(255,255,255,.16); border:1px solid rgba(255,255,255,.28); border-radius:22px; padding:14px 22px;
            text-align:center; backdrop-filter:blur(8px); min-width:130px; }
.sb-flame .f { font-size:34px; animation:sbBob 2.4s ease-in-out infinite; display:block; }
.sb-flame b { font-family:'DM Serif Display','Tajawal',serif; font-size:30px; font-weight:400; }
.sb-flame span { display:block; font-size:12px; opacity:.85; }

/* Listes (tâches, examens, cours récents) */
.sb-row { display:flex; align-items:center; gap:12px; padding:12px 14px; border-radius:16px; background:#fff;
          border:1px solid var(--line); margin-bottom:8px; transition:all .2s ease; }
.sb-row:hover { border-color:color-mix(in srgb, var(--c, #1fc48a) 50%, white); transform:translateX(3px); }
.sb-row .dot { width:38px; height:38px; border-radius:12px; display:grid; place-items:center; flex-shrink:0; font-size:18px;
               background:color-mix(in srgb, var(--c, #1fc48a) 15%, white); }
.sb-row .t { flex:1; min-width:0; }
.sb-row .t b { display:block; font-size:14.5px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.sb-row .t span { font-size:12.5px; color:var(--muted); }
.sb-row .badge { font-size:12px; font-weight:700; padding:4px 10px; border-radius:999px; white-space:nowrap;
                 background:color-mix(in srgb, var(--c, #1fc48a) 14%, white); color:var(--c, #0c9b69); }

/* Cartes de cours */
.sb-cover { height:92px; margin:0 -16px; position:relative; display:flex; align-items:flex-end; padding:14px 16px;
            background:linear-gradient(135deg, var(--c), color-mix(in srgb, var(--c) 55%, #10241c)); }
.sb-cover::after { content:""; position:absolute; inset:0; background-image:radial-gradient(rgba(255,255,255,.18) 1.5px, transparent 1.5px);
                   background-size:14px 14px; }
.sb-cover .em { position:absolute; right:14px; top:10px; font-size:42px; opacity:.9; z-index:1; }
.sb-cover .mt { position:relative; z-index:1; background:rgba(255,255,255,.22); color:#fff; font-size:11.5px; font-weight:700;
                padding:3px 10px; border-radius:999px; backdrop-filter:blur(6px); }
.sb-ctitle { font-weight:700; font-size:16px; margin:12px 0 2px; color:var(--ink); line-height:1.3;
             height:2.6em; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }  /* 2 lignes max => toutes les cartes de cours ont la même taille */

.sb-cline { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; margin-bottom:3px; }  /* une ligne : cartes de même hauteur */

/* Flashcard */
.sb-flash { perspective:1200px; margin:8px auto 16px; max-width:640px; }
.sb-flash .face { min-height:260px; border-radius:28px; padding:34px; display:flex; flex-direction:column; align-items:center;
                  justify-content:center; text-align:center; box-shadow:var(--shadow-lg); animation:sbFlip .45s ease both; position:relative; }
.sb-flash .front { background:#fff; border:1px solid var(--line); }
.sb-flash .back { background:linear-gradient(135deg, #0c9b69, #1fc48a 60%, #8a8ff0 140%); color:#fff; }
.sb-flash .lbl { position:absolute; top:16px; left:20px; font-size:11px; font-weight:800; letter-spacing:.14em; text-transform:uppercase; opacity:.6; }
.sb-flash .box { position:absolute; top:14px; right:18px; font-size:12px; font-weight:700; padding:3px 10px; border-radius:99px;
                 background:rgba(16,60,44,.07); }
.sb-flash .back .box { background:rgba(255,255,255,.2); }
.sb-flash .txt { font-family:'DM Serif Display','Tajawal',serif; font-size:28px; line-height:1.3; }
.sb-flash .back .txt { font-family:'DM Sans','Tajawal',sans-serif; font-size:20px; font-weight:500; }

/* Post-it */
.sb-note { border-radius:20px; padding:18px 18px 14px; height:200px; box-sizing:border-box; overflow:hidden; box-shadow:var(--shadow); position:relative;
           animation:sbUp .5s ease both; transition:transform .25s ease; }
.sb-exam { height:176px; box-sizing:border-box; overflow:hidden; }
.sb-exam h4 { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.sb-note:hover { transform:rotate(-1deg) translateY(-3px); }
.sb-note h5 { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; margin:0 0 8px; font-size:16px; font-weight:700; color:var(--ink); }
.sb-note p { display:-webkit-box; -webkit-line-clamp:5; -webkit-box-orient:vertical; overflow:hidden; margin:0; font-size:14px; white-space:pre-wrap; color:#24413a; line-height:1.5; }
.sb-note .pin { position:absolute; top:12px; right:14px; font-size:16px; }
.sb-note .d { font-size:11.5px; color:#5f7b70; margin-top:10px; }

/* Emploi du temps */
.sb-tt { display:grid; grid-template-columns:repeat(7, minmax(120px, 1fr)); gap:10px; overflow-x:auto; padding-bottom:6px; }
.sb-tt .col { background:rgba(255,255,255,.65); border:1px solid var(--line); border-radius:18px; padding:10px; min-height:180px; }
.sb-tt .col.today { border-color:var(--g1); box-shadow:0 0 0 3px rgba(31,196,138,.15); }
.sb-tt .day { font-weight:800; font-size:12.5px; text-transform:uppercase; letter-spacing:.08em; color:var(--muted); margin-bottom:8px; text-align:center; }
.sb-tt .slot { border-radius:12px; padding:8px 10px; margin-bottom:7px; border-left:4px solid var(--c);
               background:color-mix(in srgb, var(--c) 12%, white); font-size:12.5px; }
.sb-tt .slot b { display:block; font-size:13px; color:var(--ink); }

/* Heatmap d'activité */
.sb-heat { display:grid; grid-auto-flow:column; grid-template-rows:repeat(7, 14px); gap:4px; overflow-x:auto; padding:4px 0; }
.sb-heat i { width:14px; height:14px; border-radius:4px; background:var(--soft); display:block; }

/* Accueil public */
.sb-nav { display:flex; align-items:center; gap:26px; height:100%; justify-content:center; font-weight:600; color:var(--muted); font-size:14.5px; padding-top:8px; }
.sb-hero h1 { font-size:clamp(46px, 6.2vw, 82px) !important; line-height:1.02 !important; margin:22px 0 0 !important; letter-spacing:-.025em; }
.sb-hero p.lead { max-width:540px; margin:20px 0 26px; color:var(--muted); font-size:18px; line-height:1.6; }
.sb-mock { position:relative; height:470px; }
.sb-mock .w { position:absolute; background:#fff; border:1px solid var(--line); border-radius:22px; box-shadow:var(--shadow-lg); padding:16px 18px; }
.sb-mock .w1 { top:10px; left:6%; right:4%; animation:sbBob 6s ease-in-out infinite; }
.sb-mock .w2 { top:190px; left:0; width:52%; animation:sbBob 7s ease-in-out infinite .6s; }
.sb-mock .w3 { top:210px; right:0; width:44%; animation:sbBob 6.5s ease-in-out infinite 1.2s;
               background:linear-gradient(135deg,#0c9b69,#1fc48a); color:#fff; border:0; }
.sb-mock .w4 { top:370px; left:18%; width:62%; animation:sbBob 7.5s ease-in-out infinite .3s; }
.sb-mock .bars { display:flex; align-items:flex-end; gap:8px; height:80px; margin-top:12px; }
.sb-mock .bars i { flex:1; border-radius:8px 8px 4px 4px; background:linear-gradient(180deg, var(--g1), var(--g2)); }
.sb-mock .bars i:nth-child(even) { background:linear-gradient(180deg, var(--lav), #6f74d8); }
.sb-mock small { color:var(--muted); font-size:12px; font-weight:600; }
.sb-mock .w3 small { color:rgba(255,255,255,.8); }
.sb-mock .big { font-family:'DM Serif Display','Tajawal',serif; font-size:30px; }
.sb-chips { display:flex; gap:8px; flex-wrap:wrap; }
.sb-chip { padding:6px 13px; border-radius:999px; background:#fff; border:1px solid var(--line); font-size:13px; font-weight:600; color:var(--muted); }
.sb-strip { display:grid; grid-template-columns:repeat(4, 1fr); gap:14px; margin:40px 0 10px; }
.sb-strip div { text-align:center; padding:20px; border-radius:22px; background:rgba(255,255,255,.7); border:1px solid var(--line); }
.sb-strip b { display:block; font-family:'DM Serif Display','Tajawal',serif; font-size:40px; font-weight:400; color:var(--ink); line-height:1.1; }
.sb-strip span { color:var(--muted); font-size:13.5px; font-weight:500; }
.sb-section { text-align:center; margin:70px 0 28px; }
.sb-section .k { font-size:12px; font-weight:800; letter-spacing:.16em; text-transform:uppercase; color:var(--g2); }
.sb-section h2 { font-size:clamp(32px, 4vw, 48px) !important; margin:8px 0 6px !important; }
.sb-section p { color:var(--muted); max-width:560px; margin:0 auto; font-size:16px; }
.sb-step { text-align:left; }
.sb-step .num { font-family:'DM Serif Display','Tajawal',serif; font-size:56px; line-height:1; color:transparent;
                -webkit-text-stroke:1.5px var(--g1); }
.sb-cta { position:relative; overflow:hidden; text-align:center; border-radius:32px; padding:56px 30px 40px; margin-top:70px; color:#fff;
          background:linear-gradient(120deg, #10241c, #0c3a2a 50%, #0c9b69 120%); box-shadow:var(--shadow-lg); }
.sb-cta::before { content:""; position:absolute; width:400px; height:400px; border-radius:50%; left:-120px; top:-200px;
                  background:radial-gradient(circle, rgba(138,143,240,.5), transparent 65%); }
.sb-cta::after { content:""; position:absolute; width:400px; height:400px; border-radius:50%; right:-120px; bottom:-220px;
                 background:radial-gradient(circle, rgba(31,196,138,.6), transparent 65%); }
.sb-cta h2 { color:#fff !important; font-size:clamp(30px, 4vw, 46px) !important; position:relative; z-index:1; margin:0 !important; }
.sb-cta p { position:relative; z-index:1; opacity:.8; margin:10px 0 0; }
.sb-foot { text-align:center; color:var(--muted); font-size:13px; padding:40px 0 10px; }

/* Panneau visuel des pages connexion / inscription */
.sb-auth { border-radius:30px; padding:40px 36px; height:100%; min-height:540px; color:#fff; position:relative; overflow:hidden;
           background:linear-gradient(150deg, #10241c 0%, #0c6b4b 55%, #1fc48a 100%); box-shadow:var(--shadow-lg); }
.sb-auth::after { content:""; position:absolute; width:340px; height:340px; border-radius:50%; right:-110px; bottom:-110px;
                  background:radial-gradient(circle, rgba(138,143,240,.55), transparent 65%); }
.sb-auth h2 { color:#fff !important; font-size:38px !important; line-height:1.15 !important; position:relative; z-index:1; }
.sb-auth li { list-style:none; display:flex; gap:12px; align-items:flex-start; margin:16px 0; position:relative; z-index:1; font-size:15px; }
.sb-auth li span { width:34px; height:34px; border-radius:11px; background:rgba(255,255,255,.14); display:grid; place-items:center; flex-shrink:0; }
.sb-auth ul { padding:0; margin:26px 0 0; }
.sb-auth .q { position:relative; z-index:1; margin-top:30px; padding:16px 18px; border-radius:18px; background:rgba(255,255,255,.1);
              border:1px solid rgba(255,255,255,.18); font-style:italic; font-size:14px; }

/* Correction de quiz */
.sb-qa { border-radius:16px; padding:12px 16px; margin:6px 0 14px; font-size:14px; }
.sb-qa.ok { background:#e6f8f0; border:1px solid #b5e8d2; color:#0b6e4b; }
.sb-qa.ko { background:#fdf0e7; border:1px solid #f6cfb1; color:#9a4d14; }

/* Chatbot (emplacement réservé) */
.sb-chat-slot { position:fixed; right:26px; bottom:26px; z-index:1000; display:flex; align-items:center; gap:10px; }
.sb-chat-slot .bubble { width:60px; height:60px; border-radius:20px; display:grid; place-items:center; font-size:27px;
  background:linear-gradient(135deg, var(--g1), var(--g2)); box-shadow:0 12px 30px rgba(12,155,105,.4); animation:sbPulse 2.6s infinite; }
.sb-chat-slot .label { background:#fff; border:1px solid var(--line); border-radius:14px; padding:8px 14px; font-size:13px;
  font-weight:600; color:var(--muted); box-shadow:0 6px 18px rgba(16,60,44,.08); opacity:0; transform:translateX(8px); transition:all .25s ease; }
.sb-chat-slot:hover .label { opacity:1; transform:none; }

@media (max-width: 900px) {
  .sb-strip { grid-template-columns:repeat(2, 1fr); }
  .sb-mock { display:none; }
  .sb-head h1 { font-size:30px !important; }
}
</style>
"""


# Arabe : la page se lit de droite à gauche
CSS_RTL = """
<style>
.stApp, section[data-testid="stSidebar"], [data-testid="stToast"], div[data-baseweb="popover"] { direction:rtl; }
[data-testid="stMain"] p, [data-testid="stMain"] li, [data-testid="stMain"] label, [data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3, [data-testid="stMain"] h4,
[data-testid="stMain"] input, [data-testid="stMain"] textarea { text-align:right; }
section[data-testid="stSidebar"] .stButton button { justify-content:flex-start; text-align:right; }
section[data-testid="stSidebar"] .stButton [data-testid="stMarkdownContainer"] { text-align:right; }
.sb-step { text-align:right; }
.sb-tt .slot { border-left:0; border-right:4px solid var(--c); }
.sb-flash .lbl { left:auto; right:20px; }
.sb-flash .box { right:auto; left:18px; }
.sb-note .pin { right:auto; left:14px; }
.sb-chat-slot { right:auto; left:26px; flex-direction:row-reverse; }
h1, h2, h3, .sb-logo, .sb-stat .n, .sb-flash .txt { letter-spacing:0; }
</style>
"""


def apply_style():
    st.markdown(CSS, unsafe_allow_html=True)
    if is_rtl():
        st.markdown(CSS_RTL, unsafe_allow_html=True)


def logo():
    st.markdown(
        '<div class="sb-logo"><span class="mark">🎓</span><span>Study<b>Buddy</b></span></div>',
        unsafe_allow_html=True,
    )


def chatbot_slot():
    """Bulle en bas à droite : c'est ici que le chatbot sera intégré plus tard."""
    st.markdown(
        '<div class="sb-chat-slot"><span class="label">💡 ' + t("Assistant IA bientôt disponible") + '</span>'
        '<span class="bubble">💬</span></div>',
        unsafe_allow_html=True,
    )