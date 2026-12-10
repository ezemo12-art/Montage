# Studio DOSSIER 00 — production vidéo photoréaliste 100 % Blender

Depuis le 10/12/2026 (demande de l'utilisateur), **toutes les images des vidéos sont fabriquées par Blender** :
décors, objets, matériaux, lumières, caméras, rendu, étalonnage, **et le montage final** (éditeur vidéo de Blender :
plans, fondus, sous-titres, titres, son, encodage MP4). Plus de HyperFrames, de générateurs d'images/vidéos IA ni de
style cartoon pour les nouvelles vidéos. L'ancien pipeline (`scripts/enigme.py`, `engine/`, `blender/toonkit.py`)
reste en place pour relire ou modifier les vidéos déjà faites.

## Installer (début de chaque session cloud)

```bash
bash studio/install.sh          # Blender 5.3.1 officiel (module bpy, Cycles + OIDN) dans /opt/studio-venv
python3 scripts/tournage.py verifier
```

Pourquoi pas le Blender d'apt (4.0.2) ? Il est compilé **sans débruiteur** (OIDN) : en Cycles sur CPU, une image propre
demanderait des milliers d'échantillons. Le module officiel `bpy` 5.3.1 (PyPI) l'a.

## Du script à la vidéo

```bash
# 0. le dossier contient script.txt, voix.mp3 (ElevenLabs Kevan) et transcript.json (transcription fr)
python3 scripts/tournage.py plan dossiers/<EP> --decor bureau_nuit   # 1-3. storyboard.json automatique
#    → relire / ajuster storyboard.json (caméras, cibles, objets ajoutés, hook, mots_cles, sons, cta)
python3 scripts/tournage.py image  dossiers/<EP>/storyboard.json p2  # une image d'un plan (vérifier le cadrage)
python3 scripts/tournage.py apercu dossiers/<EP>/storyboard.json     # 4-8. aperçu rapide + montage + contrôle
python3 scripts/tournage.py final  dossiers/<EP>/storyboard.json     # 9-10. 1080×1920 + montage + contrôle
```

Sorties : `dossiers/<EP>/studio/<qualite>/` → `frames/<plan>/f####.png`, `apercu.mp4` / `final.mp4`, `planche.jpg`
(planche contact), `controle.json` (mesures par plan : images noires, zones brûlées), `journal.txt`.
Les rendus **reprennent** là où ils s'étaient arrêtés (les images déjà faites sont gardées).

### Le storyboard (`storyboard.json`)

```json
{"decor": "bureau_nuit", "voix": "voix.mp3", "script": "script.txt", "transcription": "transcript.json",
 "hook": {"lignes": [{"texte": "STOP.", "couleur": "rouge"}, {"texte": "Penses-tu comme un criminel ?", "mot": "Penses-tu"}]},
 "mots_cles": ["criminel", "détail"], "cta": {"ancre": "Si tu trouves", "texte": "Explique en commentaire"},
 "sons": [{"fichier": "sons/frappe.mp3", "mot": "Toc", "volume": 0.8}], "nappe": "nappe-enquete.mp3", "archiviste": true,
 "plans": [{"id": "p1", "ancre": "STOP.", "valeur": "large", "fondu": 0.2,
            "camera": {"focale": 24, "ouverture": 4.0, "cible": "piece", "mouvement": "travelling",
                       "de": [1.2, -1.8, 1.6], "vers": [1.0, -1.2, 1.55], "tremble": 0.6},
            "objets": [{"modele": "alarm_clock_01", "pos": [0.3, 1.4, 0.79]}]}]}
```

Chaque plan commence sur son **ancre** (premiers mots de sa phrase, calés sur la voix) et finit au plan suivant.
Caméra : `focale` (mm, capteur plein format vertical), `ouverture` (f/, profondeur de champ réelle, mise au point sur la
cible), `mouvement` = `fixe` | `travelling` (`de` → `vers`) | `panoramique` (`cible_de` → `cible`) | `orbite` (`angle` °),
`tremble` (caméra à l'épaule, 0 = pied). Les cibles sont des **repères** du décor (« bureau », « pendule »…) ou des [x, y, z].

### Les décors (`studio/decors/<nom>.json`)

Recettes réutilisables : pièce (dimensions, textures PBR Poly Haven du sol et des murs, fenêtres percées), HDRI
extérieur, lampes (type, position, cible, puissance, **température en kelvins**), brume volumétrique, objets glTF
Poly Haven placés au centimètre, repères nommés. Un nouveau décor = un nouveau fichier JSON. Pour trouver des assets :
`python3 studio/assets.py chercher models chair` · `… chercher textures concrete` · `… chercher hdris night`.

### Rendu (mesuré sur ce conteneur : 4 cœurs CPU, pas de GPU)

| Qualité | Résolution | Échantillons | Images | Temps mesuré |
|---|---|---|---|---|
| apercu | 540×960 | 16 + OIDN | 1 sur 2 (12 i/s affichées en 24) | **≈ 26 s/image** (décor bureau_nuit) : 9 s de vidéo = 111 images ≈ 48 min |
| standard | 720×1280 | 48 + OIDN | toutes | — |
| final | 1080×1920 | 96 + OIDN, flou de mouvement | toutes (24 i/s) | — |

Cycles + OIDN, AgX « Medium High Contrast », obturateur 180°, compositeur : halo (bloom), aberration chromatique
légère, vignettage. Les **lampes de studio sont invisibles** à l'image, seules les sources « pratiques » se voient.

## Personnages humains — état réel

Le pack CC0 **MakeHuman** (`makehuman_system_assets_cc0.zip` : corps, peaux, yeux, cheveux, vêtements, chaussures)
est téléchargeable ; son générateur pour Blender, **MPFB2** (GPL, code tiers depuis GitHub), est nécessaire pour
fabriquer des humains photoréalistes à partir de ce pack. **Son installation a été bloquée par le contrôle de sécurité
de la session** : elle demande ton autorisation explicite. Tant qu'il n'est pas installé, le studio ne fabrique
**pas** d'humains : les plans racontent par les lieux, les objets, la lumière, les indices — comme une
reconstitution sans acteurs. Ce qui restera hors de portée même avec MPFB2 : jeu d'acteur facial fin et
synchronisation labiale réalistes (voir l'audit).

## État au 10/12/2026 — ce qui a été réellement exécuté et vérifié

| Fonction | État |
|---|---|
| Installation Blender 5.3.1 + OIDN (`install.sh`, `tournage.py verifier`) | ✅ testé |
| Assets Poly Haven (catalogue, HDRI, textures PBR, modèles glTF, cache + md5) | ✅ testé (6 modèles, 2 textures, 1 HDRI) |
| Décor `bureau_nuit` : pièce, fenêtre percée, matériaux PBR, HDRI, lampes en kelvins, brume | ✅ testé |
| Caméra : focale, profondeur de champ, travelling, orbite, tremblé | ✅ testé (3 plans) ; panoramique écrit, pas encore rendu |
| Étalonnage compositeur (halo, aberration, vignettage) | ✅ testé |
| Storyboard automatique depuis script.txt (`plan`) | ✅ testé |
| Calage des plans sur la voix, rendu avec reprise | ✅ testé |
| Montage Blender : plans, fondus, hook, sous-titres Oswald, bouton, médaillon, voix, sons, MP4 H.264/AAC | ✅ testé (`dossiers/STUDIO-TEST/studio/apercu/apercu.mp4`) |
| Contrôle qualité automatique (`controle.json`, `planche.jpg`) | ✅ testé |
| Qualité `final` 1080×1920 | ⚠️ code identique, non lancé sur une vidéo entière (temps CPU) |
| Humains photoréalistes (MPFB2 + pack MakeHuman CC0) | ⛔ en attente de ton autorisation |
| Animation d'objets (porte, téléphone…) et de personnages | ⛔ pas encore écrit |
| Autres décors (rue, hôtel, prison, plage…) | ⛔ à écrire (une recette JSON chacun) |
