# Guide de Conky Atelier

Ce guide décrit la version 1.13.1. Les fonctions marquées **1.3** manquent dans la 1.2.8 et les versions plus anciennes. [English](guide.md)

- [Choisir et régler un thème](#choisir-et-régler-un-thème)
- [Partir d’un modèle de la galerie](#partir-dun-modèle-de-la-galerie)
- [Créer un tableau de bord](#créer-un-tableau-de-bord)
- [Composer dans le Studio 2D](#composer-dans-le-studio-2d--19)
- [Créer une scène dans le Studio 3D](#créer-une-scène-dans-le-studio-3d)
- [Animer la scène](#animer-la-scène--13)
- [Relier la scène à l’ordinateur](#relier-la-scène-à-lordinateur--13)
- [Afficher la scène sur le bureau](#afficher-la-scène-sur-le-bureau--13)
- [Enregistrer et partager](#enregistrer-et-partager)
- [Résoudre un problème](#résoudre-un-problème)

Pour un premier essai, suivez plutôt le [tutoriel du ventilateur](tutoriel-ventilateur.md).

## Choisir et régler un thème

Au premier lancement, la fenêtre **Bienvenue** propose six modèles (1.13). Cliquez sur l’un d’eux : il s’affiche aussitôt sur le bureau. Essayez-en autant que vous voulez, la bibliothèque ne garde que le dernier. **Accorder les couleurs à mon fond d’écran** repeint le modèle, sauf **Cerisiers** et **Feu de camp**, qui sont des dessins. Un bouton remet le thème d’origine. **Terminé** ferme cette fenêtre pour de bon : elle ne revient pas aux lancements suivants.

1. Ouvrez Conky Atelier depuis le menu des applications. Fermer la fenêtre laisse le gestionnaire actif dans le panneau, près de l’horloge. GNOME n’a pas cette zone : rouvrez Atelier depuis le menu, et arrêtez-le avec **Réglages → Quitter le gestionnaire** (1.13).
2. À gauche, **Créer** propose les quatre façons de commencer, et **Mes thèmes** contient votre bibliothèque. Un point vert signale le thème affiché. Le champ de recherche filtre la liste (1.9.0).
3. Sélectionnez un thème, puis **Activer**, ou double-cliquez dessus. Un clic droit donne les autres actions. Le nouveau thème remplace celui qui est affiché. En cas d’échec, Atelier tente de rétablir le bureau précédent.
4. **Personnaliser** règle les couleurs, la police, la taille et les sections des cinq thèmes classiques et de Reactor 3D. Pour une scène du Studio, ce bouton règle la qualité, et **Modifier dans le Studio** rouvre la scène (1.5.3). Cliquez ensuite sur **Activer** dans le Studio pour remplacer celle du bureau.
5. **Options → Placer sur le bureau…** choisit un coin et des marges, ou permet de déplacer le thème à la souris. Avec plusieurs écrans, il choisit aussi [celui du thème](#choisir-lécran-dun-thème--113).

**Retirer du bureau** arrête un thème et le garde dans la bibliothèque.

**Profils** enregistre un bureau complet : thèmes actifs, positions et réglages. **Enregistrer le bureau sous…** crée un profil. Un astérisque signale un bureau différent du profil. **Actualiser le profil actuel** garde vos changements.

**Réglages** contient la langue, les thèmes lancés à l’ouverture de session et le profil à utiliser au branchement ou au débranchement du chargeur.

**Importer** accepte un dossier de thème Conky, une archive ZIP ou tar, un export ConkyForge, un dépôt GitHub public, un modèle 3D ou un projet `.atelier`. Un thème Conky peut exécuter des commandes avec vos droits. N’importez que des sources de confiance.

## Partir d’un modèle de la galerie

**Choisir un modèle…**, dans la fenêtre principale, ou **Fichier → Galerie…**, dans le Studio, propose 36 modèles : douze depuis la 1.4.0, treize ajoutés dans la 1.6.0, dix dans la 1.8.0 et un dans la 1.11.0. L’aperçu est animé et utilise les mesures de votre ordinateur.

1. Cherchez un modèle, ou filtrez avec **2D** et **3D**. Essayez `anime`, `pixel`, `shader` ou `windows`.
2. Cliquez sur **Activer sur le bureau**, ou sur **Modifier dans le Studio** pour l’adapter.

| Modèle | Type | Contenu |
|---|---|---|
| **Minimal** | 2D | Heure, date et trois valeurs |
| **Aiguilles** | 2D | Compteurs de voiture |
| **Terminal** | 2D | Texte vert, barres et programmes actifs |
| **Barre latérale** | 2D | Tout l’ordinateur dans une colonne |
| **Flux** | 2D | Graphiques du réseau et des disques |
| **Verre** | 2D | Cartes translucides |
| **Style XP** | 2D | Colline verte, menu Démarrer et Poste de travail |
| **Style Windows 7** | 2D | Menu Démarrer, fenêtre de verre et gadgets |
| **Style 95** | 2D | Menu Démarrer gris, sous-menu et moniteur système |
| **Style Windows 11** | 2D | Menu Démarrer centré, widgets et réglages rapides |
| **Gel** | 2D | Fines rayures et barres en gel |
| **Console de poche** | 2D | Écran à cristaux liquides |
| **Anneaux** | 2D | Cinq anneaux autour de l’heure |
| **Néon** | 2D | Cercles lumineux sur un coucher de soleil |
| **Égaliseur** | 2D | Une colonne par processeur |
| **Liquide** | 2D | Cuves qui se remplissent |
| **Cockpit** | 2D | Cadrans et graduations |
| **Matin** | 2D | Horloge de gare, météo et musique |
| **Quête en pixels** | 2D | Pixel art : héros, cœurs de batterie, monstre du processeur |
| **Ville en pixels** | 2D | Pixel art : néons, chat et pluie |
| **Carte du système** | 2D | Pixel art : logo de votre distribution et fiche de l’ordinateur |
| **Feu de camp** | 2D | Pixel art : le feu grandit avec le processeur |
| **Ciel d’été** | 2D | Anime : nuages, champs et météo |
| **Cerisiers** | 2D | Anime : torii, pétales et musique |
| **Pilote** | 2D | Anime : portrait qui cligne des yeux et écrans de contrôle |
| **Aurore** | 2D | Aurore boréale, plus vive avec le processeur |
| **Hyperespace** | 2D | Étoiles, plus rapides avec le processeur |
| **Fusion** | 3D | Cœur lumineux et anneaux du processeur |
| **Planètes** | 3D | Une planète par mesure |
| **Ville** | 3D | Un immeuble par processeur, 16 au plus |
| **Turbine** | 3D | Vos ventilateurs, trois au plus, ou le processeur |
| **Cristal** | 3D | Mémoire utilisée et manque de mémoire |
| **Horlogerie** | 3D | Engrenages et heure |
| **Hélice** | 3D | Double hélice et processeur |
| **Globe** | 3D | Globe et trafic du réseau |
| **Flottant** | 2D | Heure et mesures posées sur votre fond d’écran, qui s’effacent au calme |

Dans les quatre styles Windows, le menu Démarrer affiche vos programmes les plus actifs et vos mesures. Ses dossiers et ses applications [s’ouvrent d’un clic](#agir-dun-clic--110) sur le bureau. Les fonds, les icônes et le signe des boutons Démarrer sont dessinés pour Atelier, sans fichier ni logo de Microsoft. Windows est une marque de Microsoft. Atelier n’est ni affilié à Microsoft ni approuvé par cette société.

**Carte du système** reprend le logo installé par votre distribution. Sans logo trouvé, elle montre un manchot. Les personnages et les paysages des thèmes anime et pixel art sont originaux.

Chaque modèle s’adapte : une mesure absente de votre ordinateur est retirée ou remplacée. La durée d’une image est mesurée sur votre ordinateur, dans l’aperçu. Vous pouvez utiliser, modifier et partager ces modèles librement.

### Ajouter un modèle reçu

**Ajouter un modèle…** place dans la galerie un fichier `.atelier` que vous avez reçu (1.5.0). Atelier contrôle tout le fichier et refuse un modèle sans licence de partage. L’auteur et la licence s’affichent sous l’aperçu. **Ajoutés** montre seulement ces modèles et **Retirer de la galerie** en supprime un, sans toucher à votre fichier.

Pour proposer le vôtre, consultez [Partager un modèle](modeles-communaute.md).

## Créer un tableau de bord

L’assistant compose un tableau de bord avec les mesures de votre choix (1.3.2).

1. Cliquez sur **Nouveau tableau de bord…** dans la fenêtre principale, ou dans le menu **Fichier** du Studio.
2. Choisissez une disposition : **Tuiles**, **Colonne**, **Bandeau** ou **Minimal**.
3. Choisissez les couleurs, la police et le **Style des mesures** (1.6.0), puis cochez les mesures. L’aperçu utilise celles de votre ordinateur.
4. Cliquez sur **Activer sur le bureau**, ou sur **Modifier dans le Studio** pour continuer.

Le tableau de bord s’ouvre dans l’onglet **Studio 2D**.

- **+ Bloc** ajoute une carte déjà reliée : horloge, processeur, mémoire, disque, réseau, batterie, programmes, météo ou musique. **Compact** propose les mêmes en plus petit.
- **Mesures…** ouvre la liste des mesures. Glissez une ligne sur la scène : le widget qui convient est créé et relié.
- **Couleurs** et **Police** changent toute la scène en un clic. Vos images et les matériaux d’origine des modèles ne changent pas.
- **Mon fond d’écran** (1.13.0), dans le menu **Couleurs** et dans l’assistant, accorde toute la scène à votre fond d’écran.
- **Police → Google Fonts…** (1.12.1) ouvre environ 1 800 polices libres. Cliquez sur une police pour la voir, puis sur **Utiliser cette police**.
- **Taille sur le bureau** règle la fenêtre, dont le cadre est visible dans le Studio. **Ajuster au contenu** la règle pour vous. Toutes les tailles suivent celle de l’écran, sauf la taille **Standard**.

## Composer dans le Studio 2D · 1.9

Le Studio a deux onglets. **Studio 2D** sert aux tableaux de bord : tout se place à plat, en pixels, comme sur une feuille. **Studio 3D** sert aux volumes, à la lumière et à la caméra. Vous pouvez passer de l’un à l’autre avec la même scène. La fenêtre principale ouvre directement l’un ou l’autre.

### Partir d’un élément tout prêt

**Éléments…** contient les morceaux de tous les modèles : fenêtres, menus Démarrer, barres des tâches, icônes, jauges, ciels et décors. Double-cliquez sur un élément ou glissez-le sur la scène. Il arrive avec ses textes, ses icônes et ses mesures déjà reliées.

1. Choisissez une famille, comme **Cadrans** ou **Icônes**, ou un modèle, comme **Style XP**.
2. Ajoutez un **Fond d’écran**, puis un **Menu Démarrer** et une **Barre des tâches**. Vous pouvez mélanger plusieurs modèles.
3. Modifiez chaque texte, chaque icône et chaque couleur dans le panneau de droite.

Pour réutiliser votre propre composition, sélectionnez-la, puis choisissez **Garder comme élément…** avec le clic droit. Elle apparaît dans la même fenêtre, sous **Ajoutés**.

### Placer à plat

| Action | Commande |
|---|---|
| Déplacer | Glisser. Des lignes montrent l’alignement avec les autres objets |
| Redimensionner | Poignées blanches. Un coin garde les proportions |
| Tourner | Poignée verte au-dessus du cadre |
| Choisir plusieurs objets | Ctrl + clic, ou tracer un rectangle autour d’eux depuis une zone vide |
| Placer au pixel près | Flèches du clavier, Maj + flèches pour 10 pixels, ou les champs **Depuis la gauche**, **Depuis le haut**, **Largeur** |
| Aligner, répartir | Boutons au-dessus de la scène. Un objet seul s’aligne sur la fenêtre |
| Copier, couper, coller | Ctrl+C, Ctrl+X, Ctrl+V, aussi d’une scène à l’autre |
| Grouper, dégrouper | Ctrl+G, Ctrl+Maj+G |
| Avancer, reculer dans son plan | Ctrl+Page préc., Ctrl+Page suiv. |
| Voir toutes les actions | Clic droit |

Un groupe se déplace d’un bloc. Double-cliquez sur un de ses objets pour le modifier seul.

Dans **Calques**, la première ligne est devant. Un groupe tient sur une ligne qui s’ouvre. Double-cliquez pour renommer. La case affiche ou masque, et la deuxième colonne verrouille : un clic sur la scène passe alors au travers de l’objet, ce qui est pratique pour un fond d’écran.

### Styles des cartes, des images et des textes

Une carte peut être ronde, à angles droits, **En relief** ou **En creux**, comme les fenêtres anciennes. Une image garde ses proportions, ou remplit son cadre avec **Étirer**. Un texte, une horloge, une date et un compteur ont leur propre graisse : **Normal**, **Gras**, **Italique** ou **Ombré**.

### Refaire un thème Windows

Les styles XP, Windows 7, 95 et 11 sont faits d’une centaine d’objets séparés et nommés. Ouvrez-en un avec **Modifier dans le Studio** : chaque fenêtre, chaque bouton et chaque ligne du menu Démarrer se déplace, se modifie ou se supprime. Chaque mesure porte son icône et son nom.

Un thème ajouté à la bibliothèque avec une version plus ancienne garde son dessin. Pour obtenir le nouveau, ajoutez-le de nouveau depuis la galerie.

## Créer une scène dans le Studio 3D

Cliquez sur **Studio 3D** dans la fenêtre principale. **Fichier** propose une **Nouvelle scène** et deux exemples modifiables, **Exemple Orbite** et **Exemple Ventilateur** (1.3).

### Ajouter

- Six formes : **Cube**, **Sphère**, **Cylindre**, **Anneau**, **Cône** et **Plan**.
- **Lumière** éclaire autour d’elle. Une scène en accepte six. Son repère n’apparaît pas sur le bureau.
- **Particules** ajoute un nuage de points.
- **+ Widget** ajoute un texte, une horloge, une date, un compteur, une barre, une jauge, un graphique, une carte, une horloge à aiguilles ou une image. Les widgets font toujours face à l’écran.
- **Importer GLB / glTF…** ajoute votre modèle. Vous pouvez aussi le déposer sur la fenêtre. S’il manque une texture, Atelier demande où elle se trouve.

L’horloge affiche les heures et les minutes. La date s’écrit jour/mois/année dans les deux langues.

### Placer

| Action | Commande |
|---|---|
| Choisir plusieurs objets | Ctrl + clic dans la vue ou dans **Calques** |
| Déplacer, tourner, redimensionner | **Déplacer**, **Tourner** ou **Échelle**, puis glisser une poignée |
| Avancer par pas de 5 unités, 15° ou 0,1 | **Magnétisme** |
| Orienter, déplacer, rapprocher la vue | Glisser avec le bouton droit, avec le bouton central, molette |
| Retrouver la vue initiale | **Recadrer** |
| Dupliquer, supprimer | Ctrl+D, Suppr |
| Annuler, rétablir | Ctrl+Z, Ctrl+Maj+Z ou Ctrl+Y, pour les 80 dernières modifications |
| Nouvelle scène, ouvrir | Ctrl+N, Ctrl+O |
| Enregistrer, enregistrer sous | Ctrl+S, Ctrl+Maj+S |

Dans **Calques**, la case affiche ou masque un objet. Les flèches changent l’ordre des widgets superposés. **Grouper** déplace plusieurs objets ensemble. **Aligner** leur donne la coordonnée du dernier objet choisi.

### Changer l’aspect

Le panneau de droite règle l’objet sélectionné. Cinq matériaux servent de départ : **Métal brossé**, **Chrome**, **Plastique**, **Carbone** et **Néon**. Ajustez ensuite la couleur, l’opacité, la rugosité, les reflets et l’émission, ou ajoutez une image avec **Texture…**. Sur un modèle importé, le changement porte sur tout le modèle. **Matériaux d’origine** rétablit ses couleurs.

La même liste propose cinq effets pour les formes et les modèles (1.7.0) :

| Effet | Rendu et réglages |
|---|---|
| **Verre** | Déforme ce qui se trouve derrière. La rugosité le dépolit. |
| **Cristal** | Ajoute des facettes et décompose la lumière. Mêmes réglages que le verre. |
| **Hologramme** | Surface transparente, lignes et bande lumineuse. L’émission règle son intensité. |
| **Énergie** | Filaments lumineux en mouvement. L’émission règle leur éclat. |
| **Lave** | Croûte sombre et coulées. L’émission règle la chaleur. |

La couleur et l’opacité agissent sur chacun, et les animations aussi. Hologramme, énergie et lave bougent seuls pendant la lecture. Le verre et le cristal montrent les objets 3D opaques placés derrière eux, mais pas un autre effet transparent. Les widgets s’affichent toujours par-dessus.

Les barres, les jauges, les graphiques et les horloges à aiguilles ont plusieurs dessins (1.6.0) : choisissez un style dans le panneau. **Afficher la valeur** montre ou cache le nombre au centre d’une jauge.

**Image / icône…** accepte aussi les GIF et les PNG animés (1.7.0). **Images par seconde** règle leur vitesse, la même pour toute l’animation. Au-delà de 240 images, Atelier en garde une sur deux, sur trois ou plus. Une grande animation est réduite.

**Défilement** fait avancer un texte trop long pour son cadre, au lieu de le rétrécir (1.7.0). Choisissez une vitesse : 20 se lit facilement. Un texte court reste fixe. Le titre d’un bloc **Musique** défile de cette façon.

### Polices de Google Fonts · 1.12.1

Choisissez **Police → Google Fonts…**, puis **Afficher les polices**. Google envoie la liste, puis chaque police sur laquelle vous cliquez, et voit votre adresse IP comme tout site web. Rien n’est téléchargé avant ce bouton.

- Une police déjà vue s’ouvre sans connexion.
- Le projet garde sa propre copie, avec le nom des auteurs et la licence. La personne qui le reçoit ne télécharge rien.
- La police s’applique à toute la scène. Les cinq polices habituelles restent dans le même menu.
- Un fichier de police est limité à 4 Mio, ce qui écarte certaines polices asiatiques.

### Couleurs de votre fond d’écran · 1.13

Choisissez **Couleurs → Mon fond d’écran**. Atelier lit l’image de votre bureau et en tire un fond, une couleur de carte, deux couleurs de texte et quatre accents. Un fond d’écran clair donne une palette claire. Les couleurs sont ajustées pour que les textes restent lisibles.

- **D’après une image…** fait de même avec l’image de votre choix.
- Cinnamon, GNOME, KDE, MATE et Xfce indiquent leur fond d’écran. Ailleurs, et avec le Flatpak d’essai, Atelier vous demande de choisir l’image.
- L’image n’est ni modifiée, ni envoyée, ni copiée dans le projet. Seules les couleurs y sont écrites.
- Les couleurs ne suivent pas un changement de fond d’écran : cliquez de nouveau. Avec un diaporama, Atelier utilise la première image.
- **Annuler** rend les couleurs précédentes en une fois.

### Fonds animés par un shader · 1.8

Un shader est un petit programme que la carte graphique exécute pour chaque pixel. **+ Widget → Shader** ajoute une image animée calculée ainsi. Choisissez son dessin dans la liste des styles : **Aurore**, **Nuages**, **Étoiles**, **Pluie**, **Neige**, **Pétales**, **Vagues**, **Feu** ou **Plasma**.

- **Valeur** règle l’intensité. Elle peut suivre une mesure : le feu grandit quand le processeur travaille.
- **Pixels, lignes** dessine le shader en pixel art, avec ce nombre de gros pixels de haut en bas. Le mouvement passe alors à 12 images par seconde. **Non** rend le dessin lisse.
- **Nuages**, **Vagues** et **Plasma** couvrent ce qui se trouve dessous. Les autres sont transparents et se posent sur une image.

Une scène accepte quatre shaders. Vous ne pouvez pas ajouter votre propre code : un projet reçu ne peut donc pas en exécuter.

Pour une scène en pixel art, choisissez aussi la police **Pixel** et les styles **Pixel** ou **Cœurs** des barres, jauges, graphiques et horloges.

Les mouvements de cette section se voient pendant la lecture et sur le bureau. Avec la qualité **Image fixe**, l’animation montre sa première image et le texte s’affiche en entier.

Pour une ombre, cochez **Ombres de la scène** et **Projeter une ombre**, puis ajoutez une surface qui la reçoit. En bas du panneau, réglez le fond, l’éclairage et la caméra.

## Animer la scène · 1.3

Sélectionnez un objet, puis **+ Animation**.

| Animation | Effet et réglages |
|---|---|
| **Rotation** | L’objet tourne sur son axe. Vitesse en tours par minute, négative pour changer de sens. |
| **Pulsation** | L’objet grossit et rétrécit. Amplitude et cycles par minute. |
| **Flottement** | L’objet monte et descend. Hauteur et cycles par minute. |
| **Orbite** | L’objet tourne autour d’un centre. Axe, rayon, vitesse et centre. |
| **Changement de couleur** | Aller-retour vers une seconde couleur. Durée. |
| **Respiration lumineuse** | La lumière émise varie. Minimum, maximum et durée. |
| **Redimensionnement** | Aller-retour entre deux tailles. Durée. |
| **Apparition** | L’opacité augmente, une seule fois par défaut. Durée. |
| **Images clés** | L’objet passe par les poses que vous choisissez (1.7.0). |

**Répétitions** à **Sans fin** ne s’arrête jamais. Le Studio propose seulement les animations possibles pour l’objet, et plusieurs peuvent s’ajouter. **Changement de couleur** et **Respiration lumineuse** désactivent les matériaux d’origine d’un modèle.

### Images clés · 1.7

1. Choisissez **+ Animation → Images clés**. L’animation proposée monte l’objet puis le ramène.
2. Choisissez une image clé dans la liste. La scène se met en pause sur ce moment.
3. Réglez sa position, sa rotation, sa taille, son opacité ou sa teinte. Ces valeurs s’ajoutent à la pose de l’objet. **Moment** place l’image clé dans la durée.
4. Le bouton « + » en ajoute une, jusqu’à 12. Le bouton « × » retire celle qui est affichée. **Lire** relance le mouvement.

### Sens, allure et synchronisation · 1.7

- **Sens** joue l’animation normalement, à l’envers ou en aller-retour.
- **Allure** change le rythme : régulière, accélère, ralentit, fluide, dépasse ou rebondit.
- **Départ après** retarde l’animation. L’objet attend dans sa pose de départ.
- **Synchroniser la sélection** donne l’animation affichée à tous les objets sélectionnés, à la place d’une animation du même type. Elles suivent la même horloge, et un réglage modifié change pour tous. **Décalage** les fait partir l’un après l’autre, dans l’ordre des calques. Chaque objet garde son propre **Départ après**. **Rendre indépendante** détache l’objet affiché.

**Lire** et **Pause** pilotent toute la scène. **Arrêter** revient à la pose d’édition, celle qui est enregistrée.

## Relier la scène à l’ordinateur · 1.3

Le panneau de droite n’ouvre que les réglages utilisés (1.12). Un titre comme **Position et taille** ou **Estompe** s’ouvre et se referme d’un clic, et montre un résumé quand il est fermé. Votre choix vaut pour les objets suivants. **Plage et lissage** contient les réglages fins d’une liaison.

Sélectionnez un objet, choisissez **+ Liaison**, puis une mesure. La liste affiche les valeurs de votre ordinateur en direct. Tapez un mot, comme « disque », pour la réduire.

| Domaine | Mesures |
|---|---|
| Processeur | Charge et fréquence, au total ou par processeur, température, puissance (1.12.1), charge moyenne |
| Mémoire | Part utilisée, espace disponible, cache, mémoire d’échange |
| Disques | Espace par dossier monté, lecture, écriture et activité par disque |
| Réseau | Réception et envoi par interface, total depuis le démarrage, signal Wi-Fi, adresse IP privée et publique |
| Carte graphique | Charge, température, mémoire, fréquence, puissance et ventilateur, selon le pilote |
| Batterie | Charge, autonomie, puissance, en charge ou non |
| Sondes | Chaque température, ventilateur et tension que Linux déclare |
| Programmes et système | Programmes les plus actifs ou les plus gros en mémoire, services en échec, mises à jour disponibles, versions |
| Météo (1.6.0) | Température, ressenti, minimum et maximum du jour, humidité, risque de pluie, vent, état du ciel |
| Musique (1.6.0) | Titre, artiste et avancement du morceau |
| Temps | Heure, minute, seconde, jour du mois, durée de fonctionnement |

Une ligne qui s’ouvre contient les éléments de votre ordinateur, comme un disque ou une sonde. La ligne elle-même suit tout l’ordinateur ou choisit pour vous : la sonde la plus chaude, le ventilateur le plus rapide, l’interface connectée à Internet.

**Mises à jour disponibles** (1.5.2) compte les paquets que `apt` mettrait à jour, d’après la dernière liste téléchargée par votre système. Atelier ne télécharge et n’installe rien. La mesure est indisponible sans `apt`.

**Météo** demande une ville, dans **Réglages** ou dans l’assistant. Atelier envoie alors à [Open-Meteo](https://open-meteo.com/) le nom que vous cherchez, puis la position de la ville à un kilomètre près, une fois par demi-heure tant qu’une scène affiche la météo. Comme tout site, ce service voit votre adresse IP. Sans ville, rien n’est envoyé. La ville reste sur votre ordinateur et n’est jamais écrite dans un projet partagé.

**Adresse IP publique** (1.12.1) est donnée par un service sur Internet. Atelier demande d’abord votre accord, et vous pouvez le retirer dans **Réglages**. [D’où viennent les mesures](capteurs.md) donne la source de chaque mesure pour AMD, Intel et NVIDIA, et les raisons d’une absence.

**Musique** suit les lecteurs qui utilisent MPRIS, comme la plupart des lecteurs et des navigateurs. Atelier lit le titre en cours, sans rien enregistrer.

Une mesure peut piloter la rotation, l’angle, la position, la taille, l’opacité, l’émission, l’intensité, la couleur ou la valeur affichée. Un objet **Texte** peut aussi afficher un nom de programme, une adresse IP ou la version du système.

- **Entrée min.** et **Entrée max.** délimitent la mesure. **Sortie min.** et **Sortie max.** donnent le résultat à ces deux extrémités. Inversez les sorties pour inverser l’effet.
- Avec la propriété **Couleur**, l’objet garde sa couleur sous l’entrée minimale et prend la **2e couleur** à partir de l’entrée maximale.
- **Lissage** adoucit les changements. À 0, ils sont immédiats.
- **Simuler** remplace les mesures par le curseur, pour essayer sans charger l’ordinateur. Le bureau utilise toujours les vraies mesures.
- **Indisponible** signale un capteur absent. Un compteur ou une jauge affiche alors un tiret, et les autres propriétés gardent leur valeur d’édition. **Valeur de repli si indisponible** permet d’en choisir une autre.

Les jauges et les barres se remplissent de 0 à 100. Pour une mesure plus grande, comme une fréquence, choisissez une sortie de 0 à 100. Un graphique relié affiche les 24 dernières secondes. Les mesures sont lues chaque seconde sur secteur et toutes les trois secondes sur batterie.

Sans liaison, les jauges, barres, compteurs et graphiques affichent les valeurs que vous saisissez.

## Plans et estompe · 1.11

### Ranger en trois plans

**Calques** contient trois plans : **Premier plan**, **Plan moyen** et **Arrière-plan**. Glissez une ligne sur un plan pour l’y ranger, ou choisissez **Plan** avec le clic droit. Les objets ajoutés vont dans **Plan moyen**, et les modèles de la galerie sont déjà rangés.

- La case d’un plan montre ou masque tout ce qu’il contient. Sa deuxième colonne le verrouille, sans changer le verrou de chaque objet.
- Cliquez sur le nom d’un plan pour régler son estompe ou pour **Sélectionner ses objets**.
- Un groupe reste entier dans un seul plan. Les objets 3D restent derrière les objets 2D de tous les plans.

### Estomper

Le panneau **Estompe** agit sur ce qui est choisi : un objet, un groupe, un plan, ou tout le thème quand rien n’est sélectionné.

| Réglage | Effet |
|---|---|
| **Opacité** | Rend l’ensemble transparent, comme une seule image |
| **Flou** | Adoucit un décor pour que les mesures ressortent |
| **Bords fondus** | Les bords disparaissent peu à peu, tout autour ou du côté choisi |
| **Fond** | Dans l’onglet **Scène**. À 0 %, seuls les objets restent sur votre fond d’écran |

Un objet 3D ne prend que l’opacité.

### Règles d’estompe

Cliquez sur **+ Règle**, puis choisissez une condition toute prête : **Aucune lecture en cours**, **Le processeur est calme**, **La nuit, de 22 h à 7 h**… ou **Une autre mesure…**. Réglez le seuil, l’opacité et l’attente. L’objet revient aussitôt que la condition cesse. Dans le Studio, l’effet se voit pendant la lecture.

Un objet presque invisible ne reçoit plus les clics. Le modèle **Flottant**, dans la galerie, réunit ces réglages.

### Sur le bureau

- La transparence demande un bureau avec effets, comme Cinnamon, GNOME ou KDE. Sans eux, la couleur de fond remplace le bureau.
- Les thèmes s’adaptent à Cinnamon, GNOME, KDE, Xfce et MATE (1.12). Sur KDE, un thème Conky classique se cache avec « Afficher le bureau », contrairement aux thèmes du Studio.
- Le flou porte sur le contenu du thème, pas sur votre fond d’écran ni vos icônes.
- **Personnaliser… → Opacité du thème** estompe un thème du Studio sans modifier son projet.
- Une scène qui utilise ces réglages demande la 1.11.0.

## Afficher la scène sur le bureau · 1.3

**Tester sur le bureau** ouvre un aperçu temporaire, sans toucher à votre thème. **Échap** ramène au Studio.

**Activer** remplace le thème affiché. Atelier copie la scène dans la bibliothèque, même si le projet n’est pas enregistré. Activez de nouveau après une modification pour mettre à jour cette copie. La scène s’affiche en haut à droite et laisse passer les clics, sauf sur ses [boutons](#agir-dun-clic--110). Placez-la, renommez-la ou ajoutez-la à un profil comme un autre thème.

**Qualité sur le bureau** se règle dans le Studio ou plus tard avec **Personnaliser**.

| Qualité | Images par seconde | Ombres | Conseillée jusqu’à |
|---|---:|---|---:|
| **Image fixe** | 0 | Oui | 2 000 000 triangles |
| **Économique** | 10 | Non | 2 000 000 triangles |
| **Équilibré** | 24 | Oui | 500 000 triangles |
| **Fluide** | 30 | Oui | 350 000 triangles |
| **Ultra** | 60 | Oui | 150 000 triangles |

Ce choix reste sur votre ordinateur et ne modifie pas le projet. Sur batterie, l’animation est limitée à 10 images/s. Elle s’arrête quand une application en plein écran couvre la scène, sauf dans une session Wayland. Si l’ordinateur est trop lent pour la qualité choisie, Atelier propose une qualité plus légère. Voir les [mesures de performance](performances-1.2.10.md).

### Choisir l’écran d’un thème · 1.13

Sélectionnez une scène du Studio ou Reactor 3D dans **Mes thèmes**, puis **Options → Placer sur le bureau…**. La liste **Écran** nomme chaque écran branché, avec sa taille.

- **Écran principal** suit le réglage de votre bureau, même si vous changez d’écran principal.
- Si l’écran choisi est débranché, le thème passe sur l’écran principal. Il revient quand vous rebranchez l’écran, même sur une autre prise si l’écran donne son nom.
- Le coin et les marges se comptent depuis l’écran choisi. La taille du thème suit aussi cet écran, sauf la taille **Standard**.
- Faire glisser le thème sur un autre écran avec **Déplacer à la souris sur le bureau…** choisit cet écran.
- Ce choix reste sur votre ordinateur et dans vos profils. Il ne part pas dans un projet partagé.
- Un thème Conky classique utilise sa propre configuration : la liste n’apparaît pas.

## Agir d’un clic · 1.10

Un objet peut servir de bouton sur le bureau. Sélectionnez-le dans le Studio, puis ouvrez **Au clic**, en bas de l’onglet **Sélection**, ou **Au clic** dans le menu du clic droit.

| Choix | Effet |
|---|---|
| Application habituelle | Ouvre le navigateur, la messagerie, le terminal, la calculatrice, les paramètres… de chaque ordinateur |
| Dossier | Ouvre Documents, Images, Musique, Téléchargements, la corbeille… |
| Musique | Lecture ou pause, morceau précédent ou suivant, dans le lecteur en cours |
| Son | Plus fort, moins fort, couper |
| Session | Verrouille l’écran, ou propose de fermer la session ou d’arrêter. Atelier demande toujours confirmation, puis votre bureau affiche sa propre fenêtre |
| Application installée… | Ouvre une application précise, à choisir dans la liste |

**Éléments… → Boutons** contient ces boutons tout prêts, avec leur icône. Le menu Démarrer, les icônes et la barre des tâches des styles XP, Windows 7, 95 et 11 les utilisent déjà, comme les blocs **Musique**. Certaines lignes, comme **Aide**, restent un simple dessin.

- Seuls les boutons prennent le clic. Partout ailleurs, il atteint vos icônes et le menu de votre bureau, comme avant.
- Rien ne s’ouvre pendant que vous travaillez dans le Studio. **Tester sur le bureau** ne réagit pas non plus : activez la scène.
- Un projet ne peut contenir ni commande, ni script, ni adresse Web. La liste ci-dessus est complète. **Détails du projet** montre ce que ses boutons peuvent faire.
- **Personnaliser… → Réagir aux clics** désactive tous les boutons d’un thème.
- Une scène avec un bouton, dont le bloc **Musique**, demande la 1.10.0. Avec le Flatpak d’essai, seule la musique répond.

## Enregistrer et partager

**Enregistrer** crée un fichier `.atelier` avec la scène, ses modèles, ses images, ses animations et ses liaisons. **Enregistrer sous…** et **Dupliquer le projet…** créent un projet distinct.

Pour partager, choisissez **Exporter en .atelier**. Indiquez l’auteur, la version et la licence, puis confirmez vos droits sur les modèles et les images.

Sur l’autre ordinateur, ouvrez le fichier par double-clic, par glisser-déposer ou avec **Importer → Projet Atelier…**. Une scène s’ouvre dans le Studio, prête à modifier ou à activer. Elle utilise les mesures de ce nouvel ordinateur.

Un projet animé ou relié au système demande la 1.2.9 ou une version plus récente. Une scène fixe s’ouvre dès la 1.2.8. Les mesures ajoutées dans la 1.3.1 demandent cette version. Une scène avec une carte, une autre police ou une autre taille demande la 1.3.2.

Le projet partagé contient le nom des mesures et des éléments choisis, comme un disque ou un dossier, mais pas leurs valeurs. Sur un autre ordinateur, un élément absent est **Indisponible** : choisissez-en un autre.

### Modèles 3D

**Modèles 3D** affiche un seul modèle avec sa vue et lit ses animations intégrées. **Ajouter à la bibliothèque** en garde une copie. **Modifier dans le Studio** crée une scène à partir du modèle. Un projet d’un seul modèle, de format v1, s’ouvre dans cette fenêtre. Le Studio le lit aussi et enregistre une nouvelle copie.

### Limites d’une scène

- 200 objets, dont 6 lumières. Au-delà de 64, le projet demande la 1.9.0.
- 64 animations et 64 liaisons.
- 96 modèles et images différents, 128 Mio au total. Au-delà de 24, le projet demande la 1.9.0.
- Deux millions de triangles, copies comprises.
- 16 mégapixels par image ajoutée et 32 au total.

Les modèles doivent être au format glTF 2.0, avec des triangles et des textures PNG ou JPEG. Exportez-les sans compression Draco ni Meshopt.

## Résoudre un problème

| Message ou symptôme | Que faire |
|---|---|
| Version .atelier incompatible | Le projet vient d’une version plus récente. Mettez Conky Atelier à jour. |
| Archive .atelier invalide ou incomplète | Le fichier est abîmé. Demandez une nouvelle copie. Une version antérieure à la 1.9.0 affiche aussi ce message pour un projet de plus de 24 images. |
| Extensions obligatoires incompatibles | Exportez de nouveau le modèle, sans compression ni extension propre au logiciel. |
| Certains effets peuvent différer | Le modèle utilise des effets glTF ignorés par Atelier. Il reste utilisable. |
| Les animations d’un modèle ne bougent pas dans le Studio | C’est normal. Ajoutez une animation du Studio à la place. |
| **Indisponible** sur une mesure | Votre ordinateur ne la fournit pas, ou son pilote la réserve à l’administrateur. Voir [d’où viennent les mesures](capteurs.md). Choisissez une valeur de repli ou une autre mesure. |
| Le thème 3D n’a pas pu démarrer | Le détail suit le message. Essayez une qualité plus légère et vérifiez votre pilote graphique. |
| La scène ralentit | Baissez la qualité, puis retirez des ombres, des particules, des lumières ou des modèles détaillés. |
| Une scène n’apparaît pas après une mise à jour | Quittez le gestionnaire depuis son icône du panneau, puis relancez-le. |

Le [format des fichiers `.atelier`](format-atelier-v2.md) est documenté pour les développeurs.
