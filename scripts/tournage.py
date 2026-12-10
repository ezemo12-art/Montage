#!/usr/bin/env python3
"""STUDIO DOSSIER 00 — production vidéo photoréaliste 100 % Blender (images, montage, encodage).

    python3 scripts/tournage.py verifier                                  # Blender 5.3 + OIDN + polices + assets OK ?
    python3 scripts/tournage.py plan  <dossier> [--decor bureau_nuit]     # script.txt → storyboard.json (brouillon auto)
    python3 scripts/tournage.py apercu <dossier>/storyboard.json [--plans p1,p3]   # rendu rapide + montage + contrôle
    python3 scripts/tournage.py final  <dossier>/storyboard.json          # rendu 1080×1920 + montage + contrôle
    python3 scripts/tournage.py image  <dossier>/storyboard.json p2 [--qualite final]  # une image d'un plan
    python3 scripts/tournage.py decors                                    # recettes de décors disponibles

Processus (demande du 10/12/2026) : 1 analyser le script · 2 storyboard · 3 personnages/décors/objets · 4 scènes 3D ·
5 matériaux/lumières · 6 animation caméra (et personnages : voir studio/README.md) · 7 aperçu · 8 contrôle ·
9 rendu final · 10 montage. Les rendus reprennent là où ils s'étaient arrêtés (images déjà faites gardées).
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine.storyboard import mots, trouver  # noqa: E402
from studio import assets  # noqa: E402
from studio.config import FORMAT, POLICES, PRESETS, PYTHON, ASSETS  # noqa: E402
from studio.decors import charger_decor, lister  # noqa: E402

SONS = ROOT / "bibliotheque" / "sons"
ARCHIVISTE = ROOT / "archiviste" / "poses" / "archi-explique.png"


def bpy_run(script: str, arg: pathlib.Path, journal: pathlib.Path) -> None:
    journal.parent.mkdir(parents=True, exist_ok=True)
    with open(journal, "a", encoding="utf-8") as j:
        r = subprocess.run([PYTHON, "-I", str(ROOT / "studio" / script), str(arg)], cwd="/tmp", stdout=j, stderr=subprocess.STDOUT)
    if r.returncode:
        raise SystemExit(f"échec de {script} (voir {journal})")


# ------------------------------------------------------------------ 1-2. script → storyboard (brouillon automatique)
PLANS_TYPES = [  # rotation de valeurs de plans, comme un monteur : large → moyen → gros plan
    {"valeur": "large", "focale": 24, "ouverture": 4.0, "mouvement": "travelling", "recul": 3.4, "avance": 0.6, "haut": 0.35},
    {"valeur": "moyen", "focale": 40, "ouverture": 2.8, "mouvement": "orbite", "recul": 1.9, "angle": 14, "haut": 0.3},
    {"valeur": "gros_plan", "focale": 60, "ouverture": 2.2, "mouvement": "travelling", "recul": 1.25, "avance": 0.25, "haut": 0.35},
]


def _camera_vers(decor: dict, cible: str, type_: dict, k: int) -> dict:
    c = decor["reperes"][cible]
    cote = (-1) ** k * 0.35
    de = [c[0] + cote * type_["recul"], c[1] - type_["recul"], c[2] + type_["haut"]]  # caméra un peu au-dessus de la cible
    cam = {"focale": type_["focale"], "ouverture": type_["ouverture"], "cible": cible, "mouvement": type_["mouvement"],
           "de": [round(v, 3) for v in de], "tremble": 0.6}
    if type_["mouvement"] == "travelling":
        f = type_["avance"] / max(0.01, type_["recul"])
        cam["vers"] = [round(de[i] + (c[i] - de[i]) * f, 3) for i in range(3)]
    else:
        cam["angle"] = type_["angle"] * (-1) ** k
    return cam


def planifier(dossier: pathlib.Path, nom_decor: str) -> dict:
    script = (dossier / "script.txt").read_text(encoding="utf-8").strip()
    decor = charger_decor(nom_decor)
    phrases = [p.strip() for p in re.split(r"(?<=[.!?…»])\s+", script) if len(p.strip()) > 1]
    reperes = [r for r in decor["reperes"] if r != "piece"]
    # un plan par phrase ; les phrases trop courtes (< 6 mots) sont fusionnées avec la suivante (plan ≥ 1,5 s)
    blocs = []
    for ph in phrases:
        if blocs and len(blocs[-1].split()) < 6:
            blocs[-1] += " " + ph
        else:
            blocs.append(ph)
    plans = []
    for k, ph in enumerate(blocs):
        mots_ph = re.findall(r"[\w'’-]+", ph.lower())
        cible = next((r for r in reperes if r in mots_ph or r + "s" in mots_ph), None)  # « la pendule » → gros plan pendule
        type_ = PLANS_TYPES[2] if cible else PLANS_TYPES[k % 3]
        if not cible:
            cible = "piece" if type_["valeur"] == "large" else reperes[k % len(reperes)]
        plans.append({"id": f"p{k + 1}", "ancre": " ".join(ph.split()[:3]), "phrase": ph, "valeur": type_["valeur"],
                      "camera": _camera_vers(decor, cible, type_, k), "fondu": 0.2})
    hook = [x for x in re.split(r"(?<=[.?!])\s+", blocs[0]) if x][:3] if blocs else []
    fusion = plans
    sb = {"titre": dossier.name, "decor": nom_decor, "script": "script.txt", "voix": "voix.mp3",
          "transcription": "transcript.json", "sous_titres": True, "archiviste": True, "nappe": "nappe-enquete.mp3",
          "hook": {"lignes": [{"texte": w, "couleur": "rouge" if j == 0 else "ivoire", **({"mot": " ".join(w.split()[:2])} if j else {})}
                              for j, w in enumerate(hook)]},
          "plans": fusion}
    (dossier / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False, indent=2), encoding="utf-8")
    return sb


# ------------------------------------------------------------------ calage des plans sur la voix
def caler(sb: dict, dossier: pathlib.Path) -> tuple[list[dict], list[dict], float]:
    ws = mots(dossier / sb["transcription"], (dossier / sb["script"]).read_text(encoding="utf-8"))
    fin_voix = ws[-1]["e"]
    total = round(fin_voix + sb.get("queue", 1.6), 2)
    idx, plans = 0, []
    for p in sb["plans"]:
        i = trouver(ws, p["ancre"], idx)
        idx = i + 1
        plans.append(dict(p, debut=0.0 if not plans else max(0.0, ws[i]["s"] - 0.08)))
    for a, b in zip(plans, plans[1:]):
        a["fin"] = b["debut"]
    plans[-1]["fin"] = total
    for p in plans:
        if p["fin"] - p["debut"] < 0.8:
            raise SystemExit(f"plan {p['id']} trop court ({p['fin'] - p['debut']:.2f} s) : fusionne-le avec son voisin")
    return plans, ws, total


# ------------------------------------------------------------------ 4-9. rendu des plans
def rendre(sb: dict, dossier: pathlib.Path, qualite: str, seulement=None, image=None) -> list[dict]:
    pr = PRESETS[qualite]
    plans, _, _ = caler(sb, dossier)
    print("· préparation des assets (cache)…", assets.preparer(sb | {"plans": [p | {"decor": p.get("decor", sb["decor"])} for p in plans]}))
    ips = FORMAT["ips"]
    for p in plans:
        if seulement and p["id"] not in seulement:
            continue
        n = int(math.ceil((p["fin"] - p["debut"] + p.get("fondu", 0)) * ips))
        out = dossier / "studio" / qualite / "frames" / p["id"]
        attendu = len(range(1, n + 1, pr["pas"]))
        if image is None and out.exists() and len(list(out.glob("f*.png"))) >= attendu:
            print(f"· {p['id']} : déjà rendu ({attendu} images)")
            continue
        travail = {"decor": p.get("decor", sb["decor"]), "objets": p.get("objets", []), "camera": p["camera"],
                   "images": n, "pas": pr["pas"], "echelle": pr["echelle"], "echantillons": pr["echantillons"],
                   "flou_mouvement": pr["flou_mouvement"], "dossier": str(out), "image_seule": image}
        tj = dossier / "studio" / qualite / f"travail-{p['id']}.json"
        tj.parent.mkdir(parents=True, exist_ok=True)
        tj.write_text(json.dumps(travail, ensure_ascii=False, indent=1))
        t0 = time.time()
        print(f"· {p['id']} ({p['valeur'] if 'valeur' in p else ''}, {n} images, pas {pr['pas']}) …", flush=True)
        bpy_run("rendu_plan.py", tj, dossier / "studio" / qualite / "journal.txt")
        print(f"  ✓ {p['id']} en {time.time() - t0:.0f} s")
    return plans


# ------------------------------------------------------------------ 10. montage (Blender VSE)
def groupes_sous_titres(ws, debut_min=0.0, max_mots=3, max_car=18):
    g, cur = [], []
    for w in ws:
        if w["s"] < debut_min:
            continue
        cur.append(w)
        txt = " ".join(x["t"] for x in cur)
        if len(cur) >= max_mots or len(txt) >= max_car or re.search(r"[.!?,:…»]$", w["t"]):
            g.append(cur); cur = []
    if cur:
        g.append(cur)
    out = []
    for i, grp in enumerate(g):
        fin = g[i + 1][0]["s"] if i + 1 < len(g) else grp[-1]["e"] + 0.6
        out.append({"texte": " ".join(x["t"] for x in grp).upper().replace(" ?", " ?").replace(" !", " !"),
                    "debut": grp[0]["s"], "fin": max(fin, grp[0]["s"] + 0.35)})
    return out


def monter(sb: dict, dossier: pathlib.Path, qualite: str) -> pathlib.Path:
    pr = PRESETS[qualite]
    plans, ws, total = caler(sb, dossier)
    m = {"ips": FORMAT["ips"], "largeur": int(FORMAT["largeur"] * pr["echelle"]) // 2 * 2,
         "hauteur": int(FORMAT["hauteur"] * pr["echelle"]) // 2 * 2, "duree": total,
         "sortie": str(dossier / "studio" / qualite / ("final.mp4" if qualite == "final" else f"{qualite}.mp4")),
         "plans": [{"dossier": str(dossier / "studio" / qualite / "frames" / p["id"]), "debut": p["debut"], "fin": p["fin"],
                    "pas": pr["pas"], "fondu": p.get("fondu", 0)} for p in plans],
         "audio": [{"fichier": str(dossier / sb["voix"]), "debut": 0.0, "volume": 1.0}], "textes": [], "images": []}
    e = pr["echelle"]
    # hook : lignes « tamponnées » plein cadre, sous-titres masqués pendant ce temps
    fin_hook = 0.0
    lignes = sb.get("hook", {}).get("lignes", [])
    if lignes:
        fin_hook = plans[1]["debut"] if len(plans) > 1 and sb.get("hook", {}).get("plan_entier") else None
        t_mots = [ws[trouver(ws, L.get("mot", L["texte"]), 0)]["s"] if j else 0.0 for j, L in enumerate(lignes)]
        fin_hook = fin_hook or (ws[min(len(ws) - 1, trouver(ws, lignes[-1].get("mot", lignes[-1]["texte"]), 0) +
                                       len(lignes[-1]["texte"].split()) - 1)]["e"] + 0.35)
        y = 0.74
        for j, L in enumerate(lignes):  # lignes empilées sans chevauchement : taille selon la longueur, retour à la ligne compté
            taille = 150 if len(L["texte"]) <= 12 else 104
            nb = max(1, math.ceil(len(L["texte"]) * taille * 0.52 / (FORMAT["largeur"] * 0.86)))
            y -= (taille * 1.15 * nb / 2) / FORMAT["hauteur"]
            m["textes"].append({"texte": L["texte"].upper(), "debut": t_mots[j], "fin": fin_hook, "taille": int(taille * e),
                                "y": round(y, 3), "couleur": L.get("couleur", "ivoire")})
            y -= (taille * 1.15 * nb / 2 + 24) / FORMAT["hauteur"]
            m["audio"].append({"fichier": str(SONS / "impact.mp3"), "debut": t_mots[j], "volume": 0.55})
    if sb.get("sous_titres", True):
        cles = {c.lower() for c in sb.get("mots_cles", [])}
        for g in groupes_sous_titres(ws, fin_hook):
            col = "ambre" if any(w.strip(".,!?:;…»«").lower() in cles for w in g["texte"].lower().split()) else "ivoire"
            m["textes"].append({"texte": g["texte"], "debut": g["debut"], "fin": g["fin"], "taille": int(84 * e),
                                "y": 0.36, "couleur": col})
    cta = sb.get("cta")
    if cta:
        t = ws[trouver(ws, cta["ancre"], 0)]["s"]
        m["textes"].append({"texte": cta["texte"].upper(), "debut": t, "fin": total, "taille": int(70 * e), "y": 0.55,
                            "couleur": "ivoire", "boite": True, "couleur_boite": "rouge"})
        m["audio"].append({"fichier": str(SONS / "ding.mp3"), "debut": t, "volume": 0.6})
    for p in plans[1:]:
        m["audio"].append({"fichier": str(SONS / "woosh.mp3"), "debut": max(0, p["debut"] - 0.15), "volume": 0.35})
    for so in sb.get("sons", []):
        m["audio"].append({"fichier": str((dossier / so["fichier"]).resolve()),
                           "debut": ws[trouver(ws, so["mot"], 0)]["s"] + so.get("decalage", 0), "volume": so.get("volume", 0.6),
                           "duree": so.get("duree")})
    if sb.get("nappe"):
        t = 0.0
        while t < total:
            m["audio"].append({"fichier": str(SONS / sb["nappe"]), "debut": t, "volume": sb.get("volume_nappe", 0.14),
                               "duree": min(30.0, total - t)})
            t += 30.0
    if sb.get("archiviste") and ARCHIVISTE.exists():
        m["images"].append({"fichier": str(ARCHIVISTE), "debut": 0.0, "fin": total, "x": 0.17, "y": 0.27, "echelle": 0.65 * e})  # ≈ 300 px de large en 1080
    mj = dossier / "studio" / qualite / "montage.json"
    mj.write_text(json.dumps(m, ensure_ascii=False, indent=1))
    bpy_run("montage.py", mj, dossier / "studio" / qualite / "journal.txt")
    return pathlib.Path(m["sortie"])


# ------------------------------------------------------------------ contrôle qualité automatique
def controler(mp4: pathlib.Path, dossier: pathlib.Path, qualite: str) -> dict:
    import numpy as np  # noqa: PLC0415
    from PIL import Image  # noqa: PLC0415
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration",
                                      "-of", "json", str(mp4)], capture_output=True, text=True).stdout or "{}")
    rapport = {"fichier": str(mp4), "ffprobe": info, "plans": {}}
    for d in sorted((dossier / "studio" / qualite / "frames").glob("p*")):
        ims = sorted(d.glob("f*.png"))
        stats = []
        for f in ims[:: max(1, len(ims) // 6)]:
            a = np.asarray(Image.open(f).convert("L"), dtype=np.float32) / 255
            stats.append({"moyenne": round(float(a.mean()), 3), "brule": round(float((a > 0.985).mean()), 4),
                          "noir": round(float((a < 0.01).mean()), 4)})
        alertes = []
        if any(s["moyenne"] < 0.04 for s in stats):
            alertes.append("image presque noire")
        if any(s["brule"] > 0.08 for s in stats):
            alertes.append("trop de zones brûlées (> 8 %)")
        rapport["plans"][d.name] = {"images": len(ims), "mesures": stats, "alertes": alertes}
    # planche contact
    vignettes = []
    for d in sorted((dossier / "studio" / qualite / "frames").glob("p*")):
        ims = sorted(d.glob("f*.png"))
        for f in (ims[0], ims[len(ims) // 2], ims[-1]):
            vignettes.append(Image.open(f).convert("RGB").resize((180, 320)))
    if vignettes:
        cols = 6
        pl = Image.new("RGB", (180 * cols, 320 * math.ceil(len(vignettes) / cols)), (16, 17, 19))
        for i, v in enumerate(vignettes):
            pl.paste(v, ((i % cols) * 180, (i // cols) * 320))
        pl.save(dossier / "studio" / qualite / "planche.jpg", quality=88)
    (dossier / "studio" / qualite / "controle.json").write_text(json.dumps(rapport, ensure_ascii=False, indent=1))
    return rapport


def verifier() -> None:
    ok = True
    r = subprocess.run([PYTHON, "-I", "-c", "import bpy; s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.denoiser='OPENIMAGEDENOISE'; print(bpy.app.version_string)"],
                       capture_output=True, text=True, cwd="/tmp")
    print(("✓" if r.returncode == 0 else "✗"), "Blender (module bpy) + Cycles + OIDN :", (r.stdout.strip().splitlines() or [r.stderr[-200:]])[-1])
    ok &= r.returncode == 0
    for f in ("Oswald-Bold.ttf", "IBMPlexMono-Bold.ttf"):
        print(("✓" if (POLICES / f).exists() else "✗"), "police", f)
    try:
        n = len(assets.catalogue("models"))
        print("✓ Poly Haven joignable :", n, "modèles ;", "cache :", ASSETS)
    except Exception as e:  # noqa: BLE001
        ok = False; print("✗ Poly Haven :", e)
    print("✓ décors :", ", ".join(lister()))
    sys.exit(0 if ok else 1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("verifier")
    sp.add_parser("decors")
    a = sp.add_parser("plan"); a.add_argument("dossier"); a.add_argument("--decor", default="bureau_nuit")
    for c in ("apercu", "standard", "final"):
        b = sp.add_parser(c); b.add_argument("storyboard"); b.add_argument("--plans"); b.add_argument("--sans-montage", action="store_true")
    i = sp.add_parser("image"); i.add_argument("storyboard"); i.add_argument("plan"); i.add_argument("--qualite", default="final"); i.add_argument("--image", type=int, default=0)
    a = ap.parse_args()
    if a.cmd == "verifier":
        verifier()
    elif a.cmd == "decors":
        for d in lister():
            print(d, "—", charger_decor(d).get("description", ""))
    elif a.cmd == "plan":
        sb = planifier(pathlib.Path(a.dossier).resolve(), a.decor)
        for p in sb["plans"]:
            print(f"{p['id']:>4} {p['valeur']:<10} → {p['camera']['cible']:<10} « {p['phrase'][:70]} »")
        print(f"✓ {a.dossier}/storyboard.json — relis-le (caméras, cibles) avant le rendu")
    elif a.cmd in ("apercu", "standard", "final"):
        f = pathlib.Path(a.storyboard).resolve()
        sb, dossier = json.loads(f.read_text(encoding="utf-8")), f.parent
        rendre(sb, dossier, a.cmd, a.plans.split(",") if a.plans else None)
        if not a.sans_montage and not a.plans:
            mp4 = monter(sb, dossier, a.cmd)
            rap = controler(mp4, dossier, a.cmd)
            print("✓ vidéo :", mp4)
            for k, v in rap["plans"].items():
                print(f"  {k}: {v['images']} images", "⚠ " + ", ".join(v["alertes"]) if v["alertes"] else "OK")
    elif a.cmd == "image":
        f = pathlib.Path(a.storyboard).resolve()
        sb = json.loads(f.read_text(encoding="utf-8"))
        plans, _, _ = caler(sb, f.parent)
        p = next(x for x in plans if x["id"] == a.plan)
        n = int(math.ceil((p["fin"] - p["debut"]) * FORMAT["ips"]))
        rendre(sb, f.parent, a.qualite, [a.plan], image=a.image or max(1, n // 2))


if __name__ == "__main__":
    main()
