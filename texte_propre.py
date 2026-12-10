"""
texte_propre.py — Répare le texte extrait des PDF fabriqués avec LaTeX : les accents y sont des signes séparés
(« ´etat », « `a », « mˆeme », « fa¸con ») et « fi », « fl »… sont des ligatures (« ﬁ », « ﬂ »).
La fonction est sans danger sur un texte déjà correct (on peut l'appliquer plusieurs fois).
"""
import re

_MAJ = {"a": "A", "e": "E", "i": "I", "o": "O", "u": "U", "c": "C", "n": "N"}


def _avec_maj(table):
    t = dict(table)
    for minuscule, accentuee in list(table.items()):
        base = {"à": "À", "á": "Á", "â": "Â", "ä": "Ä", "ã": "Ã", "è": "È", "é": "É", "ê": "Ê", "ë": "Ë", "ì": "Ì", "í": "Í",
                "î": "Î", "ï": "Ï", "ò": "Ò", "ó": "Ó", "ô": "Ô", "ö": "Ö", "õ": "Õ", "ù": "Ù", "ú": "Ú", "û": "Û", "ü": "Ü",
                "ç": "Ç", "ñ": "Ñ"}.get(accentuee)
        if base:
            t[_MAJ.get(minuscule, minuscule.upper())] = base
    return t


_AIGU = _avec_maj({"a": "á", "e": "é", "i": "í", "o": "ó", "u": "ú", "ı": "í"})
_GRAVE = _avec_maj({"a": "à", "e": "è", "i": "ì", "o": "ò", "u": "ù", "ı": "ì"})
_CIRC = _avec_maj({"a": "â", "e": "ê", "i": "î", "o": "ô", "u": "û", "ı": "î"})
_TREMA = _avec_maj({"a": "ä", "e": "ë", "i": "ï", "o": "ö", "u": "ü", "ı": "ï"})
_CEDILLE = _avec_maj({"c": "ç"})
_TILDE = _avec_maj({"n": "ñ", "a": "ã", "o": "õ"})

# signe d'accent seul (suivi de la lettre qu'il accentue) -> table de correspondance
_SIGNES = {"\u00b4": _AIGU, "\u02ca": _AIGU, "`": _GRAVE, "\u02cb": _GRAVE, "\u02c6": _CIRC, "\u00a8": _TREMA,
           "\u00b8": _CEDILLE, "\u02dc": _TILDE}
_RE_ACCENT = re.compile("([" + "".join(_SIGNES) + "])([A-Za-zı])")
_LIGATURES = {"\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl", "\ufb05": "st", "\ufb06": "st"}


def nettoyer(texte):
    if not texte:
        return texte
    for ligature, lettres in _LIGATURES.items():
        texte = texte.replace(ligature, lettres)
    texte = _RE_ACCENT.sub(lambda m: _SIGNES[m.group(1)].get(m.group(2), m.group(2)), texte)
    texte = texte.replace("\u2032", "'").replace("\u00ad", "")  # apostrophe « prime », trait d'union conditionnel
    texte = re.sub(r"(?<=[a-zà-ÿ])-\n(?=[a-zà-ÿ])", "", texte)  # mot coupé en fin de ligne : « calcu-\nlatoires »
    return texte