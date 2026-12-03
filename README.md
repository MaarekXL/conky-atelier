# Conky Dashboard

Tableau de bord Conky pour Linux sous X11. Le cadran suit les secondes, la courbe affiche la charge du processeur et les jauges regroupent la batterie, la mémoire et le disque. La connexion active est détectée automatiquement.

![Aperçu du tableau de bord sous Debian 13](apercu-conky.png)

## Installation

Le thème utilise Conky avec les modules Lua Cairo et Cairo Xlib. Il a été vérifié avec `conky-all` sur Debian 13 et Cinnamon sous X11.

Sur Debian, installe le paquet si nécessaire.

```sh
sudo apt install conky-all
```

Depuis la racine du dépôt, installe les trois fichiers côte à côte et lance Conky.

```sh
install -d "$HOME/.config/conky"
install -m 0644 conky.conf dashboard.lua materiel.lua "$HOME/.config/conky/"
conky --unique --config "$HOME/.config/conky/conky.conf"
```

Pour lancer Conky automatiquement à l’ouverture de session, installe aussi le lanceur.

```sh
install -D -m 0644 conky.desktop "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/conky.desktop"
```

## Réglages

- `gap_x` et `gap_y` dans `conky.conf` règlent la position du panneau.
- `scale` ajuste sa taille. Une valeur de `0.9` convient à un écran de 720 pixels de haut.
- `ac_interval` et `battery_interval` règlent la fréquence de rafraîchissement, en secondes.

Le modèle de l’ordinateur et la distribution sont identifiés au lancement. Les indicateurs se rafraîchissent toutes les 2 secondes sur secteur et toutes les 4 secondes sur batterie avec les réglages par défaut. Un tiret indique une mesure indisponible.

La jauge **Disque système** additionne les capacités et l’espace disponible des systèmes de fichiers locaux montés sur des périphériques de stockage. Chaque volume est compté une seule fois. L’agrégat est recalculé environ toutes les 10 secondes à l’aide de GNU `df`.

La température du processeur est lue via les sondes exposées par Linux. Le panneau reconnaît `coretemp` pour Intel et `k10temp`, `k8temp` et `zenpower` pour AMD. Pour les pilotes AMD Zen, il privilégie `Tdie` et indique `Tctl` ou `CCD` à l’écran quand cette mesure sert de repli.
