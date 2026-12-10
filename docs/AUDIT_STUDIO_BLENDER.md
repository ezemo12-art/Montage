# Audit et refonte — studio de production 100 % Blender, photoréaliste (10/12/2026)

Demande de l'utilisateur : toutes les images des vidéos fabriquées **uniquement par Blender**, rendu **photoréaliste et
cinématographique**, processus en 10 étapes, automatisation maximale, sans casser l'existant. Ce document dit ce qui
existait, ce qui a changé, ce qui a été **réellement testé**, et ce qui ne marche pas encore.

## 1. L'existant (audité avant toute modification)

| Brique | Rôle | Fabrique des images ? | Décision |
|---|---|---|---|
| `scripts/enigme.py` (+ `enigme_v1.py`) | Vidéos énigmes : HTML/GSAP → MP4 via **HyperFrames** | oui (HTML) | **gardé** pour les vidéos déjà faites ; plus utilisé pour les nouvelles |
| `engine/` + `scripts/engine.py` | Moteur narratif (storyboard → silhouettes HTML) via HyperFrames | oui | gardé ; **`engine/storyboard.py` réutilisé** (calage des mots sur la voix) |
| `motion/` + `add_motion.sh`, `build_motion.py` | Compositions motion design HyperFrames | oui | gardé (archives) |
| `blender/toonkit.py` + `blender/enigme00*.py` | Personnages/décors **cartoon** cel-shading (Blender 4.0 apt, EEVEE) | oui | gardé (épisodes 003–007) ; **remplacé** par `studio/` |
| ElevenLabs (MCP) | Voix Kevan, bruitages, images | voix/sons : non ; images : oui | **voix et sons gardés** ; plus d'images IA |
| Runway (MCP) | Images | oui | **plus utilisé** pour les images |
| Kokoro (local) | Voix française de secours | non | gardé |
| HyperFrames CLI `transcribe` (whisper.cpp) | Transcription fr mot à mot | non | **gardé** (n'est qu'un outil de transcription) |
| FFmpeg, Pillow | Découpe audio, contrôle, retouches | non (contrôle) | gardés pour l'audio et le contrôle ; l'**encodage vidéo** se fait maintenant dans Blender |
| `scripts/controle.py`, `export_leger.sh`, `calendrier.py`, `sujets.py`, `telecharger.sh` | Contrôle, export Telegram, calendrier, banque de sujets | non | **inchangés**, compatibles avec les MP4 du studio |
| `file/` (Telegram → `claude -p` → result.json) | File de production automatique (sur la machine de l'utilisateur) | non | **consignes mises à jour** vers `scripts/tournage.py` |
| `bibliotheque/sons/`, polices de la DA | Sons, typographies | non | **réutilisés** par le montage Blender |
| `archiviste/` (image officielle + poses) | Personnage permanent | image fournie | gardé tel quel (médaillon) — voir §6 |

## 2. Ce qui a changé (technique, pas seulement les consignes)

- **Nouveau moteur `studio/`** (Python, exécuté par Blender 5.3.1 officiel) :
  - `studio/scene.py` : pièces en matériaux PBR, ciel HDRI, lampes en kelvins, brume volumétrique, objets glTF, caméra cinéma (focale, ouverture, mise au point, travelling, panoramique, orbite, tremblé d'épaule), Cycles + OIDN, flou de mouvement, AgX, étalonnage au compositeur (halo, aberration chromatique, vignettage).
  - `studio/decors/*.json` : recettes de décors réutilisables, avec des repères nommés.
  - `studio/assets.py` : bibliothèque Poly Haven (CC0 : 522 modèles, HDRI, textures), avec cache et somme de contrôle, en **formats de données uniquement** (jamais de .blend téléchargé).
  - `studio/rendu_plan.py` : rendu d'un plan, avec reprise.
  - `studio/montage.py` : **montage dans l'éditeur vidéo de Blender** (plans, fondus, sous-titres et titres en Oswald, médaillon, voix, bruitages, nappe, encodage H.264/AAC).
- **Nouvelle commande `scripts/tournage.py`** : `verifier`, `plan` (script → storyboard automatique), `image`, `apercu`, `standard`, `final`, `decors`. Le contrôle qualité est automatique (images noires ou brûlées, planche contact, ffprobe).
- **Installation `studio/install.sh`** : le Blender d'apt 4.0.2 n'a **pas de débruiteur** (vérifié : « Build without OpenImageDenoiser »). Le module `bpy` 5.3.1 de PyPI l'a.
- **Réseau** : `api.polyhaven.com`, `dl.polyhaven.org` et `files.makehumancommunity.org` ont été ajoutés à l'environnement « Montage » (avec ton accord).
- **Règles** : `CLAUDE.md`, `DA.md` (nouvelle DA photoréaliste), `file/consignes/production.md`, `ROADMAP.md` mis à jour.

## 3. Contraintes techniques mesurées sur cet environnement

- **Machine** : 4 cœurs CPU, 15 Go de RAM, **aucun GPU**.
- **Cycles sur CPU** (scène simple de test, OIDN) :
  - 540×960 à 32 échantillons : **7,5 s/image** ;
  - 1080×1920 à 32 échantillons : **29 s/image** ;
  - 1080×1920 à 64 échantillons : **58 s/image**.
- **EEVEE** fonctionne, mais en rendu logiciel : **86 s/image** en 1080×1920, donc plus lent que Cycles ici.
- **Décor réel `bureau_nuit`** (6 meubles et objets Poly Haven, brume volumétrique), en aperçu 540×960 à 16 échantillons : **≈ 25 s/image** (mesuré).
- **Conséquence** : une vidéo de 45 s en qualité finale (1 080 images en 1080×1920) demanderait **plusieurs dizaines d'heures** sur ce conteneur. Le studio fonctionne, mais pour produire régulièrement **il faut un GPU** : le même code tourne tel quel sur une machine avec une carte NVIDIA (Cycles OptiX, typiquement 20 à 50 fois plus rapide). En attendant : aperçus ici, rendu final en arrière-plan, ou en qualité « standard ».
- **Hôtes bloqués** (non demandés) : Mixamo (animations, compte Adobe requis), Sketchfab, CMU mocap, blender.org.

## 4. Les personnages humains — le point dur

- **Disponible et testé** : le pack CC0 MakeHuman (280 Mo : corps, peaux, yeux, sourcils, cheveux, vêtements, chaussures) se télécharge.
- **Bloqué** : MPFB2 (l'extension MakeHuman pour Blender, code GPL venant de GitHub) est nécessaire pour assembler ces humains dans Blender. Son installation a été **refusée par le contrôle de sécurité** de la session, car c'est du code tiers. Elle demande **ton autorisation explicite**.
- **Une fois MPFB2 autorisé**, le studio pourra fabriquer :
  - des humains aux proportions réelles, avec peau, yeux, cheveux, vêtements et squelette ;
  - des poses et expressions de base ;
  - des déplacements simples (marche, gestes) animés par images clés.
- **Hors de portée honnêtement, même avec MPFB2** :
  - un jeu d'acteur facial fin ;
  - une synchronisation labiale crédible ;
  - des vêtements simulés sur des corps en mouvement long ;
  - un résultat « indiscernable de vrais acteurs filmés ».
  Ces trois limites viennent du manque de capture de mouvement et de visages scannés, et du coût de rendu.
- **La réalisation adaptée**, celle des reconstitutions de documentaires criminels :
  - acteurs de dos, mains, silhouettes, ombres, flous de profondeur ;
  - lieux et indices en gros plan.
  C'est là que le photoréalisme de Blender est le plus convaincant.

## 5. Ce qui est fait et testé / ce qui ne l'est pas

Voir le tableau en fin de `studio/README.md`. Test de bout en bout réussi : `dossiers/STUDIO-TEST` (7,2 s de voix → 3 plans large/moyen/gros plan → aperçu 540×960 de 8,6 s, H.264 + AAC), 111 images rendues en ≈ 48 min (≈ 26 s/image).

## 6. Décisions à prendre par l'utilisateur

1. **Autoriser MPFB2** (code tiers GPL depuis GitHub) pour les humains.
2. **Rendu final** : machine avec GPU (la tienne via Remote Control, ou un serveur GPU), ou bien accepter des rendus longs en arrière-plan ici.
3. **L'Archiviste** : il reste en médaillon, à partir de son image officielle (non fabriquée par Blender). Le modéliser en 3D photoréaliste (masque, chapeau, manteau) est faisable dans Blender, mais demande ta validation contre la référence officielle.
