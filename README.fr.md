# Conky Atelier

Des tableaux de bord animés pour votre bureau Linux : heure, météo, musique et mesures du système, en 2D ou en 3D. Choisissez un modèle ou composez le vôtre, sans programmer. [English](README.md)

**[Télécharger la version 1.13.1](https://github.com/MaarekXL/conky-atelier/releases/latest)** · [Guide](docs/guide.fr.md) · [Signaler un problème](https://github.com/MaarekXL/conky-atelier/issues)

![Choisir un modèle, l’accorder au fond d’écran, puis changer les couleurs et la police dans le Studio](docs/images/demo-fr.webp)

Filmé sans coupure sur un bureau virtuel.

| ![Cerisiers](atelier/examples/gallery/fr-Cherry%20trees.jpg) | ![Anneaux](atelier/examples/gallery/fr-Rings.jpg) | ![Feu de camp](atelier/examples/gallery/fr-Campfire.jpg) |
|:---:|:---:|:---:|
| Cerisiers | Anneaux | Feu de camp |
| ![Planètes](atelier/examples/gallery/fr-Planets.jpg) | ![Verre](atelier/examples/gallery/fr-Glass.jpg) | ![Hyperespace](atelier/examples/gallery/fr-Hyperspace.jpg) |
| Planètes | Verre | Hyperespace |
| ![Égaliseur](atelier/examples/gallery/fr-Equalizer.jpg) | ![Cristal](atelier/examples/gallery/fr-Crystal.jpg) | ![Ciel d’été](atelier/examples/gallery/fr-Summer%20sky.jpg) |
| Égaliseur | Cristal | Ciel d’été |

Neuf des 36 modèles de la galerie, avec des valeurs d’exemple.

## Installation

| Votre système | Paquet |
|---|---|
| Debian 13, Ubuntu 26.04 | [Paquet Debian](#paquet-debian) |
| Ubuntu 24.04, Linux Mint 22 et autres | [Flatpak](#flatpak) |

Cinnamon sous X11 est le bureau de référence. GNOME, KDE Plasma, Xfce et MATE ont été essayés dans des machines virtuelles. La prise en charge de Wayland est expérimentale. Voir la [page de compatibilité](docs/compatibilite.md).

### Paquet Debian

Téléchargez le [paquet Debian](packages/conky-atelier_1.13.1-1_all.deb), puis exécutez cette commande depuis le dossier de téléchargement.

```sh
sudo apt install ./conky-atelier_1.13.1-1_all.deb
```

### Flatpak

Cette commande installe Atelier depuis son [dépôt Flatpak](https://maarekxl.github.io/flatpak/). La première installation télécharge aussi l’environnement KDE depuis Flathub, soit plus d’un Go.

```sh
flatpak install --user https://maarekxl.github.io/flatpak/conky-atelier.flatpakref
```

Les versions suivantes arrivent avec `flatpak update`. Un Flatpak installé depuis un fichier téléchargé doit d’abord être [retiré](https://maarekxl.github.io/flatpak/) ; vos thèmes sont conservés.

Le Flatpak ne peut pas lire les programmes les plus actifs, les services en échec ni les mises à jour disponibles. Ses boutons sur le bureau ne pilotent que la musique. Il a été essayé sur Ubuntu 24.04 et Linux Mint 22 dans des conteneurs, pas encore sur de vrais bureaux.

### Premier lancement

Ouvrez **Conky Atelier** depuis le menu des applications. Le gestionnaire démarre aussi à l’ouverture de session et reste accessible depuis son icône dans le panneau. Au premier lancement, il ajoute six thèmes officiels à la bibliothèque et propose six modèles à essayer d’un clic. **Réglages → Langue** permet de choisir le français, l’anglais ou la langue du système.

En cas de mise à jour, quittez le gestionnaire depuis son icône puis relancez-le. La mise à jour conserve les imports, les placements et la sélection de démarrage. Le tableau de bord 1.1.1 d’origine devient Canopée. Si vous avez modifié ses scripts ou sa configuration, il reste dans la bibliothèque à côté des six thèmes officiels.

## Ce que vous pouvez faire

![Studio 2D avec le modèle Néon](docs/images/studio-2d-fr.jpg)

- **Partir d’un modèle.** Chacun s’adapte à votre ordinateur, et vous pouvez ajouter des [modèles d’autres personnes](docs/modeles-communaute.md).
- **Composer dans le Studio 2D**, avec des éléments prêts à poser, des calques et des groupes, ou utilisez **Nouveau tableau de bord…** pour tout régler dans une seule fenêtre.
- **Afficher toute mesure :** processeur, mémoire, disques, sondes, batterie, réseau, météo, musique, ou un seul disque ou ventilateur.
- **Animer sans programmer,** avec des images clés, neuf fonds animés et cinq effets 3D.
- **Accorder au bureau :** couleurs de votre fond d’écran, environ 1 800 polices de Google Fonts et l’écran de votre choix.
- **Placer des boutons sur le bureau** pour les applications, les dossiers, la musique, le son et la session.
- **Estomper un élément** selon l’heure, la musique ou la charge du processeur.

Atelier ne contacte aucun service de météo, de polices ou d’adresse publique avant votre demande. Les [notes de version](https://github.com/MaarekXL/conky-atelier/releases) donnent les changements de chaque version.

## Studio 3D

![Studio 3D avec le modèle Planètes](docs/images/studio-3d-fr.jpg)

Choisissez **Studio 3D** pour modifier la planète de démonstration ou **Fichier → Nouvelle scène** pour partir de zéro. Ajoutez des formes, des fichiers GLB ou glTF, des lumières et des widgets. Placez-les à la souris et changez leurs matériaux. **Tester sur le bureau** ouvre un aperçu temporaire. **Échap** ramène au Studio.

Le [guide](docs/guide.fr.md) explique le Studio pas à pas, donne les raccourcis et aide à résoudre les problèmes courants.

Vous pouvez aussi partir de l’exemple du ventilateur et suivre son [tutoriel](docs/tutoriel-ventilateur.md).

## Projets portables

Dans **Modèles 3D**, ouvrez un modèle, réglez le cadrage et choisissez **Exporter en .atelier**. Renseignez l’auteur, la version et la licence, puis confirmez vos droits de partage. Le fichier contient le modèle, ses textures, la caméra et une miniature.

Sur un autre poste, ouvrez le fichier par double-clic, par glisser-déposer ou via **Importer → Projet Atelier…**. Consultez **Détails du projet** et choisissez **Ajouter à la bibliothèque**. En cas de doublon, vous pouvez garder une copie, mettre à jour le projet existant ou annuler. La [version 1 du format](docs/format-atelier-v1.md) contient un modèle. La [version 2](docs/format-atelier-v2.md) contient une scène du Studio. Le bureau actif reste inchangé.

## Modèles 3D

1. Choisissez **Importer → Modèle 3D (GLB, glTF)…** ou déposez un fichier local sur la fenêtre principale. Le bouton **Modèles 3D** ouvre aussi la bibliothèque.
2. Pour un glTF, conservez les fichiers binaires et les textures PNG ou JPEG à côté du modèle ou dans ses sous-dossiers. Si une ressource manque, sélectionnez-la dans la boîte de dialogue. Vous pouvez annuler sans ajouter le modèle.
3. Faites glisser avec le bouton gauche pour tourner autour du modèle ou avec le bouton droit pour déplacer la vue. Utilisez la molette ou les boutons **−** et **+** pour zoomer. **Recadrer** ou un double-clic rétablit la vue initiale.
4. Cliquez sur **Ajouter à la bibliothèque**. Atelier regroupe la géométrie et les textures dans un GLB autonome sous `$XDG_DATA_HOME/conky-atelier/models` (par défaut `~/.local/share/conky-atelier/models`). Les doublons sont numérotés. La suppression porte uniquement sur la copie locale.

L’aperçu indique le poids du fichier et de ses ressources, le nombre de triangles des maillages et les animations déclarées. L’import conserve le thème actif. Choisissez **Modifier dans le Studio** pour composer une scène à partir du modèle et du cadrage courant.

Utilisez des fichiers de confiance. La visionneuse s’exécute dans un processus distinct avec vos droits. L’import accepte les maillages triangulés glTF 2.0, les ressources intégrées et les chemins relatifs locaux. Les URL distantes et les extensions obligatoires inconnues sont refusées. Pour les fichiers compressés avec Draco ou Meshopt, exportez une version sans compression. Les plafonds initiaux sont de 128 Mio, deux millions de triangles et 32 mégapixels de textures cumulés.

Pour essayer l’import depuis le dépôt, `./harness fixtures` génère une turbine animée, un logo et deux exemples glTF, dont un avec une texture à retrouver.

## Reactor 3D

Choisissez **Reactor 3D → Activer**. Les trois anneaux accélèrent et le noyau lumineux réagit à la charge CPU. Le tableau de bord affiche aussi l’heure, l’historique du processeur, la mémoire et le niveau de batterie lorsqu’il est disponible.

Dans **Personnaliser**, choisissez les couleurs, la police, la taille et l’opacité. Vous pouvez masquer les particules, choisir une image fixe ou régler la cadence de 10 à 60 images par seconde. La cadence par défaut est de 24 images/s, limitée à 10 sur batterie. Les intervalles en secondes règlent la collecte des mesures. L’aperçu est une image fixe avec des données d’exemple.

Le rendu Qt Quick 3D nécessite un pilote graphique compatible. Le gestionnaire attend la première image du processus 3D avant de valider l’activation. Les profils et le placement fonctionnent comme pour les thèmes classiques. La mise à jour conserve votre thème actuel. La scène intégrée se trouve dans `atelier/Reactor.qml` et utilise les mesures locales de Linux.

## Personnaliser un thème classique

Choisissez **Canopée** (cadran vert), **Boréal** (aiguilles), **Solaire** (fond clair), **Nébuleuse** (anneaux) ou **Carbone** (terminal). Cliquez sur **Personnaliser** pour régler les trois couleurs, la police, la taille, l’opacité du fond et les intervalles sur secteur et sur batterie. Cochez les sections à afficher. Le panneau se redimensionne automatiquement.

L’aperçu utilise le moteur Cairo du tableau de bord avec des données d’exemple. **Enregistrer** applique les réglages au thème actif ou les conserve pour sa prochaine activation. Dans la bibliothèque ou depuis l’icône du panneau, **Activer** remplace les thèmes affichés par le thème choisi. En cas d’échec, Atelier tente de rétablir le bureau précédent. Les thèmes tiers conservent leurs propres réglages et leur image d’aperçu.

## Profils de bureau

**Profils** permet de passer du bureau initial à **Nomade** (horloge et batterie) ou à **Présentation** (aucun thème). Les profils sont également accessibles depuis l’icône du panneau. Les noms initiaux dépendent de la langue au premier lancement.

1. Activez le thème voulu et placez ses composants via **Options → Placer sur le bureau**.
2. Choisissez **Profils → Enregistrer le bureau sous…**. Le profil mémorise les thèmes actifs, leurs positions et les réglages des thèmes officiels.
3. Un astérisque indique que le bureau diffère du profil enregistré. Utilisez **Actualiser le profil actuel** avant de changer de profil pour conserver les modifications dans ce profil.

Dans **Réglages**, vous pouvez associer un profil au branchement ou au débranchement du chargeur. Cette option est désactivée par défaut. Atelier vérifie l’alimentation toutes les 15 secondes quand elle est activée. La bascule se fait uniquement lors d’un changement détecté et préserve le bureau si celui-ci diffère du profil enregistré.

## Importer des thèmes

Importez un dossier, une archive ZIP ou tar, ou le lien d’un dépôt GitHub public. Le gestionnaire copie les fichiers dans la bibliothèque et regroupe les configurations d’un thème en une entrée. Utilisez **Activer** pour changer de thème. Dans **Options**, choisissez un point d’ancrage et des marges, ou déplacez un élément actif à la souris. Au démarrage, vous pouvez restaurer la dernière sélection, lancer une sélection fixe ou démarrer sans thème.

Le tableau de bord affiche l’heure, la batterie, la charge et la température du processeur, la mémoire, les disques locaux et l’activité réseau. Par défaut, il s’actualise chaque seconde sur secteur et sur batterie. Le total des disques est recalculé environ toutes les dix secondes et compte chaque périphérique local une seule fois. La température provient des sondes Linux. Pour AMD, la mesure de repli utilisée est indiquée. Les thèmes importés conservent leurs propres textes.

## Créer un skin avec ConkyForge

Créez votre skin dans [ConkyForge](https://github.com/Tasarte66/ConkyForge) et utilisez **Forge Conky** pour l’exporter. Dans Atelier, choisissez **Importer → ConkyForge ZIP…**, ouvrez le ZIP exporté et cliquez sur **Activer**. Atelier charge le fichier Lua fourni depuis sa bibliothèque et garde les calques d’animation et de texte alignés pendant le déplacement.

Si Forge télécharge `weather.sh` séparément, décompressez le ZIP, placez le script à côté des configurations et importez le dossier. Les widgets qui font appel à des images, polices ou commandes externes ont besoin de ces ressources sur votre machine.

## Licence

Conky Atelier est un logiciel libre, sous [licence GNU GPL version 3](LICENSE) ou ultérieure. Vous pouvez l’utiliser, le modifier et le partager sous la même licence. Il est fourni sans garantie. Les projets que vous créez avec Atelier restent les vôtres.

## Construction du paquet

À la racine du dépôt sous Debian, exécutez `./packaging/build-deb.sh`. Le paquet indépendant de l’architecture est créé dans `packages/`. Le tableau de bord autonome se configure dans `conky.conf`. Les paramètres `scale`, `gap_x`, `gap_y`, `ac_interval` et `battery_interval` règlent la taille, la position et la fréquence d’actualisation.

Pour développer, lancez `./harness` puis `./harness doctor`. Avec les dépendances du paquet, Xvfb et xauth, `./harness check` teste le paquet reconstruit et capture les thèmes sur un bureau virtuel. Utilisez `./packaging/check-deb.sh` pour le contrôle Debian 13 avec Docker. Consultez le [guide de développement](docs/harness.md) et le [plan 1.4](docs/plan-1.4.md).
