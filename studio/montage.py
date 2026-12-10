"""Montage final DANS BLENDER (éditeur vidéo / VSE) : séquences d'images des plans, fondus, voix, bruitages,
nappe, sous-titres et titres (polices de la DA), médaillon de l'Archiviste, encodage MP4 H.264 + AAC.

    <STUDIO_PYTHON> -I studio/montage.py <montage.json>

montage.json :
{"sortie": ".../final.mp4", "ips": 24, "largeur": 1080, "hauteur": 1920, "duree": 12.5,
 "plans":  [{"dossier": ".../frames/p1", "debut": 0.0, "pas": 2, "fondu": 0.25}],
 "audio":  [{"fichier": ".../voix.mp3", "debut": 0.0, "volume": 1.0}],
 "textes": [{"texte": "STOP.", "debut": 0.0, "fin": 0.9, "taille": 150, "y": 0.66, "couleur": "rouge",
             "police": "Oswald-Bold.ttf", "boite": false, "largeur_max": 0.86}],
 "images": [{"fichier": ".../archi.png", "debut": 0, "fin": 12.5, "x": 0.17, "y": 0.27, "echelle": 0.4}]}
"""
import json
import pathlib
import sys

import bpy

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from studio.config import POLICES  # noqa: E402

COULEURS = {"ivoire": (0.898, 0.867, 0.796), "ambre": (0.839, 0.651, 0.290), "rouge": (0.62, 0.16, 0.16),
            "charbon": (0.063, 0.067, 0.075), "blanc": (0.96, 0.95, 0.92)}


def _strips(se):
    return se.strips if hasattr(se, "strips") else se.sequences


def main(chemin):
    m = json.loads(pathlib.Path(chemin).read_text(encoding="utf-8"))
    ips = m.get("ips", 24)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = m.get("largeur", 1080), m.get("hauteur", 1920)
    sc.render.resolution_percentage = 100
    sc.render.fps = ips
    sc.frame_start = 1
    sc.frame_end = int(round(m["duree"] * ips))
    sc.view_settings.view_transform = "Standard"      # les images des plans sont déjà étalonnées (AgX)
    se = sc.sequence_editor_create()
    st = _strips(se)
    F = lambda t: 1 + int(round(t * ips))  # noqa: E731

    # --- plans (canal 1 et 2 en alternance pour les fondus enchaînés)
    precedent = None
    for i, p in enumerate(m["plans"]):
        images = sorted(pathlib.Path(p["dossier"]).glob("f*.png"))
        if not images:
            raise SystemExit(f"plan sans images : {p['dossier']}")
        rep = max(1, int(p.get("pas", 1)))
        noms = [im.name for im in images for _ in range(rep)]
        s = st.new_image(f"plan{i + 1}", str(images[0]), channel=1 + i % 2, frame_start=F(p["debut"]))
        for n in noms[1:]:
            s.elements.append(n)
        fin = F(p["fin"]) if "fin" in p else None
        if fin:
            s.frame_final_end = min(s.frame_final_end, fin + int(p.get("fondu", 0) * ips))
        if precedent is not None and p.get("fondu", 0) > 0:
            debut_f = max(s.frame_final_start, precedent.frame_final_start + 1)
            fin_f = min(precedent.frame_final_end, s.frame_final_start + int(p["fondu"] * ips))
            if fin_f > debut_f:
                st.new_effect(f"fondu{i}", "CROSS", channel=3 + i % 2, frame_start=debut_f, length=fin_f - debut_f,
                              input1=precedent, input2=s)
        precedent = s

    # --- images incrustées (médaillon de l'Archiviste…)
    for j, im in enumerate(m.get("images", [])):
        s = st.new_image(f"incrust{j}", im["fichier"], channel=8, frame_start=F(im["debut"]))
        s.frame_final_end = F(im["fin"])
        s.blend_type = "ALPHA_OVER"
        tr = s.transform
        tr.scale_x = tr.scale_y = im.get("echelle", 0.4)
        tr.offset_x = (im.get("x", 0.5) - 0.5) * sc.render.resolution_x
        tr.offset_y = (im.get("y", 0.5) - 0.5) * sc.render.resolution_y

    # --- textes (titres, sous-titres)
    polices = {}
    for k, t in enumerate(m.get("textes", [])):
        d0, d1 = F(t["debut"]), max(F(t["fin"]), F(t["debut"]) + 2)
        s = st.new_effect(f"texte{k}", "TEXT", channel=10 + k % 4, frame_start=d0, length=d1 - d0)
        s.text = t["texte"]
        s.font_size = t.get("taille", 72)
        pol = t.get("police", "Oswald-Bold.ttf")
        if pol not in polices:
            polices[pol] = bpy.data.fonts.load(str(POLICES / pol), check_existing=True)
        s.font = polices[pol]
        c = COULEURS.get(t.get("couleur", "ivoire"), COULEURS["ivoire"])
        s.color = (*c, 1.0)
        s.location = (t.get("x", 0.5), t.get("y", 0.35))
        for attr, v in (("anchor_x", "CENTER"), ("anchor_y", "CENTER"), ("alignment_x", "CENTER")):
            if hasattr(s, attr):
                setattr(s, attr, v)
        s.wrap_width = t.get("largeur_max", 0.86)
        s.use_shadow = True
        s.shadow_color = (0, 0, 0, 0.85)
        if hasattr(s, "shadow_blur"):
            s.shadow_blur = 0.35
        if hasattr(s, "use_outline"):
            s.use_outline = True; s.outline_color = (0.02, 0.02, 0.03, 1); s.outline_width = 0.12
        if t.get("boite"):
            s.use_box = True
            bc = COULEURS.get(t.get("couleur_boite", "rouge"))
            s.box_color = (*bc, 1.0)
            if hasattr(s, "box_margin"):
                s.box_margin = 0.012
        s.blend_type = "ALPHA_OVER"

    # --- son
    for a, au in enumerate(m.get("audio", [])):
        s = st.new_sound(f"son{a}", au["fichier"], channel=20 + a, frame_start=F(au.get("debut", 0)))
        s.volume = au.get("volume", 1.0)
        if au.get("duree"):
            s.frame_final_end = min(s.frame_final_end, F(au["debut"] + au["duree"]))
        if s.frame_final_end > sc.frame_end + 1:
            s.frame_final_end = sc.frame_end + 1

    # --- encodage (FFmpeg intégré à Blender)
    r = sc.render
    ims = r.image_settings
    if hasattr(ims, "media_type"):
        ims.media_type = "VIDEO"
    ims.file_format = "FFMPEG"
    r.ffmpeg.format = "MPEG4"
    r.ffmpeg.codec = "H264"
    r.ffmpeg.constant_rate_factor = "HIGH"
    r.ffmpeg.ffmpeg_preset = "GOOD"
    r.ffmpeg.gopsize = ips
    r.ffmpeg.audio_codec = "AAC"
    r.ffmpeg.audio_bitrate = 192
    r.ffmpeg.audio_channels = "STEREO"
    r.ffmpeg.audio_mixrate = 48000
    sortie = pathlib.Path(m["sortie"])
    sortie.parent.mkdir(parents=True, exist_ok=True)
    r.filepath = str(sortie)
    r.use_file_extension = False
    bpy.ops.render.render(animation=True)
    print(f"[studio] montage → {sortie}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
