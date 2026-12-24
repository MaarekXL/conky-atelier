# Compatibilité des systèmes et de Wayland

Étude du 24 décembre 2026, avec le paquet 1.4.0. Les essais ont eu lieu dans des conteneurs, avec un rendu logiciel et des bureaux virtuels. Aucun n’a eu lieu sur un vrai bureau Ubuntu ou Wayland.

## Distributions

| Système | Résultat | Raison |
|---|---|---|
| Debian 13 | Pris en charge | Système de référence, contrôlé à chaque version |
| Ubuntu 26.04 | Le paquet s’installe et ses tests passent sur un bureau X11 virtuel | Qt 6.10, Conky 1.22, systemd 259 |
| Ubuntu 24.04 | Installation impossible | Conky 1.19, systemd 255, module QML Qt Quick 3D absent |
| Linux Mint 22 | Installation impossible | Mêmes paquets qu’Ubuntu 24.04. Déduit de cette base, non essayé |

Le paquet demande Conky 1.22 et systemd 257. Une version d’Ubuntu sans session X11 n’affiche pas encore les scènes correctement sur le bureau, voir Wayland ci-dessous.

Pour refaire le contrôle : `ATELIER_IMAGE=ubuntu:26.04 ./packaging/check-deb.sh`.

### Différences avec Qt 6.10

- Fermer une vue 3D faisait planter l’application. `performance.unload` libère la scène avant la fenêtre.
- Les modèles glTF importés sont dessinés avec des couleurs plus claires. Un modèle sans normales montre des facettes nettes.

### Autres distributions

Le format proposé est Flatpak. Il apporte sa propre version de Qt et de Conky, donc il conviendrait aussi à Ubuntu 24.04 et à Linux Mint 22. Il reste à résoudre deux points avant de le construire :

- L’application démarre les thèmes avec `systemd-run --user`, qui n’est pas accessible par défaut depuis un Flatpak. Il faut une autorisation ou un autre lanceur.
- La lecture des capteurs dans `/sys` et des processus de l’ordinateur doit être vérifiée depuis le bac à sable.

## Wayland

### Prototype

Une scène de la galerie a été affichée avec le protocole `layer-shell` sous Sway 1.10, au moyen du module `qml6-module-org-kde-layershell` de Debian 13.

- La scène se place en haut à droite, avec ses marges, sans cadre.
- Elle reste derrière les fenêtres et n’entre pas dans la mosaïque.
- Le rendu, les mesures et la taille sont identiques à X11.

Le vrai `Canvas` du Studio convient sans changement. Il suffit de régler sa fenêtre avant de l’afficher :

```qml
import QtQuick
import org.kde.layershell as LayerShell

QtObject {
    function pin(win, edges, x, y) {
        const layer = win.LayerShell.Window
        layer.layer = LayerShell.Window.LayerBottom
        layer.anchors = edges
        layer.exclusionZone = -1
        layer.keyboardInteractivity = LayerShell.Window.KeyboardInteractivityNone
        layer.margins.right = x
        layer.margins.top = y
    }
}
```

### Ce que chaque bureau permet

| Bureau | Solution |
|---|---|
| Sway | Essayé avec le prototype |
| KDE Plasma, labwc, Hyprland, COSMIC | `layer-shell` annoncé par ces bureaux, non essayé |
| GNOME | Pas de `layer-shell`. Une extension GNOME Shell est nécessaire pour placer la fenêtre au fond |
| Weston | Pas de `layer-shell`. Essayé : la scène s’ouvre comme une fenêtre ordinaire, sans plantage |

### Travail restant

1. Régler la fenêtre de `scene_player.py` et de `reactor.py` quand la session est sous Wayland, et ajouter le module aux dépendances recommandées.
2. Lire l’emplacement choisi pour les quatre coins et les marges.
3. Remplacer la détection du plein écran, qui utilise X11. Sans elle, la scène continue de se dessiner sous une application en plein écran.
4. Vérifier les thèmes Conky, qui ont leur propre prise en charge de Wayland.
5. Prévenir l’utilisateur quand le bureau ne permet pas de placer une scène au fond.
