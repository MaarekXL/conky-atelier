# Format .atelier v2

**Première version compatible** : Conky Atelier 1.2.8. [English](atelier-format.md)

Un projet v2 contient une scène du Studio 3D : objets, caméra, éclairage, animations, liaisons et ressources. Un modèle seul utilise le [format v1](format-atelier-v1.md). Le type MIME des deux est `application/x-conky-atelier`.

Le fichier ne contient que des données. Aucun champ n’accepte de script, de commande, de shader, d’URL ou de chemin hors de l’archive.

## Conteneur

Archive ZIP sur un seul volume, sans chiffrement, commentaire global ni ZIP64. Les méthodes acceptées sont le stockage direct et Deflate. Atelier écrit en stockage direct. Le fichier fait 132 Mio au maximum et son répertoire central 8 Kio. Chaque membre est un fichier ordinaire, non vide et présent une seule fois.

| Membre | Limite | Contenu |
|---|---:|---|
| `theme.json` | 16 Kio | Métadonnées et empreintes |
| `scene.json` | 256 Kio | Objets, caméra et éclairage |
| `animations.json` | 64 Kio | Tableau d’animations, `[]` s’il est vide |
| `bindings.json` | 64 Kio | Tableau de liaisons, `[]` s’il est vide |
| `preview.png` | 2048 Kio | Miniature PNG de 640 × 480 pixels au maximum |
| `LICENSE` | 64 Kio | Droits et crédits, texte UTF-8 non vide |
| `assets/<sha256>.glb` | 128 Mio au total | Modèles glTF 2.0 autonomes |
| `assets/<sha256>.png` | avec les modèles | Images PNG |
| `assets/<sha256>.ttf` | 4 Mio chacun | Fichiers TrueType ou OpenType de la police (1.12.1) |

Les six premiers membres sont obligatoires. Une scène utilise 96 ressources au maximum, 24 avant la 1.9.0. Le nom d’une ressource est le SHA-256 de son contenu, en 64 caractères hexadécimaux minuscules. L’archive contient exactement les ressources citées dans `scene.json`. Tout autre membre est refusé.

Les fichiers JSON sont en UTF-8, sans clé répétée. Tous les champs décrits sont obligatoires, sauf `font`, `size`, `align`, `style`, `number`, `scroll`, `frames`, `rate`, `pixels`, `locked`, `action`, `plane`, `blur`, `feather`, `sides`, `groups`, `backdrop`, `planes`, `veils` et `rules`, et tout champ inconnu est refusé. Les nombres sont finis. Un booléen n’est pas accepté à la place d’un nombre.

## theme.json

| Clé | Règle |
|---|---|
| `formatVersion` | Entier `2` |
| `minAtelier` | Version minimale de l’application. Atelier écrit `1.2.8` pour une scène fixe et `1.2.9` dès qu’il y a une animation ou une liaison, et `1.3.1` dès qu’une source ajoutée dans cette version est utilisée. Il écrit `1.3.2` si la scène contient `font`, `size`, `align` ou un objet `Card`, `1.5.2` si elle utilise `system.updates`, et `1.6.0` si elle contient `style`, `number`, un objet `Dial`, la météo ou le lecteur de musique, et `1.7.0` si elle contient `scroll`, `frames`, `rate`, un effet de `finish` ou un champ facultatif d’animation. Il écrit `1.8.0` si elle contient un objet `Shader`, la police `Pixel` ou un style `Pixel` ou `Hearts`, et `1.9.0` si elle contient `groups`, `locked`, un style de carte, d’image ou de texte, plus de 64 objets ou plus de 24 ressources. Il écrit `1.10.0` si un objet contient `action`, et `1.11.0` si la scène utilise les plans, l’estompe ou `time.clock`. Il écrit `1.12.1` si la scène contient `typeface` ou utilise `cpu.power`, `gpu.fan` ou `net.public`. Les versions se comparent nombre par nombre : `1.10.0` suit `1.9.0`. |
| `id` | Identifiant du projet, 32 caractères hexadécimaux minuscules |
| `name` | 1 à 100 caractères |
| `author` | 1 à 100 caractères |
| `version` | Version du projet, trois entiers de 1 à 6 chiffres séparés par des points |
| `category` | 1 à 60 caractères |
| `description` | 0 à 1000 caractères |
| `resolution` | Largeur et hauteur du rendu à l’export, deux entiers de 1 à 16384. Valeur indicative. |
| `parameters` | Objet vide `{}` |
| `license` | Chaîne `LICENSE` |
| `sha256` | Empreinte de chacun des autres membres, ressources comprises |

Les textes n’acceptent pas de caractère de contrôle, donc pas de retour à la ligne.

## scene.json

| Clé | Règle | Valeur du Studio |
|---|---|---:|
| `objects` | Tableau de 200 objets au maximum, dont 6 lumières. 64 avant la 1.9.0 | `[]` |
| `camera` | Objet décrit plus bas | |
| `background` | Couleur `#rrggbb` | `#0f1b24` |
| `light` | Intensité de l’éclairage, 0 à 10 | 1.2 |
| `azimuth` | −180 à 180 degrés | -38 |
| `elevation` | −90 à 90 degrés | -35 |
| `shadows` | Ombres de la scène, booléen | `false` |
| `groups` | Facultatif (1.9.0). Noms des groupes : un objet dont chaque clé est le `group` d’au moins un objet et chaque valeur un nom de 1 à 120 caractères | `{}` |
| `backdrop` | Facultatif (1.11.0). Opacité du fond, 0 à 100 %. À 0, seuls les objets restent | 100 |
| `planes` | Facultatif (1.11.0). Plans masqués ou verrouillés : `Background`, `Middle` ou `Foreground`, chacun avec les booléens `visible` et `locked` | `{}` |
| `veils` | Facultatif (1.11.0). Estompe d’un groupe, d’un plan ou du thème, voir plus bas | `{}` |
| `rules` | Facultatif (1.11.0). Tableau de 64 règles au maximum, voir plus bas | `[]` |
| `font` | Facultatif. Police des widgets : `Sans`, `Thin`, `Serif`, `Monospace` ou `Pixel` | `Sans` |
| `typeface` | Facultatif (1.12.1). Police fournie avec le projet, à la place de `font`. Voir plus bas | `{}` |
| `size` | Facultatif. Largeur et hauteur de la fenêtre du bureau en pixels, deux entiers de 120 à 3840 | `[460, 524]` |

| Clé de `camera` | Plage | Valeur du Studio |
|---|---|---:|
| `yaw` | −360 à 360 degrés | 0 |
| `pitch` | −89.5 à 89.5 degrés | 0 |
| `panX` | −100000 à 100000 | 0 |
| `panY` | −100000 à 100000 | 0 |
| `zoom` | 0.2 à 12 | 1 |

L’axe X va vers la droite, Y vers le haut et Z vers l’utilisateur. La caméra regarde l’origine à une distance de 350 divisée par `zoom`. À l’échelle 1, un cube mesure 100 unités. Un modèle importé est centré, puis ramené à une demi-diagonale de 100 unités.

La taille `[460, 524]` est fixe. Les autres sont prévues pour un écran de 1920 × 1080 pixels et suivent sa taille. Une unité de la scène mesure 460 / 241 pixels au plan Z = 0.

### Police du projet

Depuis la 1.12.1, `typeface` contient la police choisie dans Google Fonts. Ses fichiers voyagent avec le projet : l’ouvrir ne télécharge rien.

| Clé de `typeface` | Valeur |
|---|---|
| `family` | Nom de la police, 120 caractères au maximum |
| `license` | `ofl` (SIL Open Font License 1.1), `apache2` (Apache License 2.0) ou `ufl` (Ubuntu Font Licence 1.0) |
| `author` | Auteurs de la police, 120 caractères au maximum, vide s’ils sont inconnus |
| `files` | Une ou deux ressources différentes qui finissent par `.ttf` : les lettres normales, puis les grasses |

Les fichiers sont ceux de Google Fonts, sans modification, avec leur mention de droits. Gardez les quatre clés si vous partagez le projet.

### Objets

L’ordre du tableau est celui des calques. Pour les widgets, le dernier s’affiche au-dessus. Chaque objet possède tous les champs suivants, même ceux que son type n’utilise pas.

| Clé | Règle |
|---|---|
| `id` | 32 caractères hexadécimaux minuscules, unique dans la scène |
| `kind` | Type de l’objet, voir le tableau suivant |
| `name` | 1 à 120 caractères |
| `group` | Chaîne vide, ou 32 caractères hexadécimaux partagés par les objets du groupe |
| `visible`, `shadow`, `original` | Booléens. Affichage, ombre projetée, matériaux d’origine du modèle |
| `x`, `y`, `z` | Position, −2000 à 2000 |
| `rx`, `ry`, `rz` | Rotation, −360 à 360 degrés |
| `sx`, `sy`, `sz` | Échelle, 0.01 à 20 |
| `power` | Intensité d’une lumière, 0 à 20 |
| `value` | Valeur d’un widget, 0 à 100 |
| `opacity`, `metal`, `rough`, `reflection`, `emission` | Opacité et matériau, 0 à 100 % |
| `color` | Couleur `#rrggbb` |
| `finish` | Matériau de départ, voir plus bas |
| `text` | 0 à 120 caractères |
| `align` | Facultatif. Position du texte dans son cadre : `left`, `center` ou `right` |
| `style` | Facultatif, vide par défaut. Dessin de l’objet, voir plus bas |
| `number` | Facultatif, `true` par défaut. Une jauge affiche sa valeur |
| `locked` | Facultatif, `false` par défaut (1.9.0). Dans le Studio, un clic sur la scène passe au travers de l’objet |
| `action` | Facultatif, vide par défaut (1.10.0). Ce que fait un clic sur le bureau, voir plus bas |
| `plane` | Facultatif (1.11.0). Plan de l’objet : `Background`, `Middle` par défaut, ou `Foreground` |
| `blur`, `feather` | Facultatifs, nuls par défaut (1.11.0). Flou et bords fondus d’un widget, 0 à 100. Toujours nuls pour un objet 3D |
| `sides` | Facultatif, `All` par défaut (1.11.0). Côtés fondus, voir plus bas |
| `scroll` | Facultatif, nul par défaut. Vitesse d’un `Text` plus large que son cadre, 0 à 200 unités par seconde |
| `frames` | Facultatif. Nombre d’images d’une `Image` animée, 1 à 240. Entier |
| `rate` | Facultatif. Images par seconde, 0.1 à 60, et 12 par défaut |
| `pixels` | Facultatif, nul par défaut. Hauteur d’un `Shader` en gros pixels, 0 à 400. Entier. 0 donne un dessin lisse |
| `texture` | Chaîne vide ou chemin d’une ressource PNG |
| `model` | Chemin d’une ressource GLB pour `Model`, chaîne vide pour les autres types |

| `kind` | Rendu |
|---|---|
| `Cube`, `Sphere`, `Cylinder`, `Ring`, `Cone`, `Plane` | Formes 3D |
| `Model` | Modèle de `model` |
| `Light` | Lumière ponctuelle réglée par `power` et `color` |
| `Particles` | Nuage de points. Leur nombre dépend de la qualité choisie sur l’ordinateur. |
| `Text` | Contenu de `text` |
| `Clock`, `Date` | Heure `HH:mm` et date `dd/MM/yyyy` de l’ordinateur |
| `Counter`, `Gauge` | `value` suivi de `text`, par exemple `%` |
| `Bar` | `value` de 0 à 100 |
| `Dial` | Horloge à aiguilles, à l’heure de l’ordinateur |
| `Chart` | `text` contient des hauteurs de 0 à 100 séparées par des virgules |
| `Shader` | Image animée calculée par la carte graphique. `value` règle l’intensité. Quatre au plus par scène |
| `Card` | Rectangle aux coins arrondis, à placer sous d’autres widgets |
| `Image` | Image de `texture`, obligatoire pour ce type |

Styles acceptés depuis la 1.6.0, en plus du dessin habituel :

| Objet | `style` |
|---|---|
| `Bar` | `Flat`, `Segments`, `Meter`, `Blocks`, `Gloss`, `Gel`, `Gradient`, `Dots`, `Stairs`, `Slanted`, `Outline`, `Marker`, `Glow`, `Pixel`, `Hearts` |
| `Gauge` | `Ring`, `Thin`, `Thick`, `Segments`, `Dots`, `Ticks`, `Rays`, `Pie`, `Half`, `Needle`, `Spiral`, `Liquid`, `Double`, `Glow`, `Pixel` |
| `Chart` | `Line`, `Area`, `Grid`, `Glow`, `Steps`, `Dots`, `Mirror`, `Meter`, `Pixel` |
| `Dial` | `Numbers`, `Station`, `Glass`, `Minimal`, `Pixel` |
| `Shader` | `Clouds`, `Stars`, `Rain`, `Snow`, `Petals`, `Waves`, `Fire`, `Plasma` |
| `Card` | `Square`, `Round`, `Outline`, `Glass`, `Raised`, `Sunken` |
| `Image` | `Stretch` |
| `Text`, `Counter`, `Clock`, `Date` | `Thin`, `Regular`, `Bold`, `Italic`, `Shadow` |

| `action` | Effet d’un clic |
|---|---|
| `program:` + `browser`, `mail`, `files`, `editor`, `player`, `photos`, `terminal`, `calculator`, `monitor`, `settings`, `printers` | Application habituelle de l’ordinateur |
| `folder:` + `home`, `desktop`, `documents`, `pictures`, `music`, `videos`, `downloads`, `computer`, `trash` | Dossier personnel ou emplacement du bureau |
| `media:` + `play`, `previous`, `next` | Lecteur de musique en cours |
| `volume:` + `up`, `down`, `mute` | Son de l’ordinateur |
| `session:` + `lock`, `logout`, `shutdown` | Verrouille, ou ouvre la fenêtre de confirmation du bureau |
| `app:` + identifiant d’un fichier `.desktop`, 1 à 121 caractères parmi `A-Z a-z 0-9 _ . + -` | Application installée |

Toute autre valeur est refusée. Un projet ne peut contenir ni commande, ni argument, ni adresse.

`Pixel`, `Hearts` et les styles de `Shader` datent de la 1.8.0. Ceux de `Card`, `Image`, `Text`, `Counter`, `Clock` et `Date` datent de la 1.9.0. Sans style, un `Shader` dessine une aurore. Un projet choisit un de ces dessins, mais ne peut pas contenir de code.

Une `Image` animée utilise une planche PNG de cases égales, remplies de gauche à droite puis de haut en bas. Le nombre de colonnes est la racine carrée de `frames`, arrondie au-dessus, et le nombre de lignes est `frames` divisé par les colonnes, arrondi au-dessus. Chaque case garde un pixel transparent sur ses bords.

Les widgets, de `Text` à `Image`, sont dessinés face à l’écran. Ils utilisent seulement `rz` pour la rotation et sont masqués derrière la caméra. Les objets 3D ne les cachent pas.

`finish` garde le nom du dernier matériau choisi dans le Studio. Le rendu utilise les valeurs de l’objet, pas ce nom, sauf pour les effets `Glass`, `Crystal`, `Hologram`, `Energy` et `Lava`.

| `finish` | `color` | `metal` | `rough` | `reflection` | `emission` |
|---|---|---:|---:|---:|---:|
| `Brushed metal` | `#9eb6c4` | 75 | 38 | 65 | 0 |
| `Chrome` | `#e0ebf4` | 82 | 9 | 100 | 0 |
| `Plastic` | `#32ccb2` | 5 | 32 | 45 | 0 |
| `Carbon` | `#263c4b` | 48 | 65 | 27 | 0 |
| `Neon` | `#44f5d1` | 10 | 25 | 30 | 75 |
| `Glass` | `#cfeeff` | 0 | 0 | 80 | 0 |
| `Crystal` | `#b7a4ff` | 0 | 0 | 90 | 10 |
| `Hologram` | `#46d9ff` | 0 | 0 | 0 | 60 |
| `Energy` | `#7d5cff` | 0 | 0 | 0 | 70 |
| `Lava` | `#ff5a14` | 0 | 0 | 0 | 70 |

Les cinq derniers datent de la 1.7.0 et sont réservés aux formes et à `Model`. Un shader fourni avec Atelier les dessine, si `original` est faux. `Glass` et `Crystal` utilisent `color`, `opacity`, `rough`, `reflection` et `emission`. `Hologram`, `Energy` et `Lava` utilisent `color`, `opacity` et `emission`, et bougent seuls. `texture` est alors ignorée. Un projet ne peut pas fournir de shader.

### Plans et estompe

Depuis la 1.11.0. Les objets du tableau sont rangés par plan : `Background`, puis `Middle`, puis `Foreground`. Tous les objets d’un groupe sont dans le même plan. Les objets 3D restent derrière les widgets de tous les plans.

Chaque clé de `veils` est l’identifiant d’un groupe présent, un plan, ou `Scene` pour tout le thème. Sa valeur possède quatre champs, appliqués à l’ensemble comme à une seule image.

| Champ de `veils` | Règle |
|---|---|
| `opacity` | Opacité de l’ensemble, 0 à 100 % |
| `blur`, `feather` | Flou et bords fondus, 0 à 100 |
| `sides` | `All`, `Left`, `Right`, `Top`, `Bottom`, `Left and right` ou `Top and bottom` |

Un objet 3D ne prend que l’opacité de son groupe, de son plan et du thème.

Une règle de `rules` estompe sa cible tant qu’une condition est remplie, puis lui rend aussitôt son opacité.

| Champ de `rules` | Règle |
|---|---|
| `id` | 32 caractères hexadécimaux minuscules, unique parmi les règles |
| `target` | Identifiant d’un objet ou d’un groupe, un plan, ou `Scene` |
| `source` | Mesure de `bindings.json`, sauf un texte |
| `when` | `above`, `below`, `between` ou `missing` : au-dessus de `level`, au-dessous, de `level` à `until`, ou mesure indisponible |
| `level`, `until` | Seuils, −1000000 à 1000000. Avec `time.clock`, de 22 à 7 passe par minuit |
| `opacity` | Opacité atteinte, 0 à 100 % |
| `wait` | Durée de la condition avant l’estompe, 0 à 3600 secondes |

Si plusieurs règles visent la même cible, la plus basse opacité l’emporte. Une mesure indisponible ne remplit que `missing`. Sans lecteur ouvert, `media.playing` vaut 0.

## animations.json

Tableau de 64 entrées au maximum. Les identifiants sont uniques dans `animations.json` et `bindings.json` réunis.

| Clé | Règle |
|---|---|
| `id` | 32 caractères hexadécimaux minuscules |
| `target` | `id` d’un objet de la scène |
| `kind` | Animation, voir le tableau suivant |
| `axis` | `x`, `y` ou `z` |
| `speed` | −600 à 600 tours ou cycles par minute |
| `amount` | 0 à 2000. Pourcentage pour `Pulse`, unités pour `Float` et `Orbit` |
| `low`, `high` | 0 à 100 %. De 1 à 500 % pour `Resize` |
| `duration` | 0.1 à 600 secondes |
| `repeat` | Entier de 0 à 1000. 0 répète sans fin. |
| `color` | Couleur `#rrggbb` |
| `cx`, `cy`, `cz` | Centre de l’orbite par rapport à l’objet, −2000 à 2000. Si l’objet se trouve déjà sur le cercle, l’orbite part de sa place (1.4.0). Sinon, elle part du premier axe |
| `direction` | Facultatif, `Forward` par défaut. `Backward` joue à l’envers, `Alternate` inverse un cycle sur deux |
| `ease` | Facultatif, `Usual` par défaut. Allure, voir plus bas |
| `delay` | Facultatif, nul par défaut. Attente avant le départ, 0 à 600 secondes |
| `sync` | Facultatif, vide par défaut. 32 caractères hexadécimaux partagés par les animations qui suivent la même horloge |
| `keys` | Images clés, pour `Keyframes` seulement. Voir plus bas |

| `kind` | Champs utilisés | Objets |
|---|---|---|
| `Spin` | `axis`, `speed`, `repeat`, `direction`, `ease`, `delay` | Tous sauf `Light` |
| `Pulse` | `amount`, `speed`, `repeat`, `delay` | Tous sauf `Light` |
| `Float` | `amount`, `speed`, `repeat`, `delay` | Tous |
| `Orbit` | `axis`, `amount`, `speed`, `cx`, `cy`, `cz`, `repeat`, `direction`, `ease`, `delay` | Tous |
| `Color change` | `color`, `duration`, `repeat`, `ease`, `delay` | Tous sauf `Image` |
| `Glow` | `low`, `high`, `duration`, `repeat`, `ease`, `delay` | Formes, `Model` et `Light` |
| `Resize` | `low`, `high`, `duration`, `repeat`, `ease`, `delay` | Tous sauf `Light` |
| `Fade in` | `low`, `high`, `duration`, `repeat`, `direction`, `ease`, `delay` | Tous sauf `Light` |
| `Keyframes` | `keys`, `color`, `duration`, `repeat`, `direction`, `ease`, `delay` | Tous |

Les champs inutilisés restent présents et respectent leurs plages. Un aller-retour dure `duration`. `Fade in` va dans un seul sens et garde l’opacité finale après la dernière répétition. Les rotations s’appliquent autour des axes propres de l’objet, après `rx`, `ry` et `rz`.

Les champs facultatifs datent de la 1.7.0 et ne sont écrits que s’ils diffèrent de leur valeur par défaut.

`ease` accepte `Usual`, `Linear`, `Accelerate`, `Slow down`, `Smooth`, `Overshoot` et `Bounce`. `Usual` est régulier pour `Spin`, `Orbit`, `Fade in` et `Keyframes`, et sinusoïdal pour un aller-retour. Une allure s’applique à chaque tour, à l’aller puis au retour, ou entre deux images clés. Un dépassement reste dans la plage de la propriété. Pendant `delay`, l’objet garde le début de l’animation.

`keys` contient 2 à 12 images clés. Chacune donne `at`, sa place dans `duration`, de 0 à 100 % et en ordre strictement croissant, puis des propriétés de `bindings.json` avec les mêmes plages, sauf `spin`, `value` et `text`. Une propriété absente vaut 0 pour `move`, `turn` et `color`, 100 pour `scale`, `opacity` et `power`, et l’émission de l’objet pour `emission`. Avant la première image clé et après la dernière, la pose ne change pas.

## bindings.json

Tableau de 64 entrées au maximum. Une liaison convertit une mesure en propriété.

| Clé | Règle |
|---|---|
| `id`, `target` | Comme pour une animation |
| `source` | Mesure, voir le tableau des sources |
| `property` | Propriété, voir le tableau des propriétés |
| `in_low`, `in_high` | −1000000 à 1000000, avec `in_low` inférieur à `in_high` |
| `out_low`, `out_high` | Dans la plage de la propriété, dans un ordre quelconque |
| `smooth` | Constante de temps du lissage, 0 à 10 secondes |
| `fallback` | `null`, ou valeur dans la plage de la propriété si la mesure manque |
| `color` | Seconde couleur `#rrggbb`, utilisée par `color` |

La conversion est linéaire. Une mesure hors de l’entrée reste à l’extrémité la plus proche. Sans mesure et sans repli, un compteur ou une jauge affiche un tiret et une autre propriété garde sa valeur d’édition.

| `property` | Plage de sortie | Objets |
|---|---|---|
| `spin x`, `spin y` | −600 à 600 tr/min | Formes, `Model`, `Particles` |
| `spin z` | −600 à 600 tr/min | Tous sauf `Light` |
| `turn x`, `turn y` | −3600 à 3600 degrés | Formes, `Model`, `Particles` |
| `turn z` | −3600 à 3600 degrés | Tous sauf `Light` |
| `move x`, `move y`, `move z` | −2000 à 2000 unités | Tous |
| `scale` | 1 à 500 % | Tous sauf `Light` |
| `opacity` | 0 à 100 % | Tous sauf `Light` |
| `emission` | 0 à 100 % | Formes et `Model` |
| `power` | 0 à 100 % de l’intensité réglée | `Light` |
| `color` | 0 à 100 %, de la couleur de l’objet à la seconde | Tous sauf `Image` |
| `value` | −1000000 à 1000000 | `Counter`, `Bar`, `Gauge`, `Chart`, `Shader` |
| `text` | 0 à 100, sans effet | `Text` |

Les plages d’entrée ci-dessous sont celles proposées par le Studio.

| `source` | Unité | Entrée proposée |
|---|---|---|
| `cpu.load` | % | 0 à 100 |
| `cpu.temp` | °C | 30 à 95 |
| `cpu.freq` | MHz | 400 à 5000 |
| `memory.used` | % | 0 à 100 |
| `memory.free` | Gio | 0 à 16 |
| `battery.charge` | % | 0 à 100 |
| `battery.time` | heures, absente pendant la charge | 0 à 10 |
| `battery.charging` | booléen | 0 à 1 |
| `gpu.load` | % (AMD, NVIDIA) | 0 à 100 |
| `gpu.temp` | °C | 30 à 95 |
| `gpu.memory` | % (AMD, NVIDIA) | 0 à 100 |
| `disk.used` | % | 0 à 100 |
| `disk.free` | Gio | 0 à 500 |
| `net.down` | Kio/s | 0 à 2048 |
| `net.up` | Kio/s | 0 à 2048 |
| `wifi.signal` | % | 0 à 100 |
| `time.clock` | heures, avec les minutes en décimales | 0 à 24 |
| `time.hour` | heures, sur un cadran de douze | 0 à 12 |
| `time.minute` | minutes | 0 à 60 |
| `time.second` | secondes | 0 à 60 |
| `time.day` | jour du mois | 1 à 31 |
| `uptime` | heures | 0 à 720 |
| `cpu.average` | programmes actifs ou en attente | 0 à 8 |
| `cpu.pressure` | % du temps, sur dix secondes | 0 à 100 |
| `memory.cache` | Gio | 0 à 16 |
| `memory.swap` | % | 0 à 100 |
| `memory.pressure` | % du temps, sur dix secondes | 0 à 100 |
| `battery.power` | W | 0 à 60 |
| `gpu.active` | % (Intel) | 0 à 100 |
| `gpu.freq` | MHz | 0 à 2500 |
| `gpu.power` | W | 0 à 200 |
| `gpu.fan` | tr/min | 0 à 4000 |
| `cpu.power` | W | 0 à 100 |
| `disk.read` | Mio/s | 0 à 200 |
| `disk.write` | Mio/s | 0 à 200 |
| `disk.busy` | % | 0 à 100 |
| `disk.pressure` | % du temps, sur dix secondes | 0 à 100 |
| `net.received` | Gio | 0 à 50 |
| `net.sent` | Gio | 0 à 50 |
| `sensor.temp` | °C | 20 à 100 |
| `sensor.fan` | tours par minute | 0 à 5000 |
| `sensor.volt` | V | 0 à 20 |
| `process.count` | processus | 0 à 500 |
| `system.failed` | services | 0 à 5 |
| `system.updates` | paquets à mettre à jour, avec apt | 0 à 50 |
| `weather.temp` | °C, ville choisie dans les préférences | −10 à 40 |
| `weather.feels` | °C ressentis | −10 à 40 |
| `weather.high` | °C, maximum du jour | −10 à 40 |
| `weather.low` | °C, minimum du jour | −10 à 40 |
| `weather.humidity` | % | 0 à 100 |
| `weather.rain` | % de risque de pluie dans la journée | 0 à 100 |
| `weather.wind` | km/h | 0 à 100 |
| `media.progress` | % du morceau | 0 à 100 |
| `media.playing` | booléen, musique en lecture | 0 à 1 |

Depuis la 1.3.1, une source peut suivre un élément de l’ordinateur. Son nom s’ajoute après deux-points, en 120 caractères imprimables au maximum.

| Sources | Élément | Exemple |
|---|---|---|
| `cpu.load`, `cpu.freq` | Numéro du processeur logique | `cpu.load:3` |
| `disk.used`, `disk.free` | Dossier d’un disque local monté | `disk.used:/home` |
| `disk.read`, `disk.write`, `disk.busy` | Disque physique | `disk.read:nvme0n1` |
| `net.down`, `net.up`, `net.received`, `net.sent`, `net.address` | Interface réseau | `net.down:eth0` |
| `gpu.load`, `gpu.active`, `gpu.temp`, `gpu.memory`, `gpu.freq`, `gpu.power`, `gpu.fan` | Carte, par le nom de son pilote | `gpu.load:amdgpu` |
| `sensor.temp`, `sensor.fan`, `sensor.volt` | Pilote et nom de la sonde | `sensor.temp:nvme/Composite` |
| `process.cpu`, `process.memory` | Rang, de `1` à `5` | `process.cpu:2` |

Un lecteur cherche l’élément dans la liste de l’ordinateur et ne s’en sert jamais comme chemin de fichier. Un élément absent rend la mesure indisponible.

Douze sources donnent un texte : `process.cpu`, `process.memory`, `net.address`, `net.public`, `system.host`, `system.name`, `system.kernel`, `weather.sky`, `weather.icon`, `weather.city`, `media.title` et `media.artist`. Elles vont uniquement avec la propriété `text`, sans repli. Le projet contient le nom de la source, jamais la valeur lue ni la ville choisie.

## Exemple

Un cube dont la vitesse suit le processeur. Le premier bloc est `scene.json`, le second `bindings.json`. `animations.json` contient `[]`.

```json
{
  "objects": [{
    "id": "0123456789abcdef0123456789abcdef", "kind": "Cube", "name": "Cube", "group": "",
    "visible": true, "shadow": true, "original": false,
    "x": 0, "y": 0, "z": 0, "rx": 20, "ry": 30, "rz": 0, "sx": 1, "sy": 1, "sz": 1,
    "power": 2, "value": 68, "opacity": 100, "finish": "Plastic", "color": "#32ccb2",
    "metal": 5, "rough": 32, "reflection": 45, "emission": 0,
    "text": "", "texture": "", "model": ""
  }],
  "camera": {"yaw": 0, "pitch": 0, "zoom": 1, "panX": 0, "panY": 0},
  "background": "#0f1b24", "light": 1.2, "azimuth": -38, "elevation": -35, "shadows": false
}
```

```json
[{
  "id": "fedcba9876543210fedcba9876543210", "target": "0123456789abcdef0123456789abcdef",
  "source": "cpu.load", "property": "spin y", "in_low": 0, "in_high": 100,
  "out_low": 10, "out_high": 120, "smooth": 0.8, "fallback": null, "color": "#ff6d5a"
}]
```

## Contrôles à l’ouverture

Atelier vérifie l’archive entière avant de remplacer la scène ouverte.

- Un `formatVersion` supérieur à 2 ou un `minAtelier` plus récent que l’application affiche « Version .atelier incompatible ». Toute autre erreur affiche « Archive .atelier invalide ou incomplète », ou la limite dépassée.
- Les modèles suivent les règles de l’import : glTF 2.0, triangles, aucune URI, et les seules extensions `KHR_materials_unlit`, `KHR_texture_transform` et `KHR_materials_emissive_strength`.
- La scène compte deux millions de triangles au maximum, copies comprises. Une image ajoutée compte 16 mégapixels au maximum, et l’ensemble 32.
- Les empreintes détectent un fichier abîmé. Elles ne prouvent ni l’auteur ni les droits de partage.

La qualité, la position et l’état de lecture restent sur l’ordinateur. Ils ne sont jamais écrits dans le projet.

## Évolution

Un lecteur v2 refuse tout champ, type, mesure ou propriété inconnu. Un ajout demande donc un nouveau `minAtelier`, et un changement de structure un nouveau `formatVersion`. Un projet v1 s’ouvre dans le Studio et s’enregistre sous un nouveau fichier v2.

`tests/test_language.py` compare les tableaux de cette page au code et valide l’exemple.
