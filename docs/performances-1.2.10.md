# Conky Atelier 1.2.10 · Qualité et consommation

Cette page donne les mesures. Pour l’utilisation, lisez le [guide de Conky Atelier](guide.fr.md). La 1.2.11 garde les mêmes réglages et [réduit le coût processeur du Studio](#coût-processeur-réduit-dans-la-1211). La dernière version publiée reste la 1.2.8.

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

## Limites

La consommation dépend de l’ordinateur, de l’écran et des applications ouvertes. La charge GPU dépend des informations publiées par le pilote. Le premier tableau compare Reactor de la 1.2.10 à une scène différente.
