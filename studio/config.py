"""Studio DOSSIER 00 — réglages communs (chemins, préréglages de rendu).

Tout ce qui fabrique des IMAGES passe par Blender (module `bpy` officiel 5.3, Cycles + débruiteur OIDN),
installé hors du dépôt par `studio/install.sh` dans STUDIO_PYTHON. Les assets téléchargés (HDRI, textures,
modèles glTF Poly Haven, CC0) sont mis en cache dans STUDIO_ASSETS, hors du dépôt (re-téléchargeables).
"""
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
STUDIO = ROOT / "studio"
ASSETS = pathlib.Path(os.environ.get("STUDIO_ASSETS", "/opt/studio-assets"))
PYTHON = os.environ.get("STUDIO_PYTHON", "/opt/studio-venv/bin/python")
POLICES = STUDIO / "polices"
DECORS = STUDIO / "decors"

# Préréglages de rendu. « apercu » = contrôle rapide (moitié de la résolution, 1 image sur 2, peu d'échantillons) ;
# « final » = livraison 1080×1920. Cycles CPU + OIDN : ~30 s/image en 1080×1920 à 32 échantillons sur une scène simple
# (4 cœurs, mesuré le 10/12/2026) — une vraie scène meublée est 2 à 4 fois plus lente.
PRESETS = {
    "apercu": {"echelle": 0.5, "echantillons": 16, "pas": 2, "flou_mouvement": False},
    "standard": {"echelle": 0.667, "echantillons": 48, "pas": 1, "flou_mouvement": True},
    "final": {"echelle": 1.0, "echantillons": 96, "pas": 1, "flou_mouvement": True},
}
FORMAT = {"largeur": 1080, "hauteur": 1920, "ips": 24}
