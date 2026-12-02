"""
test_gemini.py — Diagnostic de ta clé Gemini, sans ouvrir l'application.
À lancer dans le dossier studybuddy :   python test_gemini.py
Il montre : quelle clé est lue (4 derniers caractères seulement), quels modèles répondent, et la VRAIE raison des refus.
"""
import pathlib
import re

chemins = [pathlib.Path(".streamlit/secrets.toml"), pathlib.Path.home() / ".streamlit" / "secrets.toml"]
cle = None
for chemin in chemins:
    if chemin.exists():
        m = re.search(r'GEMINI_API_KEY\s*=\s*"([^"]+)"', chemin.read_text(encoding="utf-8"))
        print(f"Fichier lu : {chemin.resolve()}  ->  clé trouvée : {bool(m)}")
        if m and not cle:
            cle = m.group(1).strip()
if not cle:
    raise SystemExit("Aucune GEMINI_API_KEY trouvée. Vérifie .streamlit/secrets.toml (dans le dossier où tu lances Streamlit).")
print(f"Clé utilisée : ...{cle[-4:]}  (compare avec les 4 derniers caractères de ta nouvelle clé sur AI Studio)\n")

from google import genai

client = genai.Client(api_key=cle)
try:
    tous = [m for m in client.models.list() if "generateContent" in (getattr(m, "supported_actions", None) or [])]
except Exception as e:
    raise SystemExit(f"Impossible de lister les modèles : {type(e).__name__} {str(e)[:300]}")
noms = sorted(m.name.replace("models/", "") for m in tous)
print(f"Modèles proposés à cette clé ({len(noms)}) :")
print("  " + ", ".join(noms))

# on teste les vrais modèles texte (Flash, Flash-Lite, Pro), pas les modèles d'images, de voix ou d'embeddings
texte = [n for n in noms if re.fullmatch(r"gemini-[\d.]+-(flash|pro)(-lite)?", n)]
texte.sort(key=lambda n: [-float(re.search(r"gemini-([\d.]+)", n).group(1)), "lite" in n, "pro" in n])
print(f"\nTest de {len(texte[:12])} modèles texte (une toute petite question) :")
import time
for nom in texte[:12]:
    try:
        rep = client.models.generate_content(model=nom, contents="Réponds juste : OK")
        print(f"  ✅ {nom:28} répond : {(rep.text or '').strip()[:30]}")
    except Exception as e:
        msg = str(e).replace("\n", " ")
        pistes = []
        if "limit: 0" in msg:
            pistes.append("quota gratuit = 0")
        if "PerDay" in msg or "per day" in msg.lower():
            pistes.append("limite PAR JOUR")
        if "PerMinute" in msg or "per minute" in msg.lower():
            pistes.append("limite PAR MINUTE")
        if "no longer available" in msg:
            pistes.append("modèle retiré")
        if "high demand" in msg:
            pistes.append("serveurs surchargés (temporaire)")
        print(f"  ❌ {nom:28} {getattr(e, 'code', type(e).__name__)} {' / '.join(pistes)}")
    time.sleep(1)
print("\nFin. Envoie-moi ce texte (sans la clé).")