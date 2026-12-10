"""Recettes de décors réutilisables (studio/decors/<nom>.json).

Un décor décrit une fois pour toutes : la pièce (dimensions, matériaux Poly Haven du sol et des murs, fenêtres),
l'éclairage (HDRI extérieur, lampes avec température de couleur), la brume, les objets (modèles glTF Poly Haven placés)
et des REPÈRES nommés (« bureau », « pendule »…) que les plans visent avec la caméra. Les plans d'un storyboard
réutilisent le décor et n'ajoutent que la caméra (et au besoin quelques objets).
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from studio.config import DECORS  # noqa: E402


class ErreurDecor(ValueError):
    pass


def charger_decor(nom_ou_dict) -> dict:
    if isinstance(nom_ou_dict, dict):
        base = charger_decor(nom_ou_dict["base"]) if "base" in nom_ou_dict else {}
        return valider(base | {k: v for k, v in nom_ou_dict.items() if k != "base"})
    f = DECORS / f"{nom_ou_dict}.json"
    if not f.exists():
        raise ErreurDecor(f"décor inconnu : {nom_ou_dict} (connus : {lister()})")
    return valider(json.loads(f.read_text(encoding="utf-8")))


def lister() -> list[str]:
    return sorted(p.stem for p in DECORS.glob("*.json"))


def valider(d: dict) -> dict:
    err = []
    p = d.get("piece")
    if p:
        for k in ("largeur", "profondeur", "hauteur"):
            if not isinstance(p.get(k), (int, float)) or p[k] <= 0:
                err.append(f"piece.{k} doit être un nombre > 0")
    for i, o in enumerate(d.get("objets", [])):
        if not (o.get("modele") or o.get("forme")):
            err.append(f"objets[{i}] : 'modele' (Poly Haven) ou 'forme' requis")
        if len(o.get("pos", [0, 0, 0])) != 3:
            err.append(f"objets[{i}].pos : 3 coordonnées")
    for i, l in enumerate(d.get("lumieres", [])):
        if l.get("type") not in ("zone", "point", "spot", "soleil"):
            err.append(f"lumieres[{i}].type : zone | point | spot | soleil")
    if err:
        raise ErreurDecor(f"décor {d.get('nom', '?')} invalide :\n- " + "\n- ".join(err))
    textures = []
    if p:
        textures += [t for t in (p.get("sol"), p.get("murs"), p.get("plafond")) if isinstance(t, str)]
    d["textures_utilisees"] = sorted(set(textures))
    return d


def repere(decor: dict, cible) -> list[float]:
    """Un repère nommé du décor, ou des coordonnées [x, y, z]."""
    if isinstance(cible, str):
        if cible not in decor.get("reperes", {}):
            raise ErreurDecor(f"repère inconnu « {cible} » (décor {decor.get('nom')} : {sorted(decor.get('reperes', {}))})")
        return list(decor["reperes"][cible])
    return list(cible)
