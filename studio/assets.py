"""Bibliothèque d'assets photoréalistes (Poly Haven, licence CC0) avec cache local.

Uniquement des FORMATS DE DONNÉES : HDRI (.hdr), textures (.jpg), modèles glTF (.gltf + .bin + textures).
Jamais de .blend téléchargé (un .blend peut contenir du code).

    python3 studio/assets.py chercher models lamp        # liste les modèles dont le nom contient « lamp »
    python3 studio/assets.py hdri dikhololo_night 2k     # télécharge (cache) et affiche le chemin
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from studio.config import ASSETS  # noqa: E402

API = "https://api.polyhaven.com"
UA = {"User-Agent": "dossier00-studio/1.0"}


def _get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def _json(url: str):
    return json.loads(_get(url))


def _telecharger(url: str, dest: pathlib.Path, md5: str | None = None) -> pathlib.Path:
    if dest.exists() and (md5 is None or hashlib.md5(dest.read_bytes()).hexdigest() == md5):
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    data = _get(url)
    if md5 and hashlib.md5(data).hexdigest() != md5:
        raise RuntimeError(f"somme de contrôle invalide : {url}")
    tmp = dest.with_suffix(dest.suffix + ".part")
    tmp.write_bytes(data)
    tmp.replace(dest)
    return dest


def catalogue(type_: str) -> dict:
    """type_ : hdris | textures | models. Mis en cache une journée."""
    f = ASSETS / "polyhaven" / f"catalogue-{type_}.json"
    import time
    if not f.exists() or time.time() - f.stat().st_mtime > 86400:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(_json(f"{API}/assets?t={type_}")))
    return json.loads(f.read_text())


def chercher(type_: str, mot: str) -> list[str]:
    mot = mot.lower()
    return sorted(k for k, v in catalogue(type_).items()
                  if mot in k.lower() or mot in " ".join(v.get("tags", []) + v.get("categories", [])).lower())


def hdri(nom: str, res: str = "2k") -> pathlib.Path:
    f = _json(f"{API}/files/{nom}")["hdri"][res]["hdr"]
    return _telecharger(f["url"], ASSETS / "polyhaven" / "hdri" / f"{nom}_{res}.hdr", f.get("md5"))


def texture(nom: str, res: str = "2k") -> dict[str, pathlib.Path]:
    """Cartes PBR : couleur, rugosité, normale (OpenGL), déplacement si dispo."""
    d = _json(f"{API}/files/{nom}")
    cartes = {"couleur": "Diffuse", "rugosite": "Rough", "normale": "nor_gl", "relief": "Displacement", "ao": "AO",
              "metal": "Metal"}
    out = {}
    for cle, k in cartes.items():
        if k in d and res in d[k] and "jpg" in d[k][res]:
            f = d[k][res]["jpg"]
            out[cle] = _telecharger(f["url"], ASSETS / "polyhaven" / "textures" / nom / f"{nom}_{k}_{res}.jpg", f.get("md5"))
    if "couleur" not in out:
        raise RuntimeError(f"texture {nom} sans carte couleur en {res}")
    return out


def modele(nom: str, res: str = "1k") -> pathlib.Path:
    """Modèle glTF (fichier .gltf + .bin + textures) ; renvoie le chemin du .gltf."""
    g = _json(f"{API}/files/{nom}")["gltf"][res]["gltf"]
    base = ASSETS / "polyhaven" / "modeles" / f"{nom}_{res}"
    for rel, f in g.get("include", {}).items():
        _telecharger(f["url"], base / rel, f.get("md5"))
    return _telecharger(g["url"], base / f"{nom}.gltf", g.get("md5"))


def preparer(storyboard: dict) -> dict:
    """Télécharge tout ce qu'un storyboard + ses décors demandent (avant le rendu, hors Blender)."""
    from studio.decors import charger_decor  # noqa: PLC0415
    faits = {"hdri": set(), "textures": set(), "modeles": set()}
    for pl in storyboard["plans"]:
        dec = charger_decor(pl["decor"])
        for h in [dec.get("hdri", {}).get("nom")] + [pl.get("hdri")]:
            if h:
                hdri(h, dec.get("hdri", {}).get("res", "2k")); faits["hdri"].add(h)
        for t in dec.get("textures_utilisees", []):
            texture(t); faits["textures"].add(t)
        for p in dec.get("objets", []) + pl.get("objets", []):
            if p.get("modele"):
                modele(p["modele"], p.get("res", "1k")); faits["modeles"].add(p["modele"])
    return {k: sorted(v) for k, v in faits.items()}


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["chercher"]:
        print("\n".join(chercher(a[1], a[2] if len(a) > 2 else "")))
    elif a[:1] == ["hdri"]:
        print(hdri(a[1], a[2] if len(a) > 2 else "2k"))
    elif a[:1] == ["texture"]:
        print(texture(a[1], a[2] if len(a) > 2 else "2k"))
    elif a[:1] == ["modele"]:
        print(modele(a[1], a[2] if len(a) > 2 else "1k"))
    else:
        print(__doc__)
