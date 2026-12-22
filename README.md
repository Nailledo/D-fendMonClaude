# D-Fend : La Quête de Samuel

Tower defense 3D coopératif (1 à 4 joueurs) jouable dans le navigateur, inspiré des mécaniques de Kingdom Rush.
La princesse Ethan a été enlevée par le démon Kessin : Samuel, le dernier chevalier debout, part la sauver.

- **Mode histoire** : 8 niveaux sur 3 biomes (Vallée d’Aubeclair, Marais de Brumenoire, Terres de Cendre), 3 boss dont Kessin en 3 phases, dialogues et carte de campagne. Solo ou coop.
- **Mode survie** : vagues infinies générées procéduralement, une mutation toutes les 5 vagues, un boss toutes les 10, classement par carte et par nombre de joueurs.
- **4 familles de tours** (archers, caserne, mages, artillerie), 3 niveaux puis 2 spécialisations avec compétences, **4 héros** (Samuel, Patoche, Matéo, William), 2 sorts.
- **Art hybride** : modèles low-poly construits en code (primitives, toon shading) qui servent de repli, remplacés un à un par des **modèles 3D générés dans Higgsfield (Meshy 7)** et cuits au format du jeu (voir [docs/modeles-3d.md](docs/modeles-3d.md)). Sons et musique synthétisés (Web Audio).

## Démarrage rapide

Prérequis : Node.js 22 et pnpm (`corepack enable`).

```bash
pnpm install
pnpm dev          # client sur http://localhost:5173 (+ serveur sur :3000)
```

En production locale :

```bash
pnpm build
pnpm start        # http://localhost:3000
```

## Commandes

| Commande | Rôle |
|---|---|
| `pnpm dev` | Client Vite + serveur en rechargement automatique |
| `pnpm build` | Construit le client (`packages/client/dist`) et le serveur (`packages/server/dist`) |
| `pnpm start` | Lance le serveur de production (sert aussi le client) |
| `pnpm test` | Tests de la simulation (Vitest) |
| `pnpm typecheck` | Vérification TypeScript de tout le dépôt |
| `pnpm balance` | Rapport d’équilibrage : des bots jouent chaque niveau pour 1 à 4 joueurs |
| `pnpm families` | Compare les familles de tours : un bot ne construit qu’une seule famille, en solo |
| `pnpm tune` | Recalibre automatiquement les niveaux (long) |
| `pnpm bench` | Benchmark de rendu sur une scène de stress (~400 ennemis) ; `-- --gpu` pour utiliser la carte graphique, `-- --fp` pour la même scène vue par les yeux du héros, `-- --qualite=haut` pour choisir la qualité |
| `pnpm smoke` | Test de fumée multijoueur dans un vrai navigateur (2 joueurs, construction, une vague) |
| `pnpm models:prompts` | Régénère `docs/modeles-3d.md` (liste des modèles à produire dans Higgsfield, prompts et réglages) |
| `pnpm models:bake` | Cuit les GLB de `assets/models-src/` vers `packages/client/public/models/` (décimation, textures, animation) |
| `pnpm models:pose` | Retouches de pose sur les GLB cuits (ex. bras qui traverse le corps) ; à relancer après `models:bake` |
| `pnpm hf:example` | Exemple d'appel de l'API Higgsfield (Seedance 2.5) via le SDK officiel ; lit `HF_CREDENTIALS` dans `.env.local` (facturable) |

`bench` et `smoke` utilisent Playwright et un serveur lancé sur `http://localhost:3000` (ou `BENCH_URL` / `SMOKE_URL`).

## Architecture

```
packages/
  shared/   simulation déterministe (20 ticks/s), données du jeu, équilibrage, protocole binaire
  client/   Three.js (rendu instancié), art procédural, interface Svelte 5, audio synthétisé
  server/   WebSocket (salons à code), validation des scores par rejeu, classement SQLite
tools/      équilibrage par bots, benchmark, test de fumée
deploy/     Dockerfile, docker-compose, Caddyfile
```

- **Une seule simulation** (`packages/shared/src/sim.ts`) : en solo elle tourne dans un Web Worker, en multijoueur sur le serveur (autoritaire).
  Le client reçoit des snapshots binaires (~10 octets par ennemi) et les interpole avec ~100 ms de retard.
- **Déterminisme** : RNG à graine, aucune fonction transcendante dans la simulation. Les scores de survie solo sont validés en rejouant la partie côté serveur à partir de la graine et du journal des commandes.
- **Rendu** : un `InstancedMesh` par modèle (ennemis, soldats, tours, décor, projectiles, particules), animations procédurales dans le vertex shader, zéro allocation par frame. ~60 draw calls avec 400 ennemis.

### Modèles 3D importés (Higgsfield)

Le pipeline est dans `tools/models/` :

- `catalog.ts` : les 81 modèles (clé, fichier source, hauteur en jeu, budget de triangles, taille de texture, mode d'animation, prompt).
- `pnpm models:prompts` écrit `docs/modeles-3d.md` : la liste à suivre pour générer chaque modèle dans Higgsfield (Meshy 7, lowpoly, rig A-pose pour les personnages) et l'enregistrer dans `assets/models-src/` (ignoré par git).
- `pnpm models:bake` lit ces GLB et produit des GLB compacts dans `packages/client/public/models/` + `manifest.json` :
  fusion en un seul maillage, pose de repos, **parties animées par sommet** (jambes/bras depuis le squelette Meshy, ou découpe automatique pour quadrupèdes, volants, végétation) avec poids de fondu aux articulations,
  décimation meshoptimizer au budget, normalisation (pieds à y = 0, hauteur du catalogue, regard vers +Z), texture unique réduite en JPEG, occlusion ambiante cuite dans les couleurs de sommets.
- Au lancement d'une partie, le client charge les modèles du manifeste nécessaires au biome ; toute clé absente garde l'art construit en code. Les modèles importés passent par le **même** `InstancedMesh` + vertex shader que l'art en code (un draw call par modèle, pas de squelette à l'exécution), donc le budget de performance ne change pas.

### Équilibrage

Toutes les formules sont dans `packages/shared/src/balance.ts` et `packages/shared/src/data/levels.ts` :

- les PV des ennemis augmentent au fil des vagues (`hpRamp`) sans augmenter les primes : c’est ce qui crée la pression ;
- le multiplicateur de PV selon le nombre de joueurs (`hpByPlayers`) et son intensité par niveau (`multiK`) ont été calibrés pour que 2, 3 et 4 joueurs aient la même difficulté que le solo ;
- objectif en Vétéran : un joueur qui ne pose que des archers perd dès le premier niveau ; un joueur qui diversifie, améliore et utilise ses sorts gagne avec environ 10 vies ;
- en coopération, chacun peut améliorer (et spécialiser) la tour d’un autre avec son propre or ; seul le propriétaire la vend ou déplace son point de ralliement ;
- un héros prend les coups de l’ennemi qu’il combat, même si des soldats le bloquent déjà, et retient jusqu’à deux ennemis de plus autour de lui.

Après une modification des données, `pnpm balance` montre l’effet, `pnpm tune` recalibre.

## Contrôles

Tout se fait à la souris : clic sur un emplacement pour construire, clic sur une tour pour l’améliorer, clic droit pour déplacer le héros, molette pour zoomer, glisser pour déplacer la caméra.
Raccourcis par défaut (disposition AZERTY, tous modifiables dans *Paramètres > Contrôles*) :

| Action | Touche |
|---|---|
| Héros / compétences / ultime | `H` / `A`, `Z` / `R` |
| Prendre la faveur de gauche / de droite | `Q` / `E` |
| Météores / renforts | `1` / `2` |
| Construire archers, caserne, mages, artillerie | `W`, `X`, `C`, `V` |
| Améliorer / vendre / ralliement | `U` / `S` / `D` |
| Appeler la vague / vitesse ×2 | `Espace` / `F` |
| Discussion / signal | `Entrée` / `Alt` + clic |
| Voir par les yeux du héros | `G` |
| Pause, menu / debug | `Échap` / `F3` |

### Vue à la première personne

`G`, l’œil près du portrait ou *Select* sur une manette. Cette vue a son propre jeu de touches (*Réglages > Commandes > Par les yeux du héros*) :

| Action | Clavier et souris | Manette | Tactile |
|---|---|---|---|
| Marcher | `Z` `Q` `S` `D` ou les flèches | stick gauche | pouce gauche |
| Regarder | souris | stick droit | glisser à droite |
| Frapper | clic gauche, tenu pour enchaîner | `RT` | sceau rouge, ou à l’arrêt devant l’ennemi |
| Compétences / ultime | `A`, `E` / `R` | `X`, `Y` / `B` | autour du sceau rouge |
| Sorts et objets | `1` à `4` | croix | autour du sceau rouge |
| Envoyer le héros au point regardé | clic droit | | |
| Se servir de ce qu’on regarde | `F` | `A` | toucher l’étiquette |
| Coup d’œil à la carte, et retour | `Tab` | | |
| Quitter la vue | `G` ou `Échap` | `Select` | flèche en haut |

Un sort de zone se vise touche tenue et part quand on la relâche.

Les touches sont enregistrées par position physique : elles restent au même endroit sur un clavier QWERTY.

## Déploiement (VPS + Docker + Caddy)

1. **DNS** : créez un enregistrement `A` (et `AAAA` si IPv6) pour `defend.sayk.fr` vers l’IP du VPS.
2. **Récupérez le code** sur le VPS, puis :
   ```bash
   cp .env.example deploy/.env      # ajustez DOMAIN si besoin
   cd deploy
   docker compose up -d --build
   ```
   Caddy obtient automatiquement le certificat HTTPS. Le jeu est sur `https://defend.sayk.fr`.
3. **Caddy déjà installé sur le VPS ?** Utilisez plutôt :
   ```bash
   cd deploy
   docker compose -f docker-compose.game-only.yml up -d --build
   ```
   puis ajoutez le bloc de `deploy/Caddyfile.host` à votre Caddyfile et rechargez Caddy (`caddy reload`). Le jeu n’écoute que sur `127.0.0.1:3000`.

**Mettre à jour** : `git pull && docker compose up -d --build` (dans `deploy/`).
**Sauvegarder le classement** : la base SQLite est dans le volume `game_data` :
```bash
docker compose cp game:/data/scores.db ./scores-$(date +%F).db
```
**Santé** : `https://defend.sayk.fr/health` renvoie le nombre de salons et de joueurs connectés.

Variables d’environnement :

| Variable | Rôle |
|---|---|
| `DOMAIN` | Domaine servi par Caddy |
| `PORT` | Port du jeu (3000) |
| `MAX_ROOMS` | Salons simultanés (60) |
| `MAX_CLIENTS` | Connexions WebSocket simultanées (500) |
| `MAX_CONN_PER_IP` | Connexions WebSocket par adresse IP (8) |
| `TRUST_PROXY` | `1` derrière Caddy : l’IP des joueurs est lue dans `X-Forwarded-For`. À laisser vide si le jeu est exposé directement, sinon l’en-tête est falsifiable |
| `SCORE_SECRET` | Clé de signature des tickets de survie (`openssl rand -hex 32`). Sans elle, une clé aléatoire est tirée à chaque démarrage |
| `ALLOWED_ORIGINS` | Origines supplémentaires autorisées pour le WebSocket, séparées par des virgules |
| `LOG_LEVEL` | `info` ou `silent` |
| `DB_PATH`, `STATIC_DIR` | Emplacements de la base et du client construit |
| `SAYK_API_ORIGIN` | Service de comptes ouvert dans la CSP (connexion Discord). Par défaut `https://api.sayk.fr` quand le jeu est servi sous `sayk.fr` ; `off` pour le fermer |

### Comptes sayk.fr (connexion Discord)

Sous `*.sayk.fr`, l’écran titre propose « Se connecter avec Discord ». Le service de comptes du hub (`api.sayk.fr`, dépôt ClaudeGame) pose un cookie partagé par les sous-domaines ; le client (`packages/client/src/account.svelte.ts`) y enregistre :

- `profile` : la progression (campagne, étoiles, atelier), le nom, le héros et la difficulté ;
- `settings` : les réglages qui ne dépendent pas de l’appareil (volumes, accessibilité) et les raccourcis clavier.

À la connexion, la progression de l’appareil et celle du compte sont fusionnées (`packages/shared/src/progress.ts`) : ce qui se gagne n’est jamais perdu, ce qui se dépense vient du côté modifié le plus récemment. Hors de `sayk.fr` (développement), le jeu reste anonyme ; pour tester en local, lancer le client avec `VITE_SAYK_API=http://localhost:<port du service>`.

Côté hub, `defend` doit figurer dans la variable `GAMES` du `.env` du service `auth`, sinon `/api/games/defend/*` répond 404.

## Sécurité

- **Classement de survie** : la graine de chaque partie est tirée et signée par le serveur (`POST /api/seed`, ticket HMAC à usage unique, valable 6 h, 6 par IP toutes les 10 min). À l’envoi du score, le serveur vérifie le ticket, refuse un journal plus long que le temps réellement écoulé (vitesse ×2 comprise), puis rejoue la partie dans un thread dédié, tué au bout de 30 s. Le classement est séparé par difficulté.
- **Salons** : codes de 6 caractères, 3 créations et 5 tentatives pour rejoindre par minute et par connexion (10 et 20 par IP), salon vide supprimé immédiatement, 40 messages par seconde et par connexion (fermeture au-delà du double).
- **WebSocket** : Origin vérifiée à la connexion, nombre de connexions plafonné par IP et au total.
- **En-têtes** : CSP stricte (aucun script en ligne), `X-Frame-Options`, `Permissions-Policy`, `nosniff`, envoyés par le serveur du jeu quel que soit le proxy.
- **Noms et discussion** : caractères de contrôle, invisibles et bidirectionnels retirés, noms réservés (« Système »…) refusés.

## Notes

- Le classement utilise `node:sqlite` (intégré à Node 22) plutôt que `better-sqlite3`, pour éviter toute compilation native dans l’image Docker.
- Interface « Coffre à jouets » : panneaux crème cernés d’encre, ombrage en 3 paliers et ombres colorées, comme les modèles 3D ; une couleur par famille de tours, l’or pour l’argent, le rouge pour les vies. Les écrans de récit (dialogues, carte de campagne, fin de chapitre) passent en « Livre du conteur » (classe `.paper` : papier, encre, aquarelle). Jetons et composants de base dans `packages/client/src/app.css`, icônes au trait dans `packages/client/src/ui/icons.ts`.
- Polices hébergées avec le jeu (aucune requête vers un service tiers) : Nunito et IM Fell English via `@fontsource`, et pour les titres une copie corrigée de Lilita One renommée « DFend Titres » (`packages/client/src/fonts/`, licence OFL).
- La carte de campagne est peinte en code (lavis d’aquarelle et encre en SVG) ; l’écran titre est un diorama 3D animé.
- Les menus sont en Svelte 5 ; le HUD est mis à jour à 10 Hz, les éléments qui suivent la caméra (menu radial, boutons de vague) sont positionnés directement à chaque frame.
