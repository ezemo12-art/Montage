#!/usr/bin/env bash
# Installe le studio photoréaliste (à lancer au début de chaque session cloud : le conteneur repart de zéro).
#   bash studio/install.sh
# - Blender 5.3.1 officiel sous forme de module Python « bpy » (PyPI) : Cycles + débruiteur OpenImageDenoise.
#   (Le Blender 4.0 d'apt n'a PAS de débruiteur : inutilisable pour du photoréalisme sur CPU.)
# - Pillow dans le même environnement (contrôle qualité), police IBM Plex (apt).
# - Les assets Poly Haven se téléchargent tout seuls au premier rendu (cache STUDIO_ASSETS=/opt/studio-assets).
set -euo pipefail
VENV="${STUDIO_VENV:-/opt/studio-venv}"
BPY_VERSION="${BPY_VERSION:-5.3.1}"
if [ ! -x "$VENV/bin/python" ]; then
  python3.13 -m venv "$VENV"
fi
if ! "$VENV/bin/python" -c "import bpy" 2>/dev/null; then
  "$VENV/bin/pip" install -q "bpy==$BPY_VERSION"
fi
"$VENV/bin/python" -c "import PIL" 2>/dev/null || "$VENV/bin/pip" install -q pillow
fc-list | grep -q IBMPlexMono || apt-get install -y -q fonts-ibm-plex >/dev/null 2>&1 || true
mkdir -p "${STUDIO_ASSETS:-/opt/studio-assets}"
cd "$(dirname "$0")/.." && python3 scripts/tournage.py verifier
