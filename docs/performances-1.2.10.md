# Conky Atelier 1.2.10 · Qualité et consommation

Ce guide complète [Animations et données système](animations-1.2.9.md). La 1.2.10 est en développement et n’est pas encore publiée.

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

Résultats du 24 décembre 2026 sur Debian 13, Intel Iris Xe, sur secteur, avec la scène du ventilateur. Mesures de 5 secondes par moteur.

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

## Limites

La consommation électrique n’est relevée que sur batterie, et reste à mesurer. La charge GPU dépend des informations publiées par le pilote. La comparaison porte sur Reactor de la 1.2.10 et sur une scène différente. Celle avec Reactor 1.2.5 à scène identique reste à faire.
