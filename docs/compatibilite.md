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

Le format proposé est Flatpak. Il apporte sa propre version de Qt et de Conky, donc il conviendrait aussi à Ubuntu 24.04 et à Linux Mint 22. Il reste à résoudre deux points avant de le construire :

- L’application démarre les thèmes avec `systemd-run --user`, qui n’est pas accessible par défaut depuis un Flatpak. Il faut une autorisation ou un autre lanceur.
- La lecture des capteurs dans `/sys` et des processus de l’ordinateur doit être vérifiée depuis le bac à sable.

## Wayland

La version 1.5.0 affiche les scènes du Studio et Reactor sur les bureaux qui proposent le protocole `layer-shell`. Cette prise en charge est expérimentale.

### Fonctionnement

Au démarrage d’un thème, `atelier/wayland.py` demande au bureau la liste de ses protocoles.

- `layer-shell` est présent : la scène s’attache au fond du bureau, avec l’emplacement et les marges choisis. Le module `qml6-module-org-kde-layershell` est nécessaire. Il fait partie des paquets recommandés.
- Il est absent : la scène garde une fenêtre X11, affichée au moyen de Xwayland. C’est le comportement des versions précédentes.

### Bureaux

| Bureau | Résultat |
|---|---|
| Sway 1.10 | Essayé : coins, centre, marges, scène sous les applications |
| labwc 0.8 | Essayé : scène affichée en haut à droite |
| Weston 14 | Sans `layer-shell` et sans Xwayland, la scène s’ouvre comme une fenêtre ordinaire |
| KDE Plasma | `layer-shell` attendu, non essayé. KWin ne démarre pas dans le conteneur de test |
| GNOME | Pas de `layer-shell`. Passage par Xwayland, non essayé |

`test_wayland.py` lance Sway et Weston sans écran, puis mesure la position de la scène sur une capture. Le contrôle du paquet l’exécute à chaque version.

### Limites

- La pause en plein écran fonctionne seulement sous X11. Sous Wayland, la scène continue de se dessiner derrière une application en plein écran.
- La scène s’affiche sur l’écran choisi par le bureau.
- Les thèmes Conky classiques utilisent leur propre configuration et passent par Xwayland.
- Aucun essai n’a eu lieu sur un vrai écran.
