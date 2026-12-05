# Conky Atelier

Gestionnaire de thèmes Qt 6 et tableau de bord système pour Conky sous Debian 13 avec X11. [English](README.md)

## Installation

Téléchargez le [paquet Debian](packages/conky-atelier_1.1.1-1_all.deb), puis exécutez cette commande depuis le dossier de téléchargement.

```sh
sudo apt install ./conky-atelier_1.1.1-1_all.deb
```

Ouvrez **Conky Atelier** depuis le menu des applications. Le gestionnaire démarre aussi à l’ouverture de session et reste accessible depuis son icône dans le panneau. Au premier lancement, il ajoute le tableau de bord fourni à la bibliothèque. **Réglages → Langue** permet de choisir le français, l’anglais ou la langue du système.

## Thèmes

Importez un dossier, une archive ZIP ou tar, ou le lien d’un dépôt GitHub public. Le gestionnaire copie les fichiers dans la bibliothèque et regroupe les configurations d’un thème en une entrée. Utilisez **Ajouter au bureau** ou **Remplacer** pour activer vos thèmes. Dans **Options**, choisissez un point d’ancrage et des marges, ou déplacez un élément actif à la souris. Au démarrage, vous pouvez restaurer la dernière sélection, lancer une sélection fixe ou démarrer sans thème.

Le tableau de bord affiche l’heure, la batterie, la charge et la température du processeur, la mémoire, les disques locaux et l’activité réseau. Il s’actualise chaque seconde sur secteur et sur batterie. Le total des disques est recalculé environ toutes les dix secondes et compte chaque périphérique local une seule fois. La température provient des sondes Linux. Pour AMD, la mesure de repli utilisée est indiquée. Les thèmes importés conservent leurs propres textes.

## Créer un skin avec ConkyForge

Créez votre skin dans [ConkyForge](https://github.com/Tasarte66/ConkyForge) et utilisez **Forge Conky** pour l’exporter. Dans Atelier, choisissez **Importer → ConkyForge ZIP…**, ouvrez le ZIP exporté et cliquez sur **Ajouter au bureau**. Atelier charge le fichier Lua fourni depuis sa bibliothèque et garde les calques d’animation et de texte alignés pendant le déplacement.

Si Forge télécharge `weather.sh` séparément, décompressez le ZIP, placez le script à côté des configurations et importez le dossier. Les widgets qui font appel à des images, polices ou commandes externes ont besoin de ces ressources sur votre machine.

## Construction du paquet

À la racine du dépôt sous Debian, exécutez `./packaging/build-deb.sh`. Le paquet indépendant de l’architecture est créé dans `packages/`. Le tableau de bord autonome se configure dans `conky.conf`. Les paramètres `scale`, `gap_x`, `gap_y`, `ac_interval` et `battery_interval` règlent la taille, la position et la fréquence d’actualisation.

Exécutez les tests de régression avec `PYTHONPATH=atelier /usr/bin/python3 -m unittest discover -s tests`.

![Tableau de bord Conky](apercu-conky.png)
