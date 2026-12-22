# Prompt de refonte : « D-Fend : La Quête de Samuel », nouvelle direction artistique et améliorations

> À donner tel quel à Claude Code dans une session ouverte sur ce dépôt. Il complète `PROMPT.md` (le prompt
> d'origine) et le remplace pour tout ce qui touche au style visuel et aux modèles 3D.
> Rédigé à partir d'une revue de la version `1bea4a5` (branche `main`, 18 novembre 2026).

---

## 0. Avant toute chose : la bonne version

La branche par défaut du dépôt GitHub était une vieille branche (`3e2ee46`, 87 commits de retard sur `main`). Une
session peut donc démarrer sur un jeu périmé. Vérifie d'abord :

```bash
git fetch origin main && git merge-base --is-ancestor 1bea4a5 HEAD && echo "bonne version"
```

Si la commande n'affiche rien, pars de `origin/main` avant de lire quoi que ce soit.

Lis ensuite `README.md`, `packages/client/src/art/models.ts`, `render/{materials,InstPool,Entities,World,Castle}.ts`,
`tools/models/catalog.ts` et les données de `packages/shared/src/data/`.

---

## 1. Rôle et objectif

Tu es directeur artistique technique et développeur principal du jeu. Trois objectifs, dans cet ordre :

1. **Refaire tous les modèles 3D**, sans exception, avec des **scripts Python exécutés par Blender**. Un seul style,
   propre et reconnaissable, du gobelin au château. À la fin, plus aucun modèle tiers (KayKit, Quaternius, Kenney),
   plus de « kitbash », et plus d'art de secours construit en TypeScript.
2. **Donner une âme au jeu** : des personnages qui ont du caractère, des lieux qu'on reconnaît, un monde qui réagit.
3. **Améliorer l'application** : ergonomie, mécaniques, architecture, sans casser ce qui marche.

### Ce qui ne change pas

Le jeu est riche et équilibré. Conserve : la simulation déterministe à 20 ticks/s et la validation des scores par
rejeu, le multijoueur, la connexion Discord, l'Atelier, l'arbre du héros (6 classes, 3 voies, rangs, éveils et faveurs), les bannières et leurs doctrines, les 11 sorts, la
météo, le jour et la nuit, le prologue, l'humour des textes, l'interface « Carnet d'aventure » (section 3) et le HUD tactile.
Pas de nouvelle dépendance au chargement de la page sans raison mesurée.

---

## 2. Constat de départ (vérifié sur `1bea4a5`)

### Modèles

Les 87 GLB viennent de trois bibliothèques gratuites (KayKit, Quaternius, Kenney), réassemblées et repeintes pour combler
les trous (la liste exacte est dans `tools/models/import-free.ts`). Ouvre `preview-models.html?g=enemy` puis `?g=tower`
pendant `pnpm dev` : tout se voit d'un coup d'œil.

| Problème | Exemples |
|---|---|
| Le modèle n'est pas ce que dit le jeu | le **loup** est une tête de chien sans corps ; le **gobelin** est une tête posée au sol, qui vue de haut se confond avec un buisson ; les **Rôdeurs** (caserne, niveau 5) logent dans une tour violette prévue pour des nécromanciens ; le champignon du marais a des yeux de monstre |
| Le même modèle repeint | **Kessin phase 1 = Démon cornu**, **Kessin phase 2 = Grôlbak** en bleu : le boss final n'a pas de modèle à lui ; Soldat = Chevalier = Garde royal = Chevalier infernal = héros Samuel ; Corbeau = Chauve-souris ; saule = chêne |
| Styles incompatibles côte à côte | planches de bois réalistes (archers, casernes), pièces de plastique violet et orange (mages, artillerie), feuillage en texture découpée (buisson) à côté d'arbres en boules lisses |
| Les niveaux d'une tour ne se suivent pas | archers : trois tours de bois, puis une tour de pierre, puis un fortin sans rapport |
| Fichiers morts | `gate-*.glb` et `spawn-*.glb` (0,76 Mo) sont livrés mais jamais utilisés : le château et les grottes sont construits en code |

### Rendu et animation

- L'animation est procédurale, par morceaux rigides. En mêlée, elle suit une horloge globale
  (`fract(uTime * 1.25 + …)` dans `materials.ts`) : **les coups visibles ne correspondent pas aux dégâts**.
- `adopt()` corrige les défauts des modèles importés au chargement (`rightHanded`, `anchorHeld`, `softenShoulders`).
- `InstPool.setTeam` et `Fx.ts` écrivent des couleurs sRGB (`/255`) dans des attributs lus comme linéaires : couleurs
  d'équipe et particules délavées.
- À la vue par défaut en 1280×720, un personnage fait **environ 30 px** de haut. C'est la taille à laquelle le style
  doit fonctionner.

### Lieux

`World.ts` ne connaît que le biome. **Aucune carte n'a d'élément propre** : pas de moulin aux « Moulins du Val », pas
de trône dans la « Salle du Trône », seulement un chemin et du décor semé au hasard.

### Ergonomie

- Les messages « Nouvel ennemi » (haut de l'écran, au centre) **recouvrent les crânes qui servent à lancer la vague**.
- En solo, les emplacements réservés au multijoueur restent affichés comme des **fosses sombres**, plus visibles que
  les emplacements utilisables.
- Premier lancement : une fenêtre bloquante avec cinq lignes d'explications, neuf personnages et six couleurs de peau,
  avant même d'avoir vu le jeu. En 1280×720, le bouton de validation est coupé en bas de l'écran.
- `gameModelKeys` charge les 25 ennemis et les 9 héros à chaque partie, même s'il n'en apparaît que trois.

### Qualité

- `pnpm test` : 92 tests réussis. `pnpm typecheck` : 0 erreur. `pnpm bench` : 396 entités, 95 draw calls, 292 000
  triangles. `pnpm balance` (Vétéran) : le bot varié gagne presque toujours, le bot naïf jamais. **Garde ces chiffres
  comme référence.**
- `pnpm smoke` échouait à cause de la fenêtre du premier lancement : **corrigé** pendant l'étape 1.
- Aucune intégration continue. `sim.ts` : 2 685 lignes. `GameClient.ts` : 2 392, dont 740 pour la seule `handleEvent`.

---

## 3. Direction artistique : des figurines lisses, sculptées et peintes

**Aucun aspect géométrique.** Pas de facettes, pas de low-poly, pas de cubes, cônes ou cylindres reconnaissables. On veut
les beaux modèles lisses et ronds d'un vrai jeu de tower defense du commerce. Chaque personnage ressemble à une figurine
de vinyle peinte à la main, posée sur un diorama ; ce diorama sort d'une vieille carte, et l'interface est le carnet de
l'aventurier qui la tient.

### Références (s'en inspirer, ne jamais copier un personnage)

| Jeu | Ce qu'on lui prend |
|---|---|
| Clash Royale, Clash of Clans | volumes ronds et généreux, couleurs franches, métal brillant, lumière chaude et ombre violette |
| Kingdom Rush | silhouettes immédiates, humour, tours habitées par ceux qui y travaillent |
| Bloons TD 6 | lisibilité vue de haut, niveaux de tours qu'on distingue sans texte |

### Règles de forme

- **Une grosse forme, deux moyennes, quelques petites.** Si la silhouette noire à 40 px n'est pas identifiable, le
  modèle est refusé, quel que soit son détail.
- Personnages : 2,5 à 3 têtes de haut, mains et pieds larges, armes surdimensionnées, cou presque absent. **La tête est
  relevée de 10 à 14°** vers la caméra (`lever()`), sinon on ne voit que des casques.
- Tout est **sculpté en volumes fondus** : un congé arrondi à chaque jonction, aucune arête vive, même sur la pierre, le
  bois et le métal. Une tuile, une planche ou un pavé est un petit coussin aux bords doux.
- Rien de parfaitement droit ni symétrique : murs évasés à la base, toits bombés, planches inégales. Variation toujours
  tirée d'une graine fixe.
- La caméra regarde de haut : **soigne le dessus** (chapeaux, toits, dos, épaules). C'est là que vont les couleurs
  d'identité.
- Aucune facette visible au zoom maximal du jeu, **effets compris** : particules, étangs, anneaux, projectiles.

### Règles de couleur

- **Couleurs de sommets seulement**, aucune texture, aucun UV. Un seul matériau pour tout le jeu.
- Une palette unique dans `art/lib/palette.py` : 40 couleurs au plus, nommées (`BOIS_CLAIR`, `ACIER`, `PEAU_GOBELIN`…).
  Aucun code hexadécimal ailleurs.
- Peinture en quatre passes : couleur locale, dégradé vertical (pieds plus sombres et plus froids), arêtes légèrement
  éclaircies, occlusion ambiante cuite **fondue vers une ombre violette ou bleue**, jamais vers le gris.
- Chaque pièce a une **brillance** (`gloss`) : 0,05 à 0,2 pour la peau, la pierre et le tissu, 0,85 à 0,95 pour le métal et
  l'or. C'est elle qui distingue les matières.
- Le décor est **moins saturé et moins contrasté** que les unités. Le chemin est la zone la plus calme de l'image.
- Rouge et violet vifs réservés aux ennemis et au danger. Or réservé à ce qui se gagne. La couleur du joueur apparaît
  toujours au même endroit : cape ou écharpe pour les unités, bannière pour les tours.

### Un langage de formes par camp

| Camp | Formes | Couleurs | Matières |
|---|---|---|---|
| Aubeclair (héros, soldats, tours) | rondes, trapues, solides | crème, bleu roi, bois miel, acier clair | tissu épais, bois, pierre claire |
| Vallée (gobelins, loups) | pointes, oreilles, objets volés | verts, brun, rouille | cuir rapiécé, casseroles, os |
| Marais | gouttes, choses qui pendent | bleu-vert, vase, jaune maladif | algues, mousse, bois gorgé d'eau |
| Cendre (démons) | cornes, triangles, fissures | rouge sombre, noir chaud, braise | roche craquelée, fer forgé, lave lumineuse |

---

### L'interface : un carnet d'aventure

**Fait** (`app.css`, `ui/*.svelte`, matières et objets dans `art/`). À respecter pour tout nouvel écran :

- **Aucun aplat bleu ni violet, aucun panneau de verre sombre, aucun dégradé décoratif.** C'est ce qui donnait un air de
  gabarit tout fait. Le bleu n'existe que sur les objets du royaume : blason, toits, plumet.
- Chaque pièce est une **matière**, et la matière dit à quoi elle sert :

| Matière | Usage | Image |
|---|---|---|
| Parchemin aux bords roussis, traits à la plume | ce qui se lit : fenêtres, fiches, dialogues | `feuille`, `papier`, `trait` |
| Étiquette de papier | ce qui flotte sur la partie : vies, or, vague, messages | `etiquette`, `etiquette-kraft` |
| Planche de bois | ce qui se presse ; miel pour l'action principale, clair pour le reste, rouge pour détruire | `bouton-*` |
| Rond de cuir cousu | outils : retour, pause, réglages | `cuir`, `cuir-sombre` |
| Sceau de cire | ce qui compte : jouer, chapitres de la carte | `sceau-*` |

- Texte à l'encre brune (`--ink`), jamais blanc sur du papier. Contraste de 4,5 au moins.
- Une seule action miel par écran. Le retour est toujours en haut à gauche, l'action toujours en bas.
- En jeu, l'interface ne couvre pas plus de 12 % de l'écran : ressources en haut à gauche, vague en haut au centre, pause en haut à
  droite, héros et sorts en bas à gauche, fiche de la sélection en bas à droite. Sur téléphone, tout ce qui se touche est en bas.
- La carte de campagne est un royaume en relief qui sort d'une carte dessinée à la plume (`art/carte.py`).

---

## 4. La chaîne Python et Blender

Elle existe et marche : **pars de `art/`, ne la réécris pas.** Voir `art/README.md`.

```bash
python3.13 -m venv .venv-art && .venv-art/bin/pip install -r art/requirements.txt
.venv-art/bin/python art/build.py enemy:gobelin --apercu art/out
```

### Principe

1. Un modèle est une petite fonction Python qui **sculpte** avec des volumes mathématiques (champs de distance signée) :
   `ball`, `caps`, `tube`, `lathe`, `slab`… fondus par `.u(autre, k)`, creusés par `.cut()`, tordus par `.bend()` ou `.warp()`.
2. Le volume devient un maillage fin (marching cubes), que **Blender** réduit au budget demandé.
3. Chaque sommet est recollé sur la surface exacte, et sa normale est calculée par le volume lui-même. C'est ce qui donne un
   ombrage **parfaitement lisse** avec peu de triangles.
4. Couleurs, occlusion et brillance sont peintes par sommet : aucune texture.
5. Un écrivain GLB maison (positions sur 16 bits) garde les fichiers petits ; Blender (Cycles) rend les planches.

### Organisation

| Fichier | Rôle |
|---|---|
| `art/build.py` | point d'entrée : clés, ou groupes `prefixe:` ; `--apercu`, `--sortie`, `-j` ; tient `manifest.json` à jour |
| `art/lib/sculpt.py` | volumes et opérations |
| `art/lib/figure.py` | pièces, maillage, réduction, occlusion, peinture |
| `art/lib/pieces.py`, `batir.py` | briques communes : yeux, poings ; tours, toits de tuiles, planches, rochers, petits habitants |
| `art/lib/palette.py` | toutes les couleurs |
| `art/lib/glb.py`, `preview.py` | export compact, planches de contrôle |
| `art/papier.py` | matières de l'interface : parchemin, étiquettes, planches, cuir, cire (calculées, 3 s) |
| `art/interface.py` | objets de l'interface et titre du jeu, sculptés puis rendus en images |
| `art/carte.py` | carte de campagne |
| `art/models/` | les modèles ; `__init__.py` est le catalogue (clé du manifeste → fonction) |

- Même graine, même fichier. Les **GLB produits sont commités** : l'image Docker se construit sans Blender. Les scripts font
  foi ; on ne retouche jamais un GLB à la main.
- **Une seule construction à la fois vers le même dossier** (le manifeste est réécrit à la fin).
- `ECHELLES`, dans `build.py`, grossit les unités pour la caméra haute.

### Pièges déjà rencontrés (gagne du temps)

| Piège | Solution |
|---|---|
| EEVEE fait planter Blender sans écran (`libEGL` absent) | Cycles CPU |
| Le `bpy` de pip n'a pas OpenVDB : pas de volumes Blender | volumes calculés en numpy |
| `lambda` qui réutilise une variable réaffectée : récursion infinie | un nom différent par étape, ou un argument par défaut |
| Petites pièces anguleuses après réduction | donner plus de poids (`w`) à la pièce ; un minimum par pièce est déjà garanti |
| Tuiles ou lames déchirées | en faire de vrais volumes épais aux bords ronds, pas du relief sur une surface |
| Puissance d'un nombre négatif : `NaN`, modèle vide | borner à 0 avant la puissance |
| Grand modèle allégé dans le navigateur : toits et murs « froissés » (les normales du petit relief restent sur de grandes facettes) | version légère **sculptée** par Python avec `lisse` (`castle:*:loin`) ; le navigateur n'allège que l'ombre |
| 16 attributs au plus par sommet en WebGL | peau, brillance et émission partagent `aSkin` (3 valeurs) |
| Mousse, herbe et pierre claire « brûlées » par le soleil du jeu | couleurs moins claires dans la palette que sur la planche |

### Planches de contrôle, obligatoires

Pour chaque modèle, `--preview` produit une image avec : face, trois quarts, profil, dos ; **la vue du jeu à la taille
réelle (30 à 40 px) et agrandie 4 fois** ; la silhouette noire ; et une pose par clip. Pour chaque groupe, une planche
où tous les modèles sont côte à côte **à la même échelle, sur le sol de leur biome**.

**Regarde chaque planche** avant de passer au modèle suivant et corrige ce qui ne va pas : proportions, objets qui
flottent, trous, expression du visage, lisibilité. Prévois deux ou trois passes par modèle. Un script qui s'exécute
sans erreur ne prouve rien sur l'image.

---

## 5. Contrat technique entre Blender et le jeu

### Bâtiments, décor, objets : le contrat actuel

Un maillage unique, avec `COLOR_0`, `NORMAL` et `_PART = (pièce, brillance, émission, peau)`, plus la table des pièces
(partie animée et pivot) dans `extras.parts`. `adoptSculpted()` le lit. Les parties existent déjà dans le
shader : 8 balancement, 9 rotation, 12 tête orientable, 13 et 14 canons, 15 bras de catapulte, 16 roue, 17 wagonnet,
18 flamme, 7 couleur d'équipe. Ajoute au besoin des parties à la suite, sans renuméroter.

### Personnages : de vrais squelettes et de vrais clips

Remplace l'animation par morceaux rigides :

1. Cinq squelettes types : **humanoïde** (héros, soldats, gobelins, démons), **quadrupède**, **volant**, **mou** (limons,
   ver, vasière), **grand boss**. 24 os au plus, deux influences par sommet (`_BONE` et `_WEIGHT`).
2. Clips écrits dans `anim.py`, cadencés à 30 images/s : attente, marche, course, attaque, touché, étourdi, mort,
   apparition ; pour les héros : tir, visée, sort, et un jeu d'attaques par style d'arme (six styles).
   Chaque attaque déclare son **image d'impact**.
3. `export.py` échantillonne les matrices d'os et écrit une texture flottante par squelette (3 texels par os et par
   image). `InstPool` l'échantillonne avec `texelFetch` et mélange deux clips. Un personnage reste **un seul draw call par
   modèle**. Les ombres utilisent le même code.
4. Les armes sont liées à l'os de la main et partagent les données d'instance du porteur : les 7 armes vont à tous les
   personnages.
5. **Synchronise l'attaque avec la simulation** : l'image d'impact tombe quand les dégâts tombent. S'il manque une
   information, ajoute un événement **à la fin** de l'énumération `Ev` ; il ne doit rien changer à l'état simulé.
6. Garde le marquage de la peau (`skin=True` sur une pièce) pour les six couleurs de peau.

Pendant la transition, le champ `"blender"` du manifeste choisit le nouveau chemin (`adoptSculpted`), et les corrections
`rightHanded`, `anchorHeld` et `softenShoulders` ne s'appliquent pas aux nouveaux modèles. **À la fin, supprime
l'ancien chemin et ces trois fonctions.**

### Budgets

Le modèle complet n'est affiché qu'en gros plan ; près du sol (accueil, vue du héros), le décor lointain passe en version
légère (`StaticDecor`). Le jeu en tire seul des versions légères (`LOD_RATIOS`), et une version
minuscule réservée aux ombres.

| Élément | Triangles (modèle complet) | Vu de loin |
|---|---|---|
| Ennemi courant, soldat | 9 000 | 900 |
| Héros, gros ennemi | 12 000 | 1 200 |
| Boss | 20 000 | 2 000 |
| Arme | 2 000 à 2 800 | 500 |
| Tour (niveaux 1 → 5) | 12 000 → 22 000 | 2 400 → 4 400 |
| Arbre, rocher, herbe | 500 à 2 100 | 100 à 420 |
| Château | 52 000 (qualité haute, et écran titre dès la moyenne), 24 000 (`:loin`) | jamais allégé, sauf l'ombre |

Total dans `pnpm bench` : **120 draw calls et 350 000 triangles au plus**, en moyenne sur 10 s (le banc échoue au-delà). Dossier `models/` sous 25 Mo une fois tout refait
(environ 200 Ko par personnage ou tour), et moins de 6 Mo à charger pour le premier niveau : ne charge que la distribution
de la partie (`LevelDef.roster` ou les ennemis de la survie), puis le reste en arrière-plan.

`pnpm art:check` échoue si : une clé attendue manque, un budget est dépassé, les pieds ne sont pas à `y = 0`, la hauteur
ne correspond pas au catalogue, un attribut du contrat est absent, ou **deux modèles ont la même géométrie** (fini les
recoloriages).

---

## 6. La bible des modèles

Les descriptions du jeu (`desc` dans `packages/shared/src/data/`) sont drôles et précises. **Ce sont elles le cahier des
charges** : chaque modèle montre la blague de sa fiche. Les clés sont celles du manifeste ; ne les renomme pas.

### Héros : neuf apparences et trois personnages (`hero:*`)

| Clé | Idée |
|---|---|
| `samuel` | chevalier trop petit pour son casque, plumet bleu, bouclier rond cabossé, un petit four glissé dans la ceinture |
| `lyra` | rôdeur en vert, capuche à feuille, carquois trop plein |
| `brom` | nain plus large que haut, barbe tressée rousse, tablier de forge, deux marteaux |
| `nox` | érudit pâle, chapeau immense, grimoires sanglés dans le dos |
| `ombre` | silhouette en goutte, capuche rouge, visage dans le noir avec deux yeux clairs |
| `paladin` | armure blanche et or, éclatante, soleil derrière la tête |
| `druide` | barbu coiffé de vrais bois de cerf où pousse du lierre et niche un oiseau |
| `ours` | barbare sous une tête d'ours blanc, l'air plus gentil que l'ours |
| `brasier` | mage rousse, chapeau brûlé au bout, ourlets qui fument |
| `ethan` | princesse en robe pratique, diadème de travers, manches retroussées : elle se débrouille très bien seule |
| `roi` | roi Gontran, rond, couronne trop grande, hermine, toujours paniqué |
| `narrateur` | vieux conteur au chapeau bleu, long nez, livre plus grand que lui |

**Armes** : épée longue, arc, marteau et bouclier, bâton à orbe, bâton à crâne, lance-fioles, épée courte.

### Soldats (`soldier:0` à `7`)

Milicien (casserole sur la tête, fourche), Soldat (casque à rebord, écu), Chevalier (heaume, grand bouclier),
Garde royal (hallebarde, cape, plumet), Rôdeur (capuche, deux lames), Renfort (fermier au chapeau de paille),
Squelette (os épais et lisibles, casque trop grand), Tourelle de forge (trépied de laiton, deux canons). **Chaque
rang se distingue par sa coiffe**, visible de haut.

### Ennemis : 25 types (`enemy:*`)

| Clé | Idée à montrer |
|---|---|
| `gobelin` | un **corps entier**, voûté, grandes oreilles, cuillères volées à la ceinture |
| `chapardeur` | son propre modèle : masque, foulard, énorme sac qui tinte |
| `loup` | crinière en mèches franches, museau clair, corps bas de coureur (annexe A) |
| `brute` | orque en armoire, épaulières de fer, petite tête |
| `chaman` | masque de bois peint, coiffe de plumes, os de poulet brandi |
| `bouclier` | caché derrière une porte arrachée à ses gonds, poignée comprise |
| `corbeau` | corbeau casqué, ailes larges, message ou pierre dans les serres |
| `noye` | corps gonflé, algues qui pendent, poisson coincé dans l'armure |
| `sorciere` | chapeau tordu, nez, chaudron en bandoulière |
| `crapaud` | crapaud énorme, **mèche allumée** sur le dos |
| `limon`, `petitlimon` | gelée translucide simulée par la couleur, objets avalés visibles ; le petit est une goutte avec de gros yeux |
| `ver` | segments, bouche ronde à dents, motte de vase autour de la sortie de terre |
| `chauvesouris` | porte vraiment un noyé dans ses pattes |
| `diablotin` | petit, ventru, fourche trop longue, sourire |
| `cornu` | taureau debout, cornes en avant, fissures qui s'allument quand il enrage |
| `golem` | blocs de basalte, cœur de lave visible, démarche lourde |
| `invocateur` | robe longue, crâne lumineux en main, manches traînantes |
| `gargouille` | pierre usée, mousse, ailes lourdes |
| `chevalierinf` | armure noire à pointes, braises dans la visière, grande épée |
| `grolbak` | chef gobelin gigantesque qui porte **les coiffes des chefs qu'il a mangés** |
| `vasiere` | reine du marais : colline de vase couronnée de roseaux, petits yeux partout |
| `kessin1` | « chèvre carbonisée » : démon bouc très élégant, costume de bal, sceptre, monocle |
| `kessin2` | le **même** Kessin, costume déchiré, ailes déployées, monocle fendu |
| `kessin3` | sa forme véritable : immense, cœur de lave, toujours les lambeaux du costume et les mêmes cornes |

Les propriétés **camouflé, plomb, régénérant** ajoutent un accessoire visible (branches, plaques grises, bourgeons),
pas seulement une teinte.

### Tours : 6 familles × 5 (`tower:famille-niveau`)

Une famille se reconnaît à sa silhouette, un niveau à sa hauteur. Le niveau 2 garde les pièces du niveau 1 et en
ajoute ; les niveaux 4 et 5 (spécialisations) partagent la base du niveau 3 et divergent en haut. **Les tours sont
habitées** : on voit ceux qui y travaillent, ils visent, rechargent et fêtent la fin de vague.

| Famille | Silhouette et accent | 1 → 2 → 3 | 4 | 5 |
|---|---|---|---|---|
| 0 Archers | haute et fine, toit pointu vert | perchoir de bois, un archer → deux archers → bastion à base de pierre | Tireurs d'élite : nid très haut, longue-vue, un seul tireur | Arbalétriers : baliste à répétition sur pivot |
| 1 Caserne | large et basse, toit rouge, porte qui s'ouvre | cabane et mannequin → maison d'armes → petit donjon | Gardes royaux : toit doré, vitrail, blason | **Rôdeurs** : pavillon forestier, arbres, trophées |
| 2 Mages | torsadée, toit bleu nuit, cristal flottant | cabane d'apprenti qui penche → deux étages, livres qui volent → tour d'enchanteur et anneaux | Arcaniste : observatoire ouvert, grand prisme violet | Givre : tour prise dans la glace |
| 3 Artillerie | trapue, pierre et laiton, cheminée | petite catapulte naine → catapulte ferrée → grand trébuchet | Mortier à flammes : fourneau, gueule rougeoyante | Tesla : bobine de cuivre, arcs |
| 4 Mine | entrée de galerie, tas qui grandit | cuivre → fer → argent, wagonnet et rails | Mine d'or : veine brillante, treuil | Ferme royale : moulin, potager, une vache |
| 5 Campement | toiles, fanions, feu | tente et marmite → palissade → camp et forge | Tour de guet : vigie, cor, lanterne | Tente de commandement : grande tente rayée, général debout sur une caisse, qui crie |

### Décor et lieux

- **Vallée** : chêne (3 variantes), sapin (2), buisson, rocher (2), fleurs (3 couleurs), herbe, clôture, meule de foin.
  **Marais** : saule pleureur (un vrai), arbre mort, roseaux, champignons lumineux, rocher moussu, nénuphars, souche,
  ponton cassé. **Cendre** : colonnes de basalte, arbre calciné, cristal de feu, rocher fissuré, crâne à cornes, pic,
  chaînes, geyser.
- **Trois châteaux** (un par biome, à la place de `castle.ts`) en **trois états** : intact, abîmé (moins de la moitié des
  vies), en ruine (moins du quart). Trois **entrées ennemies** (à la place de `spawnGeometry`).
- Emplacement de tour, tonneau de poudre, camp de mercenaires, neuf secrets de `SECRETS`, projectiles, sac du
  chapardeur, étoiles d'étourdissement, rocher de catapulte.
- **Un repère unique par carte** : voir la section 8.

---

## 7. Rendu

- Corrige d'abord les couleurs (`setTeam`, `Fx.ts`) avec `THREE.Color` et compare avant et après.
- Lumière : la rampe à trois paliers durs est **déjà remplacée** par une rampe douce, avec un liseré de lumière, un reflet du
  soleil et du ciel selon la brillance, et l'émission (`LOOK_FRAGMENT` dans `materials.ts`). Reste à colorer l'ombre par
  biome.
- Contour fin (coque inversée) sur le héros, les boss et l'élément survolé ou sélectionné, pas sur le reste.
- Ombre de contact douce sous chaque unité, même quand les ombres portées sont désactivées.
- **Lumière vivante, faite** : halo autour de ce qui brille, couleurs par biome, lissage et vignette (`render/Post.ts`) ; ombres de
  nuages qui glissent sur la carte, lumière des torches la nuit (`uAmb` et `uLamps` dans `materials.ts` et `terrain.ts`) ; rayons
  de soleil, pollen, lucioles et braises (`render/Ambiance.ts`). Coupée en qualité basse et par le réglage « Effets de lumière » ;
  retirée la première quand l'appareil peine. Reste à faire : reflets du ciel sur l'eau, éclair pendant l'orage, chaleur qui
  ondule au-dessus de la lave, lumière projetée par les sorts et les explosions.
- Sol, **fait** (`render/terrain.ts`) : herbe épaisse et bombée, chemin creusé dedans avec un bord arrondi, mares au fond d'une
  plage. Quatre champs calculés une fois (distance à l'herbe, à la rive, relief, distance aux emplacements) servent au maillage,
  à la hauteur des personnages et à l'éclairage par pixel. Le maillage ne se densifie qu'au bord du chemin. Teintes par biome
  dans `LOOKS`, ajouts propres dans `PAINT` (flaques du Marais, croûte fendue de la Cendre), liquides dans `LIQUID`.
- Refais les **portraits** avec les nouveaux modèles. L'accueil montre déjà le château, une bataille et le héros choisi.

---

## 8. Une âme

### Des lieux dont on se souvient

Chaque carte reçoit un repère visible au premier coup d'œil et **une** règle qui lui est propre. Les règles sont dans la
simulation : déterministes, testées, annoncées dans l'aperçu de vague. Propositions :

| Carte | Repère | Règle |
|---|---|---|
| Le Pont d'Aubeclair | grand pont de pierre, décor seulement (l'ancien pont interactif a été retiré exprès, ne le ramène pas) | aucune : c'est le niveau d'apprentissage |
| Les Moulins du Val | deux moulins qui tournent | le vent se lève certaines vagues : flèches plus lointaines, volants plus lents |
| La Clairière de Grôlbak | camp gobelin, trône de casseroles | le gong sonne : une horde sans or, mais avec un sac à rattraper |
| La Lisière de Brumenoire | lanternes le long du chemin | la brume réduit la portée loin des lanternes |
| L'Antre de Mère Vasière | mare centrale où dort la reine | elle ouvre un œil : une vague sort de la mare |
| Les Plaines de Cendre | carcasse de dragon | geysers annoncés à l'avance, qui blessent tout le monde |
| Les Remparts de la Citadelle | la citadelle qui grandit au fond | balistes ennemies à désactiver avec le héros |
| La Salle du Trône | trône, vitraux, cage d'Ethan | Ethan sabote un sort de Kessin à chaque phase |

Le vent et la brume **prolongent la météo existante** (`weatherFor` : pluie et nuit changent déjà le givre, le feu et la
portée des archers) au lieu de créer un second système. Les trois cartes de survie reçoivent un repère, sans règle.

Ajoute à chaque niveau une ou deux **vagues écrites à la main** (les autres restent générées) : « tous les loups », « un
seul chapardeur, très loin devant », « le dernier chaman ».

### Des personnages vivants

- Petites scènes d'attente : un gobelin trébuche et perd une cuillère, un milicien bâille, un loup s'ébroue.
- Réactions : les tours lèvent les bras à la fin d'une vague parfaite, les soldats saluent le héros qui passe, les
  ennemis paniquent quand leur boss tombe.
- Bulles courtes et rares au-dessus des unités (12 s au moins entre deux, réglage pour les couper), dans le ton des
  textes actuels.
- Le **château raconte la partie** : fissures, fumée, puis le roi à la fenêtre qui agite un mouchoir.
- Kessin commente la partie entre deux vagues, selon ce que fait le joueur (il « s'adapte » déjà).

### Des souvenirs

- **La vitrine** : l'encyclopédie devient le bestiaire du carnet. Chaque ennemi vaincu y pose sa figurine, qu'on
  fait tourner du doigt et qui joue ses clips. Les boss et les secrets ont un socle à eux.
- Les lettres d'Ethan, portées par le corbeau, se relisent dans un carnet.
- La carte de l'histoire (en relief, **faite**) se peuple des repères des niveaux terminés.

### Le son

Tout est synthétisé dans `Audio.ts`. Ajoute des couches de musique selon la tension (calme, combat, boss, dernière vie),
un son propre à chaque matière touchée (bois, pierre, os, gelée) et une signature sonore par boss.

---

## 9. Ergonomie

1. **Annonces d'ennemis** : remplace les messages du centre par une carte sur le côté, avec la figurine, son nom et **un
   conseil** (« Les flèches ricochent : magie ou explosions »). Une à la fois, en file, cliquable vers sa fiche. Rien ne
   recouvre jamais un crâne de vague, le menu radial ou le héros : vérifie-le avec des captures.
2. **Emplacements verrouillés** : invisibles en solo. En équipe, un simple piquet discret.
3. **Premier lancement** : le joueur arrive dans le niveau 1 en moins de deux clics. Choix du personnage après la première
   victoire, avec les figurines en 3D. Pseudo demandé seulement pour le multijoueur ou le classement.
4. **Apprentissage par l'action** au niveau 1 : une consigne à la fois, qui disparaît quand elle est faite.
5. **Lisibilité au combat** : silhouettes, barres de vie seulement si l'unité est blessée, icônes de résistance au survol,
   aperçu de portée avant la construction **et** avant l'amélioration (l'écart en surbrillance).
6. Vérifie tout en 1280×720, 1920×1080, téléphone en paysage et en portrait, taille de texte maximale, mode daltonien,
   animations réduites.

---

## 10. Architecture

1. **D'abord un filet** : un test « de référence » qui rejoue une dizaine de parties enregistrées (histoire et survie, 1 à
   4 joueurs, avec commandes) et compare l'empreinte de l'état à chaque vague. Il doit exister **avant** de toucher à
   `sim.ts`. Quand une règle de la section 8 change volontairement un résultat, mets l'empreinte à jour dans un commit à
   part qui l'explique, et vérifie le rejeu des scores côté serveur.
2. Découpe `sim.ts` en systèmes (vagues, tours, unités, héros, sorts, éléments de carte), sans changer un seul résultat.
3. Découpe `GameClient.ts` : entrées, sélection, caméra du héros, boucle, et une table d'effets par événement à la place de
   `handleEvent`.
4. `materials.ts` : sors les shaders dans leurs propres fichiers, un par usage.
5. À la fin de la refonte, supprime `tools/models/`, `tools/higgsfield/`, `art/{enemies,units,towers,decor,castle,props,weapons,builder}.ts`,
   les dépendances devenues inutiles, les GLB morts et les documents `docs/modeles-3d*.md`. Écris `docs/art.md`.
   Vérifie d'abord avec une recherche que plus rien ne s'en sert (les icônes 3D utilisent `builder.ts`).
6. Ajoute une intégration continue GitHub Actions : typecheck, tests, build, `art:check`, smoke,
   bench. L'intégration continue ne lance pas Blender.
7. Mets `README.md` à jour, avec les crédits (plus aucun modèle tiers).

---

## 11. Déroulement

Travaille par étapes, un commit par sujet, en gardant le jeu jouable à chaque commit.

| Étape | Contenu | Terminé quand |
|---|---|---|
| **1. Tranche verticale** | `art/lib/`, palette, couleurs et lumière. Modèles : voir « Où en est l'étape 1 » ci-dessous. Niveau 1 jouable avec eux | planches et captures avant/après prêtes, `bench` dans le budget. **ARRÊTE-TOI et montre le résultat : la suite attend l'accord sur le style** |
| 2. Vallée | squelettes humanoïde et quadrupède, textures d'os, le reste des héros, armes, soldats, ennemis de la Vallée, Grôlbak, décor, niveaux 1 à 3 | trois niveaux jouables, entièrement refaits |
| 3. Tours | les 30 modèles, avec leurs occupants | planche des 30 tours : famille et niveau reconnaissables sans texte |
| 4. Marais | 7 ennemis, Vasière, décor, niveaux 4 et 5 | idem |
| 5. Cendre | 6 ennemis, les trois Kessin, décor, niveaux 6 à 8 | idem |
| 6. Survie, accueil, portraits, icônes, vitrine | plus aucun ancien modèle | `art:check` au vert, anciens dossiers supprimés |
| 7. Ergonomie | section 9 (interface déjà refaite) | captures dans chaque format |
| 8. Architecture | section 10 | tests de référence identiques |
| 9. Performances et stabilité | section 13 ; les mesures d'abord, **avant** les étapes 2 à 6 si le jeu se fige ou se ferme chez quelqu'un | budgets tenus, tests de longue partie au vert |
| 10. Première personne | section 14 | critères de fin de la section 14 |
| 11. Âme | section 8 : règles de cartes, vagues écrites, réactions, son | `pnpm balance` et `pnpm tune` relancés, rapport d'équilibrage |

L'ergonomie (7) peut passer avant les biomes si on te le demande : elle ne dépend pas des modèles.

### Où en est l'étape 1

**Fait et visible au niveau 1** : Samuel, milicien, gobelin, loup, brute, sept armes et le bouclier, chênes, sapin, buisson, rocher, fleurs, herbe, emplacements, torches, tonneau, camp, trois
secrets de la Vallée, grotte, château avec herse et drapeaux, lumière douce, particules rondes.

**Fait dans les trois biomes** : terrain, chemin, eau, vase et lave ; décor (`art/models/biomes.py`), grottes et châteaux du
Marais et de la Cendre ; nénuphars, roseaux et galets des rives.

**Interface refaite** : accueil, carte, toutes les fenêtres, HUD, menu radial, dialogues, fin de partie, écran de chargement.

**Compétences refaites** (système et écrans) : l'arbre du héros est un vrai arbre rendu par Blender (`art/arbre.py`), une page par
classe ; trois rangs par compétence, un éveil au choix au troisième, technique, ultime et passifs pris dans les voies que l'on
veut, un don par voie ; en partie, une faveur au choix aux niveaux 2, 4, 6 et 8. À l'Atelier, sept bannières et une doctrine au
choix aux rangs 3 et 5. Les anciennes sauvegardes sont converties et leurs points rendus.

**Tours refaites et habitées** : les 30 tours (`art/models/tours.py`, `donjons.py`, `chantiers.py`) et 14 habitants
(`equipage.py`) à douze os. Les archers prennent une flèche, bandent et lâchent ; les mages lèvent le bâton, chargent et
lancent ; les servants pointent, tirent et rechargent ; la porte de la caserne s'ouvre quand un soldat sort ; mineurs, fermier
et campeurs travaillent. Les gestes sont dans `packages/client/src/art/crew.ts`, le dessin dans `render/Crew.ts`. Le projectile
part toujours de la main ou de la bouche du canon, au moment où la simulation tire : elle n'a pas changé.

**Vue à la première personne refaite** : marche directe, mains et armes sculptées pour les sept armes, interface, manette et
tactile (section 14).

**Encore dans l'ancien style** : les huit autres apparences, les sept autres soldats, 22 ennemis,
les secrets du Marais et de la Cendre, les projectiles, une partie des icônes de compétences. **Pas commencé** : les vrais
squelettes et clips (section 5), le repère du pont (section 8).

### Décisions à faire valider à la fin de l'étape 1

Propose ta recommandation et continue avec elle si personne ne répond, sauf pour la première :

1. Le style de la tranche verticale : **réponse obligatoire**.
2. Artillerie : les niveaux 1 à 3 sont des catapultes, mais s'appellent « Artillerie naine », « Artillerie lourde » et
   « Grand obusier ». Recommandation : renommer en « Catapulte naine », « Catapulte ferrée », « Grand trébuchet ».
3. Les règles de cartes de la section 8 : lesquelles garder.

---

## 12. Méthode et vérification

- **Regarde ce que tu produis.** Une capture ou une planche pour chaque changement visible, ouverte et critiquée avant le
  commit. Compare toujours à l'ancienne version, au même endroit et au même zoom.
- Mesure avant et après : draw calls, triangles, poids, temps de chargement. Le rendu logiciel d'un conteneur ne dit rien
  des FPS réels : dis-le au lieu de donner un chiffre trompeur, et donne la commande à lancer sur une vraie machine.
- À chaque étape : `pnpm typecheck`, `pnpm test`, `pnpm art:check`, `pnpm smoke`, `pnpm bench`.
- Rapporte honnêtement : ce qui est fait, ce qui ne l'est pas, ce que tu n'as pas pu vérifier.
- Pas de contenu tiers, même libre : si un modèle te résiste, simplifie-le.
- Interface, textes et commentaires en français, avec les accents et l'apostrophe typographique dans les textes affichés.

### La refonte est finie quand

- tous les modèles affichés sortent de `art/`, et `pnpm art` les reconstruit à l'identique ;
- quelqu'un qui n'a jamais joué nomme les 25 ennemis et les 6 familles de tours sur une planche à la taille du jeu, ou
  du moins les distingue tous ;
- chaque coup visible tombe avec ses dégâts ;
- chaque carte se reconnaît sur une vignette sans titre ;
- les budgets, les tests et le test multijoueur passent dans l'intégration continue.

---

## 13. Performances et stabilité

But : un jeu fluide sur un téléphone de milieu de gamme, et qui ne se fige, ne se vide ni ne se bloque jamais. **Mesure
d'abord, corrige ensuite, remesure** : aucun changement « pour les performances » sans un chiffre avant et après.

### Se donner des yeux

1. **Panneau F3 complet** : images par seconde (moyenne et 1 % les plus lentes), temps du calcul, du rendu et de la mise à jour
   de l'interface, draw calls, triangles, textures et géométries en mémoire, retard du serveur, ticks simulés par seconde.
2. **Journal de bord** : `window.onerror`, `unhandledrejection`, erreurs du worker et pertes de contexte vont dans une liste
   de 50 lignes, copiable depuis les réglages. Aucun `catch` vide.
3. **Banc d'essai** : garde `pnpm bench` (options `--fp`, `--gpu`, `--qualite=bas|moyen|haut|ultra`) et ajoute trois scènes : pire vague de survie à 4 joueurs, nuit de pluie avec boss,
   vue à la première personne au milieu de la mêlée. Relève aussi la mémoire après 10 parties enchaînées.

### Budgets

| Mesure | Téléphone moyen (qualité basse) | PC courant (moyenne) |
|---|---|---|
| Images par seconde | 30 au moins, 45 visés | 60 |
| Travail du fil principal par image | 12 ms | 6 ms |
| Un tick de simulation (survie, 4 joueurs) | 8 ms | 4 ms |
| Draw calls, triangles | 90, 200 000 | 120, 350 000 |
| Mémoire après 10 parties | + 5 % au plus par rapport à la première | idem |
| Premier niveau jouable (4G simulée) | 12 s | 5 s |

Un conteneur sans carte graphique ne mesure ni les images par seconde ni la chauffe : note ces lignes « à vérifier sur un
vrai appareil » et donne la marche à suivre, ne les invente pas.

### Où en est-on

Scène de stress du banc (400 ennemis de 13 sortes, toutes les tours au maximum, 1080p), appels et triangles par image :

| Scène | Avant | Après |
|---|---|---|
| Qualité basse | 94, 375 000 | 81, 324 000 |
| Qualité moyenne | 163, 1 010 000 | 118, 566 000 |
| Haute qualité | 163, 1 079 000 | 111, 644 000 |
| Vue du héros, basse (pire direction) | 102, 413 000 | 86, 335 000 |
| Vue du héros, moyenne (pire direction) | 187, 1 155 000 | 166, 604 000 |
| Partie ordinaire, moyenne (niveau 1, 5 tours) | 95, 292 000 | 67, 218 000 |

Ce qui a été fait, et qu'il faut préserver :

- **Le sol est peint une fois** au chargement dans deux textures (`BakedGround`, `terrain.ts`) ; seules les parties qui bougent
  (flaques, braises) et ce qu'on voit de tout près sont encore calculées par pixel. Il prenait 40 % de l'image.
- **Ombres une image sur deux** (sauf en ultra), modèles allégés selon la foule (`InstPool.setLod`, `cullNear`), envoi des seules
  instances utilisées (`envoi.ts`), lots de décor regroupés, terrain à un centimètre près avec moitié moins de triangles.
- **Mémoire stable** : `liberer.ts` rend tout à la carte graphique en quittant une partie. Avant, chacune laissait 129 maillages ;
  après quatre parties de suite, le compte ne bouge plus. Tout nouvel objet qui possède une texture pose un `userData.dispose`.
- **Aucun shader compilé en pleine partie** : équipages et ciel sont préparés au chargement (`Crew.prechauffe`, `prepareSky`).

Encore au-dessus du budget visé : la scène de stress aux qualités moyenne et haute, surtout à cause des ombres. Les images par seconde
restent **à vérifier sur un vrai appareil** (`pnpm bench -- --gpu --qualite=moyen`).

### Fluidité

1. **Zéro allocation par image** dans la boucle, `Entities`, `InstPool` et `Fx` : pas de tableau, de fermeture ni de `Vector3`
   créés à chaque image. Vérifie avec un profil mémoire de 30 s : une ligne presque plate, pas des dents de scie.
2. **Interface découplée** : le HUD se rafraîchit 10 fois par seconde, et seulement les valeurs qui ont changé. Ce qui suit la
   scène (crânes, menu radial) bouge par `transform`, sans relire la mise en page pendant l'image.
3. **Envois à la carte graphique** : ne renvoie que la partie utilisée de chaque tampon d'instances ; un seul agrandissement par
   doublement de taille ; matériaux et shaders préparés pendant le chargement (`warmup`), jamais en pleine vague.
4. **Qualité qui s'adapte** : l'ordre existe déjà (effets de lumière coupés en premier, puis résolution). Ajoute ensuite ombres
   puis densité du décor, une étape toutes les 3 s au plus, et une remontée prudente. Le joueur garde la main dans les réglages.
5. **Interpolation** : les unités avancent entre deux ticks avec le temps réel, même quand un tick arrive en retard ; au-delà de
   250 ms de retard, on rattrape en accéléré, sans saut.
6. **Chargement** : la distribution de la partie d'abord, le reste en arrière-plan. Les modèles sont décodés par lots de 10 ms.
   Icônes et textures en WebP, avec leurs dimensions déclarées.

### Éviter les bugs

| Risque | Ce qu'il faut |
|---|---|
| **Contexte WebGL perdu** (téléphone verrouillé, onglet resté longtemps caché) : rien ne le gère aujourd'hui | écouter `webglcontextlost` et `webglcontextrestored`, mettre en pause, recréer textures et cibles de rendu, reprendre au même tick ; au second échec, message clair et bouton « Recharger » sans perdre la partie |
| **Onglet caché** | pause automatique en solo ; en équipe, la simulation du serveur continue et le client se recale au retour |
| **Fuite entre deux parties** | un seul point de sortie (`GameClient.dispose`) qui rend géométries, matériaux, textures, écouteurs, minuteries et worker ; un test enchaîne 10 parties et compare `renderer.info.memory` |
| **Écouteurs en double** | tous posés avec un même `AbortController` par écran |
| **Commande invalide ou en double** | la simulation refuse et répond pourquoi ; l'interface affiche la raison sur l'élément touché |
| **Réseau coupé** | reprise dans la même partie pendant 60 s, états affichés en clair ; aucun écran bloqué |
| **Sauvegarde abîmée** | version, validation et valeur par défaut pour chaque clé de `storage.ts` ; l'ancienne copie est gardée |
| **Modèle manquant ou illisible** | modèle de secours neutre et ligne au journal, jamais d'écran noir |
| **Shader refusé par un appareil** | version simple du matériau ; les effets de lumière se retirent déjà seuls (`postFailed`) |

### Filet de sécurité

- Test « longue partie » : 60 vagues de survie, 4 robots qui jouent au hasard, sans erreur, `NaN` ni unité hors de la carte.
- Test « doigts nerveux » dans `pnpm smoke` : 500 clics, touches et changements d'écran au hasard (graine fixe).
- Test des tailles d'écran : aucun bouton hors de l'écran, ni sous un autre, dans les cinq formats de la section 9.
- Ces tests, `bench` et `typecheck` tournent dans l'intégration continue ; un budget dépassé bloque la fusion.

---

## 14. Vue à la première personne

**Fait.** La vue du héros était une caméra de spectateur ; c'est maintenant une vraie vue à la première personne : **on se déplace
avec ZQSD, on regarde avec la souris, on frappe au clic**. Le texte ci-dessous reste la règle à respecter quand on y touche.

| Quoi | Où |
|---|---|
| Marche du héros, règles communes au jeu et à la prédiction | `shared/src/drive.ts`, `Hero.drive` dans `sim.ts`, commandes `hdir` et `hfree` |
| Clavier, souris, manette, doigts, prédiction, caméra | `client/src/game/FirstPerson.ts` |
| Mains et armes : modèles, poses et gestes | `art/models/mains.py`, `client/src/render/Hands.ts` |
| Interface | `ui/VueHeros.svelte`, `game/FpHud.ts` (boussole, coups reçus, manche), règles `.fpv` et `.doigt` de `Hud.svelte` |
| Détail de la foule et du décor vus de près | `cullPools` et `cullNear` dans `InstPool.ts` |

**À vérifier sur de vrais appareils** : la fluidité, la sensibilité de la souris et des doigts, une manette, une partie en ligne avec
de la latence. **Pas fait** : l'herbe plus dense autour du joueur, l'éclairage des mains par les torches la nuit.

### Commandes

| Action | Clavier et souris | Manette | Tactile |
|---|---|---|---|
| Entrer, sortir | `G`, ou l'œil sur le portrait ; `Échap` pour sortir | Select | bouton œil |
| Avancer, reculer, pas de côté | **Z S Q D** (et les flèches) | stick gauche | manette virtuelle sous le pouce gauche, qui naît où le doigt se pose |
| Regarder | souris, pointeur capturé | stick droit | glisser sur la moitié droite |
| Attaquer | clic gauche (maintenu : enchaîner) | RT | bouton épée ; attaque automatique en option |
| Compétences et ultime | `A`, `E`, `R` | X, Y, B | boutons autour de l'épée |
| Sorts et objets | `1` à `4`, visés au centre de l'écran | croix | mêmes boutons qu'en vue d'ensemble |
| Lancer la vague | `Entrée` | Start | bouton |
| Courir vers l'ordre donné | clic droit sur le sol : le héros y va seul, une touche de déplacement reprend la main | | |

- **Les touches dépendent du mode.** En vue d'ensemble, `KeyQ`, `KeyW`, `KeyS`, `KeyD` et `KeyZ` servent déjà (compétences, faveurs, vente,
  ralliement, construction). Crée deux jeux de touches dans `settings.ts` (`keys` et `keysFpv`), chacun modifiable dans les
  réglages, avec la même détection des doublons.
- Lis la **position** des touches (`event.code` : `KeyW KeyA KeyS KeyD`), jamais la lettre : ZQSD sur un clavier français et WASD
  ailleurs marchent sans réglage. Affiche la lettre réelle avec `keyLabel`.
- Un changement de fenêtre, une perte du pointeur ou l'ouverture du chat **relâche toutes les touches** : le héros ne court
  jamais tout seul.
- Construire et améliorer restent dans la vue d'ensemble : `Tab` y remonte le temps d'un choix, puis redescend.

### Déplacement : dans la simulation, prédit par le client

1. Nouvelle commande `hdir` : direction dans le monde sur 8 bits, allure sur 2 bits. Le client l'envoie **quand elle change**,
   avec un rappel toutes les 250 ms ; sans nouvelle depuis 500 ms, la simulation arrête le héros. Ajoute-la **à la fin** du
   protocole, avec contrôle côté serveur et rejeu des scores.
2. Le héros avance à **sa vitesse normale** : la vue ne donne aucun avantage. Reculer : 70 %. Il glisse le long des tours, des
   rochers et de l'eau (`pushOut` existe) au lieu de s'y coller.
3. Un mouvement direct annule l'ordre `hmove` en cours et libère la cible ; lâcher les touches laisse l'attaque automatique
   reprendre, comme en vue d'ensemble.
4. **Prédiction** : le client déplace la caméra tout de suite avec les mêmes règles, garde les directions pas encore confirmées,
   et corrige en douceur sur 150 ms (saut au-delà de 1,5 unité). À 150 ms de latence, le pas doit rester immédiat.
5. Le résultat est déterministe : un test rejoue 30 s de déplacements et compare l'empreinte de l'état.

### Caméra

- `requestPointerLock` à l'entrée, avec repli sur le glisser actuel si le navigateur refuse. Sensibilité, axe vertical inversé
  et champ de vision (60 à 95°) dans les réglages. Inclinaison bornée de −65° à +55°. Aucun lissage du regard.
- Le héros tourne avec le regard ; les autres joueurs le voient tourner (cap envoyé avec `hdir`).
- Vie du corps : balancement léger lié aux pas, tangage à l'atterrissage d'un coup, recul à l'impact. **Tout s'éteint** avec
  « animations réduites », et aucun mouvement ne vient de la caméra quand le joueur ne fait rien.
- **On voit ses mains** : un modèle `hands:*` par style d'arme (six styles), sculpté en Python, avec les poses attente, marche,
  attaque, compétence et parade. L'image d'impact tombe avec les dégâts.
- La caméra ne traverse ni tour, ni arbre, ni ennemi : distance minimale, et fondu des objets à moins de 0,6 unité.

### Interface

Une **étiquette de parchemin** en haut pour les vies, l'or et la vague ; en bas, le portrait et les compétences, réduits. Au
centre, un point de visée qui se resserre et se dore sur un ennemi à portée (le rouge est réservé aux coups reçus). Une **boussole** en haut signale les entrées, le château et les
ennemis qui s'en approchent dans votre dos. Les dégâts reçus marquent le bord de l'écran du côté d'où ils viennent. Au
premier passage, une seule consigne : « ZQSD pour marcher, la souris pour regarder, clic pour frapper ».

### Rendu à hauteur d'homme

Les personnages les plus proches gardent leur modèle complet, les autres passent en version légère, et la limite se resserre quand
la foule grossit ; ce qui est hors de l'écran n'est pas dessiné. Le ciel, les collines et la brume existent (`Sky.ts`). Même budget
que la vue d'ensemble : `pnpm bench -- --fp`.

### Terminé quand

- un joueur sans explication traverse le niveau 1 en première personne, tue un gobelin et revient en vue d'ensemble ;
- `AZERTY`, `QWERTY`, manette et tactile marchent, et les touches de la vue d'ensemble n'ont pas bougé ;
- la même partie jouée dans les deux vues donne un rejeu valide ;
- captures prises dans les trois biomes, de jour et de nuit, sans objet qui bouche l'écran.

---

## Annexe A : un modèle complet (le loup)

Extrait de `art/models/ennemis.py`, tel qu'il est dans le jeu. `python art/build.py enemy:loup --apercu art/out` le
reconstruit et produit sa planche.

```python
def loup():
    """encolure énorme, gueule ouverte, tout en avant"""
    P = []
    dos, clair = lin(LOUP_FONCE), lin(LOUP_CLAIR)
    c = ball(0.165, 0.185, 0.210, LOUP).at(0, 0.440, 0.12).u(ball(0.130, 0.140, 0.190, LOUP).at(0, 0.420, -0.20), 0.12)
    c = c.u(ball(0.175, 0.190, 0.150, LOUP).at(0, 0.520, 0.225), 0.08)
    c = c.u(ball(0.108, 0.100, 0.10, LOUP).at(0, 0.60, 0.31), 0.08)
    # mèches de la crinière et de l'échine : grosses, rondes, peu nombreuses
    M = []
    for a in np.linspace(-2.3, 2.3, 9):
        x, y = np.sin(a) * 0.165, 0.525 + np.cos(a) * 0.18
        M.append(caps((x * 0.75, 0.525 + (y - 0.525) * 0.75, 0.235), (x * 1.32, 0.52 + (y - 0.52) * 1.28, 0.085), 0.062, 0.006))
    for z, h in ((0.02, 0.10), (-0.11, 0.085), (-0.23, 0.07)): M.append(caps((0, 0.55, z + 0.03), (0, 0.555 + h, z - 0.085), 0.055, 0.006))
    c = c.u(union(*M, k=0.02).col(LOUP), 0.035)
    peint = lambda Q, k: mix(mix(k, dos[None], 0.85 * smooth(0.52, 0.72, Q[:, 1] - 0.15 * np.abs(Q[:, 0]))), clair[None], np.clip(smooth(0.42, 0.29, Q[:, 1]) + 0.9 * smooth(0.27, 0.34, Q[:, 2]) * smooth(0.56, 0.44, Q[:, 1]), 0, 1))
    P += [Part(c.paint(peint), 0.12, w=2.6, h=0.013)]
    # tête
    t = ball(0.150, 0.130, 0.140, LOUP).at(0, 0.640, 0.400).u(ball(0.075, 0.075, 0.09, LOUP).at(0.095, 0.600, 0.375).mir(), 0.05)
    t = t.u(caps((0, 0.625, 0.480), (0, 0.612, 0.610), 0.080, 0.052, LOUP), 0.05)
    t = t.u(cone((0.105, 0.585, 0.37), (0.215, 0.535, 0.275), 0.060, 0.008).mir().col(LOUP), 0.03)
    or_ = caps((0.085, 0.720, 0.370), (0.135, 0.905, 0.325), 0.066, 0.010, LOUP).cut(caps((0.092, 0.745, 0.415), (0.128, 0.86, 0.375), 0.034, 0.008), 0.012, 0xC98AA0)
    t = t.u(or_.mir(), 0.025)
    t = t.paint(lambda Q, k: mix(mix(k, dos[None], 0.8 * smooth(0.68, 0.78, Q[:, 1])), clair[None], np.clip(smooth(0.635, 0.585, Q[:, 1] + 0.02 * np.sin(Q[:, 0] * 30)) + smooth(0.055, 0.04, np.hypot(np.abs(Q[:, 0]) - 0.058, Q[:, 1] - 0.728)) * (Q[:, 2] > 0.45), 0, 1)))
    P += [Part(t, 0.2, w=1.8, h=0.010)]
    m = caps((0, 0.545, 0.455), (0, 0.515, 0.575), 0.060, 0.040, LOUP_CLAIR).cut(caps((0, 0.590, 0.46), (0, 0.552, 0.60), 0.052, 0.030), 0.008, BOUCHE)
    P += [Part(m, 0.2, w=0.8, h=0.008)]
    P += [Part(caps((0, 0.555, 0.47), (0, 0.532, 0.600), 0.034, 0.022, LANGUE).etire(1, 1, 1), 0.7, w=0.5, h=0.007)]
    d = cone((0.036, 0.582, 0.612), (0.036, 0.528, 0.622), 0.015, 0.003).u(cone((0.052, 0.582, 0.555), (0.052, 0.545, 0.560), 0.012, 0.003)).u(cone((0.029, 0.528, 0.588), (0.030, 0.568, 0.598), 0.011, 0.003)).mir()
    P += [Part(d.col(BLANC), 0.7, w=0.7, h=0.005, ao=0.3)]
    P += [Part(ball(0.036, 0.028, 0.030, NOIR).at(0, 0.652, 0.655), 0.95, w=0.5, h=0.006)]
    P += yeux(0.068, 0.683, 0.500, 0.036, iris=None, blanc=IRIS_JAUNE, tourne=24, paupiere=LOUP_FONCE, colere=0.75, ferme=0.30)
    q = tube([(0, 0.46, -0.34), (0, 0.49, -0.47), (0, 0.60, -0.58), (0, 0.74, -0.61)], [0.045, 0.082, 0.088, 0.012], LOUP)
    P += [Part(q.paint(lambda Q, k: mix(mix(k, dos[None], 0.5), clair[None], smooth(0.60, 0.68, Q[:, 1]))), 0.12, w=1.0, h=0.011)]
    # pattes : trot en diagonale
    for x, z, part, av in ((0.105, 0.20, JAMBE_G, 1), (-0.105, 0.20, JAMBE_D, 1), (0.10, -0.245, JAMBE_D, 0), (-0.10, -0.245, JAMBE_G, 0)):
        if av: v = caps((0, 0.40, 0), (0, 0.22, -0.02), 0.075, 0.048).u(caps((0, 0.22, -0.02), (0, 0.06, 0.0), 0.048, 0.044), 0.03)
        else: v = ball(0.078, 0.115, 0.105).at(0, 0.36, 0.02).u(caps((0, 0.27, 0.02), (0, 0.175, -0.06), 0.055, 0.042), 0.04).u(caps((0, 0.175, -0.06), (0, 0.06, -0.01), 0.042, 0.042), 0.02)
        v = v.u(ball(0.058, 0.042, 0.078).at(0, 0.040, 0.028), 0.03)
        for a in (-0.028, 0.0, 0.028): v = v.u(ball(0.020, 0.022, 0.026).at(a, 0.026, 0.092 - abs(a) * 0.3), 0.008)
        v = v.inter(half((0, -1, 0), 0), 0.01).col(LOUP).paint(lambda Q, k: mix(k, clair[None], smooth(0.17, 0.09, Q[:, 1])))
        P += [Part(v.at(x, 0, z), 0.15, part=part, pivot=(x, 0.40, z), w=0.9, h=0.011)]
    return dict(parts=P, tris=9000)
```
