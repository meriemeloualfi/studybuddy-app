"""
chatbot.py — Connexion au chatbot StudyBuddy (workflow n8n).

L'application envoie la question au webhook n8n et reçoit {mode, text, questions}.
L'adresse du webhook se règle dans .streamlit/secrets.toml :
    N8N_WEBHOOK_URL = "https://studybuddychat.app.n8n.cloud/webhook/study-buddy"
"""
import os
import re

import requests
import streamlit as st

URL_PAR_DEFAUT = "https://studybuddy.app.n8n.cloud/webhook/study-buddy"
URL_UPLOAD_PAR_DEFAUT = "https://studybuddy.app.n8n.cloud/webhook/rag-ingestion"  # workflow « RAG - Ingestion Multi-Format »
FICHIER_PAR_DEFAUT = ""  # aucun cours imposé : l'assistant utilise les cours que l'étudiant a lui-même ajoutés

MODES = {
    "SOCRATIQUE": ("🧠", "Mode socratique"),
    "QUIZ": ("📝", "Quiz"),
    "RESUME": ("📋", "Résumé"),
    "EVALUATION": ("✅", "Évaluation"),
    "REFERENCES": ("📚", "Réponse avec références"),
    "FEEDBACK": ("⭐", "Feedback du quiz"),
    "MAIL": ("📧", "E-mail"),
    "FALLBACK": ("⚠️", "Erreur"),
}

# n8n commence ses réponses par « [MODE: =SOCRATIQUE] » : on l'enlève du texte affiché
_ENTETE = re.compile(r"^\s*\[MODE:\s*=?\s*[A-Za-zÉé_]+\s*\]\s*", re.I)


class ChatError(Exception):
    """Erreur affichable telle quelle à l'étudiant."""


def _secret(nom, defaut=None):
    try:
        return st.secrets.get(nom) or os.environ.get(nom) or defaut
    except Exception:  # pas de fichier secrets.toml
        return os.environ.get(nom, defaut)


def url():
    return _secret("N8N_WEBHOOK_URL", URL_PAR_DEFAUT)


def url_upload():
    return _secret("N8N_UPLOAD_URL", URL_UPLOAD_PAR_DEFAUT)


def nom_fichier_index(titre, course_id):
    """Nom du fichier envoyé à Pinecone : sans accents ni espaces, unique grâce au numéro du cours."""
    import unicodedata
    base = unicodedata.normalize("NFKD", titre).encode("ascii", "ignore").decode()
    base = re.sub(r"[^A-Za-z0-9]+", "-", base).strip("-")[:40] or "cours"
    return f"{base}_{course_id}.txt"


def indexer(nom_fichier, texte, user):
    """Envoie le texte d'un cours au workflow n8n d'ingestion (découpage + Pinecone)."""
    octets = texte.encode("utf-8")
    # le fichier est envoyé sous deux noms de champ (« data » et « file ») : n8n lit celui qu'il attend
    fichiers = [("data", (nom_fichier, octets, "text/plain")), ("file", (nom_fichier, octets, "text/plain"))]
    try:
        rep = requests.post(url_upload(), files=fichiers, timeout=180,
                            data={"fileName": nom_fichier, "email": user["email"], "name": user["nom"]})
    except requests.exceptions.Timeout:
        raise ChatError("L'indexation met trop de temps. Réessaie dans un instant.")
    except requests.exceptions.RequestException:
        raise ChatError("Impossible de joindre le workflow d'ingestion. Vérifie ta connexion et qu'il est publié dans n8n.")
    if rep.status_code != 200:
        raise ChatError(f"L'indexation a échoué (code {rep.status_code}). Regarde l'onglet Executions du workflow dans n8n.")
    try:
        data = rep.json()
    except ValueError:
        data = {}
    if isinstance(data, dict) and (data.get("success") is False or data.get("error")):
        raise ChatError(f"L'indexation a été refusée : {data.get('message') or data.get('error')}")
    return nom_fichier


_INDEXATIONS = set()   # cours en cours d'indexation
_ECHECS = {}           # cours dont l'indexation a échoué récemment : (utilisateur, cours) -> heure


def indexer_en_arriere_plan(user, cours):
    """Prépare un cours pour l'assistant sans faire attendre l'étudiant : le cours est envoyé au workflow n8n d'ingestion
    en arrière-plan, puis marqué comme indexé. `cours` : dict avec id, titre et contenu."""
    import threading
    import time
    import database as db
    cle = (user["id"], cours["id"])
    if cle in _INDEXATIONS or time.time() - _ECHECS.get(cle, 0) < 120 or not (cours.get("contenu") or "").strip():
        return
    _INDEXATIONS.add(cle)
    nom = nom_fichier_index(cours["titre"], cours["id"])

    def travail():
        try:
            indexer(nom, f"{cours['titre']}\n\n{cours['contenu']}", user)
            db.set_course_indexed(cours["id"], user["id"], nom)
        except Exception:
            _ECHECS[cle] = time.time()  # on réessaiera plus tard
        finally:
            _INDEXATIONS.discard(cle)

    fil = threading.Thread(target=travail, daemon=True)
    try:
        from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx
        ctx = get_script_run_ctx()
        if ctx is not None:
            add_script_run_ctx(fil, ctx)
    except Exception:
        pass
    fil.start()


def fichier_par_defaut():
    return _secret("N8N_DEFAULT_FILE", FICHIER_PAR_DEFAUT)


def avec_references(texte, refs, question=""):
    """Ajoute la liste des références cliquables sous une réponse (les numéros [1], [2]… renvoient à cette liste),
    puis des liens de recherche pour aller plus loin (Google, Google Scholar)."""
    from urllib.parse import quote_plus
    if refs:
        texte += "\n\n**📚 Références**\n" + "\n".join(
            f"{i}. [{titre}]({lien})" for i, (titre, lien) in enumerate(refs, 1))
    else:
        texte += ("\n\n*📚 Aucune source précise n'a pu être associée à cette réponse : "
                  "vérifie-la avec les recherches ci-dessous.*")
    q = quote_plus((question or "").strip()[:150])
    if q:
        texte += (f"\n\n🔎 **Pour aller plus loin** : [Google](https://www.google.com/search?q={q}) · "
                  f"[Google Scholar](https://scholar.google.com/scholar?q={q}) · "
                  f"[YouTube](https://www.youtube.com/results?search_query={q})")
    return texte


_SALUT = re.compile(r"^\s*(bonjour|bonsoir|salut|coucou|hello|hi|hey|salam|salam alaykum|marhaba|merci|ok|d'accord)\s*[!.?]*\s*$", re.I)


def _sans_support(question):
    """Pas de support de cours : l'assistant répond avec Gemini et ajoute les références (sources web)."""
    import ai
    from i18n import langue
    if _SALUT.match(question):  # un simple salut n'a pas besoin de l'IA
        return {"mode": "SOCRATIQUE", "questions": [], "texte":
                "Bonjour ! 👋 Pose-moi une question sur le sujet de ton choix, ou choisis un de tes cours avec le "
                "trombone 📎 pour que je réponde à partir de lui."}
    if not ai.disponible():
        raise ChatError("L'assistant n'est pas disponible pour le moment : choisis un cours avec le trombone 📎.")
    try:
        texte, refs = ai.repondre_avec_references(question, langue())
    except ai.AIError as e:
        raise ChatError(str(e))
    texte = avec_references(texte, refs, question)
    return {"mode": "REFERENCES", "texte": texte, "questions": []}


_DEMANDE_RESUME = re.compile(r"\b(r[ée]sum[ée]r?|r[ée]sume[rz]?|synth[èe]se|summari[sz]e|summary)\b", re.I)
_PARTIE = re.compile(r"\b(chapitre|partie|section|page|slide|paragraphe|d[ée]finition|th[èe]me|notion)\b", re.I)


def _resume_complet(question, user, fichier):
    """« Fais-moi un résumé de mon cours » : on lit TOUT le texte du cours (déjà stocké dans l'application) au lieu de
    quelques passages retrouvés par la recherche. Renvoie None si ce n'est pas une demande de résumé complet."""
    if not fichier or not _DEMANDE_RESUME.search(question) or _PARTIE.search(question):
        return None, ""
    import ai
    import database as db
    from i18n import langue
    cours = db.get_course_by_index(fichier, user["id"])
    if not cours or not (cours.get("contenu") or "").strip():
        return None, "le texte de ce cours est introuvable dans l'application"
    if not ai.disponible():
        return None, "clé Gemini introuvable : vérifie .streamlit/secrets.toml (une seule ligne GEMINI_API_KEY)"
    try:
        texte = ai.resumer_cours(cours["titre"], cours["contenu"], langue())
    except ai.AIError as e:
        return None, str(e)[:200]  # on retombe sur le chatbot n8n
    return {"mode": "RESUME", "texte": re.sub(r"(?m)^\s*=\s*", "", texte) + f"\n\n*📚 Source : {titre_source(fichier, user)} (cours complet)*",
            "questions": []}, ""


def titre_source(fichier, user):
    """Nom du cours à afficher dans « Source : … » (et non le nom du fichier indexé, du genre Cours-IA_6.txt)."""
    import database as db
    cours = db.get_course_by_index(fichier, user["id"])
    if cours and (cours.get("titre") or "").strip():
        return " ".join(cours["titre"].split())
    nom = re.sub(r"\.\w{2,4}$", "", re.sub(r"_\d+(\.\w+)?$", "", fichier))
    return nom.replace("-", " ").replace("_", " ").strip() or fichier


def demander(question, user, conv_id, fichier=""):
    """Envoie la question au chatbot n8n. Renvoie {"mode", "texte", "questions"}.
    Sans support de cours (fichier vide) : réponse avec références, sans passer par n8n."""
    if not (fichier or "").strip():
        return _sans_support(question)
    complet, raison = _resume_complet(question, user, fichier)
    if complet:
        return complet
    resume_voulu = bool(_DEMANDE_RESUME.search(question) and not _PARTIE.search(question))
    charge = {
        "question": question,
        "sessionId": f"user-{user['id']}-conv-{conv_id}",  # n8n retient la conversation grâce à ce numéro
        "email": user["email"],
        "name": user["nom"],
        "fileName": fichier or "",
    }
    try:
        rep = requests.post(url(), json=charge, timeout=90)
    except requests.exceptions.Timeout:
        raise ChatError("Le chatbot met trop de temps à répondre. Réessaie dans un instant.")
    except requests.exceptions.RequestException:
        raise ChatError("Impossible de joindre le chatbot. Vérifie ta connexion Internet.")
    if rep.status_code != 200:
        raise ChatError(f"Le chatbot a rencontré une erreur (code {rep.status_code}). Réessaie.")
    try:
        data = rep.json()
    except ValueError:
        raise ChatError("Le chatbot a renvoyé une réponse illisible. Réessaie.")
    if not isinstance(data, dict):
        raise ChatError("Le chatbot a renvoyé une réponse inattendue. Réessaie.")

    mode = str(data.get("mode") or "SOCRATIQUE").lstrip("=").strip().upper()
    texte = _ENTETE.sub("", str(data.get("text") or "")).strip()
    texte = re.sub(r"(?m)^\s*=\s*", "", texte)  # n8n ajoute parfois un « = » devant les lignes
    questions = data.get("questions") or []
    if not isinstance(questions, list):
        questions = []
    if mode == "QUIZ" and questions and not texte:
        texte = formater_quiz(questions)
    if not texte:
        raise ChatError("Le chatbot n'a pas renvoyé de réponse. Reformule ta question.")
    if resume_voulu and mode == "RESUME":
        texte += ("\n\n*⚠️ Résumé court : le résumé complet du cours n'a pas pu être généré"
                  + (f" ({raison})" if raison else "") + ". Réessaie dans un instant.*")
    if mode not in ("FALLBACK", "VISITEUR") and fichier:
        texte += f"\n\n*📚 Source : {titre_source(fichier, user)}*"  # référence : le cours utilisé pour répondre
    return {"mode": mode, "texte": texte, "questions": questions}


def formater_quiz(questions):
    """Affiche un quiz (liste de QCM) sous forme de texte simple."""
    lignes = []
    for i, q in enumerate(questions, 1):
        if not isinstance(q, dict):
            continue
        lignes.append(f"**{i}. {q.get('q', '')}**")
        for lettre, opt in zip("ABCD", q.get("options", [])):
            lignes.append(f"- {lettre}. {opt}")
        lignes.append("")
    return "\n".join(lignes).strip()


# ---------------------------------------------------------------------------
# Mode visiteur : étudiant pas encore connecté
# ---------------------------------------------------------------------------
FONCTIONNALITES = """StudyBuddy est une plateforme de révision tout-en-un, 100 % gratuite et sans publicité, pour le collège, le lycée et l'université.
Elle existe en français, anglais et arabe. Fonctionnalités (après connexion) :
- Bibliothèque de cours : PDF, Word, PowerPoint, texte ou image, rangés par matière et cherchables.
- Résumé automatique : phrases essentielles et mots-clés de chaque cours, et notes de révision générées par l'IA.
- Flashcards intelligentes : répétition espacée (méthode de Leitner), création à la main, import rapide ou génération par l'IA.
- Quiz : QCM depuis les flashcards et textes à trous depuis les cours, corrigés aussitôt, avec historique des scores.
- Minuteur Pomodoro : sessions de focus enregistrées dans les statistiques.
- Planning et examens : tâches, emploi du temps et compte à rebours avant chaque examen.
- Calculateur de moyenne : moyenne pondérée par matière et note à viser pour atteindre un objectif.
- Statistiques et série : temps d'étude, progression des quiz, calendrier d'activité.
- Assistant IA : une fois connecté, il répond aux questions sur le cours, explique, résume et pose des questions de révision.
Créer un compte est gratuit et prend 30 secondes."""

_ETUDE = ("explique", "résume", "resume", "corrige", "fais-moi", "fais moi", "donne-moi", "donne moi", "génère",
          "genere", "définis", "definis", "qu'est-ce", "c'est quoi", "pose-moi", "pose moi", "traduis", "calcule")

_PRESENTATION = (
    "Bonjour ! Je suis l'assistant **StudyBuddy** 👋 StudyBuddy est une plateforme de révision tout-en-un, "
    "**100 % gratuite**, pour le collège, le lycée et l'université. Demande-moi ce que tu veux savoir sur les "
    "fonctionnalités. Pour réviser avec moi (questions sur ton cours, quiz, résumés), connecte-toi ou crée un compte."
)

_FONCTIONS = (
    "Voici ce que propose StudyBuddy ✨\n\n"
    "- 📚 **Bibliothèque de cours** : PDF, Word, PowerPoint, texte ou image, rangés par matière\n"
    "- ✨ **Résumés automatiques** et notes de révision générées par l'IA\n"
    "- 🃏 **Flashcards** avec répétition espacée (Leitner)\n"
    "- 🎯 **Quiz** : QCM et textes à trous, corrigés aussitôt\n"
    "- 🍅 **Minuteur Pomodoro** pour rester concentré\n"
    "- 📅 **Planning et examens** avec compte à rebours\n"
    "- 🧮 **Calculateur de moyenne** et 📈 **statistiques**\n"
    "- 🤖 **Assistant IA** pour t'expliquer ton cours et te poser des questions (une fois connecté)"
)

_COMMENT = (
    "C'est simple, en 3 étapes 🚀\n\n"
    "1. **Crée ton compte** gratuit (30 secondes)\n"
    "2. **Ajoute tes cours** : StudyBuddy en tire des résumés et des flashcards\n"
    "3. **Révise** avec les flashcards, les quiz et le minuteur Pomodoro, et pose tes questions à l'assistant\n\n"
    "Utilise les boutons ci-dessous pour commencer 👇"
)

_FAQ = [
    (("gratuit", "prix", "payant", "coût", "cout", "tarif", "pub"),
     "StudyBuddy est **100 % gratuit et sans publicité** 💚"),
    (("flashcard", "carte", "leitner", "répétition", "repetition"),
     "🃏 Les **flashcards** utilisent la répétition espacée (Leitner) : tu revois chaque carte au bon moment. "
     "Tu peux les créer à la main, les importer d'un coup ou les générer à partir d'un cours."),
    (("quiz", "qcm", "test", "trous"),
     "🎯 Les **quiz** : des QCM depuis tes flashcards et des textes à trous depuis tes cours, corrigés aussitôt, "
     "avec l'historique de tes scores."),
    (("pomodoro", "focus", "minuteur", "concentration"),
     "🍅 Le **minuteur Pomodoro** te fait travailler par sessions de focus, enregistrées dans tes statistiques."),
    (("planning", "examen", "tâche", "tache", "emploi du temps"),
     "📅 Le **planning** regroupe tes tâches, ton emploi du temps et un compte à rebours avant chaque examen."),
    (("moyenne", "note", "calcul"),
     "🧮 Le **calculateur de moyenne** calcule ta moyenne pondérée par matière et la note à viser pour atteindre ton objectif."),
    (("statistique", "série", "serie", "progress"),
     "📈 Les **statistiques** montrent ton temps d'étude, la progression de tes quiz et ton calendrier d'activité."),
    (("cours", "pdf", "word", "powerpoint", "fichier", "résumé", "resume"),
     "📚 Tu peux ajouter tes cours en **PDF, Word, PowerPoint, texte ou image**. Ils sont rangés par matière, "
     "cherchables, et StudyBuddy en tire un résumé et des notes de révision."),
    (("langue", "arabe", "anglais", "english"),
     "🌍 StudyBuddy existe en **français, anglais et arabe**."),
    (("compte", "inscri", "connexion", "connecter", "créer", "creer"),
     "Créer un compte est **gratuit** et prend 30 secondes. Utilise les boutons ci-dessous 👇"),
    (("fonctionnalit", "propose", "offre", "peux-tu faire", "peut faire", "sert", "outil"), _FONCTIONS),
    (("comment", "réviser", "reviser", "commencer", "utiliser", "marche", "fonctionne"), _COMMENT),
    (("bonjour", "salut", "hello", "bonsoir", "coucou", "salam", "qui es", "que fais", "que faite", "présente", "presente"),
     _PRESENTATION),
]

REPONSE_DEFAUT = (
    "Je suis l'assistant StudyBuddy 👋 Je peux t'expliquer toutes les fonctionnalités : cours, résumés, flashcards, "
    "quiz, Pomodoro, planning, moyenne et statistiques. Pour que je t'aide à réviser (questions sur ton cours, quiz, "
    "résumés), **connecte-toi ou crée un compte gratuit** avec les boutons ci-dessous."
)


def faq(question, strict=False):
    """Réponse sans IA, à partir de mots-clés. Avec strict=True, renvoie "" si aucun mot-clé ne correspond."""
    q = question.lower()
    # une demande d'étude (« explique-moi… », « fais-moi un quiz »…) n'est pas une question sur la plateforme
    if strict and "studybuddy" not in q and any(v in q for v in _ETUDE):
        return ""
    morceaux = [rep for mots, rep in _FAQ if any(m in q for m in mots)]
    if morceaux:
        return "\n\n".join(morceaux[:2])
    return "" if strict else REPONSE_DEFAUT


def repondre_visiteur(question, langue="fr", historique=()):
    """Réponse de l'assistant à quelqu'un qui n'est pas connecté : il explique la plateforme
    et l'invite à se connecter pour tout le reste."""
    import ai
    texte = ""
    # 1) question courante : réponse instantanée, sans appeler l'IA
    rapide = faq(question, strict=True)
    if rapide:
        return {"mode": "VISITEUR", "texte": rapide, "questions": []}
    # 2) sinon, Gemini avec un modèle rapide ; en cas de lenteur ou d'erreur, réponse de secours
    if ai.disponible():
        recent = "\n".join(f"{'Visiteur' if m['role'] == 'etudiant' else 'Assistant'} : {m['texte']}"
                           for m in list(historique)[-6:])
        prompt = f"""Tu es l'assistant de la plateforme StudyBuddy. La personne qui te parle n'est PAS connectée.
Réponds en {ai.NOMS_LANGUES.get(langue, 'français')}, en 2 à 5 phrases courtes, avec un ton chaleureux.

Règles :
- Réponds uniquement sur la plateforme, à partir de la description ci-dessous. N'invente aucune fonctionnalité.
- Si la personne veut de l'aide pour étudier (expliquer un cours, quiz, résumé, correction, questions sur un cours),
  explique que c'est possible une fois connectée et invite-la à se connecter ou à créer un compte gratuit
  avec les boutons sous le chat.
- Si la question n'a aucun rapport avec StudyBuddy, dis poliment que tu peux seulement aider sur StudyBuddy.

Description de la plateforme :
{FONCTIONNALITES}

Conversation récente :
{recent}

Question : {question}"""
        texte = _gemini_rapide(prompt)
    return {"mode": "VISITEUR", "texte": texte or REPONSE_DEFAUT, "questions": []}


def _gemini_rapide(prompt):
    """Gemini avec un modèle Flash-Lite (rapide) et 12 s maximum. Renvoie "" si ça échoue."""
    import ai
    try:
        cle = ai._secret("GEMINI_API_KEY")
        client = ai._client(cle)
        modeles = [m for m in ai._modeles(cle) if "lite" in m][:2] or ai._modeles(cle)[:1]
        for modele in modeles:
            try:
                rep = client.models.generate_content(
                    model=modele, contents=prompt,
                    config={"max_output_tokens": 350, "http_options": {"timeout": 12_000}})
                texte = (rep.text or "").strip()
                if texte:
                    return texte
            except Exception:
                continue  # modèle saturé ou trop lent : on essaie le suivant
    except Exception:
        pass
    return ""