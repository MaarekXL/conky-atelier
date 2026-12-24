# Tutoriel · Un ventilateur piloté par le processeur

Construisez à la souris un thème 3D dont les pales accélèrent avec la charge du processeur. Aucun fichier à modifier. Il faut Conky Atelier 1.2.12 ou une version plus récente. [English](fan-tutorial.md)

![Résultat du tutoriel dans le Studio 3D](tutoriel-ventilateur.png)

Pour voir le résultat tout de suite, ouvrez **Studio 3D** et choisissez **Fichier → Exemple Ventilateur**. C’est une scène ordinaire : modifiez-la, enregistrez-la ou exportez-la. Pour la refaire vous-même, suivez les étapes. Les nombres se saisissent avec le séparateur décimal de votre système.

## 1. Importer le ventilateur

1. Choisissez **Fichier → Nouvelle scène**.
2. Cliquez sur **Importer GLB / glTF…** et ouvrez `/usr/share/conky-atelier/examples/Ventilateur.glb`. Vous pouvez aussi utiliser votre propre modèle.
3. Dans **Échelle**, à droite, saisissez `0,8` pour X, Y et Z.

## 2. Le relier au processeur

1. Le ventilateur étant sélectionné, choisissez **+ Liaison système → Charge du processeur**. Les pales tournent.
2. Vérifiez la propriété **Vitesse de rotation Z**. La vitesse va de 10 tr/min à 0 % de charge jusqu’à 120 tr/min à 100 %.
3. Sous la vue, cochez **Simuler** et déplacez le curseur. À 50 %, le ventilateur se stabilise à 65 tr/min. Décochez pour revenir aux mesures de votre ordinateur.

## 3. Afficher la charge

1. Choisissez **+ Widget → Jauge**. Réglez l’échelle sur `0,6` pour X et Y.
2. Cliquez sur **Couleur** et choisissez `#ffc666`.
3. Choisissez **+ Liaison système → Charge du processeur**. La propriété proposée est **Valeur**.

## 4. Ajouter un halo animé

1. Cliquez sur **Anneau**. Réglez l’échelle sur `1,45` pour X et Y, et `0,3` pour Z.
2. Dans la liste des matériaux, choisissez **Néon**.
3. Choisissez **+ Animation → Respiration lumineuse**.

## 5. Ajouter un titre et l’heure

1. Choisissez **+ Widget → Texte**, saisissez `Processeur`, puis réglez la position Y sur `80`.
2. Choisissez **+ Widget → Horloge** et réglez la position Y sur `-80`.

Une erreur ? **Annuler** revient en arrière, étape par étape.

## 6. L’utiliser et le partager

1. Cliquez sur **Enregistrer** et choisissez un nom. Le modèle est inclus dans le fichier `.atelier`.
2. Cliquez sur **Tester sur le bureau** pour un aperçu temporaire. **Échap** ramène au Studio.
3. Cliquez sur **Activer** pour remplacer le thème affiché. En cas d’échec, Atelier tente de rétablir le précédent.
4. Pour le partager, cliquez sur **Exporter en .atelier**, puis renseignez l’auteur et la licence. Sur l’autre ordinateur, ouvrez le fichier depuis le Studio et choisissez **Activer**. Le ventilateur suit alors le processeur de cette machine.

## Pour aller plus loin

- Reliez la couleur du halo à **Température du processeur**. Si votre ordinateur ne fournit pas cette mesure, le Studio affiche **Indisponible**.
- Changez les plages, le lissage ou la valeur de repli dans **Données système**. Voir [Relier la scène à l’ordinateur](guide.fr.md#relier-la-scène-à-lordinateur--13).
- Choisissez une qualité adaptée à votre ordinateur. Voir [Afficher la scène sur le bureau](guide.fr.md#afficher-la-scène-sur-le-bureau--13).

Le modèle du ventilateur est généré par `tools/fan_fixture.py`, sans ressource externe.
