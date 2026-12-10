"""Rend UN plan dans Blender (lancé par scripts/tournage.py avec le Python du studio, jamais à la main).

    <STUDIO_PYTHON> -I studio/rendu_plan.py <travail.json>

travail.json : {"decor": ..., "objets": [...], "camera": {...}, "images": N, "pas": 1|2, "echelle": 0.5,
                "echantillons": 16, "flou_mouvement": false, "dossier": ".../frames/<plan>", "etalonnage": true,
                "image_seule": null|k}
"""
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from studio import scene  # noqa: E402
from studio.config import FORMAT  # noqa: E402
from studio.decors import charger_decor  # noqa: E402


def main(chemin: str):
    t = json.loads(pathlib.Path(chemin).read_text(encoding="utf-8"))
    decor = charger_decor(t["decor"])
    w = int(round(FORMAT["largeur"] * t.get("echelle", 1.0) / 2) * 2)
    h = int(round(FORMAT["hauteur"] * t.get("echelle", 1.0) / 2) * 2)
    scene.reinitialiser(w, h, FORMAT["ips"], t.get("echantillons", 32), t.get("flou_mouvement", True))
    t0 = time.time()
    scene.construire_decor(decor, t.get("objets", []))
    scene.camera(decor, t["camera"], t["images"])
    if t.get("etalonnage", True):
        scene.etalonnage()
    print(f"[studio] scène construite en {time.time() - t0:.1f} s", flush=True)
    dossier = pathlib.Path(t["dossier"])
    if t.get("image_seule"):
        k = int(t["image_seule"])
        import bpy
        bpy.context.scene.frame_set(k)
        bpy.context.scene.render.filepath = str(dossier / f"f{k:04d}.png")
        dossier.mkdir(parents=True, exist_ok=True)
        bpy.ops.render.render(write_still=True)
    else:
        scene.rendre(dossier, 1, t["images"], t.get("pas", 1))
    print(f"[studio] rendu terminé en {time.time() - t0:.1f} s → {dossier}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
