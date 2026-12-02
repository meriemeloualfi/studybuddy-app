"""
ai.py — Connexion à Google Gemini (gratuit avec une clé de Google AI Studio).

La clé se met dans .streamlit/secrets.toml :
    GEMINI_API_KEY = "ta-clé"
    # GEMINI_MODEL = "gemini-3.5-flash"   (facultatif : sinon le meilleur modèle Flash est choisi tout seul)
"""
import json
import os
import re
import time

import streamlit as st

from i18n import t

NOMS_LANGUES = {"fr": "français", "en": "English", "ar": "العربية (arabe standard)"}


class AIError(Exception):
    """Erreur affichable telle quelle à l'étudiant (déjà traduite)."""


class QuotaError(AIError):
    """Limite gratuite de Gemini atteinte (par minute ou par jour)."""


def _secret(nom):
    try:
        return st.secrets.get(nom) or os.environ.get(nom)
    except Exception:  # pas de fichier secrets.toml
        return os.environ.get(nom)


def disponible():
    cle = _secret("GEMINI_API_KEY")
    return bool(cle) and cle != "colle-ta-cle-ici"  # texte d'exemple pas encore remplacé


@st.cache_resource
def _client(cle):
    from google import genai
    # 40 s maximum par appel : un modèle saturé peut faire attendre plusieurs minutes sans répondre
    return genai.Client(api_key=cle, http_options={"timeout": 40_000})


@st.cache_resource(ttl=24 * 3600)
def _modeles(cle):
    """Modèles gratuits à essayer dans l'ordre (Flash et Flash-Lite récents).
    Les noms changent souvent (2.5, 3.5…), donc on lit la liste chez Google."""
    choisi = _secret("GEMINI_MODEL")
    flash, lite = [], []
    try:
        for m in _client(cle).models.list():
            nom = (m.name or "").removeprefix("models/")
            if "generateContent" not in (m.supported_actions or []):
                continue
            v = re.fullmatch(r"gemini-(\d+(?:\.\d+)?)-flash(-lite)?", nom)  # ni preview, ni image/audio
            if v:
                (lite if v.group(2) else flash).append((float(v.group(1)), nom))
    except Exception:
        pass
    flash = [n for _, n in sorted(flash, reverse=True)[:2]]
    lite = [n for _, n in sorted(lite, reverse=True)[:2]]
    # le meilleur Flash d'abord ; s'il est saturé, un Flash-Lite (rapide) avant d'essayer les autres
    noms = flash[:1] + lite[:1] + flash[1:] + lite[1:]
    noms += ["gemini-flash-latest", "gemini-flash-lite-latest"]
    if choisi:
        noms.insert(0, choisi)
    return list(dict.fromkeys(noms))  # sans doublons, ordre conservé


def _generer(prompt, config=None, max_modeles=None):
    """Appelle Gemini (avec bascule automatique entre modèles) et renvoie la réponse brute."""
    cle = _secret("GEMINI_API_KEY")
    if not cle:
        raise AIError(t("L'assistant IA n'est pas configuré : ajoute la clé API dans .streamlit/secrets.toml."))
    from google.genai import errors
    rep, erreurs = None, []  # erreurs : [(modèle, code ou type d'erreur)]
    # Si un modèle est saturé (503), trop lent ou a épuisé son quota gratuit (429), on passe au suivant
    for modele in _modeles(cle)[:max_modeles]:
        try:
            rep = _client(cle).models.generate_content(model=modele, contents=prompt, config=config)
            break
        except errors.APIError as e:
            erreurs.append((modele, e.code))
            if e.code in (400, 401, 403) and "key" in str(e).lower():
                raise AIError(t("La clé de l'assistant IA n'est pas valide. Vérifie-la dans .streamlit/secrets.toml."))
            if e.code not in (404, 429, 500, 503, 504):
                raise AIError(t("L'assistant n'a pas pu répondre : {erreur}", erreur=e.message or e.code))
        except Exception as e:
            if "timeout" not in type(e).__name__.lower() and "timed out" not in str(e).lower():
                raise AIError(t("L'assistant n'a pas pu répondre : {erreur}", erreur=e))  # pas d'Internet, etc.
            erreurs.append((modele, "délai dépassé"))
    if rep is None:
        detail = " ; ".join(f"{m} : {c}" for m, c in erreurs)
        if not _secret("AI_DEBUG"):  # le détail technique n'est montré que pour le développeur
            detail = ""
        if any(c == 429 for _m, c in erreurs):
            raise QuotaError(t("L'assistant est très sollicité en ce moment. "
                               "Attends une minute puis réessaie.") + (f" ({detail})" if detail else ""))
        raise AIError(t("L'assistant est très sollicité en ce moment. Réessaie dans une minute.")
                      + (f" ({detail})" if detail else ""))
    return rep


def rapide(prompt, delai=8, max_tokens=500):
    """Réponse rapide : un seul modèle Flash-Lite, `delai` secondes au plus. Renvoie "" si ça échoue (jamais d'exception)."""
    cle = _secret("GEMINI_API_KEY")
    if not cle:
        return ""
    try:
        modeles = [m for m in _modeles(cle) if "lite" in m][:1] or _modeles(cle)[:1]
        for modele in modeles:
            rep = _client(cle).models.generate_content(
                model=modele, contents=prompt,
                config={"max_output_tokens": max_tokens, "http_options": {"timeout": int(delai * 1000)}})
            texte = _nettoyer(rep.text)
            if texte:
                return texte
    except Exception:
        pass
    return ""


def _nettoyer(texte):
    # Gemini entoure parfois sa réponse de ```markdown … ```
    return re.sub(r"^```(?:markdown|md)?\s*\n(.*)\n```$", r"\1", (texte or "").strip(), flags=re.S).strip()


def _appeler(prompt, en_json=False):
    rep = _generer(prompt, {"response_mime_type": "application/json"} if en_json else None)
    texte = (rep.text or "").strip()
    if not texte:
        raise AIError(t("L'assistant n'a pas renvoyé de réponse. Réessaie."))
    return _nettoyer(texte)


def generer_notes(titre, contenu, langue="fr"):
    """Notes de révision structurées (Markdown), rédigées uniquement à partir du cours."""
    prompt = f"""Tu es un excellent professeur. Transforme le cours ci-dessous en notes de révision claires et structurées.

Règles :
- Rédige les notes en {NOMS_LANGUES.get(langue, "français")}, même si le cours est dans une autre langue.
- Base-toi UNIQUEMENT sur le cours : n'ajoute aucune information extérieure, n'invente rien.
- Garde ce qui est important pour l'examen (définitions, idées principales, étapes, formules, exemples clés)
  et laisse de côté les détails secondaires et les phrases administratives.
- Format Markdown :
  - un titre principal avec # ;
  - une section ## pour chaque grande partie du cours, dans l'ordre du cours ;
  - des listes à puces courtes, avec des sous-puces quand c'est utile ;
  - les termes clés en **gras**, suivis de leur définition ;
  - garde les formules telles quelles ;
  - termine par une section ## avec 5 à 8 points essentiels à retenir.
- Réponds seulement avec les notes, sans introduction ni conclusion.

Titre du cours : {titre}

Cours :
\"\"\"
{contenu[:300_000]}
\"\"\""""
    return _appeler(prompt)


def generer_flashcards(titre, contenu, nombre=None, langue="fr"):
    """Flashcards (question, réponse) sur les notions importantes du cours."""
    combien = (f"exactement {nombre} flashcards" if nombre else
               "une flashcard par notion importante (entre 5 et 25 selon la richesse du contenu)")
    prompt = f"""Tu es un excellent professeur. Crée {combien} de révision à partir du cours ci-dessous.

Règles :
- Rédige les flashcards en {NOMS_LANGUES.get(langue, "français")}, même si le cours est dans une autre langue.
- Base-toi UNIQUEMENT sur le cours, n'invente rien.
- Choisis les notions les plus importantes pour l'examen : définitions, idées clés, causes et conséquences,
  étapes, formules, dates. Ignore les détails sans importance et les informations administratives.
- Une seule notion par carte. Question courte et précise ; réponse juste et complète, en 1 à 3 phrases au maximum.
- Varie les questions (« Qu'est-ce que… », « Pourquoi… », « Quelles sont les étapes de… »…).
- Réponds uniquement avec un tableau JSON de la forme :
  [{{"question": "...", "reponse": "..."}}]

Titre du cours : {titre}

Cours :
\"\"\"
{contenu[:300_000]}
\"\"\""""
    texte = _appeler(prompt, en_json=True)
    try:
        cartes = json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", texte.strip()))
    except json.JSONDecodeError:
        raise AIError(t("L'assistant a renvoyé une réponse illisible. Réessaie."))
    if isinstance(cartes, dict):  # parfois {"flashcards": [...]}
        cartes = next((v for v in cartes.values() if isinstance(v, list)), [])
    return [(str(c.get("question", "")).strip(), str(c.get("reponse", "")).strip())
            for c in cartes if isinstance(c, dict) and c.get("question") and c.get("reponse")]


# ---------------------------------------------------------------------------
# Quiz : explications, synthèse et feedback
# ---------------------------------------------------------------------------
def expliquer_reponse(question, bonne_reponse, reponse_etudiant, extrait="", titre_cours="", langue="fr"):
    """Explique pourquoi la bonne réponse est la bonne, pour un étudiant qui n'a pas compris."""
    source = (f'Extrait du cours « {titre_cours} » :\n"""{extrait}"""' if extrait
              else "Aucun support de cours n'est disponible pour cette question.")
    prompt = f"""Tu es un professeur patient. Un étudiant s'est trompé à une question de quiz et n'a pas compris.
Explique-lui en {NOMS_LANGUES.get(langue, "français")}, simplement, en 5 à 8 lignes maximum.

Question : {question}
Réponse de l'étudiant : {reponse_etudiant or "(aucune réponse)"}
Bonne réponse : {bonne_reponse}
{source}

Structure (Markdown) :
1. **Pourquoi la bonne réponse est juste** (1 à 3 phrases).
2. **Pourquoi la réponse de l'étudiant ne convient pas** (1 à 2 phrases, sans le juger).
3. **Un exemple ou une astuce pour retenir** (1 phrase).
4. **📚 Référence** : {"cite le cours « " + titre_cours + " » et l'extrait utilisé" if extrait else "indique une source fiable et connue (livre, documentation officielle ou site de référence) sans inventer de lien"}.
Ne rajoute aucune introduction."""
    return _appeler(prompt)


def synthese_quiz(titre, lignes, langue="fr"):
    """Synthèse + feedback d'un quiz terminé. `lignes` = liste de dicts
    {question, bonne_reponse, reponse, ok, reference}."""
    detail = "\n".join(
        f"{i}. {'OK' if l['ok'] else 'FAUX'} — Q : {l['question']} | Réponse : {l['reponse'] or '(vide)'} | "
        f"Attendu : {l['bonne_reponse']}" + (f" | Réf : {l['reference']}" if l.get("reference") else "")
        for i, l in enumerate(lignes, 1))
    prompt = f"""Tu es un coach pédagogique bienveillant. Voici le résultat d'un quiz ({titre}).
Rédige en {NOMS_LANGUES.get(langue, "français")}, en Markdown, une synthèse courte et utile :

## 📋 Synthèse
(2 phrases : score et niveau global)
## ✅ Points forts
(2 à 3 puces, notions maîtrisées)
## 🔁 À revoir
(puces : chaque notion ratée + la bonne réponse en une phrase)
## 🎯 Plan de révision
(3 actions concrètes et courtes)
## 💬 Feedback
(2 phrases encourageantes et honnêtes)

Base-toi uniquement sur les données ci-dessous, n'invente rien.

{detail}"""
    return _appeler(prompt)


# ---------------------------------------------------------------------------
# Réponses avec références : Gemini consulte le web (« grounding ») et chaque information
# retenue est reliée à sa source par un petit lien cliquable [1], [2]…
# ---------------------------------------------------------------------------
def _citations(rep):
    """Renvoie (texte avec marqueurs cliquables, [(titre, url), ...]) à partir du grounding de Gemini."""
    texte = rep.text or ""
    try:
        gm = rep.candidates[0].grounding_metadata
        chunks = gm.grounding_chunks or []
    except Exception:
        return texte, []
    sources, numero, par_chunk = [], {}, {}
    for i, ch in enumerate(chunks):
        web = getattr(ch, "web", None)
        if web and getattr(web, "uri", None):
            if web.uri not in numero:
                sources.append((web.title or web.uri, web.uri))
                numero[web.uri] = len(sources)
            par_chunk[i] = numero[web.uri]
    inserts = []
    try:
        for sup in gm.grounding_supports or []:
            fin = sup.segment.end_index
            nums = sorted({par_chunk[i] for i in (sup.grounding_chunk_indices or []) if i in par_chunk})
            if nums and fin:
                inserts.append((fin, nums))
    except Exception:
        inserts = []
    if inserts:  # end_index est un décalage en octets UTF-8
        octets = texte.encode("utf-8")
        for fin, nums in sorted(inserts, reverse=True):
            marque = " " + "".join(f"[\\[{n}\\]]({sources[n - 1][1]})" for n in nums)
            octets = octets[:fin] + marque.encode("utf-8") + octets[fin:]
        texte = octets.decode("utf-8", errors="ignore")
    return texte, sources


def _wikipedia(question, langue="fr", n=3):
    """Cherche des articles Wikipédia sur la question : [(titre, lien, extrait)]. Liste vide si indisponible."""
    import requests
    lang = {"fr": "fr", "en": "en", "ar": "ar"}.get(langue, "fr")
    try:
        r = requests.get(f"https://{lang}.wikipedia.org/w/api.php", timeout=8,
                         headers={"User-Agent": "StudyBuddy/1.0 (projet pédagogique)"},
                         params={"action": "query", "generator": "search", "gsrsearch": question, "gsrlimit": n,
                                 "prop": "extracts|info", "exintro": 1, "explaintext": 1, "exchars": 1500,
                                 "inprop": "url", "redirects": 1, "format": "json"})
        pages = ((r.json() or {}).get("query") or {}).get("pages") or {}
    except Exception:
        return []
    trouves = sorted(pages.values(), key=lambda p: p.get("index", 99))
    return [(p["title"], p.get("fullurl") or f"https://{lang}.wikipedia.org/?curid={p.get('pageid')}", p["extract"])
            for p in trouves if p.get("extract")]


def _lier(texte, sources):
    """Transforme les marqueurs [1], [2, 3]… en petits liens cliquables vers les sources."""
    def remplacer(m):
        nums = [int(x) for x in re.findall(r"\d+", m.group(1))]
        liens = [f"[\\[{n}\\]]({sources[n - 1][1]})" for n in nums if 1 <= n <= len(sources)]
        return "".join(liens)
    return re.sub(r"\[(\d+(?:\s*,\s*\d+)*)\]", remplacer, texte)


_GOOGLE_PAUSE = 0  # heure avant laquelle on n'essaie pas la recherche Google (après un refus)


def _repondre_web(prompt, question=None, langue="fr"):
    """Réponse avec références cliquables : (texte, [(titre, url), ...]).
    1) recherche Google intégrée à Gemini : plusieurs sites, chaque information reliée à sa source [1] [2]…, et les
       articles Wikipédia ajoutés en complément ;
    2) si la recherche Google échoue : articles Wikipédia lus par Gemini (liens fiables) ;
    3) sinon : réponse sans source."""
    wiki = _wikipedia(question, langue) if question else []
    contexte = ""
    if wiki:
        contexte = ("\n\nContexte utile (extraits de Wikipédia) :\n"
                    + "\n\n".join(f"- {titre} : {texte}" for titre, _u, texte in wiki)
                    + "\n\nN'écris pas de numéros entre crochets et pas de liste de sources : elles sont ajoutées à part.")
    # 1) recherche Google (12 s par modèle, 2 modèles au plus). Elle est FACULTATIVE : si elle est refusée (quota de la
    #    recherche Google = 0, surcharge…), on passe aux étapes suivantes au lieu d'afficher une erreur.
    global _GOOGLE_PAUSE
    if time.time() >= _GOOGLE_PAUSE:
        try:
            rep = _generer(prompt + contexte, {"tools": [{"google_search": {}}], "http_options": {"timeout": 12000}},
                           max_modeles=2)
            texte, web = _citations(rep)
            texte = _nettoyer(texte)
            if texte and web:
                vus = {u for _t, u in web}
                complement = [(titre, url) for titre, url, _x in wiki if url not in vus]
                return texte, (web + complement)[:8]
        except Exception:
            _GOOGLE_PAUSE = time.time() + 600  # on ne réessaie pas la recherche Google pendant 10 minutes
    # 2) Wikipédia seul, avec numéros cliquables
    if wiki:
        extraits = "\n\n".join(f"[{i}] {titre} : {texte}" for i, (titre, _u, texte) in enumerate(wiki, 1))
        rep = _generer(f"""{prompt}

Sources à utiliser (extraits de Wikipédia, numérotés) :
{extraits}

Règles de citation : appuie-toi d'abord sur ces extraits. Quand une information vient d'un extrait, ajoute son numéro entre
crochets juste après la phrase, par exemple [1] ou [1, 2]. N'utilise jamais un numéro absent de la liste. Si les extraits ne
suffisent pas, complète avec tes connaissances SANS mettre de numéro. N'écris pas la liste des sources.""")
        texte = _nettoyer(rep.text)
        if texte:
            sources = [(titre, url) for titre, url, _x in wiki]
            return _lier(texte, sources), sources
    # 3) réponse sans source
    rep = _generer(prompt)
    texte = _nettoyer(rep.text)
    if not texte:
        raise AIError(t("L'assistant n'a pas renvoyé de réponse. Réessaie."))
    return texte, []


def repondre_avec_references(question, langue="fr"):
    """Chat sans support de cours (juste une question ou un titre) : réponse + références cliquables."""
    return _repondre_web(f"""Tu es l'assistant pédagogique de StudyBuddy. L'étudiant n'a pas de support de cours : il pose seulement
une question ou un titre. Réponds en {NOMS_LANGUES.get(langue, "français")}, de façon claire et structurée
(définition, explication, un exemple), en 120 à 220 mots.

Question / sujet : {question}""", question, langue)


def expliquer_quiz(question, bonne_reponse, reponse_etudiant, extrait="", titre_cours="", langue="fr"):
    """Explication d'une question de quiz : (texte, sources web). Avec un extrait de cours, il sert de référence."""
    if extrait:
        return expliquer_reponse(question, bonne_reponse, reponse_etudiant, extrait, titre_cours, langue), []
    return _repondre_web(f"""Tu es un professeur patient. Un étudiant n'a pas compris une question de quiz.
Explique-lui en {NOMS_LANGUES.get(langue, "français")}, en 6 à 9 lignes, en Markdown :
1. **La bonne réponse et l'argument** : pourquoi elle est juste.
2. **Pourquoi la réponse de l'étudiant ne convient pas** (sans le juger).
3. **Une astuce pour retenir**.

Question : {question}
Réponse de l'étudiant : {reponse_etudiant or "(aucune réponse)"}
Bonne réponse : {bonne_reponse}""", f"{question} {bonne_reponse}", langue)


# ---------------------------------------------------------------------------
# Résumé de TOUT un cours
# ---------------------------------------------------------------------------
def _consigne_resume(titre, langue, nb_parties=None):
    return f"""Tu es un excellent professeur. Fais le résumé COMPLET du cours « {titre} » en {NOMS_LANGUES.get(langue, "français")}.
Le résumé doit couvrir TOUT le cours, du début à la fin, dans l'ordre : ne te limite pas aux premières parties.

Réponds EXACTEMENT dans ce format, sans aucune introduction :

TITRE : <un titre qui décrit tout le cours>

POINTS CLES :
* **<Partie 1 — nom de la partie>** : 1 à 2 phrases sur ce qu'elle apprend.
* **<Partie 2 — nom de la partie>** : ...
(une puce par grande partie ou chapitre du cours, de la première à la dernière, entre 8 et 14 puces ; mets en gras les termes importants)

A RETENIR :
* 3 ou 4 idées essentielles de l'ensemble du cours.

EXEMPLE : un exemple concret et court tiré du cours.

Règles : n'invente rien, base-toi uniquement sur le texte fourni, n'oublie aucune grande partie."""


def resumer_cours(titre, texte, langue="fr"):
    """Résumé de tout le cours : l'assistant lit le texte complet (et non quelques passages).
    Un cours très long est lu par morceaux, puis les résumés partiels sont assemblés."""
    consigne = _consigne_resume(titre, langue)
    limite, taille = 60_000, 45_000  # morceaux courts : chaque appel reste bien sous le délai de 40 s
    if len(texte) <= limite:
        return _appeler(f"{consigne}\n\nTEXTE DU COURS :\n{texte}")
    morceaux = [texte[i:i + taille] for i in range(0, len(texte), taille)]
    parties = []
    for n, morceau in enumerate(morceaux, 1):
        parties.append(_appeler(
            f"Voici la partie {n}/{len(morceaux)} du cours « {titre} ». Liste, dans l'ordre, ses grandes parties et notions "
            f"importantes en 10 à 15 puces courtes, sans rien inventer.\n\n{morceau}"))
    return _appeler(f"{consigne}\n\nRÉSUMÉS PARTIELS, DANS L'ORDRE DU COURS :\n" + "\n\n".join(parties))


# ---------------------------------------------------------------------------
# Feedback encourageant après un quiz
# ---------------------------------------------------------------------------
def feedback_encourageant(prenom, titre, score, total, lignes, langue="fr"):
    detail = "\n".join(f"- {'OK' if l['ok'] else 'FAUX'} : {l['question']} (attendu : {l['bonne_reponse']})"
                       for l in lignes)
    texte = rapide(f"""Tu es le coach de révision de {prenom}. Il/elle vient de terminer le quiz « {titre} » : {score}/{total}.
Écris en {NOMS_LANGUES.get(langue, "français")} un feedback personnalisé, chaleureux et honnête, de 5 à 8 lignes, en Markdown :
- commence par son prénom et une phrase d'encouragement adaptée au score ;
- cite 1 ou 2 notions réussies précisément (d'après les questions) ;
- cite les notions à revoir (d'après les erreurs) avec la bonne réponse en quelques mots ;
- termine par une prochaine étape concrète et une phrase motivante.
Ne dis pas de mal de lui/elle. Base-toi uniquement sur les données :
{detail}""")
    if not texte:
        raise AIError(t("L'assistant n'a pas renvoyé de réponse. Réessaie."))
    return texte


def feedback_quiz_chat(quiz_texte, reponses, extraits, prenom, langue="fr"):
    """Corrige un quiz posé dans le chat à partir des réponses saisies (ex. « 1B 2A 3C »)."""
    cours = ("\n\nPassages du cours à utiliser comme référence :\n" + "\n".join(f"- {e}" for e in extraits)
             if extraits else "\n\n(Aucun extrait de cours disponible : appuie-toi sur tes connaissances et reste prudent.)")
    return _appeler(f"""Tu es le coach de révision de {prenom}. Voici un quiz à choix multiples et les réponses de l'étudiant.
Réponds en {NOMS_LANGUES.get(langue, "français")}, en Markdown concis :
1. **Score** : X/N.
2. **Correction** : pour chaque question, ✅ ou ❌, la bonne lettre et une justification d'une phrase,
   avec « 📚 Réf : » et le passage du cours quand il est fourni.
3. **Feedback personnalisé** : encouragement chaleureux avec son prénom, ce qui est bien compris, ce qu'il faut revoir, prochaine étape.
Si une réponse de l'étudiant est absente, compte-la fausse.

QUIZ :
{quiz_texte}

RÉPONSES DE L'ÉTUDIANT : {reponses}{cours}""")