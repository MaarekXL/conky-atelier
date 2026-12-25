# Conky Atelier 1.2.10 · Qualité et consommation

Cette page donne les mesures. Pour l’utilisation, lisez le [guide de Conky Atelier](guide.fr.md). La 1.2.11 garde les mêmes réglages et [réduit le coût processeur du Studio](#coût-processeur-réduit-dans-la-1211).

## Choisir une qualité

La qualité s’applique aux scènes du Studio affichées sur le bureau. Réglez-la dans **Studio 3D → Scène → Qualité sur le bureau** avant le test ou l’activation, ou plus tard dans la bibliothèque avec **Personnaliser**.

| Qualité | Cadence | Ombres | Particules par objet | Textures | Triangles conseillés |
|---|---:|---|---:|---:|---:|
| Image fixe | 0 | Oui | 48 | 2 048 px | 2 000 000 |
| Économique | 10 images/s | Non | 16 | 512 px | 2 000 000 |
| Équilibré, par défaut | 24 images/s | Oui | 48 | 2 048 px | 500 000 |
| Fluide | 30 images/s | Oui | 72 | 4 096 px | 350 000 |
| Ultra | 60 images/s | Oui | 96 | Toutes | 150 000 |

- **Image fixe** arrête les animations et les vitesses de rotation. Les valeurs, tailles et couleurs reliées au système restent à jour, sans transition.
- Sur batterie, la cadence ne dépasse pas 10 images/s.
- Les textures sont réduites dans la copie temporaire du moteur. Le projet n’est pas modifié.
- Ce choix reste sur l’ordinateur. Il n’est pas enregistré dans le fichier `.atelier`. Il suit les profils du bureau et les mises à jour de la scène.

Reactor 3D garde ses propres réglages de cadence et de particules. Les thèmes Conky classiques ne sont pas concernés.

## Pause en plein écran

Une scène ou Reactor 3D s’arrête quand une application en plein écran recouvre toute sa fenêtre sur l’espace de travail courant. L’état est vérifié chaque seconde. Une fenêtre agrandie, réduite ou placée sur un autre écran ne déclenche pas la pause.

## Scène trop lourde

Au démarrage, le moteur mesure le temps nécessaire pour dessiner une image. S’il dépasse 80 % du temps disponible à la cadence choisie, Atelier propose une qualité plus légère, un thème classique ou de garder la scène. La mesure s’affiche aussi dans **Personnaliser**.

Dans le Studio, un message signale un nombre de triangles supérieur au maximum conseillé, les effets glTF qui ne sont pas pris en charge et les animations intégrées qui restent fixes. Ces messages ne bloquent rien.

## Mesurer sur votre ordinateur

```bash
./harness bench
```

Des fenêtres s’affichent quelques secondes en haut à gauche. La commande n’active aucun thème et ne modifie pas vos réglages. `--scene projet.atelier` mesure votre scène, `--installed` utilise le paquet installé et `--seconds` allonge la mesure. Le rapport est enregistré sous `.harness/`.

Résultats de la 1.2.10, relevés le 24 décembre 2026 sur Debian 13, Intel Iris Xe, sur secteur, avec la scène du ventilateur. Mesures de 5 secondes par moteur.

| Moteur | Démarrage | Cadence | CPU, un cœur | GPU | Mémoire |
|---|---:|---:|---:|---:|---:|
| Boréal, thème classique | 0,04 s | — | 1,4 % | — | 9 Mio |
| Reactor 3D, 24 images/s | 0,52 s | 24,5 | 9,8 % | 3,2 % | 129 Mio |
| Studio, image fixe | 0,48 s | 2,2 | 1,4 % | 0,1 % | 135 Mio |
| Studio, économique | 0,41 s | 12,9 | 5,9 % | 1,2 % | 109 Mio |
| Studio, équilibré | 0,38 s | 27,0 | 10,4 % | 2,5 % | 109 Mio |
| Studio, fluide | 0,39 s | 33,4 | 14,3 % | 3,8 % | 109 Mio |
| Studio, ultra | 0,37 s | 59,8 | 26,2 % | 6,7 % | 109 Mio |

La cadence relevée peut dépasser légèrement la cible, car une jauge reliée au système ajoute ses propres rafraîchissements. Dans la même session, une fenêtre en plein écran a fait passer la scène et Reactor à 0 image/s. Ils ont repris à sa fermeture.

Le nombre de triangles conseillé vient d’une mesure sur le même GPU. Une image prend 2 ms pour une scène simple, 8 ms pour 500 000 triangles et 10 à 14 ms pour 1,9 million. Les seuils réservent environ un cinquième du temps de chaque image. Un autre matériel donnera d’autres valeurs, d’où la mesure faite au démarrage.

## Consommation sur batterie

Mesure du 24 décembre 2026 sur le même portable, débranché, luminosité au maximum. Chaque moteur s’ajoute au bureau habituel pendant 8 secondes, trois fois, dans un ordre différent. La référence, sans moteur supplémentaire, est de 14,7 W pour tout l’ordinateur. L’écart est calculé avec la référence du même tour, d’après le compteur d’énergie `psys` du processeur.

| Moteur | Cadence | Écart médian | Écarts relevés |
|---|---:|---:|---:|
| Boréal, thème classique | — | +0,4 W | +0,4 à +0,7 W |
| Reactor 3D, limite batterie | 10,8 | +0,6 W | −0,3 à +0,9 W |
| Studio, image fixe | 0,7 | −0,3 W | −0,5 à +0,1 W |
| Studio, équilibré, limite batterie | 11,9 | −0,2 W | −0,4 à +0,8 W |
| Studio, équilibré sans limite | 26,1 | +0,5 W | 0 à +0,6 W |
| Studio, ultra sans limite | 60,1 | +1,0 W | +1,0 à +1,3 W |

D’autres applications étaient ouvertes. Un écart inférieur à 0,5 W environ se confond avec leurs variations. Seul Ultra sans limite s’en détache nettement, avec environ 7 % de consommation en plus. Le capteur de la batterie donne le même classement pour Ultra, avec +1,0 à +2,6 W. L’écran s’est assombri pendant le premier relevé de l’image fixe.

Sur batterie, Conky Atelier limite toutes les scènes à 10 images/s. Les deux dernières lignes montrent ce que cette limite évite.

## Reactor 1.2.5 et la même scène dans le Studio

La scène de Reactor 1.2.5 a été refaite dans un projet du Studio, avec les mêmes maillages, vitesses de rotation, mesures système et disposition. Mesure du 24 décembre 2026 sur le même portable, débranché, avec une cadence imposée à chaque moteur. Médianes de trois passages de 8 secondes, dans un ordre différent.

| Moteur | Cadence | CPU, un cœur | GPU | Mémoire | Démarrage |
|---|---:|---:|---:|---:|---:|
| Boréal, thème classique | — | 1,8 % | — | 9 Mio | 0,06 s |
| Reactor 1.2.5, 24 images/s | 25,0 | 10,1 % | 3,1 % | 126 Mio | 0,51 s |
| Studio 1.2.10 équilibré, 24 images/s | 24,8 | 19,5 % | 4,6 % | 130 Mio | 0,64 s |
| Reactor 1.2.5, 10 images/s | 10,8 | 4,0 % | 1,4 % | 126 Mio | 0,48 s |
| Studio 1.2.10 équilibré, 10 images/s | 11,0 | 8,5 % | 2,0 % | 130 Mio | 0,66 s |

À cadence égale, le Studio 1.2.10 demande environ deux fois plus de processeur et 1,4 à 1,5 fois plus de GPU que Reactor. La mémoire est presque la même. La consommation électrique ne les départage pas : les écarts entre deux relevés du même moteur dépassent ceux entre les moteurs.

Les deux scènes ne sont pas identiques au pixel près. Le Studio ne reproduit ni le balancement des anneaux, ni la turbulence du plasma, remplacée par une texture. La courbe devient un histogramme et les particules sont des sphères d’une seule couleur. Sa fenêtre est 11 % plus grande et l’anticrénelage diffère.

### Coût processeur réduit dans la 1.2.11

Jusqu’à la 1.2.10, le Studio renvoyait l’état de tous les objets à chaque image, et chacun recalculait toutes ses propriétés. La 1.2.11 n’écrit plus que les propriétés modifiées. Mesure du même jour sur secteur, médianes de trois passages de 5 secondes en alternance.

| Scène | 1.2.10, CPU d’un cœur | 1.2.11 |
|---|---:|---:|
| Scène de Reactor dans le Studio, 24 images/s | 18,1 % | 12,2 % |
| Scène de Reactor dans le Studio, 10 images/s | 8,3 % | 5,0 % |
| Ventilateur, 24 images/s | 11,4 % | 8,7 % |

Reactor 1.2.5 demande 10,1 % à 24 images/s dans la même série. La charge GPU, la mémoire et le démarrage changent peu.

## Mesures de la 1.2.14

Relevés du 24 décembre 2026 avec le paquet installé, sur Debian 13, Cinnamon sous X11 et Intel Iris Xe. Chaque ligne donne la médiane de trois passages, dans un ordre différent. D’autres applications étaient ouvertes.

### Sur secteur

| Moteur | Cadence | CPU, un cœur | GPU | Mémoire | Démarrage |
|---|---:|---:|---:|---:|---:|
| Boréal, thème classique | — | 1,4 % | — | 9 Mio | 0,05 s |
| Reactor 1.2.5, 24 images/s | 24,6 | 10,5 % | 2,8 % | 126 Mio | 0,54 s |
| Même scène dans le Studio, 24 images/s | 24,8 | 11,6 % | 4,5 % | 134 Mio | 0,69 s |
| Reactor 1.2.5, 10 images/s | 10,8 | 4,5 % | 1,4 % | 130 Mio | 0,65 s |
| Même scène dans le Studio, 10 images/s | 10,6 | 5,2 % | 2,0 % | 133 Mio | 0,65 s |
| Ventilateur, image fixe | 1,5 | 0,9 % | 0,1 % | 115 Mio | 0,58 s |
| Ventilateur, économique | 11,7 | 4,0 % | 1,1 % | 115 Mio | 0,56 s |
| Ventilateur, équilibré | 26,6 | 8,7 % | 2,6 % | 116 Mio | 0,59 s |
| Ventilateur, fluide | 34,4 | 11,0 % | 3,1 % | 116 Mio | 0,56 s |
| Ventilateur, ultra | 59,9 | 20,5 % | 5,6 % | 115 Mio | 0,53 s |

Pour la même scène, le Studio demande environ 1,1 fois le processeur de Reactor 1.2.5 et 1,4 à 1,6 fois son GPU. Avec la 1.2.10, le rapport était de deux pour le processeur.

### Sur batterie

Passages de 8 secondes, avec la limite de 10 images/s sauf pour la dernière ligne. L’écart compare la consommation de l’ordinateur, d’après le compteur `psys`, à la référence sans moteur du même tour.

| Moteur | Cadence | CPU, un cœur | GPU | Écarts relevés |
|---|---:|---:|---:|---:|
| Boréal, thème classique | — | 1,9 % | — | −0,7 à +0,3 W |
| Reactor 1.2.5 | 10,5 | 4,4 % | 1,4 % | −0,2 à +0,8 W |
| Même scène dans le Studio | 10,9 | 5,7 % | 2,0 % | −0,5 à +0,2 W |
| Ventilateur, image fixe | 0,7 | 0,9 % | 0,0 % | −0,2 à +0,3 W |
| Ventilateur, équilibré | 11,7 | 4,7 % | 1,3 % | −0,4 à +1,1 W |
| Ventilateur, ultra sans limite | 60,1 | 21,2 % | 6,6 % | +0,3 à +1,1 W |

L’ordinateur consomme 12 à 14 W sans moteur. Tous les écarts restent proches des variations des autres applications, donc cette série ne classe pas les moteurs. L’écran s’est assombri à la fin du premier tour. Le premier passage d’Ultra, qui tombait à ce moment, n’est pas compté dans les écarts.

### Données système

Les 21 mesures ont été comparées à une autre source du même ordinateur (`/proc`, `sensors`, `upower`, `free`, `df`), puis affichées par une scène sur le bureau, sur secteur et sur batterie.

| Mesure | Sur secteur | Sur batterie |
|---|---|---|
| Processeur, mémoire, disque, réseau, heure, durée de fonctionnement | Conformes | Conformes |
| Charge de la batterie | Conforme | Conforme |
| En charge | 1 | 0 |
| Autonomie | Indisponible, comme prévu | 1,8 h, comme `upower` |
| Charge, température et mémoire du GPU | Indisponibles | Indisponibles |

- La moitié des cœurs occupés pendant quelques secondes a fait passer la charge de 22 à 58 % et la température de 48 à 71 °C.
- Une mesure indisponible affiche un tiret, ou sa valeur de repli.
- Dans le Studio, **Simuler** à 0, 50 et 100 % donne les valeurs attendues avec les deux alimentations, y compris pour les capteurs absents.

### Limites observées sur ce matériel

- Le pilote Intel ne fournit pas les mesures du GPU demandées par Atelier.
- La fréquence du processeur change plusieurs fois par seconde. Deux lectures successives peuvent différer du simple au triple.
- Le signal Wi-Fi reprend la qualité de liaison du noyau. `nmcli` utilise une autre échelle et affichait 74 % au lieu de 87 %.
- La plage proposée pour la durée de fonctionnement s’arrête à 24 h. Au-delà, élargissez l’entrée et la sortie de la liaison.

## Modèles de la galerie

Mesures du 24 décembre 2026 avec la version 1.4.0 installée, sur Debian 13, X11, écran 1920 × 1080 et carte Intel Iris Xe. Le PC était sur secteur et la qualité réglée sur Équilibré. Chaque modèle a tourné 7 secondes, sans répétition. Le modèle Aiguilles a été mesuré avant la correction du sens de rotation, qui ne change pas son coût.

| Modèle | Images/s | CPU (% d’un cœur) | GPU (%) | Mémoire (Mio) |
|---|---|---|---|---|
| Minimal | 1,0 | 3,8 | 0,1 | 107 |
| Aiguilles | 7,3 | 3,4 | 0,7 | 111 |
| Terminal | 1,0 | 3,7 | 0,1 | 111 |
| Barre latérale | 2,0 | 4,1 | 0,1 | 110 |
| Flux | 2,0 | 2,0 | 0,2 | 110 |
| Verre | 1,3 | 4,1 | 0,1 | 113 |
| Fusion | 23,8 | 11,1 | 4,5 | 134 |
| Planètes | 23,8 | 25,9 | 6,0 | 149 |
| Ville | 23,8 | 15,4 | 4,4 | 132 |
| Turbine | 23,9 | 9,0 | 3,8 | 140 |
| Cristal | 23,8 | 9,0 | 4,7 | 153 |
| Horlogerie | 23,8 | 9,4 | 5,0 | 123 |
| Thème Conky Boréal | — | 1,7 | — | 9 |

La puce consommait de 5,1 à 5,8 W sans modèle et de 5,2 à 5,9 W avec. L’écart est trop faible pour classer les modèles sur ce critère.

### Modèles ajoutés dans la 1.6.0

Mesures du 25 décembre 2026 avec la version 1.6.0 installée, sur le même ordinateur et avec les mêmes réglages. Chaque modèle a tourné 3 secondes après son démarrage, sans répétition.

| Modèle | Images/s | CPU (% d’un cœur) | GPU (%) | Mémoire (Mio) |
|---|---|---|---|---|
| Style XP | 2,1 | 4,2 | 0,2 | 113 |
| Style Windows 7 | 2,4 | 4,8 | 0,3 | 112 |
| Style 95 | 1,9 | 4,3 | 0,2 | 110 |
| Gel | 1,2 | 1,8 | 0,1 | 108 |
| Console de poche | 1,2 | 5,6 | 0,1 | 106 |
| Anneaux | 2,5 | 3,1 | 0,2 | 110 |
| Néon | 1,5 | 2,4 | 0,2 | 113 |
| Égaliseur | 1,8 | 5,1 | 0,2 | 110 |
| Liquide | 1,8 | 5,4 | 0,2 | 105 |
| Cockpit | 2,4 | 3,9 | 0,2 | 111 |
| Matin | 2,1 | 2,4 | 0,2 | 108 |
| Hélice | 23,8 | 10,8 | 4,3 | 115 |
| Globe | 23,9 | 10,2 | 4,9 | 124 |

La puce consommait de 5,2 à 6,6 W sans modèle, en trois relevés, et de 5,2 à 6,8 W avec. Là encore, l’écart ne permet pas de classer les modèles.

### Textes et images animés de la 1.7.0

Mesures du 25 décembre 2026 dans les mêmes conditions, avec un seul objet par scène et 7 secondes par relevé.

| Scène | Images/s | CPU (% d’un cœur) | GPU (%) |
|---|---|---|---|
| Texte fixe | 0 | 0,3 | 0 |
| Texte qui défile | 23,8 | 6,2 | 1,3 |
| GIF de 320 × 240 à 10 images/s | 10,1 | 3,5 | 0,6 |

### Images clés de la 1.7.0

Mêmes conditions. Chaque animation compte 11 images clés qui changent la hauteur, l’angle, la taille et la couleur d’un cube.

| Scène | Images/s | CPU (% d’un cœur) | GPU (%) |
|---|---|---|---|
| 1 cube, rotation | 23,8 | 7,0 | 1,9 |
| 1 cube, images clés | 23,9 | 7,4 | 1,9 |
| 10 cubes, rotation | 23,8 | 8,7 | 2,0 |
| 10 cubes synchronisés, images clés | 23,9 | 14,0 | 1,9 |

### Effets 3D de la 1.7.0

Mêmes conditions, avec 6 secondes par relevé. La sphère occupe les trois quarts de la largeur du panneau.

| Scène | Qualité | Images/s | CPU (% d’un cœur) | GPU (%) | ms par image |
|---|---|---|---|---|---|
| Plastique, rotation | Équilibré | 23,9 | 8,1 | 3,0 | 3,4 |
| Verre immobile | Équilibré | 0 | 0,3 | 0 | 2,9 |
| Verre, rotation | Équilibré | 23,9 | 8,8 | 3,2 | 2,6 |
| Cristal, rotation | Équilibré | 23,9 | 8,6 | 5,6 | 5,2 |
| Hologramme | Équilibré | 23,9 | 7,5 | 4,6 | 3,5 |
| Énergie | Équilibré | 23,8 | 7,5 | 3,9 | 3,1 |
| Lave | Équilibré | 23,9 | 7,1 | 6,5 | 5,2 |
| 10 petites sphères, deux de chaque effet | Équilibré | 23,9 | 11,3 | 9,6 | 3,4 |
| 10 petites sphères, deux de chaque effet | Ultra | 58,9 | 24,9 | 25,5 | 7,9 |
| 10 petites sphères en plastique | Ultra | 59,0 | 22,2 | 12,8 | 3,9 |
| Grande sphère en cristal dépoli | Ultra | 59,0 | 18,7 | 18,4 | 5,3 |

Une scène fixe avec du verre ou du cristal n’est pas redessinée. Hologramme, énergie et lave bougent en permanence et coûtent donc comme une animation, sauf en **Image fixe**.

### Modèles et shaders de la 1.8.0

Mesures du 25 décembre 2026 avec la 1.8.0 non installée, sur le même ordinateur, sur secteur, en qualité **Équilibré** et sans répétition. Chaque relevé dure 3 secondes. D’autres applications étaient ouvertes.

| Modèle | Images/s | CPU (% d’un cœur) | GPU (%) | Mémoire (Mio) | ms par image |
|---|---|---|---|---|---|
| Style XP | 1,9 | 6,2 | 0,2 | 107 | 3,6 |
| Style Windows 7 | 2,4 | 4,5 | 0,3 | 97 | 3,8 |
| Style 95 | 2,5 | 5,9 | 0,3 | 94 | 3,8 |
| Style Windows 11 | 2,4 | 5,4 | 0,3 | 99 | 4,4 |
| Quête en pixels | 6,9 | 7,5 | 0,6 | 90 | 3,6 |
| Ville en pixels | 13,4 | 10,3 | 1,7 | 138 | 3,3 |
| Carte du système | 1,8 | 3,6 | 0,2 | 88 | 3,7 |
| Feu de camp | 14,1 | 10,8 | 1,4 | 108 | 3,4 |
| Ciel d’été | 24,9 | 12,8 | 5,9 | 95 | 3,8 |
| Cerisiers | 25,0 | 8,7 | 5,2 | 101 | 4,1 |
| Pilote | 9,0 | 9,6 | 1,0 | 97 | 3,1 |
| Aurore | 25,1 | 8,4 | 4,0 | 99 | 2,8 |
| Hyperespace | 25,6 | 11,1 | 4,5 | 101 | 5,5 |

Un seul shader par scène, sur 960 × 540 unités :

| Shader | Images/s | CPU (% d’un cœur) | GPU (%) | ms par image |
|---|---|---|---|---|
| Aurore | 23,8 | 6,3 | 3,5 | 3,3 |
| Nuages | 23,8 | 6,9 | 3,7 | 3,1 |
| Étoiles | 23,8 | 6,9 | 4,2 | 3,6 |
| Pluie | 23,8 | 6,3 | 3,0 | 5,0 |
| Neige | 23,8 | 6,6 | 3,7 | 5,5 |
| Pétales | 23,8 | 5,4 | 4,3 | 6,6 |
| Vagues | 23,8 | 6,3 | 3,0 | 4,5 |
| Feu | 24,1 | 5,7 | 3,5 | 5,3 |
| Plasma | 23,9 | 5,6 | 2,8 | 3,8 |
| Aurore, pixels sur 120 lignes | 12,0 | 3,6 | 1,3 | 4,7 |
| Nuages, pixels sur 120 lignes | 12,0 | 4,2 | 1,2 | 5,0 |
| Pluie, pixels sur 120 lignes | 12,1 | 4,5 | 1,2 | 5,2 |
| Feu, pixels sur 120 lignes | 12,0 | 4,8 | 1,4 | 2,7 |

Un shader lisse coûte comme une animation, car il change à chaque image. En pixel art, il n’est redessiné que 12 fois par seconde. Avec la qualité **Image fixe**, il ne bouge pas.

### Plans et estompe de la 1.11.0

Mesures du 25 décembre 2026 avec la 1.11.0 non installée, sur le bureau virtuel et **sans carte graphique**. Une mesure change à chaque image. Médiane de 32 images, en ms par image. La valeur sans effet est donnée au début et à la fin du relevé.

| Réglage | Style XP | Style Windows 11 | Feu de camp |
|---|---|---|---|
| Sans effet | 19,0 à 17,5 | 22,0 à 23,6 | 12,5 à 12,7 |
| Arrière-plan flou | 12,8 | 18,4 | 9,9 |
| Arrière-plan à 60 % | 16,3 | 24,4 | 12,9 |
| Bords du thème fondus | 15,3 | 12,1 | 8,5 |
| Premier plan à 60 % | 13,9 | 21,5 | 13,0 |

Aucun réglage ne ralentit nettement le dessin : un plan estompé qui ne change pas est gardé comme une image. Chaque plan ou groupe estompé demande en échange une image de sa taille en mémoire. Ces chiffres ne permettent pas de prévoir le coût sur une carte graphique.

### Plans et estompe sur une carte graphique

Mesures du 25 décembre 2026 sur l’Intel Iris Xe du PC, branché sur secteur, dans une fenêtre hors de l’écran. Les réglages sont alternés pour que la fréquence du processeur pèse autant sur chacun. Médiane d’environ 250 images par réglage, en ms par image. Les lignes suivantes donnent l’écart avec la première.

| Réglage | Style XP | Style Windows 11 |
|---|---|---|
| Sans effet | 6,76 | 7,54 |
| Arrière-plan flou | −0,51 | −0,28 |
| Arrière-plan à 60 % | −0,64 | −0,77 |
| Bords du thème fondus | +1,39 | +1,39 |
| Premier plan à 60 % | −1,63 | −2,28 |
| Plan moyen flou, avec des mesures qui changent | +5,31 | +4,05 |

Un décor flou ou estompé ne coûte rien de mesurable. Les bords fondus du thème ajoutent environ 1,4 ms, car le thème entier change à chaque image. Flouter un plan dont le contenu bouge ajoute 4 à 5 ms : préférez le flou pour un décor immobile.

## Limites

La consommation dépend de l’ordinateur, de l’écran et des applications ouvertes. La charge GPU dépend des informations publiées par le pilote. Le tableau de la 1.2.10 compare Reactor à une scène différente. Ces relevés portent sur un seul ordinateur.
