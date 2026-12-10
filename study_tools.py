"""
study_tools.py — Outils d'analyse de texte qui fonctionnent sans IA ni Internet.

À partir du texte d'un cours : mots-clés, résumé automatique, quiz à trous
et QCM depuis les flashcards.
"""
import random
import re
from collections import Counter

STOPWORDS = set("""
a à afin ai aie aient ainsi alors après as au aucun aucune aussi autre autres aux avant avec avoir
bien bon c ça car ce ceci cela celle celles celui cependant certains ces cet cette ceux chaque chez ci
comme comment d dans de des deux devant doit donc dont du elle elles en encore entre est et étaient
était été être eu eux fait faire faut font fois hors ici il ils j je jusqu l la là le les leur leurs lors
lorsque lui m ma mais me même mêmes mes moi moins mon n ne ni non nos notre nous on ont ou où par parce
pas peu peut peuvent plus plusieurs pour pourquoi qu quand que quel quelle quelles quels qui quoi s sa
sans se selon ses si sinon soit son sont sous sur t ta te tel telle tels tes toi ton tous tout toute
toutes très tu un une une unes uns vers voici voilà vos votre vous y ainsi exemple partie chapitre
également notamment cas ensemble avoir permet permettent ensuite entre the of and to in is are for on
with that this be as by an it from or at which
was were has have had not but can will would should also into than then there their them they these
those such its our your his her she him who what when where why how all any each more most other some
only very about after before between during over under while being been does did doing
في من على إلى عن مع هذا هذه ذلك تلك التي الذي الذين هو هي هم نحن أنت كان كانت يكون تكون أن إن لا ما
لم لن قد ثم أو بل كل بعض غير بين عند حتى إذا كما لكن أي وهو وهي وفي ومن فيه فيها منه منها عليه عليها
""".split())

# Lettres acceptées dans un mot : latin accentué + alphabet arabe
LETTRES = "A-Za-zÀ-ÖØ-öø-ÿ\u0621-\u064A"


def phrase_lisible(p):
    """Écarte les « phrases » qui sont des formules, des légendes de schémas ou des suites de chiffres."""
    if sum(c.isalpha() for c in p) < 0.72 * len(p):
        return False
    if re.search(r"(?:\b\d{1,2}\b\s+){4,}", p):  # « 1 23 45 6 7 8 » : figure du PDF
        return False
    mots = p.split()
    return len(mots) >= 5 and sum(len(m) == 1 for m in mots) <= 0.25 * len(mots)


def sentences(text):
    """Découpe le texte en phrases propres."""
    text = re.sub(r"\s+", " ", text or "")
    parts = re.split(r"(?<=[.!?;؟؛])\s+(?=[A-ZÀ-Ý0-9«\"(\u0621-\u064A])", text)
    return [p.strip() for p in parts if 25 <= len(p.strip()) <= 400 and phrase_lisible(p.strip())]


def words(text):
    return re.findall(f"[{LETTRES}][{LETTRES}'-]+", (text or "").lower())


def keywords(text, n=12):
    """Les mots les plus fréquents (hors mots vides), avec leur nombre d'occurrences."""
    cnt = Counter(w.strip("'-") for w in words(text) if len(w) >= 4 and w not in STOPWORDS)
    return cnt.most_common(n)


def reading_time(text):
    """Temps de lecture estimé en minutes (≈ 200 mots/minute)."""
    return max(1, round(len(words(text)) / 200))


def summarize(text, ratio=0.25, max_sentences=8):
    """Résumé extractif : garde les phrases qui contiennent le plus de mots importants."""
    phrases = sentences(text)
    if len(phrases) <= 3:
        return phrases
    freq = dict(keywords(text, 40))
    if not freq:
        return phrases[:3]
    top = max(freq.values())
    scores = []
    for i, p in enumerate(phrases):
        ws = [w for w in words(p) if w in freq]
        score = sum(freq[w] / top for w in ws) / (len(words(p)) ** 0.5 or 1)
        scores.append((score, i))
    k = max(3, min(max_sentences, round(len(phrases) * ratio)))
    garde = sorted(i for _, i in sorted(scores, reverse=True)[:k])
    return [phrases[i] for i in garde]


def extrait_pertinent(text, requete, max_car=320):
    """Référence dans le cours : la phrase qui partage le plus de mots avec la question + la réponse."""
    voulus = {w for w in words(requete) if len(w) >= 4 and w not in STOPWORDS}
    if not voulus:
        return ""
    meilleur, score = "", 0
    for p in sentences(text):
        n = len(voulus & set(words(p)))
        if n > score:
            meilleur, score = p, n
    return meilleur[:max_car] if score else ""


_MOTS_VIDES_EN_PLUS = {  # verbes et mots de liaison fréquents qui ne sont pas des notions du cours
    "avons", "avez", "allons", "allez", "sommes", "serait", "seront", "seraient", "faites", "voici", "voilà", "ainsi",
    "alors", "aussi", "parce", "depuis", "pendant", "toutes", "tous", "toute", "autres", "cette", "cependant", "puisque",
    "lorsque", "tandis", "quelque", "quelques", "plusieurs", "chaque", "doivent", "pouvons", "pouvez", "peuvent", "devons",
    "pourrait", "pourrions", "pourquoi", "comment", "toujours", "jamais", "souvent", "encore", "également", "donc",
}


def _mot_utile(w):
    """Un vrai mot du cours : lettres seulement (pas « d'un »), au moins 5 lettres, pas un mot vide."""
    return (bool(re.fullmatch(r"[A-Za-zÀ-ÿ\-]{5,}", w)) and w.lower() not in STOPWORDS
            and w.lower() not in _MOTS_VIDES_EN_PLUS)


def _distracteurs(mot, candidats, rnd, n=3):
    """Mauvaises réponses crédibles : des mots du cours qui ressemblent à la bonne réponse
    (longueur proche, même majuscule, même terminaison comme -tion / -ment, même pluriel)."""
    def ressemblance(w):
        s = -abs(len(w) - len(mot))
        s += 2 if w[:1].isupper() == mot[:1].isupper() else 0
        s += 2 if w.endswith("s") == mot.endswith("s") else 0
        for k in (4, 3, 2):
            if len(w) > k and len(mot) > k and w[-k:].lower() == mot[-k:].lower():
                s += k
                break
        return s

    pool = [w for w in candidats if w.lower() != mot.lower()]
    pool.sort(key=lambda w: (-ressemblance(w), rnd.random()))
    proches = pool[:10]  # les plus ressemblants, tirés au hasard parmi eux pour varier les quiz
    rnd.shuffle(proches)
    return proches[:n]


def cloze_quiz(text, n=6, seed=None):
    """Quiz à trous : une phrase du cours dont un mot-clé est remplacé par ____ ,
    avec 4 propositions (la bonne réponse + 3 mots du cours qui lui ressemblent)."""
    rnd = random.Random(seed)
    kws = [w for w, _ in keywords(text, 150) if _mot_utile(w)]
    if len(kws) < 4:  # cours très court : on garde tous les mots-clés
        kws = [w for w, _ in keywords(text, 40)]
        if len(kws) < 4:
            return []
    questions, utilises = [], set()
    phrases = sentences(text)
    rnd.shuffle(phrases)
    for p in phrases:
        if len(p) > 260:  # phrase trop longue pour un quiz
            continue
        candidats = [w for w in kws if w not in utilises and re.search(rf"\b{re.escape(w)}\b", p, re.I)]
        if not candidats:
            continue
        mot = candidats[0]
        trou = re.sub(rf"\b{re.escape(mot)}\b", "______", p, count=1, flags=re.I)
        autres = _distracteurs(mot, kws, rnd)
        if len(autres) < 3:
            continue
        options = autres + [mot]
        rnd.shuffle(options)
        questions.append({"question": trou, "options": options, "reponse": mot, "extrait": p})
        utilises.add(mot)
        if len(questions) >= n:
            break
    return questions


def mcq_from_cards(cards, n=10, seed=None):
    """QCM à partir des flashcards : le recto est la question, les mauvaises réponses
    sont les versos d'autres cartes."""
    rnd = random.Random(seed)
    if len(cards) < 4:
        return []
    choix = rnd.sample(cards, min(n, len(cards)))
    questions = []
    for c in choix:
        autres = rnd.sample([x["verso"] for x in cards if x["id"] != c["id"] and x["verso"] != c["verso"]],
                            k=min(3, len(cards) - 1))
        options = autres + [c["verso"]]
        rnd.shuffle(options)
        questions.append({"question": c["recto"], "options": options, "reponse": c["verso"],
                          "matiere": c["matiere"], "cours_id": c.get("course_id")})
    return questions


# ---------------------------------------------------------------------------
# Motivation
# ---------------------------------------------------------------------------
CITATIONS = [
    ("Le succès, c'est tomber sept fois, se relever huit.", "Proverbe japonais"),
    ("L'éducation est l'arme la plus puissante pour changer le monde.", "Nelson Mandela"),
    ("Ce n'est pas parce que les choses sont difficiles que nous n'osons pas, "
     "c'est parce que nous n'osons pas qu'elles sont difficiles.", "Sénèque"),
    ("La connaissance s'acquiert par l'expérience, tout le reste n'est que de l'information.", "Albert Einstein"),
    ("Un petit pas chaque jour vaut mieux qu'un grand saut une fois par mois.", "StudyBuddy"),
    ("Apprendre sans réfléchir est vain. Réfléchir sans apprendre est dangereux.", "Confucius"),
    ("Le génie, c'est 1 % d'inspiration et 99 % de transpiration.", "Thomas Edison"),
    ("La motivation te fait démarrer, l'habitude te fait continuer.", "Jim Ryun"),
    ("Tu n'as pas besoin d'être génial pour commencer, mais tu dois commencer pour être génial.", "Zig Ziglar"),
    ("Chaque expert a d'abord été un débutant.", "Helen Hayes"),
]

CONSEILS = [
    ("🔁", "Répétition espacée", "Révise une notion à J+1, J+3, J+7 puis J+15 : c'est ce que font tes flashcards."),
    ("🧪", "Test actif", "Te tester (quiz, flashcards) retient 2× mieux que relire passivement ton cours."),
    ("🍅", "Pomodoro", "25 min de focus total, 5 min de pause. Toutes les 4 sessions, une vraie pause de 15 min."),
    ("🗣️", "Méthode Feynman", "Explique la notion avec des mots simples, comme à un enfant. Les trous apparaissent vite."),
    ("😴", "Sommeil", "Le cerveau consolide la mémoire pendant la nuit : une nuit blanche efface tes révisions."),
    ("📵", "Zéro distraction", "Téléphone dans une autre pièce : même éteint à côté de toi, il réduit ta concentration."),
    ("🔀", "Entrelacement", "Alterne les matières et les types d'exercices au lieu d'enchaîner le même chapitre."),
    ("✍️", "Fiches à la main", "Reformuler à la main oblige à synthétiser : c'est déjà réviser."),
]