"""Construction des scènes photoréalistes dans Blender (à exécuter avec le Python du studio, module `bpy` 5.3).

Pièce (murs, sol, plafond, fenêtres) en matériaux PBR Poly Haven · ciel HDRI · lampes en kelvins · brume volumétrique
· objets glTF · caméra cinéma (focale, ouverture, mise au point, mouvements, tremblé « à l'épaule ») · rendu Cycles
(OIDN, flou de mouvement, AgX) · étalonnage léger (vignettage, grain) dans le compositeur de Blender.
"""
from __future__ import annotations

import math
import pathlib

import bpy
from mathutils import Vector

from studio import assets
from studio.decors import repere


# ------------------------------------------------------------------ réglages de rendu
def reinitialiser(largeur: int, hauteur: int, ips: int, echantillons: int, flou_mouvement: bool):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = echantillons
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02
    cy.use_denoising = True
    cy.denoiser = "OPENIMAGEDENOISE"
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 8, 3, 4, 8
    cy.volume_bounces = 1
    cy.sample_clamp_indirect = 8.0          # évite les « lucioles » (points blancs)
    cy.blur_glossy = 1.0
    sc.render.resolution_x, sc.render.resolution_y = largeur, hauteur
    sc.render.resolution_percentage = 100
    sc.render.fps = ips
    sc.render.use_motion_blur = flou_mouvement
    sc.render.motion_blur_shutter = 0.5      # obturateur à 180°, comme au cinéma
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "8"
    sc.render.use_overwrite = False          # reprise : les images déjà rendues sont gardées
    sc.render.use_placeholder = True
    sc.view_settings.view_transform = "AgX"
    for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            sc.view_settings.look = look
            break
        except TypeError:
            continue
    sc.view_settings.exposure = 0.0
    return sc


# ------------------------------------------------------------------ couleurs et matériaux
def kelvin(k: float) -> tuple[float, float, float]:
    """Couleur (linéaire approx.) d'un corps noir à k kelvins (approximation de Tanner Helland)."""
    t = k / 100.0
    r = 255 if t <= 66 else 329.698727446 * ((t - 60) ** -0.1332047592)
    g = 99.4708025861 * math.log(t) - 161.1195681661 if t <= 66 else 288.1221695283 * ((t - 60) ** -0.0755148492)
    b = 255 if t >= 66 else (0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307)
    return tuple(max(0.0, min(1.0, c / 255.0)) ** 2.2 for c in (r, g, b))


def materiau_pbr(nom: str, cartes: dict, echelle: float = 1.0, rugosite_mult: float = 1.0) -> bpy.types.Material:
    """Matériau PBR à projection « boîte » (pas besoin d'UV) : couleur, rugosité, normale."""
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / echelle, 1 / echelle, 1 / echelle)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    def image(chemin, non_couleur):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(chemin), check_existing=True)
        if non_couleur:
            n.image.colorspace_settings.name = "Non-Color"
        n.projection = "BOX"
        n.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n

    nt.links.new(image(cartes["couleur"], False).outputs["Color"], bsdf.inputs["Base Color"])
    if "rugosite" in cartes:
        r = image(cartes["rugosite"], True)
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = rugosite_mult
        nt.links.new(r.outputs["Color"], mul.inputs[0]); nt.links.new(mul.outputs[0], bsdf.inputs["Roughness"])
    if "normale" in cartes:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(image(cartes["normale"], True).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def materiau(nom: str, couleur=(0.8, 0.8, 0.8), rugosite=0.5, metal=0.0, transmission=0.0, emission=0.0, kelv=None, ior=1.45):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*couleur, 1)
    b.inputs["Roughness"].default_value = rugosite
    b.inputs["Metallic"].default_value = metal
    b.inputs["Transmission Weight"].default_value = transmission
    b.inputs["IOR"].default_value = ior
    if emission:
        b.inputs["Emission Color"].default_value = (*(kelvin(kelv) if kelv else couleur), 1)
        b.inputs["Emission Strength"].default_value = emission
    return m


def _boite(nom, centre, taille, mat):
    bpy.ops.mesh.primitive_cube_add(location=centre)
    o = bpy.context.object
    o.name = nom
    o.scale = (taille[0] / 2, taille[1] / 2, taille[2] / 2)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    return o


# ------------------------------------------------------------------ pièce
def piece(p: dict):
    """Pièce centrée : x ∈ [-L/2, L/2], y ∈ [-P/2, P/2], sol à z = 0. Fenêtres percées dans le mur du fond (y = +P/2)."""
    L, P, H, e = p["largeur"], p["profondeur"], p["hauteur"], 0.15
    ech = p.get("echelle_texture", 1.5)
    sol = materiau_pbr("sol", assets.texture(p["sol"]), ech) if p.get("sol") else materiau("sol", (0.3, 0.2, 0.12), 0.6)
    mur = materiau_pbr("murs", assets.texture(p["murs"]), ech * 1.6, 1.1) if p.get("murs") else materiau("murs", (0.7, 0.66, 0.6), 0.8)
    plafond = materiau("plafond", (0.75, 0.73, 0.7), 0.9)
    _boite("sol", (0, 0, -e / 2), (L + 2 * e, P + 2 * e, e), sol)
    _boite("plafond", (0, 0, H + e / 2), (L + 2 * e, P + 2 * e, e), plafond)
    _boite("mur_gauche", (-L / 2 - e / 2, 0, H / 2), (e, P, H), mur)
    _boite("mur_droit", (L / 2 + e / 2, 0, H / 2), (e, P, H), mur)
    _boite("mur_avant", (0, -P / 2 - e / 2, H / 2), (L, e, H), mur)
    fond = _boite("mur_fond", (0, P / 2 + e / 2, H / 2), (L, e, H), mur)
    _boite("plinthe", (0, P / 2 - 0.01, 0.06), (L, 0.02, 0.12), materiau("plinthe", (0.12, 0.08, 0.05), 0.4))
    verre = materiau("vitre", (0.95, 0.97, 1.0), 0.02, transmission=1.0, ior=1.5)
    cadre = materiau("cadre_fenetre", (0.08, 0.07, 0.06), 0.35, metal=0.6)
    for i, f in enumerate(p.get("fenetres", [])):
        cx, z0, fl, fh = f["centre_x"], f["bas"], f["largeur"], f["hauteur"]
        trou = _boite(f"trou{i}", (cx, P / 2 + e / 2, z0 + fh / 2), (fl, e * 3, fh), cadre)
        mod = fond.modifiers.new("fenetre", "BOOLEAN"); mod.object = trou; mod.operation = "DIFFERENCE"
        bpy.context.view_layer.objects.active = fond
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(trou)
        _boite(f"vitre{i}", (cx, P / 2 + e / 2, z0 + fh / 2), (fl, 0.01, fh), verre)
        for dz in (0, fh):  # cadre : traverses haute/basse + montants + meneau
            _boite(f"traverse{i}", (cx, P / 2 + 0.02, z0 + dz), (fl + 0.08, 0.06, 0.06), cadre)
        for dx in (-fl / 2, 0, fl / 2):
            _boite(f"montant{i}", (cx + dx, P / 2 + 0.02, z0 + fh / 2), (0.05, 0.06, fh), cadre)
        _boite(f"rebord{i}", (cx, P / 2 - 0.05, z0 - 0.03), (fl + 0.2, 0.22, 0.05), materiau("rebord", (0.6, 0.58, 0.55), 0.5))


# ------------------------------------------------------------------ ciel, lumières, brume
def ciel_hdri(nom: str, res="2k", force=1.0, rotation=0.0):
    w = bpy.data.worlds.new("monde")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(assets.hdri(nom, res)), check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value[2] = math.radians(rotation)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    bg = nt.nodes["Background"]
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = force
    return w


def brume(densite: float):
    """Atmosphère volumétrique légère (rayons de lumière, profondeur). Coûteuse : densité faible."""
    if not densite:
        return
    w = bpy.context.scene.world
    nt = w.node_tree
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = densite
    vol.inputs["Anisotropy"].default_value = 0.4
    nt.links.new(vol.outputs["Volume"], nt.nodes["World Output"].inputs["Volume"])


def lumiere(l: dict):
    t = {"zone": "AREA", "point": "POINT", "spot": "SPOT", "soleil": "SUN"}[l["type"]]
    data = bpy.data.lights.new(l.get("nom", t.lower()), t)
    data.energy = l.get("puissance", 100)
    data.color = kelvin(l.get("kelvin", 5000))
    if t == "AREA":
        data.shape = "RECTANGLE"; data.size = l.get("taille", 1.0); data.size_y = l.get("taille_y", l.get("taille", 1.0))
    if t in ("POINT", "SPOT"):
        data.shadow_soft_size = l.get("rayon", 0.1)
    if t == "SPOT":
        data.spot_size = math.radians(l.get("angle", 45)); data.spot_blend = 0.4
    o = bpy.data.objects.new(data.name, data)
    bpy.context.collection.objects.link(o)
    o.visible_camera = l.get("visible", False)   # une lampe de studio ne se voit pas à l'image…
    o.visible_transmission = l.get("visible", False)  # …ni à travers une vitre
    o.location = l.get("pos", (0, 0, 3))
    if "cible" in l:
        d = Vector(l["cible"]) - o.location
        o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return o


# ------------------------------------------------------------------ objets glTF
def objet(spec: dict):
    if spec.get("modele"):
        chemin = assets.modele(spec["modele"], spec.get("res", "1k"))
        avant = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(chemin))
        nouveaux = [o for o in bpy.data.objects if o not in avant]
        racine = bpy.data.objects.new(spec["modele"], None)
        bpy.context.collection.objects.link(racine)
        for o in nouveaux:
            if o.parent is None:
                o.parent = racine
    else:  # forme simple (repli)
        racine = _boite(spec.get("nom", "forme"), (0, 0, 0), spec.get("taille", (0.3, 0.3, 0.3)),
                        materiau(spec.get("nom", "forme"), tuple(spec.get("couleur", (0.5, 0.5, 0.5)))))
    racine.location = spec.get("pos", (0, 0, 0))
    rx, ry = spec.get("rot_x", 0), spec.get("rot_y", 0)   # ex. coucher un objet à plat : "rot_x": 90
    racine.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(spec.get("rot", 0)))
    s = spec.get("echelle", 1.0)
    racine.scale = (s, s, s)
    return racine


def construire_decor(decor: dict, extra_objets=()):
    if decor.get("piece"):
        piece(decor["piece"])
    h = decor.get("hdri")
    if h:
        ciel_hdri(h["nom"], h.get("res", "2k"), h.get("force", 1.0), h.get("rotation", 0))
    else:
        w = bpy.data.worlds.new("monde"); bpy.context.scene.world = w; w.use_nodes = True
        w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.01, 0.01, 0.012, 1)
    brume(decor.get("brume", 0))
    for l in decor.get("lumieres", []):
        lumiere(l)
    for o in list(decor.get("objets", [])) + list(extra_objets):
        objet(o)


# ------------------------------------------------------------------ caméra
def _vise(o, cible):
    o.rotation_euler = (Vector(cible) - o.location).to_track_quat("-Z", "Y").to_euler()


def camera(decor: dict, spec: dict, nb_images: int):
    """Mouvements : fixe | travelling (de → vers) | panoramique (cible_de → cible) | orbite (autour de la cible).
    Toujours une mise au point sur la cible (profondeur de champ réelle), et en option un léger tremblé d'opérateur."""
    sc = bpy.context.scene
    cam_d = bpy.data.cameras.new("camera")
    cam_d.lens = spec.get("focale", 35)
    cam_d.sensor_fit = "VERTICAL"; cam_d.sensor_height = 24.0   # capteur plein format posé à la verticale
    cam_d.dof.use_dof = spec.get("ouverture", 2.8) > 0
    cam_d.dof.aperture_fstop = spec.get("ouverture", 2.8) or 8
    cam_d.dof.aperture_blades = 7
    cam_d.clip_start = 0.02
    cam = bpy.data.objects.new("camera", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    viseur = bpy.data.objects.new("viseur", None)
    sc.collection.objects.link(viseur)
    c = cam.constraints.new("TRACK_TO"); c.target = viseur; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    cam_d.dof.focus_object = viseur

    cible = repere(decor, spec.get("cible", "piece"))
    de = Vector(spec.get("de", (0, -2, 1.6)))
    vers = Vector(spec.get("vers", spec.get("de", (0, -2, 1.6))))
    mouv = spec.get("mouvement", "fixe")
    f0, f1 = 1, nb_images
    if mouv == "orbite":
        rayon = (Vector(de.xy) - Vector(cible[:2])).length
        a0 = math.atan2(de.y - cible[1], de.x - cible[0]); a1 = a0 + math.radians(spec.get("angle", 25))
        for i, f in enumerate((f0, (f0 + f1) // 2, f1)):
            a = a0 + (a1 - a0) * i / 2
            cam.location = (cible[0] + rayon * math.cos(a), cible[1] + rayon * math.sin(a), de.z)
            cam.keyframe_insert("location", frame=f)
    else:
        cam.location = de; cam.keyframe_insert("location", frame=f0)
        cam.location = vers; cam.keyframe_insert("location", frame=f1)
    cible_de = repere(decor, spec["cible_de"]) if mouv == "panoramique" and "cible_de" in spec else cible
    viseur.location = cible_de; viseur.keyframe_insert("location", frame=f0)
    viseur.location = cible; viseur.keyframe_insert("location", frame=f1)
    for ob in (cam, viseur):  # accélération / décélération douces
        if ob.animation_data and ob.animation_data.action:
            for fc in _fcurves(ob):
                for k in fc.keyframe_points:
                    k.interpolation = "BEZIER"; k.easing = "EASE_IN_OUT"
    if spec.get("tremble", 0):
        amp = 0.004 * spec["tremble"]
        for fc in _fcurves(cam):
            n = fc.modifiers.new("NOISE"); n.scale = 40; n.strength = amp; n.phase = fc.array_index * 13.7
    return cam


def _fcurves(ob):
    """Courbes d'animation d'un objet (API « slotted actions » de Blender 4.4+, avec repli)."""
    act = ob.animation_data.action
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for cb in strip.channelbags:
                out += list(cb.fcurves)
    return out


# ------------------------------------------------------------------ étalonnage (compositeur Blender 5.x)
def etalonnage(vignette=0.32, halo=0.25, dispersion=0.004):
    """Rendu « objectif de cinéma » dans le compositeur de Blender : halo doux sur les hautes lumières,
    légère aberration chromatique, vignettage. API 5.x (groupes de nœuds) ; renvoie False si elle diffère."""
    sc = bpy.context.scene
    try:
        ng = bpy.data.node_groups.new("etalonnage", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        n, L = ng.nodes, ng.links.new
        rl = n.new("CompositorNodeRLayers")
        glare = n.new("CompositorNodeGlare")
        glare.inputs["Type"].default_value = "Bloom"
        glare.inputs["Threshold"].default_value = 1.0
        glare.inputs["Strength"].default_value = halo
        L(rl.outputs["Image"], glare.inputs["Image"])
        lens = n.new("CompositorNodeLensdist")
        lens.inputs["Dispersion"].default_value = dispersion
        L(glare.outputs["Image"], lens.inputs["Image"])
        ell = n.new("CompositorNodeEllipseMask")
        ell.inputs["Size"].default_value = (1.0, 0.82)
        blur = n.new("CompositorNodeBlur")
        blur.inputs["Size"].default_value = (sc.render.resolution_x * 0.18, sc.render.resolution_x * 0.18)
        L(ell.outputs["Mask"], blur.inputs["Image"])
        mr = n.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = 1 - vignette
        L(blur.outputs["Image"], mr.inputs["Value"])
        mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        rgba = [s_ for s_ in mix.inputs if s_.type == "RGBA"]
        L(lens.outputs["Image"], rgba[0]); L(mr.outputs["Result"], rgba[1])
        out = n.new("NodeGroupOutput")
        L(mix.outputs["Result"] if "Result" in mix.outputs else [o for o in mix.outputs if o.type == "RGBA"][0], out.inputs[0])
        sc.compositing_node_group = ng
        return True
    except Exception as e:  # noqa: BLE001
        print("[studio] étalonnage compositeur ignoré :", e)
        return False


def rendre(dossier: pathlib.Path, f0: int, f1: int, pas: int = 1):
    sc = bpy.context.scene
    dossier.mkdir(parents=True, exist_ok=True)
    sc.frame_start, sc.frame_end, sc.frame_step = f0, f1, pas
    sc.render.filepath = str(dossier / "f")
    bpy.ops.render.render(animation=True)
