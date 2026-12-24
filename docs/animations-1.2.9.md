# Conky Atelier 1.2.9 · Animations et données système

Cette page présente le jalon 1.2.9, non publié, et précise l’origine de chaque mesure. Pour utiliser la version actuelle, lisez le [guide de Conky Atelier](guide.fr.md).

## Relier un ventilateur au processeur

Le [tutoriel du ventilateur](tutoriel-ventilateur.md) détaille un thème complet, du modèle au bureau.

1. Ouvrez **Studio 3D**, choisissez **Fichier → Nouvelle scène** et importez un ventilateur GLB ou glTF. Pour un essai, `./harness fixtures` génère `Turbine.glb`.
2. Sélectionnez le ventilateur. Dans le panneau de droite, choisissez **+ Liaison système → Charge du processeur**. La propriété proposée est **Vitesse de rotation Z**, de 10 à 120 tr/min pour une charge de 0 à 100 %. La lecture démarre.
3. Cochez **Simuler** sous la vue et déplacez le curseur. À 0, 50 et 100 %, la vitesse se stabilise à 10, 65 et 120 tr/min. Décochez pour revenir aux mesures réelles.
4. Choisissez **Tester sur le bureau**. L’aperçu utilise toujours les mesures réelles. **Échap** ramène au Studio.
5. Enregistrez. La liaison suit l’identifiant de l’objet. Vous pouvez le renommer sans la perdre.

## Lecture

**Lire** et **Pause** pilotent toutes les animations et liaisons de la scène. **Arrêter** rétablit la pose d’édition et remet les animations à zéro. L’enregistrement et la miniature utilisent la pose d’édition. L’ajout d’une animation ou d’une liaison lance la lecture.

La cadence est de 24 images/s, limitée à 10 sur batterie. La 1.2.10 permet de [la régler](performances-1.2.10.md) pour le bureau. Les mesures sont relevées chaque seconde sur secteur et toutes les trois secondes sur batterie, dans un fil séparé pour ne pas bloquer le rendu. Une scène fixe n’utilise aucun de ces minuteurs. Les particules suivent la même cadence et tournent pendant la lecture.

## Activer la scène sur le bureau

Choisissez **Activer** dans la barre du Studio, ou **Activer sur le bureau** depuis l’aperçu. La scène remplace les thèmes affichés et réagit aux mesures de votre machine. Vous pouvez continuer à la modifier, puis choisir de nouveau **Activer** pour actualiser le bureau.

- Atelier arrête les thèmes affichés, lance la scène et attend sa première image avant d’enregistrer le changement. En cas d’échec, il tente de rétablir le bureau précédent et affiche l’erreur.
- La scène est copiée dans la bibliothèque de thèmes, même si le projet n’est pas enregistré. Vous pouvez l’activer, la placer, la renommer ou la supprimer comme les autres thèmes. Les profils et la restauration à l’ouverture de session fonctionnent aussi.
- Une nouvelle activation du même projet met à jour son entrée et conserve sa position. Enregistrer une copie crée un projet distinct.
- Le panneau mesure 460 × 524 pixels et s’affiche en haut à droite par défaut. Il laisse passer les clics.

Si Conky Atelier n’est pas lancé, le Studio le démarre. Après une mise à jour, quittez puis relancez le gestionnaire pour qu’il reconnaisse les scènes.

## Animations prédéfinies

| Animation | Réglages |
|---|---|
| Rotation | Axe propre de l’objet, vitesse en tours par minute. Une valeur négative inverse le sens. |
| Pulsation | Amplitude, fréquence en cycles par minute. |
| Flottement | Hauteur, fréquence. |
| Orbite | Axe, rayon, vitesse, centre par rapport à la position de l’objet. |
| Changement de couleur | Seconde couleur, durée d’un aller-retour. |
| Respiration lumineuse | Minimum et maximum, durée. Agit sur l’émission d’un objet ou sur l’intensité d’une lumière. |
| Redimensionnement | Taille minimale et maximale, durée. |
| Apparition | Opacité de départ et d’arrivée, durée. Jouée une fois par défaut. |

**Répétitions** à 0 signifie sans fin. Plusieurs animations peuvent s’ajouter sur un même objet. Seuls les effets compatibles avec le type d’objet sont proposés. La respiration lumineuse et le changement de couleur désactivent les **Matériaux d’origine** d’un modèle importé.

## Liaisons système

Une liaison convertit une plage d’entrée en plage de sortie de façon linéaire. Une mesure hors de la plage d’entrée reste à l’extrémité correspondante. Inversez les valeurs de sortie pour inverser l’effet. **Lissage** étale la transition, 0 la rend immédiate.

| Source | Mesures | Origine |
|---|---|---|
| Processeur | Charge, température, fréquence | `/proc/stat`, sondes hwmon, cpufreq |
| Mémoire | Utilisée, disponible | `/proc/meminfo` |
| Batterie | Charge, autonomie, en charge | `/sys/class/power_supply`, périphériques exclus |
| GPU | Charge, température, mémoire | Pilote amdgpu uniquement |
| Disque système | Utilisé, libre | Système de fichiers de `/` |
| Réseau | Réception, envoi, signal Wi-Fi | Interface de la route IPv4 par défaut |
| Système | Heure, minute, seconde, jour, durée de fonctionnement | Horloge locale |

Les propriétés pilotables sont la vitesse de rotation, l’angle, le décalage, la taille, l’opacité, l’émission, l’intensité d’une lumière, la couleur et la valeur d’un widget. Pour des seuils de couleur, réglez l’entrée minimale et maximale. L’objet garde sa couleur en dessous du premier seuil et prend la seconde couleur au-dessus du second. Un graphique relié à une valeur affiche les 24 dernières secondes. Les jauges et les barres se remplissent de 0 à 100. Adaptez la sortie pour une mesure qui dépasse cette plage.

**Indisponible** s’affiche quand un capteur manque. Un compteur ou une jauge montre alors un tiret et les autres propriétés gardent leur valeur d’édition. Cochez **Valeur de repli si indisponible** pour choisir une autre valeur. L’autonomie est indisponible pendant la charge. Dans la 1.2.9, les GPU Intel et NVIDIA ne sont pas pris en charge. La 1.3.1 [ajoute d’autres mesures](guide.fr.md#relier-la-scène-à-lordinateur--13).

## Format

La [description du format v2](format-atelier-v2.md) donne tous les champs. Les scènes animées restent des projets `.atelier` v2. `animations.json` et `bindings.json` contiennent chacun 64 entrées et 64 Kio au maximum. `scene.json` est inchangé. Un projet animé demande la 1.2.9. Une scène fixe reste lisible par la 1.2.8. Les noms de mesures, d’animations et de propriétés proviennent d’une liste fermée. Un projet ne peut fournir ni commande ni chemin de fichier.

## Limites

Les images clés ne sont pas prises en charge. Les animations intégrées aux fichiers GLB restent sur leur première image dans le Studio, pour ne pas s’ajouter aux vitesses réglées. **Modèles 3D** continue de les lire. La taille du panneau d’une scène active est fixe.
