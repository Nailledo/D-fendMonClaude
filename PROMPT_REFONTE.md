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
rejeu, le multijoueur, la connexion Discord, l'Atelier, l'arbre du héros (6 classes, 3 routes), les 11 sorts, la
météo, le jour et la nuit, la vue du héros, le prologue, l'humour des textes, l'habillage « Coffre à jouets » et
« Livre du conteur » de l'interface, le HUD tactile (bon sur un téléphone simulé en paysage). Pas de nouvelle dépendance au
chargement de la page sans raison mesurée.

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
- `pnpm smoke` **échoue** : la fenêtre du premier lancement bloque le test. Avec
  `localStorage['dfend.skinChosen2'] = 'true'` avant le chargement, il passe.
- Aucune intégration continue. `sim.ts` : 2 685 lignes. `GameClient.ts` : 2 392, dont 740 pour la seule `handleEvent`.

---

## 3. Direction artistique : « les figurines du coffre à jouets »

L'interface raconte déjà un coffre à jouets et un livre de contes. La 3D doit raconter la même chose : **chaque
personnage est une figurine sculptée et peinte à la main, posée sur un diorama**. L'histoire du royaume d'Aubeclair est
jouée avec ces figurines. C'est l'idée qui tranche toutes les questions de style.

### Règles de forme

- **Une grosse forme, deux moyennes, quelques petites.** Si la silhouette noire à 40 px n'est pas identifiable, le
  modèle est refusé, quel que soit son détail.
- Personnages : 2,5 à 3 têtes de haut, mains et pieds larges, armes surdimensionnées (×1,4), cou presque absent.
- Les volumes d'un corps sont **fondus** (union puis remaillage), jamais des primitives posées l'une contre l'autre.
  Les objets fabriqués (pierre, bois, métal) ont des **arêtes chanfreinées**, assez larges pour accrocher la lumière.
- Rien de parfaitement droit ni symétrique : murs évasés à la base, toits qui penchent, planches inégales. Variation
  toujours tirée d'une graine fixe.
- La caméra regarde de haut : **soigne le dessus** (chapeaux, toits, dos, épaules). C'est là que vont les couleurs
  d'identité.

### Règles de couleur

- **Couleurs de sommets seulement**, aucune texture, aucun UV. Un seul matériau pour tout le jeu.
- Une palette unique dans `art/lib/palette.py` : 40 couleurs au plus, nommées (`BOIS_CLAIR`, `ACIER`, `PEAU_GOBELIN`…).
  Aucun code hexadécimal ailleurs.
- Peinture en quatre passes : couleur locale, dégradé vertical (pieds plus sombres et plus froids), **arêtes éclaircies**
  selon la courbure, occlusion ambiante cuite **fondue vers une ombre violette ou bleue**, jamais vers le gris.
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

## 4. La chaîne Blender

### Installation (vérifiée dans un conteneur Linux)

```bash
python3.13 -m venv .venv-art && .venv-art/bin/pip install bpy pillow numpy
```

`bpy` 5.3.1 pèse environ 1 Go et n'a pas besoin de l'application Blender. Ajoute `.venv-art/` et `art/out/` au
`.gitignore`. Les scripts doivent **aussi** marcher avec un Blender installé (`blender -b -P art/build.py -- …`).

### Organisation

```
art/
  build.py          point d'entrée : python art/build.py [clé…] [--group enemy] [--preview] [--check]
  lib/
    palette.py      toutes les couleurs
    mesh.py         volumes, fusion par remaillage, chanfreins, décimation, touffes, tissus
    paint.py        dégradés, arêtes, occlusion cuite, ombre teintée
    rig.py          squelettes types, poids automatiques puis corrigés
    anim.py         clips écrits en Python (poses clés + courbes), échantillonnage
    export.py       GLB + attributs + animations, contrôle du contrat (section 5)
    preview.py      planches de contrôle (Cycles CPU)
  models/           heros.py soldats.py ennemis_vallee.py ennemis_marais.py ennemis_cendre.py boss.py
                    armes.py tours_archers.py … tours_camp.py decor.py cartes.py chateaux.py objets.py
```

- Un modèle est une fonction courte qui assemble des briques de `lib/`. Même graine, même fichier : une seconde
  construction doit redonner **le même contenu**.
- `build.py` ne reconstruit que ce qui a changé et traite les modèles en parallèle, un processus chacun.
- Les **GLB produits sont commités** dans `packages/client/public/models/` avec `manifest.json` : l'image Docker se
  construit sans Blender. Les scripts font foi ; on ne retouche jamais un GLB à la main.
- Scripts `package.json` : `pnpm art`, `pnpm art:preview`, `pnpm art:check`.

### Pièges déjà rencontrés (gagne du temps)

| Piège | Solution |
|---|---|
| EEVEE fait planter Blender sans écran (`libEGL` absent) | Cycles CPU, pour les planches comme pour la cuisson |
| Axes : le jeu attend un modèle tourné vers **+Z**, pieds à `y = 0` | dans Blender, regarder vers **−Y** ; l'export convertit positions et normales |
| Un attribut personnalisé n'est **pas** converti | écrire le pivot dans le repère du jeu : `(x, z, −y)` de Blender |
| Attribut à 4 valeurs | type `QUATERNION`, exporté tel quel. `FLOAT_COLOR` crée un `COLOR_1` parasite |
| Sommets dédoublés | couleurs et attributs dans le domaine `POINT`, ombrage lissé, aucun calque UV |
| Cuisson de l'occlusion | `bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')`, avec un plan de sol temporaire |
| `action.fcurves` a disparu dans Blender 5 | échantillonner `pose.bones[…].matrix` après `scene.frame_set()` |
| Draco et Meshopt absents du module pip | compresser après coup avec `@gltf-transform`, puis vérifier que les attributs `_…` ont survécu |
| three.js met en minuscules les attributs inconnus | `_ANIM` devient `_anim` (déjà géré dans `adopt()`) |

L'**annexe A** est un script complet et testé : 88 lignes, une seconde de calcul, un loup de 1 404 triangles et 45 Ko que
le jeu actuel charge sans aucune modification. Pars de là pour écrire `lib/`.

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

Un maillage unique, avec `COLOR_0`, `NORMAL` et `_ANIM = (partie, pivot x, y, z)`. Les parties existent déjà dans le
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
6. Garde l'attribut `_SKIN` (sommets de peau) pour les six couleurs de peau.

Pendant la transition, un champ `"rig"` dans le manifeste choisit l'ancien ou le nouveau chemin, et les corrections
`rightHanded`, `anchorHeld` et `softenShoulders` ne s'appliquent pas aux nouveaux modèles. **À la fin, supprime
l'ancien chemin et ces trois fonctions.**

### Budgets

| Élément | Triangles (modèle complet) |
|---|---|
| Ennemi courant, soldat | 900 à 1 500 |
| Gros ennemi, héros | 1 500 à 2 500 |
| Boss | 4 000 à 6 000 |
| Tour (niveaux 1 → 5) | 1 000 → 2 500 |
| Arbre, rocher, herbe | 60 à 500 |
| Château | 6 000 |

Total dans `pnpm bench` : **120 draw calls et 350 000 triangles au plus**, dossier `models/` sous 8 Mo, et moins de 4 Mo
de modèles à charger pour le premier niveau (ne charge que la distribution de la partie, `LevelDef.roster` ou les
ennemis de la survie, puis le reste en arrière-plan).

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
- Lumière : remplace la rampe à trois paliers durs par une rampe douce à deux tons, une ombre colorée par biome et un
  **liseré de lumière** (Fresnel) sur les unités seulement. C'est lui qui détache une figurine du sol.
- Contour fin (coque inversée) sur le héros, les boss et l'élément survolé ou sélectionné, pas sur le reste.
- Ombre de contact douce sous chaque unité, même quand les ombres portées sont désactivées.
- Émissif (lave, cristaux, fenêtres la nuit, braises) : un canal, pas une teinte. Halo lumineux facultatif en qualité
  haute, seulement si la mesure l'autorise.
- Sol : garde le shader actuel, accorde ses teintes à la palette, baisse le contraste du bruit, sème de petits objets
  peints près du chemin plutôt que partout.
- Refais les **portraits** et la **scène d'accueil** avec les nouveaux modèles. L'accueil montre la même idée que le
  reste : un coffre ouvert d'où sort le diorama d'Aubeclair.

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

- **La vitrine** : l'encyclopédie devient l'étagère du coffre à jouets. Chaque ennemi vaincu y pose sa figurine, qu'on
  fait tourner du doigt et qui joue ses clips. Les boss et les secrets ont un socle à eux.
- Les lettres d'Ethan, portées par le corbeau, se relisent dans un carnet.
- La carte de l'histoire devient un diorama qui se peuple des repères des niveaux terminés.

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
6. Répare `pnpm smoke`, puis ajoute une intégration continue GitHub Actions : typecheck, tests, build, `art:check`, smoke,
   bench. L'intégration continue ne lance pas Blender.
7. Mets `README.md` à jour, avec les crédits (plus aucun modèle tiers).

---

## 11. Déroulement

Travaille par étapes, un commit par sujet, en gardant le jeu jouable à chaque commit.

| Étape | Contenu | Terminé quand |
|---|---|---|
| **1. Tranche verticale** | `art/lib/`, palette, squelette humanoïde et quadrupède, textures d'os, couleurs et lumière. Modèles : **Samuel, milicien, gobelin, loup, tour d'archers 1 à 3, caserne 1, chêne, sapin, rocher, herbe, grotte, château de la Vallée, le pont**. Niveau 1 jouable avec eux | planches et captures avant/après prêtes, `bench` dans le budget. **ARRÊTE-TOI et montre le résultat : la suite attend l'accord sur le style** |
| 2. Vallée | le reste des héros, armes, soldats, ennemis de la Vallée, Grôlbak, décor, niveaux 1 à 3 | trois niveaux jouables, entièrement refaits |
| 3. Tours | les 30 modèles, avec leurs occupants | planche des 30 tours : famille et niveau reconnaissables sans texte |
| 4. Marais | 7 ennemis, Vasière, décor, niveaux 4 et 5 | idem |
| 5. Cendre | 6 ennemis, les trois Kessin, décor, niveaux 6 à 8 | idem |
| 6. Survie, accueil, portraits, icônes, vitrine | plus aucun ancien modèle | `art:check` au vert, anciens dossiers supprimés |
| 7. Ergonomie | section 9 | captures dans chaque format |
| 8. Architecture | section 10 | tests de référence identiques |
| 9. Âme | section 8 : règles de cartes, vagues écrites, réactions, son | `pnpm balance` et `pnpm tune` relancés, rapport d'équilibrage |

L'ergonomie (7) peut passer avant les biomes si on te le demande : elle ne dépend pas des modèles.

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

## Annexe A : un modèle complet, testé (le loup)

`python loup.py -- loup.glb`, avec le Python de `.venv-art`. Copie le résultat sous
`packages/client/public/models/enemy-loup.glb` et lance `pnpm dev` : le loup remplace la tête de chien, et ses pattes
marchent déjà. À lire comme une démonstration de la technique : dans `art/`, ces fonctions vont dans `lib/`, et le loup
reçoit un vrai squelette.

```python
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=48
def lin(h):
    r=[((h>>s)&255)/255 for s in (16,8,0)]
    return Vector([c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in r])
# avant du modele = -Y Blender (= +Z glTF, sens attendu par le jeu)
def ell(loc,rad,rot=(0,0,0),sub=3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=loc,rotation=rot,scale=rad); return bpy.context.object
def cone(loc,r,h,rot,seg=5,r2=0):
    bpy.ops.mesh.primitive_cone_add(vertices=seg,radius1=r,radius2=r2,depth=h,location=loc,rotation=rot); return bpy.context.object
def join(obs,name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    if len(obs)>1: bpy.ops.object.join()
    o=bpy.context.object; o.name=name; bpy.ops.object.transform_apply(location=True,rotation=True,scale=True); return o
def sculpt(o,vox,tris,smooth=6):
    m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=vox
    s=o.modifiers.new('s','SMOOTH'); s.factor=.5; s.iterations=smooth
    bpy.context.view_layer.objects.active=o
    for n in ('r','s'): bpy.ops.object.modifier_apply(modifier=n)
    n=sum(len(p.vertices)-2 for p in o.data.polygons)
    d=o.modifiers.new('d','DECIMATE'); d.ratio=min(1,tris/n); bpy.ops.object.modifier_apply(modifier='d'); return o
def tuft(p,d,r,l,seg=4):
    q=Vector(d).to_track_quat('Z','Y'); return cone(Vector(p)+Vector(d).normalized()*l*.4,r,l,q.to_euler(),seg)
# --- corps d'un seul tenant : volumes fondus par remesh
B=[ell((0,-.16,.47),(.155,.19,.175)),ell((0,.06,.46),(.125,.2,.135)),ell((0,.25,.47),(.135,.15,.145)),
   ell((0,-.30,.58),(.115,.13,.135),(.6,0,0)),ell((0,-.42,.68),(.125,.12,.11)),ell((0,-.55,.635),(.062,.12,.052)),
   ell((.065,-.42,.655),(.06,.07,.06)),ell((-.065,-.42,.655),(.06,.07,.06)),
   ell((0,.43,.50),(.055,.13,.06),(.35,0,0)),ell((0,.58,.46),(.075,.14,.075),(.2,0,0)),ell((0,.72,.44),(.035,.08,.035))]
for s in (-1,1):                                             # criniere : meches franches, lisibles de loin
    for k in range(5):
        a=k/4; B.append(tuft((s*(.03+.10*a),-.25,.73-.24*a),(s*(.35+.6*a),.75,.45-.55*a),.06,.17))
B+= [tuft((0,-.08+.11*k,.60-.015*k),(0,.8,.55),.045,.13) for k in range(4)]
body=sculpt(join(B,'body'),.018,760)
# --- pattes : objets separes = parties animees (pivot a la hanche)
def leg(x,y,rear):
    s=1 if x>0 else -1
    P=[ell((x,y,.40),(.062,.085 if rear else .07,.12)),ell((x,y+(.035 if rear else 0),.24),(.04,.042,.10),(.25 if rear else 0,0,0)),
       ell((x,y+(.03 if rear else -.005),.12),(.034,.036,.09)),ell((x,y-.025,.035),(.05,.07,.035))]
    return sculpt(join(P,'leg'),.016,120,3)
L=[(leg(.095,-.17,0),1,(.095,-.17,.42)),(leg(-.095,-.17,0),2,(-.095,-.17,.42)),(leg(.095,.26,1),2,(.095,.26,.42)),(leg(-.095,.26,1),1,(-.095,.26,.42))]
# --- details nets, non remailles
ears=join([cone((s*.075,-.385,.80),.05,.15,(-.12,s*.28,0),4) for s in (-1,1)],'ears')
nose=join([ell((0,-.665,.655),(.03,.025,.024),sub=1)],'nose')
eyes=join([ell((s*.072,-.515,.705),(.024,.018,.03),(0,s*.35,s*.35),sub=1) for s in (-1,1)],'eyes')
pup=join([ell((s*.077,-.532,.705),(.010,.008,.022),(0,0,s*.35),sub=1) for s in (-1,1)],'pup')
brow=join([ell((s*.068,-.52,.742),(.046,.024,.014),(0,-s*.5,s*.3),sub=1) for s in (-1,1)],'brow')
fang=join([cone((s*.034,-.60,.585),.011,.05,(math.pi,0,0),4) for s in (-1,1)],'fang')
objs=[(body,0,(0,0,0),'fur')]+[(o,p,v,'fur') for o,p,v in L]+[(ears,0,(0,0,0),'ear'),(nose,0,(0,0,0),0x2b2430),(eyes,0,(0,0,0),0xffc93c),(pup,0,(0,0,0),0x2b1a12),(brow,0,(0,0,0),0x3b4259),(fang,0,(0,0,0),0xfff4dc)]
DOS,FLANC,VENTRE,PATTE=lin(0x454f6b),lin(0x7b89a6),lin(0xd9dbe0),lin(0x343a50)
def mix(a,b,t): t=max(0,min(1,t)); return a+(b-a)*t
for o,part,piv,mat in objs:
    me=o.data; me.shade_smooth()
    c=me.color_attributes.new('Color','FLOAT_COLOR','POINT'); an=me.attributes.new('_ANIM','QUATERNION','POINT')
    for v,cv,a in zip(me.vertices,c.data,an.data):
        p,n=v.co,v.normal
        if mat=='fur':
            col=mix(FLANC,DOS,(n.z*.75+(p.z-.50)*3.2)) if n.z>-.2 else FLANC.copy()
            col=mix(col,VENTRE,(-n.z-.15)*1.6 if p.z>.3 else 0)
            if p.y<-.47 and p.z<.665: col=mix(col,VENTRE,.85)              # museau clair
            if part and p.z<.30: col=mix(col,PATTE,(.30-p.z)*5)           # chaussettes sombres
            if p.y>.62: col=mix(col,VENTRE,(p.y-.62)*8)                    # bout de queue clair
        elif mat=='ear': col=mix(DOS,lin(0xe59a94),1 if n.y<-.5 else 0)
        else: col=lin(mat)
        cv.color=(*col,1)
        # pivot exprime dans le repere glTF (Y vers le haut) : (x, z, -y)
        t=(part,piv[0],piv[2],-piv[1]); a.value=t
w=join([o for o,*_ in objs],'loup')
me=w.data; me.color_attributes.active_color=me.color_attributes['Color']
# --- AO cuite dans un attribut, puis fondue avec une ombre teintee (jamais du gris)
ao=me.color_attributes.new('AO','FLOAT_COLOR','POINT'); me.color_attributes.active_color=ao
bpy.ops.mesh.primitive_plane_add(size=6); pl=bpy.context.object
bpy.ops.object.select_all(action='DESELECT'); w.select_set(True); bpy.context.view_layer.objects.active=w
bpy.ops.object.bake(type='AO',target='VERTEX_COLORS')
me=w.data; ombre=lin(0x5a4a86)*1.3
for c,a in zip(me.color_attributes['Color'].data,me.color_attributes['AO'].data):
    k=min(1,(a.color[0]*1.25)**1.1); c.color=(*[x*(k+(1-k)*o) for x,o in zip(c.color[:3],ombre)],1)
me.color_attributes.remove(me.color_attributes['AO']); me.color_attributes.active_color=me.color_attributes['Color']
me.color_attributes.render_color_index=list(me.color_attributes).index(me.color_attributes['Color'])
z=max(v.co.z for v in me.vertices); print('TRIS',sum(len(p.vertices)-2 for p in me.polygons),'H',round(z,3))
bpy.data.objects.remove(pl); m=bpy.data.materials.new('m'); me.materials.clear(); me.materials.append(m); me.validate()
while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])                # pas de texture, donc pas d'UV
bpy.ops.object.select_all(action='DESELECT'); w.select_set(True)
bpy.ops.export_scene.gltf(filepath=sys.argv[-1],use_selection=True,export_attributes=True,export_animations=False,export_yup=True,export_vertex_color='ACTIVE')
```
