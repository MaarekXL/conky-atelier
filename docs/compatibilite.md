# Compatibilité des systèmes et de Wayland

Étude du 24 décembre 2026, avec les paquets 1.4.0 et 1.5.0. Les essais ont eu lieu dans des conteneurs, avec un rendu logiciel et des bureaux virtuels. Aucun n’a eu lieu sur un vrai bureau Ubuntu ou Wayland.

## Distributions

| Système | Résultat | Raison |
|---|---|---|
| Debian 13 | Pris en charge | Système de référence, contrôlé à chaque version |
| Ubuntu 26.04 | Le paquet s’installe et ses tests passent sur un bureau X11 virtuel | Qt 6.10, Conky 1.22, systemd 259 |
| Ubuntu 24.04 | Installation impossible | Conky 1.19, systemd 255, module QML Qt Quick 3D absent |
| Linux Mint 22 | Installation impossible | Mêmes paquets qu’Ubuntu 24.04. Déduit de cette base, non essayé |

Le paquet demande Conky 1.22 et systemd 257. Pour une session sans X11, voir Wayland ci-dessous.

Pour refaire le contrôle : `ATELIER_IMAGE=ubuntu:26.04 ./packaging/check-deb.sh`.

### Différences avec Qt 6.10

- Fermer une vue 3D faisait planter l’application. `performance.unload` libère la scène avant la fenêtre.
- Les modèles glTF importés sont dessinés avec des couleurs plus claires. Un modèle sans normales montre des facettes nettes.

### Autres distributions

Le format choisi est Flatpak. Il apporte sa propre version de Qt et de Conky, donc il fonctionne aussi sur Ubuntu 24.04 et Linux Mint 22. Il a été essayé dans des conteneurs, voir ci-dessous.

## Bureaux X11

Essai du 25 décembre 2026 avec la 1.12.0, dans des conteneurs Debian 13 : le gestionnaire de fenêtres de chaque bureau, ses icônes pour Xfce et MATE, et le rendu logiciel. Un thème transparent du Studio avec un bouton, puis un thème Conky classique.

| Bureau | Thème du Studio | Thème Conky classique |
|---|---|---|
| Cinnamon | Utilisé chaque jour sur le PC de référence | Utilisé sur le même PC |
| GNOME, Mutter 48 | Tout passe | Tout passe |
| Xfce, avec et sans effets | Tout passe | Tout passe |
| MATE, avec et sans effets | Tout passe depuis la 1.12.0 | Tout passe depuis la 1.12.0 |
| KDE, KWin X11 | Tout passe depuis la 1.12.0 | Se cache avec « Afficher le bureau » |

« Tout passe » : place demandée, fond d’écran visible, carte à moitié transparente, clic reçu par le bouton et laissé au bureau ailleurs, thème visible après un clic sur le bureau et avec « Afficher le bureau », thème derrière les fenêtres. Sans effets, la couleur de fond remplace le fond d’écran.

La 1.12.0 choisit le type de fenêtre selon le bureau, dans `performance.desktop_kind` et `conky.conf` :

- **MATE :** les icônes recouvraient une fenêtre de type « bureau » dès le premier clic. Le type est maintenant « dock », toujours en dessous.
- **KDE :** une fenêtre de type « bureau » était noire là où elle est transparente, et disparaissait au premier clic. Le type est maintenant « normal ». Une fenêtre témoin d’un pixel garde le thème sur tous les bureaux virtuels et avec « Afficher le bureau ».

Les commandes de fermeture de session de GNOME, MATE et Xfce acceptent les options utilisées par Atelier. Leurs fenêtres de confirmation n’ont pas été ouvertes. Non essayés : une session complète de ces bureaux, le panneau de KDE Plasma, une carte graphique, les thèmes Conky importés, qui gardent leur propre type de fenêtre.

## Flatpak

Essai du 24 décembre 2026 sur Debian 13, avec Qt 6.11 et Conky 1.22.1. Rien n’est publié. Le paquet pèse 8,8 Mo, sans l’environnement KDE partagé entre les applications.

`packaging/build-flatpak.sh [dossier]` le construit. Il faut `flatpak-builder`, le dépôt Flathub configuré et environ 6 Go libres, sur un système de fichiers Linux. La recette est dans `packaging/flatpak/`.

### Fonctionnement

- **Thèmes :** `systemd-run` n’est pas accessible. `atelier/sandbox.py` démarre un petit processus gardien par thème. Il attend la première image, garde le journal et arrête tous les programmes du thème. Le thème reste affiché quand le gestionnaire s’arrête.
- **Ouverture de session :** au premier lancement, `atelier/autostart.py` demande au portail `Background` du bureau de lancer `conky-atelier --session`. La demande n’est faite qu’une fois. La case **Lancer Conky Atelier à l’ouverture de session** des Préférences permet de changer d’avis. Elle n’existe que dans le Flatpak.
- **Autorisations :** affichage X11 et Wayland, carte graphique, réseau et zone de notification. L’application ne voit pas vos dossiers et ne peut pas lancer de programme hors du bac à sable.

### Résultats

- Les capteurs, la batterie, le processeur, la mémoire, le réseau, le Wi-Fi et le disque système donnent les mêmes valeurs que sur le système.
- Sur un écran virtuel : premier démarrage, activation depuis un second lancement, arrêt et reprise du gestionnaire, scène 2D, scène 3D et thème Conky classique.
- Ouverture de session simulée avec le vrai portail de Cinnamon et une configuration séparée : le thème revient en 1 seconde, une seule fois. Une entrée retirée par l’utilisateur n’est pas réécrite.
- Ubuntu 24.04.5 et Linux Mint 22.3, dans des conteneurs, avec un compte ordinaire et Flatpak 1.14.6 : installation, premier thème en 1,3 seconde au plus, activation d’une scène 3D et ouverture d’un fichier `.atelier` par la commande du bureau.
- Fichiers ouverts par le portail sur ces deux systèmes, avec la vraie boîte de dialogue GTK : import d’une archive, d’un dossier, d’un modèle `.glb`, d’un `.gltf` et d’une image, ajout à la galerie, enregistrement, export, ouverture et modification d’un projet. Cet essai a révélé que l’enregistrement et l’export échouaient. Ils passent maintenant par un fichier provisoire, car le portail refuse de créer un dossier à côté du document.
- Entrée de démarrage écrite par le portail de Linux Mint.
- Seize suites de tests ont tourné dans le bac à sable. Deux tests y échouent à cause de l’outillage : la détection du plein écran demande `xprop`, absent du Flatpak, et le transfert de projet utilise un dossier de session au chemin trop long. Ce transfert réussit avec le vrai dossier de session.
- `test_upgrade.py` et `test_harness.py` concernent le paquet Debian et n’ont pas été lancés dans le Flatpak.

### Limites

- Si vous retirez l’entrée de démarrage dans les réglages du bureau, la case des Préférences reste cochée. Pour la rétablir, décochez-la, enregistrez, puis cochez-la de nouveau.
- Le paquet Debian et le Flatpak ne se connaissent pas. Installés ensemble, ils affichent chacun leur thème.
- Cinq mesures affichent un tiret : nombre de programmes, programmes les plus gourmands en processeur et en mémoire, services en échec, mises à jour disponibles. Un Flatpak ne voit pas les programmes de l’ordinateur.
- Seul le disque système est proposé, pas les autres disques.
- Un thème Conky importé ne trouve pas les commandes installées sur l’ordinateur.
- Pour un `.gltf`, une boîte de dialogue s’ouvre pour chaque fichier associé. L’application ne voit que les fichiers choisis. Un `.glb` évite ces questions.
- Non essayés : une vraie reconnexion, les portails de GNOME et de KDE, Wayland, une carte graphique sur Ubuntu ou Linux Mint, installation sur un vrai bureau. Le portail de GNOME ne fonctionne pas sans GNOME Shell, absent des conteneurs.

## Wayland

La version 1.5.0 affiche les scènes du Studio et Reactor sur les bureaux qui proposent le protocole `layer-shell`. Cette prise en charge est expérimentale.

### Fonctionnement

Au démarrage d’un thème, `atelier/wayland.py` demande au bureau la liste de ses protocoles.

- `layer-shell` est présent : la scène s’attache au fond du bureau, avec l’emplacement et les marges choisis. Le module `qml6-module-org-kde-layershell` est nécessaire. Il fait partie des paquets recommandés.
- Il est absent : la scène garde une fenêtre X11, affichée au moyen de Xwayland. C’est le comportement des versions précédentes.

### Bureaux

| Bureau | Résultat |
|---|---|
| Sway 1.10 | Essayé : coins, centre, marges, scène sous les applications, choix entre deux écrans, écran retiré puis remis (1.13) |
| labwc 0.8 | Essayé : scène affichée en haut à droite |
| Weston 14 | Sans `layer-shell` et sans Xwayland, la scène s’ouvre comme une fenêtre ordinaire |
| KDE Plasma | `layer-shell` attendu, non essayé. KWin ne démarre pas dans le conteneur de test |
| GNOME | Pas de `layer-shell`. Passage par Xwayland, non essayé |

`test_wayland.py` lance Sway et Weston sans écran, puis mesure la position de la scène sur une capture. Le contrôle du paquet l’exécute à chaque version.

### Limites

- La pause en plein écran fonctionne seulement sous X11. Sous Wayland, la scène continue de se dessiner derrière une application en plein écran.
- Une scène ou Reactor redémarre pour changer d’écran, donc disparaît une ou deux secondes.
- Les thèmes Conky classiques utilisent leur propre configuration et passent par Xwayland.
- Aucun essai n’a eu lieu sur un vrai écran.
