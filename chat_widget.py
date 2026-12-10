"""
chat_widget.py — Fenêtre de chat flottante de l'assistant StudyBuddy, visible sur toutes les pages.

- Étudiant connecté : l'assistant interroge le chatbot n8n (cours, quiz, résumés…) et garde un historique.
- Visiteur non connecté : l'assistant explique les fonctionnalités et invite à se connecter.
"""
import itertools
import re
import threading
import time
import uuid

import streamlit as st

import chatbot
import database as db
import mailer
from i18n import is_rtl, langue, t

# Pages de l'application accessibles depuis le chat : (page, emoji, nom, mots-clés ; le 1er sert aussi pour les réponses du bot)
PAGES_LIENS = [
    ("quiz", "🎯", "Quiz", ("quiz", "qcm", "évaluation", "evaluation", "teste-moi", "tester")),
    ("flashcards", "🃏", "Flashcards", ("flashcard", "carte", "leitner", "répétition", "repetition")),
    ("cours", "📚", "Mes cours", ("mes cours", "cours", "document", "pdf", "bibliothèque", "résumé", "resume", "fiche")),
    ("focus", "🍅", "Pomodoro", ("pomodoro", "focus", "minuteur", "concentration")),
    ("planning", "📅", "Planning", ("planning", "examen", "tâche", "tache", "emploi du temps", "agenda")),
    ("notes", "🗒️", "Notes", ("notes rapides", "note rapide", "mémo", "memo")),
    ("moyenne", "🧮", "Moyenne", ("moyenne", "coefficient")),
    ("stats", "📈", "Statistiques", ("statistique", "progression", "série", "serie", "progrès", "progres")),
    ("profil", "👤", "Profil", ("profil", "mot de passe", "avatar")),
    ("tableau", "🏠", "Tableau de bord", ("tableau de bord", "accueil")),
]
try:
    from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx
except Exception:  # anciennes versions de Streamlit
    add_script_run_ctx = get_script_run_ctx = None

_TACHES = {}  # session -> réponse de l'assistant en cours de calcul : {"fini": bool, "erreur": str ou None}
_DEMANDE_MAIL = re.compile(r"\b(envoie|envoyer|envoi|send)\b.*\b(mail|e-mail|email|courriel)\b", re.I)

SUGGESTIONS_ETUDIANT = [
    ("📋", "Résumer mon cours", "Fais-moi un résumé de mon cours"),
    ("🎯", "Me faire un quiz", "Fais-moi un quiz de 5 questions sur mon cours"),
    ("🧠", "Me poser des questions", "Pose-moi des questions pour réviser"),
]
SUGGESTIONS_VISITEUR = [
    "Quelles sont les fonctionnalités ?",
    "C'est gratuit ?",
    "Comment réviser avec StudyBuddy ?",
]

CSS = """
<style>
.st-key-chat_fab { position:fixed; right:26px; bottom:26px; z-index:1002; width:auto !important; }
.st-key-chat_fab button { width:60px; height:60px; min-height:60px; padding:0; border-radius:20px; font-size:26px; border:0;
  color:#fff; background:linear-gradient(135deg, var(--g1), var(--g2)); box-shadow:0 12px 30px rgba(12,155,105,.4);
  animation:sbPulse 2.6s infinite; }
.st-key-chat_fab button:hover { color:#fff; transform:scale(1.06); }

.st-key-chat_panel { position:fixed; right:26px; bottom:96px; z-index:1001; width:430px; max-width:calc(100vw - 32px);
  max-height:calc(100vh - 100px);
  background:#fff; border:1px solid var(--line); border-radius:22px; box-shadow:0 24px 60px rgba(16,60,44,.28);
  overflow:hidden; gap:0 !important; padding:0 !important; }
.st-key-chat_panel > div { flex:0 0 auto !important; min-height:0; }
.st-key-chat_panel > div:has(> .st-key-chat_msgs) { height:auto !important; }
.st-key-chat_head { background:linear-gradient(135deg, var(--g1), var(--g2)); padding:12px 12px 12px 16px; gap:6px !important; }
.st-key-chat_head { position:relative; cursor:pointer; }
.st-key-chat_head .st-key-chat_title { position:absolute !important; inset:0; z-index:1; width:100% !important; height:100% !important; }
.st-key-chat_head .st-key-chat_title button { position:absolute; inset:0; width:100% !important; height:100% !important; min-height:0 !important;
  padding:0; margin:0; border:0; border-radius:0; background:transparent !important; opacity:0; cursor:pointer; }
.st-key-chat_head [data-testid="stColumn"]:not(:first-child) { position:relative; z-index:2; cursor:default; }
.st-key-chat_head .ct b { display:block; color:#fff; font-size:16px; line-height:1.2; }
.st-key-chat_head .ct span { color:rgba(255,255,255,.85); font-size:12px; }
.st-key-chat_head button { background:rgba(255,255,255,.2); border:0; color:#fff; min-height:34px; height:34px;
  padding:0 6px; border-radius:12px; }
.st-key-chat_head button:hover { background:rgba(255,255,255,.35); color:#fff; }
.st-key-chat_head [data-testid="stPopoverButton"] div[aria-hidden="true"] { display:none; }
.st-key-chat_head [data-testid="stPopover"] button, .st-key-chat_head button { font-size:16px; justify-content:center; }
.st-key-chat_panel .st-key-chat_msgs { padding:10px 12px 0; flex:0 0 auto !important;
  height:clamp(260px, calc(100vh - 290px), 620px) !important; }
.st-key-chat_panel [data-testid="stChatMessage"] { padding:8px 10px; border-radius:16px; background:#eefaf4; }
.st-key-chat_panel [data-testid="stChatMessage"]:has([data-testid*="AvatarUser"]) { background:#f0f0ff; }
.st-key-chat_panel [data-testid="stChatMessage"] { padding:10px 12px; border:1px solid #d6efe2; margin-bottom:6px; }
.st-key-chat_panel [data-testid="stChatMessage"]:has([data-testid*="AvatarUser"]) { border-color:#dcdcf6; }
.st-key-chat_panel [data-testid="stChatMessage"] p, .st-key-chat_panel [data-testid="stChatMessage"] li { font-size:14.5px; line-height:1.55; }
.st-key-chat_panel [data-testid="stChatMessage"] a { color:#0c8a5f; font-weight:600; }
.chat-mode { display:inline-block; font-size:11px; font-weight:700; letter-spacing:.3px; color:#0c8a5f; background:#d9f3e7;
  border-radius:999px; padding:2px 10px; margin-bottom:6px; }
.st-key-chat_msgs [data-testid="stHorizontalBlock"] button { border-radius:999px; }

/* --- Design : fond doux, bulles de l'assistant blanches, bulles de l'étudiant vertes à droite --- */
.st-key-chat_panel .st-key-chat_msgs { background:#f5faf7; overflow-x:hidden !important; }
.st-key-chat_panel .st-key-chat_msgs * { max-width:100%; }
.st-key-chat_panel [data-testid="stChatMessage"] { background:#fff; border:1px solid #e1eee7; border-radius:18px 18px 18px 6px;
  box-shadow:0 2px 10px rgba(16,60,44,.06); margin-right:28px; width:auto !important; max-width:calc(100% - 28px);
  box-sizing:border-box; overflow-wrap:anywhere; }
.st-key-chat_panel [data-testid="stChatMessage"]:has([data-testid*="AvatarUser"]) {
  flex-direction:row-reverse; margin:0 0 6px auto; width:fit-content !important; max-width:calc(100% - 56px);
  border:0; border-radius:18px 18px 6px 18px;
  background:linear-gradient(135deg, var(--g1), var(--g2)); box-shadow:0 4px 14px rgba(12,155,105,.28); }
.st-key-chat_panel [data-testid="stChatMessage"]:has([data-testid*="AvatarUser"]) [data-testid*="AvatarUser"] { display:none; }
.st-key-chat_panel [data-testid="stChatMessage"]:has([data-testid*="AvatarUser"]) p { color:#fff; }
.chat-hero { text-align:center; padding:26px 12px 14px; }
.chat-hero .chat-hero-ico { width:64px; height:64px; border-radius:20px; margin:0 auto 12px; display:flex; align-items:center; justify-content:center;
  font-size:32px; background:linear-gradient(135deg, var(--g1), var(--g2)); box-shadow:0 10px 24px rgba(12,155,105,.35); }
.chat-hero b { display:block; font-size:21px; color:#0f2e23; margin-bottom:4px; }
.chat-hero span { font-size:14px; color:#5c7a6c; }
.st-key-chat_msgs .st-key-chat_sugg_box { padding:4px 4px 0; gap:8px !important; }
.st-key-chat_msgs .st-key-chat_sugg_box button { justify-content:flex-start; text-align:left; border-radius:16px; padding:12px 16px;
  min-height:52px; font-size:15px; font-weight:600; background:#fff; border:1px solid #d6efe2; box-shadow:0 2px 8px rgba(16,60,44,.06);
  transition:transform .15s, border-color .15s, box-shadow .15s; }
.st-key-chat_msgs .st-key-chat_sugg_box button:hover { transform:translateY(-2px); border-color:var(--g1);
  box-shadow:0 8px 18px rgba(12,155,105,.18); color:#0c8a5f; }
.st-key-chat_in_box [data-testid="stChatInput"] { border-radius:999px; background:#fff; border:1.5px solid #cfe8dc; box-shadow:0 2px 8px rgba(16,60,44,.06); }
.st-key-chat_in_box [data-testid="stChatInput"]:focus-within { border-color:var(--g1); box-shadow:0 0 0 3px rgba(12,155,105,.15); }
.st-key-chat_msgs [data-testid="stExpander"] { border-radius:14px; margin:2px 0 10px; }
.st-key-chat_msgs [class*="st-key-mailrow_"] { margin:2px 0 12px; }
.st-key-chat_msgs [class*="st-key-mailrow_"] button, .st-key-chat_msgs [class*="st-key-mailrow_"] a {
  min-height:40px; border:1.5px solid var(--g1); color:#0c8a5f; background:#fff; font-weight:700; font-size:14px; border-radius:12px; }
.st-key-chat_msgs [class*="st-key-mailrow_"] button:hover, .st-key-chat_msgs [class*="st-key-mailrow_"] a:hover {
  background:#e9f8f1; color:#0c8a5f; border-color:var(--g1); }
.st-key-chat_msgs [class*="st-key-fiche_"] { border-radius:12px; padding:12px 16px 2px; margin:10px 0; gap:.45rem !important;
  border-left:4px solid var(--fc); background:var(--fb); }
.st-key-chat_msgs [class*="st-key-fiche_blue_"] { --fc:#5b7cf0; --fb:#f1f4ff; }
.st-key-chat_msgs [class*="st-key-fiche_green_"] { --fc:#12b886; --fb:#ecfaf3; }
.st-key-chat_msgs [class*="st-key-fiche_amber_"] { --fc:#f5a524; --fb:#fff8e8; }
.st-key-chat_msgs [class*="st-key-fiche_orange_"] { --fc:#ee7a3a; --fb:#fff1e8; }
.st-key-chat_msgs [class*="st-key-fiche_purple_"] { --fc:#8b6cf0; --fb:#f4f0ff; }
.st-key-chat_msgs [class*="st-key-fiche_"] [data-testid="stMarkdownContainer"] { margin-bottom:0 !important; }
.st-key-chat_msgs [class*="st-key-fiche_"] p, .st-key-chat_msgs [class*="st-key-fiche_"] li { margin:0 0 6px; line-height:1.55; }
.st-key-chat_msgs [class*="st-key-fiche_"] ul { margin:0; padding-left:1.2rem; }
.fiche-t { font-weight:800; font-size:13px; letter-spacing:.4px; text-transform:uppercase; color:var(--fc); line-height:1.3; }
.st-key-chat_guest { padding:6px 12px 0; }
.st-key-chat_guest button { min-height:36px; font-size:13px; }
.st-key-chat_in_box { padding:8px 12px 12px; }
.st-key-chat_msgs button { min-height:32px; padding:2px 10px; font-size:12.5px; }
@media (max-width: 640px) { .st-key-chat_panel { right:16px; bottom:92px; } .st-key-chat_fab { right:16px; bottom:16px; } }

/* --- Écrans étroits (téléphone) : le chat prend presque tout l'écran, l'en-tête reste sur une ligne --- */
@media (max-width: 640px) {
  .st-key-chat_panel { left:8px !important; right:8px !important; bottom:84px; width:auto !important; max-width:none;
    max-height:calc(100dvh - 96px); border-radius:18px; }
  .st-key-chat_panel .st-key-chat_msgs { height:clamp(200px, calc(100dvh - 300px), 560px) !important; }
  .st-key-chat_head [data-testid="stHorizontalBlock"] { flex-wrap:nowrap !important; gap:4px !important; }
  .st-key-chat_head [data-testid="stColumn"] { min-width:0 !important; width:auto !important; flex:1 1 0 !important; }
  .st-key-chat_head [data-testid="stColumn"]:first-child { flex:3 1 0 !important; }
  .st-key-chat_head button { min-height:32px; height:32px; padding:0 2px; }
  .st-key-chat_head .ct b { font-size:14px; }
  .st-key-chat_head .ct span { font-size:11px; }
  .st-key-chat_fab { right:12px; bottom:12px; }
  .st-key-chat_fab button { width:52px; height:52px; min-height:52px; font-size:22px; }
  .st-key-chat_panel [data-testid="stChatMessage"] { margin-right:8px; max-width:calc(100% - 8px); }
  .st-key-chat_panel [data-testid="stChatMessage"]:has([data-testid*="AvatarUser"]) { max-width:calc(100% - 24px); }
  .st-key-chat_msgs [data-testid="stHorizontalBlock"] { flex-wrap:wrap !important; }
  .st-key-chat_msgs [data-testid="stHorizontalBlock"] [data-testid="stColumn"] { min-width:30% !important; }
}
/* la flèche d'envoi reste toujours cliquable */
.st-key-chat_in_box [data-testid="stChatInputSubmitButton"] { position:relative; z-index:5; pointer-events:auto; cursor:pointer; }
</style>
"""

CSS_RTL = """<style>
.st-key-chat_fab { right:auto; left:26px; } .st-key-chat_panel { right:auto; left:26px; direction:rtl; }
</style>"""


# Secours : si la flèche ne réagit pas au clic, on déclenche l'envoi comme avec la touche Entrée.
_JS_ENVOI = """<script>
const doc = window.parent.document;
function lier() {
  const bouton = doc.querySelector('.st-key-chat_in_box [data-testid="stChatInputSubmitButton"]');
  if (bouton && !bouton.dataset.sbLie) {
    bouton.dataset.sbLie = "1";
    bouton.addEventListener("click", function (e) {
      const zone = doc.querySelector('.st-key-chat_in_box textarea');
      if (zone && zone.value.trim()) {
        e.preventDefault(); e.stopImmediatePropagation();
        zone.focus();
        zone.dispatchEvent(new KeyboardEvent("keydown", {key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true, cancelable: true}));
      }
    }, true);
  }
}
setInterval(lier, 400);
</script>"""


def ouvrir_chat(question=None, fichier=None):
    """Ouvre le chat (depuis n'importe quelle page) et, si besoin, y envoie une question dans une nouvelle conversation.
    `fichier` : cours indexé que l'assistant doit utiliser."""
    ss = st.session_state
    ss.chat_open = True
    if fichier:
        ss.chat_fichier = ss["chat_fichier_sel"] = fichier
        ss._fichier_choisi = True
        ss.conv_id = None  # nouvelle conversation sur ce cours
    if question:
        ss.conv_id = None
        ss.chat_sugg = question
    st.rerun()


def ajouter_au_chat(user, titre, echanges, fichier=None):
    """Crée une conversation avec ces messages [(role, texte, mode), …] et ouvre le chat dessus (sans recharger la page)."""
    ss = st.session_state
    cid = db.create_conversation(user["id"], titre, (fichier if fichier is not None else ss.get("chat_fichier", "")).strip())
    for role, texte, mode in echanges:
        db.add_chat_message(cid, role, texte, mode)
    ss.conv_id = cid
    ss.chat_open = True


def poster_dans_chat(user, titre, echanges, fichier=None):
    """Comme ajouter_au_chat, puis recharge la page pour afficher le chat."""
    ajouter_au_chat(user, titre, echanges, fichier)
    st.rerun()


def liens_pour(question, reponse, mode=None):
    """Pages à proposer sous une réponse du bot : celles dont la question ou la réponse parle."""
    q, r = (question or "").lower(), (reponse or "").lower()
    trouves = []
    if mode in ("QUIZ", "FEEDBACK"):
        trouves.append("quiz")
    if mode == "RESUME":
        trouves.append("cours")
    for page, _ic, _nom, mots in PAGES_LIENS:
        if page not in trouves and (any(m in q for m in mots) or mots[0] in r):
            trouves.append(page)
    return [p for p in PAGES_LIENS if p[0] in trouves][:3]


def _correction_quiz(user, m):
    """Sous un quiz du chat : l'étudiant saisit ses réponses (ex. 1B 2A 3D) et reçoit sa correction + un feedback personnalisé."""
    import ai
    import study_tools as tools
    from i18n import langue as _langue
    with st.expander("✅ " + t("Je réponds à ce quiz")):
        reps = st.text_input(t("Tes réponses (ex : 1B 2A 3C 4D 5B)"), key=f"qrep_{m['id']}")
        if st.button(t("Corriger mon quiz"), key=f"qcorr_{m['id']}", type="primary"):
            if not reps.strip():
                st.warning(t("Écris tes réponses, par exemple : 1B 2A 3C 4D 5B"))
                return
            if not ai.disponible():
                st.error(t("L'assistant IA n'est pas configuré : ajoute la clé API dans .streamlit/secrets.toml."))
                return
            ss = st.session_state
            cours = db.get_course_by_index((ss.get("chat_fichier") or "").strip(), user["id"])
            extraits = []
            if cours:  # passages du cours qui servent de référence pour chaque question
                for bloc in re.split(r"\n(?=\s*\**\s*\d+\s*[.)])", m["texte"]):
                    e = tools.extrait_pertinent(cours["contenu"], bloc)
                    if e and e not in extraits:
                        extraits.append(e)
            with st.spinner(t("Ton coach corrige ton quiz…")):
                try:
                    texte = ai.feedback_quiz_chat(m["texte"], reps.strip(), extraits[:8],
                                                  user["nom"].split()[0], _langue())
                except ai.AIError as e:
                    st.error(str(e))
                    return
            db.add_chat_message(ss.conv_id, "etudiant", f"{t('Mes réponses au quiz')} : {reps.strip()}")
            db.add_chat_message(ss.conv_id, "bot", texte, "FEEDBACK")
            st.rerun()


def _actions(user, m, question):
    """Boutons sous une réponse du bot : liens vers les pages de l'application + envoi par mail."""
    from ui import go
    if m.get("mode") == "QUIZ":
        _correction_quiz(user, m)
    liens = liens_pour(question, m["texte"], m.get("mode"))
    if liens:
        cols = st.columns(len(liens), gap="small")
        for col, (page, ic, nom, _mots) in zip(cols, liens):
            if col.button(f"{ic} {t(nom)}", key=f"lien_{m['id']}_{page}", help=t("Aller à la page « {nom} »", nom=t(nom))):
                st.session_state._chat_garder = True  # navigation voulue depuis le chat : il reste ouvert
                go(page)
    with st.container(key=f"mailrow_{m['id']}"):
        mailer.bouton_mail(user, "StudyBuddy — réponse de l'assistant", m["texte"], key=f"mail_{m['id']}", large=True)


_MOTS_FICHE = ("TITRE", "POINTS CLES", "POINTS CLÉS", "A RETENIR", "À RETENIR", "EXEMPLE", "SCORE",
               "POINTS CORRECTS", "A AMELIORER", "À AMÉLIORER", "CONSEIL")
_RE_FICHE = re.compile(r"(?:(?<=\s)|^)(" + "|".join(_MOTS_FICHE) + r")\s*:")


def _sections(texte):
    """Découpe une fiche de résumé ou une évaluation du chatbot en [(mot, contenu)]. Renvoie (None, "") si ce n'est pas une fiche."""
    corps, source = texte, ""
    m = re.search(r"\n\s*\*?\s*📚 Source.*$", texte, re.S)
    if m:
        corps, source = texte[:m.start()], texte[m.start():].strip()
    reperes = list(_RE_FICHE.finditer(corps))
    if len(reperes) < 2 or corps[:reperes[0].start()].strip():
        return None, ""
    fin = [r.start() for r in reperes[1:]] + [len(corps)]
    return [(r.group(1), corps[r.end():f].strip()) for r, f in zip(reperes, fin)], source


_COMPTEUR_FICHES = itertools.count()
_CARTES = {  # mot de la fiche : (couleur, icône, titre)
    "POINTS CLES": ("blue", "🔑", "Points clés"), "POINTS CLÉS": ("blue", "🔑", "Points clés"),
    "A RETENIR": ("green", "⭐", "À retenir"), "À RETENIR": ("green", "⭐", "À retenir"),
    "EXEMPLE": ("amber", "💡", "Exemple"),
    "POINTS CORRECTS": ("green", "✅", "Points corrects"),
    "A AMELIORER": ("orange", "🔧", "À améliorer"), "À AMÉLIORER": ("orange", "🔧", "À améliorer"),
    "CONSEIL": ("purple", "💬", "Conseil"),
}


def _rendre_fiche(sections, source):
    """Affiche une fiche (résumé, évaluation) : titre, puis des cartes à bordure colorée, une par rubrique."""
    for mot, corps in sections:
        if not corps:
            continue
        if mot == "TITRE":
            st.markdown(f"#### 📘 {corps}")
        elif mot == "SCORE":
            n = re.match(r"\s*(\d+(?:[.,]\d+)?)\s*/\s*(\d+)", corps)
            couleur = "green"
            if n:
                r = float(n.group(1).replace(",", ".")) / max(float(n.group(2)), 1)
                couleur = "green" if r >= 0.7 else "orange" if r >= 0.5 else "red"
            st.markdown(f"#### 🏆 {t('Score')} : :{couleur}[**{corps}**]")
        elif mot in _CARTES:
            couleur, ic, titre = _CARTES[mot]
            with st.container(key=f"fiche_{couleur}_{next(_COMPTEUR_FICHES)}"):
                st.markdown(f'<div class="fiche-t">{ic} {t(titre)}</div>', unsafe_allow_html=True)
                st.markdown(corps)
    if source:
        st.markdown(source)


def _bulle(role, texte, mode=None):
    ensemble = role == "etudiant"
    with st.chat_message("user" if ensemble else "assistant", avatar="user" if ensemble else "🤖"):
        if ensemble:
            st.markdown(texte)
            return
        sections, source = _sections(texte)
        if sections:
            _rendre_fiche(sections, source)
        elif mode == "QUIZ":  # numéros des questions en couleur
            st.markdown(re.sub(r"(?m)^(\d+)\.\s+(.+)$", r"**:green[\1.] \2**", texte))
        else:
            st.markdown(texte)


def _libelle_cours(uid):
    """Nom du cours utilisé par l'assistant, pour l'afficher dans l'en-tête."""
    import html
    ss = st.session_state
    f = (ss.get("chat_fichier") or "").strip()
    if not f:
        return html.escape(t("Sans support de cours"))
    titres = {i["nom_fichier"]: i["titre"] for i in db.get_indexed_courses(uid)}
    nom = titres.get(f, f)
    return html.escape(t("Cours : {nom}", nom=nom if len(nom) <= 30 else nom[:29] + "…"))


def _entete(user):
    ss = st.session_state
    with st.container(key="chat_head"):
        colonnes = st.columns([3, 1, 1, 1, 1, 1] if user else [8, 1], vertical_alignment="center")
        with colonnes[0]:
            sous_titre = _libelle_cours(user["id"]) if user else t("Assistant IA en ligne")
            st.markdown('<div class="ct"><b>🎓 StudyBuddy</b><span>● ' + sous_titre + '</span></div>',
                        unsafe_allow_html=True)
            if st.button("Fermer", key="chat_title", help=t("Cliquer sur l'en-tête pour fermer l'assistant")):
                ss.chat_open = False
                st.rerun()
        if user:
            with colonnes[1].popover("", icon=":material/attach_file:", help=t("Support de cours utilisé par l'assistant"), width="stretch"):
                _choix_cours(user["id"])
            with colonnes[2].popover("", icon=":material/explore:", help=t("Aller à une page"), width="stretch"):
                _navigation()
            with colonnes[3].popover("", icon=":material/history:", help=t("Historique"), width="stretch"):
                _historique(user["id"])
            if colonnes[4].button("", icon=":material/add:", key="chat_new", help=t("Nouvelle conversation"), width="stretch"):
                ss.conv_id = None
                st.rerun()
        if colonnes[-1].button("", icon=":material/close:", key="chat_close", help=t("Fermer"), width="stretch"):
            ss.chat_open = False
            st.rerun()


def _choix_cours(uid):
    """Choix du support de cours : cours par défaut, cours que l'étudiant a indexés, ou aucun (réponse avec références)."""
    ss = st.session_state
    indexes = db.get_indexed_courses(uid)
    titres = {i["nom_fichier"]: " ".join((i["titre"] or "").split()) for i in indexes}
    options = list(titres) + [""]  # uniquement les cours ajoutés par cet étudiant, puis « sans support de cours »
    if ss.chat_fichier not in options:  # ancien choix (cours supprimé, fichier d'un autre compte…) : on le remplace
        ss.chat_fichier = options[0]
    titres[""] = t("Sans support de cours (réponse avec références)")
    choix = st.selectbox(t("Support de cours utilisé par l'assistant"), options, index=options.index(ss.chat_fichier),
                         format_func=lambda f: titres.get(f, f), key="chat_fichier_sel")
    if choix != ss.chat_fichier:
        ss._fichier_choisi = True  # l'étudiant a choisi lui-même : on ne change plus sa sélection
    ss.chat_fichier = choix


def _navigation():
    """Liste de toutes les pages : on passe de l'une à l'autre sans fermer le chat."""
    from ui import go
    for page, ic, nom, _mots in PAGES_LIENS:
        if st.button(f"{ic} {t(nom)}", key=f"navchat_{page}", width="stretch",
                     type="primary" if st.session_state.get("page") == page else "secondary"):
            st.session_state._chat_garder = True  # navigation voulue depuis le chat : il reste ouvert
            go(page)


def _historique(uid):
    ss = st.session_state
    convs = db.get_conversations(uid)
    if not convs:
        st.caption(t("Ton historique apparaîtra ici."))
    for c in convs[:25]:
        a, b = st.columns([0.8, 0.2], vertical_alignment="center")
        actuelle = c["id"] == ss.get("conv_id")
        if a.button(f"💬 {c['titre'][:30]}", key=f"conv_{c['id']}", width="stretch",
                    type="primary" if actuelle else "secondary", help=c["date"]):
            ss.conv_id = c["id"]
            st.rerun()
        if b.button("🗑️", key=f"delconv_{c['id']}", help=t("Supprimer")):
            db.delete_conversation(c["id"], uid)
            if actuelle:
                ss.conv_id = None
            st.rerun()


def _afficher(user, messages):
    """Contenu de la zone de messages : accueil + suggestions quand la conversation est vide, sinon l'historique."""
    import html
    ss = st.session_state
    if user:
        if not messages:
            prenom = html.escape(user["nom"].split()[0])
            st.markdown(f'<div class="chat-hero"><div class="chat-hero-ico">🎓</div><b>{t("Bonjour {nom} !", nom=prenom)}</b>'
                        f'<span>{t("Je suis ton assistant de révision. Que veux-tu faire ?")}</span></div>',
                        unsafe_allow_html=True)
            with st.container(key="chat_sugg_box"):
                for ic, titre, question in SUGGESTIONS_ETUDIANT:
                    if st.button(f"{ic}  {t(titre)}", key=f"sugg_{titre}", width="stretch"):
                        ss.chat_sugg = question
                        st.rerun()
            return
    else:
        _bulle("bot", t("Bonjour ! Je suis l'assistant StudyBuddy 👋 Pose-moi tes questions sur la plateforme. "
                        "Pour réviser avec moi (questions sur ton cours, quiz, résumés), connecte-toi."))
    precedente = ""
    for m in messages:
        _bulle(m["role"], m["texte"], m.get("mode"))
        if m["role"] == "etudiant":
            precedente = m["texte"]
        elif user and m.get("id"):
            _actions(user, m, precedente)
    if not user and not messages:
        for sug in SUGGESTIONS_VISITEUR:
            if st.button(t(sug), key=f"sugg_{sug}", width="stretch"):
                ss.chat_sugg = sug
                st.rerun()


def _boutons_visiteur():
    from ui import go
    with st.container(key="chat_guest"):
        a, b = st.columns(2)
        if a.button("🔑 " + t("Se connecter"), key="chat_login", width="stretch"):
            st.session_state.chat_open = False  # la conversation (guest_msgs) reste en mémoire
            go("connexion")
        if b.button("✨ " + t("Créer un compte"), key="chat_signup", type="primary", width="stretch"):
            st.session_state.chat_open = False
            go("inscription")


def _repondre_mail(user):
    """« Envoie-moi ça par mail » : envoie la dernière réponse de l'assistant à l'adresse de l'étudiant."""
    ss = st.session_state
    msgs = db.get_chat_messages(ss.conv_id, user["id"])
    dernier = next((m for m in reversed(msgs) if m["role"] == "bot"), None)
    if not dernier:
        return "Je n'ai encore rien à t'envoyer : pose-moi d'abord une question 😊"
    if not mailer.disponible():
        return "L'envoi automatique n'est pas configuré. Utilise le bouton 📧 sous ma réponse : il ouvre ta messagerie."
    try:
        mailer.envoyer(user["email"], "StudyBuddy — réponse de l'assistant", dernier["texte"])
    except mailer.MailError as e:
        return str(e)
    return f"✅ Je t'ai envoyé ma dernière réponse par mail à **{user['email']}**."


def _sid():
    ss = st.session_state
    if "_chat_sid" not in ss:
        ss._chat_sid = uuid.uuid4().hex
    return ss._chat_sid


def _lancer(travail):
    """Lance la réponse de l'assistant en arrière-plan : le chat reste utilisable (on peut le fermer) pendant que Gemini répond,
    et la réponse est enregistrée dans la conversation même si le chat a été fermé entre-temps."""
    tache = {"fini": False, "erreur": None}

    def executer():
        try:
            travail()
        except chatbot.ChatError as e:
            tache["erreur"] = str(e)
        except Exception as e:
            tache["erreur"] = f"{t('Une erreur est survenue')} : {e}"
        finally:
            tache["fini"] = True

    fil = threading.Thread(target=executer, daemon=True)
    ctx = get_script_run_ctx() if get_script_run_ctx else None
    if ctx is not None:
        add_script_run_ctx(fil, ctx)
    _TACHES[_sid()] = tache
    fil.start()


def _attendre(zone):
    """Affiche « L'assistant réfléchit… » tant que la réponse n'est pas prête. Chaque mise à jour de l'écran laisse Streamlit
    traiter un clic (fermer le chat, changer de page…) sans attendre la fin de l'appel à Gemini."""
    tache = _TACHES.get(_sid())
    if not tache:
        return
    with zone:
        with st.chat_message("assistant", avatar="🤖"):
            attente = st.empty()
            i = 0
            while not tache["fini"]:
                attente.markdown("⏳ " + t("L'assistant réfléchit") + "." * (i % 3 + 1))
                i += 1
                time.sleep(0.4)
            if tache["erreur"]:
                attente.error(tache["erreur"])  # l'erreur remplace le « réfléchit… » dans la même bulle
            else:
                attente.empty()
    _TACHES.pop(_sid(), None)
    if tache["erreur"]:
        return
    st.rerun()


def _envoyer(question, user, zone):
    ss = st.session_state
    if user and ss.get("conv_id") is not None and _DEMANDE_MAIL.search(question):
        db.add_chat_message(ss.conv_id, "etudiant", question)
        db.add_chat_message(ss.conv_id, "bot", _repondre_mail(user), "MAIL")
        st.rerun()
    if user:
        if ss.get("conv_id") is None:
            ss.conv_id = db.create_conversation(user["id"], question, ss.chat_fichier.strip())
        db.add_chat_message(ss.conv_id, "etudiant", question)  # la question est enregistrée tout de suite
        conv_id, fichier = ss.conv_id, ss.chat_fichier.strip()

        def travail():
            rep = chatbot.demander(question, user, conv_id, fichier)
            db.add_chat_message(conv_id, "bot", rep["texte"], rep["mode"])
    else:
        guest, lang = ss.guest_msgs, langue()
        guest.append({"role": "etudiant", "texte": question})

        def travail():
            rep = chatbot.repondre_visiteur(question, lang, guest[:-1])
            guest.append({"role": "bot", "texte": rep["texte"], "mode": rep["mode"]})
    _lancer(travail)
    with zone:
        _bulle("etudiant", question)
    _attendre(zone)


def _panneau(user):
    ss = st.session_state
    if user:
        if ss.get("conv_id") is not None and not db.get_conversation(ss.conv_id, user["id"]):
            ss.conv_id = None
        messages = db.get_chat_messages(ss.conv_id, user["id"]) if ss.get("conv_id") else []
    else:
        messages = ss.guest_msgs
    with st.container(key="chat_panel"):
        _entete(user)
        zone = st.container(height=480, key="chat_msgs", autoscroll=True)
        with zone:
            _afficher(user, messages)
        if not user:
            _boutons_visiteur()
        with st.container(key="chat_in_box"):
            saisie = st.chat_input(t("Écris ta question…"), key="chat_in")
            try:
                import streamlit.components.v1 as components
                components.html(_JS_ENVOI, height=0)
            except Exception:
                pass
        question = saisie or ss.pop("chat_sugg", None)
        if question:
            _envoyer(question.strip(), user, zone)
        elif _sid() in _TACHES:  # le chat a été rouvert pendant que l'assistant réfléchissait
            _attendre(zone)


def chat_widget():
    """À appeler à la fin de app.py : affiche la bulle 💬 et, si elle est ouverte, la fenêtre de chat."""
    ss = st.session_state
    ss.setdefault("chat_open", False)
    ss.setdefault("guest_msgs", [])
    if "chat_fichier" not in ss:
        ss.chat_fichier = chatbot.fichier_par_defaut()
    user = ss.get("user")
    if user and ss.guest_msgs:  # le visiteur vient de se connecter : sa conversation de visiteur est effacée
        ss.guest_msgs = []
        ss.conv_id = None
        _TACHES.pop(_sid(), None)
    if user and not ss.get("_fichier_choisi"):  # sans choix de l'étudiant : l'assistant utilise son dernier cours
        indexes = db.get_indexed_courses(user["id"])
        ss.chat_fichier = indexes[0]["nom_fichier"] if indexes else chatbot.fichier_par_defaut()
    page = ss.get("page")
    if ss.get("_chat_page") != page:  # changement de page : le chat se ferme (sauf navigation voulue depuis le chat)
        if ss.get("_chat_page") is not None and not ss.get("_chat_garder"):
            ss.chat_open = False
        ss.pop("_chat_garder", None)
        ss._chat_page = page
    st.markdown(CSS + (CSS_RTL if is_rtl() else ""), unsafe_allow_html=True)
    if ss.chat_open:
        _panneau(user)
    with st.container(key="chat_fab"):
        if st.button("✕" if ss.chat_open else "💬", key="fab_chat",
                     help=t("Fermer l'assistant") if ss.chat_open else t("Ouvrir l'assistant IA")):
            ss.chat_open = not ss.chat_open
            st.rerun()