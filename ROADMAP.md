## 10/12/2026 — Studio 100 % Blender photoréaliste
- ✅ Moteur `studio/` + `scripts/tournage.py` (décors PBR, HDRI, lumières, caméra cinéma, Cycles+OIDN, montage Blender) — testé
- ✅ Bibliothèque Poly Haven CC0 (modèles, textures, HDRI) avec cache — testé
- ⏳ Humains photoréalistes : pack MakeHuman CC0 téléchargé ; MPFB2 (code tiers) en attente de ton autorisation
- ⏳ Rendu final régulier : demande un GPU (CPU 4 cœurs ici : ~25 s/image en aperçu 540×960)
- ⏳ Archiviste en 3D photoréaliste (à valider contre l'image officielle)
- ⏳ Plus de décors (rue de nuit, couloir d'hôtel, prison, plage…), animation d'objets (porte, téléphone, verre)

# DOSSIER 00 — Feuille de route de production

Ce qui est en place ✅, ce qui manque ⏳ et ce qu'il faut pour le débloquer.

## Phase 1 — Fondations ✅
- ✅ Direction artistique officielle : `DA.md` + `da/da.css`
- ✅ Bible de l'Archiviste + référence officielle v1 : `archiviste/`
- ✅ Prompts verrouillés du personnage : `prompts/archiviste.md`
- ✅ Script de génération d'images avec références : `scripts/gen_image.py`
- ✅ Modèle d'épisode (scénario, sources, storyboard, prompts, son, couverture, publication) + fiche QC
- ✅ Création d'un épisode : `scripts/new_episode.sh <num> "<titre>"`
- ✅ Montage motion design + voix + sous-titres + export MP4 (HyperFrames, testé)

## Phase 2 — Bibliothèque de l'Archiviste ⏳
- ✅ Règle fixée : l'image fournie fait foi exactement (`archiviste/CHARACTER.md` §1)
- ⏳ Générer Front, Profile, Back, Closeup, Expressions, Poses → `archiviste/candidats/` → validation → `references/`
- **Bloquant : clé API OpenAI** (GPT Image). Coût indicatif : quelques centimes par image en qualité haute
  (à confirmer sur la page tarifs OpenAI).

## Phase 3 — Système de motion design permanent ✅
- ✅ 9 compositions réutilisables dans `motion/` : ouverture dossier, chronologie, carte de France
  (vraies frontières, placement GPS), empreinte digitale, document confidentiel, personnes citées,
  annotations, révélation typographique, clôture + slogan. Catalogue : `motion/README.md`.
- ✅ Bande démo exportée et vérifiée (61 s, 1080 × 1920, 30 im/s).
- ✅ Réutilisation dans un épisode : `scripts/add_motion.sh`.
- ⏳ Plus tard : sons de marque (papier, machine à écrire, nappe) — à poser épisode par épisode.

## Phase 3 bis — Moteur de motion design narratif ⏳ (en cours)
Architecture : `docs/ARCHITECTURE_MOTION_NARRATIF.md` · mode d'emploi : `engine/README.md`.
- ✅ Storyboard (personnages, lieux, plans, actions, caméra) validé + calé mot à mot sur la voix
- ✅ Sous-titres fidèles au script (alignement script ↔ transcription)
- ✅ Personnage articulé généré depuis une fiche (même apparence dans tous les plans) + bibliothèque persistante
- ✅ Actions : marcher, courir, entrer, se retourner, téléphoner, apparaître, tomber ; portes, lumières, bruit
- ✅ Décors : maison de nuit, couloir intérieur, voisinage ; caméra avec parallaxe
- ✅ Démo complète rendue sur la narration d'exemple (6 plans, 13,2 s), avec l'Archiviste en narrateur
- ✅ Plan « Archiviste » : image officielle telle quelle, sortie de l'ombre, lumière ambre, caméra
- ✅ Sous-titres découpés par proposition, groupes équilibrés
- ⏳ Plus de décors (rue, voiture qui roule, forêt, poste de police, ruban, bureau) et de poses (vue de face, expressions)
- ⏳ Style « illustration 2.5D IA » (clé OpenAI) : couches générées + détourage local + parallaxe
- ⏳ Style « clip vidéo IA » (fournisseur vidéo à choisir)
- ⏳ Analyse automatique du script via l'API Claude (aujourd'hui faite par Claude Code)

## Phase 4 — Voix officielle de l'Archiviste ⏳
Voix française masculine grave et toujours identique. Options :
1. **Voicebox** sur ton ordinateur (gratuit, local) : voix de synthèse ou ta propre voix clonée.
2. **ElevenLabs** (payant, API) : voix « designée » grave, automatisable ici.
3. Kokoro (installé ici) : gratuit, mais **pas de voix masculine française** → ne convient pas comme voix officielle.
- **Bloquant : choix du moteur.**

## Phase 5 — Animation vidéo de l'Archiviste ⏳
⚠️ L'API vidéo Sora d'OpenAI a été fermée (24/09/2026) : il faut un autre fournisseur.
Candidats avec images de référence (tarifs à vérifier sur les sites officiels) :
- **Google Veo 3.1** (Gemini API) — jusqu'à 3 images de référence.
- **Kling** (API officielle ou fal.ai) — modèle « reference to video ».
- **Runway** (API Gen-4.x).
- **Bloquant : choix du fournisseur + clé API.** Ensuite : script `scripts/gen_video.py`
  (image → vidéo, journal des coûts, nouvelles tentatives), sur le modèle de `gen_image.py`.

## Phase 6 — Premier épisode complet ⏳
Recherche → scénario → storyboard (validation) → images → vidéos → voix → montage → QC → publication manuelle.

## Phase 7 — Boutique « LES DOSSIERS CONFIDENTIELS » ⏳
Jeux d'enquête **fictifs** en PDF : EXPRESS 4,90 € · CLASSIQUE 9,90 € · CONFIDENTIEL 19,90 €.
- Faisable ici : écriture de l'enquête, vérification que la solution est unique et déductible,
  mise en page PDF imprimable + lisible sur téléphone.
- Mention « fiction » sur chaque document ; aucun faux document présenté comme authentique.
- Plus tard : plateforme de vente (Gumroad, Payhip, Shopify…) — choix et compte à toi.

## Phase 8 — Automatisation ⏳ (file en place)
- ✅ File de production `file/` : relais Telegram, routeur, consignes production / reprise / publication /
  apprentissage, validation humaine obligatoire — testée hors ligne de bout en bout
- ✅ Calendrier 8 h · 13 h · 18 h, banque de sujets + détection « déjà fait », contrôles hook / planches / voix,
  version légère Telegram
- ⏳ À installer sur ton ordinateur (bot Telegram, cron / launchd) : `file/README.md`
- ⏳ Publication automatique (Buffer ou API des réseaux) : pas encore connectée
Chaîne : affaire → recherche → sources → scénario → storyboard → images → vidéo → voix →
montage → couverture → publication préparée → PDF → fiches produits → suivi des ventes.
- **Validation humaine obligatoire** avant toute publication d'histoire vraie et toute mise en vente.
- Publication automatique sur Instagram/TikTok : nécessite leurs API officielles (comptes pro) — plus tard.

## Règles techniques
- Clés API uniquement dans des variables d'environnement / secrets de l'environnement, jamais dans git.
- Chaque génération journalisée (`generations.jsonl`) pour suivre les coûts.
- Pas de génération inutile : réutiliser une référence existante quand elle suffit.
- Rien n'est « terminé » sans vérification du fichier et de sa qualité (fiche QC).
