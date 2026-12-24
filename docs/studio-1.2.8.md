# Conky Atelier 1.2.8 · Studio 3D

Cette page décrit la 1.2.8, dernière version publiée. Le [guide de Conky Atelier](guide.fr.md) décrit la version actuelle, avec les animations, les données du système et l’activation d’une scène sur le bureau.

Ouvrez **Studio 3D** dans la fenêtre principale. La scène **Orbite** sert de point de départ. Vous pouvez la retrouver avec **Fichier → Exemple Orbite** ou commencer avec **Fichier → Nouvelle scène**.

## Construire un tableau de bord

1. Créez une scène vide. Cliquez sur **Importer GLB / glTF…** ou déposez un modèle local sur la fenêtre. Gardez les ressources du glTF avec le fichier source. Depuis la visionneuse, **Modifier dans le Studio** reprend aussi le cadrage.
2. Sélectionnez le modèle et choisissez **Échelle**. Glissez depuis le centre des poignées pour le réduire, puis choisissez **Déplacer** et décalez-le vers la gauche. Vous pouvez aussi saisir directement une position X de `-36` et une échelle de `0,74` sur les trois axes, en utilisant le séparateur décimal de votre système.
3. Ajoutez une **Lumière**. Déplacez-la et réglez sa couleur et son intensité. La petite sphère qui la repère disparaît dans l’aperçu. Pour obtenir une ombre, activez **Ombres de la scène** et **Projeter une ombre**, puis ajoutez une surface pour la recevoir.
4. Cliquez sur **+ Widget → Jauge**, puis réglez X sur `58`, Z sur `0` et la valeur sur `76`. Saisissez ` %` dans le champ de suffixe. Ajoutez un graphique en dessous avec une suite de valeurs comme `20,45,38,70,55,80`. **Image / icône…** accepte les images PNG et JPEG.
5. Cliquez sur **Tester sur le bureau**. L’aperçu temporaire masque la grille et les poignées. Appuyez sur **Échap** pour retrouver la scène. Votre thème actif et vos préférences de démarrage sont conservés.
6. Cliquez sur **Enregistrer**. Rouvrez le fichier avec **Ouvrir…** ou par double-clic. Les modèles et les textures sont inclus.

L’horloge et la date suivent le système. Les jauges, barres, compteurs et graphiques utilisent des valeurs saisies à la main. La 1.2.8 propose seulement un aperçu temporaire du projet sur le bureau. Les mesures du système et l’activation permanente d’une scène sont arrivées avec la 1.2.9.

## Gestes et raccourcis

| Action | Commande |
|---|---|
| Choisir plusieurs objets | Ctrl + clic dans la vue ou dans les calques |
| Modifier une dimension | Glisser la poignée X, Y ou Z en mode Déplacer, Tourner ou Échelle |
| Déplacer librement | Glisser le centre en mode Déplacer |
| Ajuster par pas | Activer Magnétisme pour des pas de 5 unités, 15° ou 0,1 en échelle |
| Orienter, déplacer et rapprocher la caméra | Clic droit et glisser, bouton central et glisser, molette |
| Revenir au cadrage initial | Recadrer |
| Dupliquer ou supprimer la sélection | Ctrl+D ou Suppr |
| Annuler ou rétablir | Ctrl+Z ou Ctrl+Maj+Z, également Ctrl+Y pour rétablir |
| Créer ou ouvrir une scène | Ctrl+N ou Ctrl+O |
| Enregistrer ou créer une copie | Ctrl+S ou Ctrl+Maj+S |

**Grouper** associe les calques sélectionnés. **Dégrouper** les rend indépendants. **Aligner** reprend la coordonnée du calque actif sur l’axe choisi. Les transformations communes utilisent ce calque comme pivot. Les cases de la liste gèrent la visibilité. Les flèches changent l’ordre des calques, notamment pour superposer les widgets. Les volumes restent soumis à la profondeur 3D. L’historique conserve les 80 dernières modifications pendant l’édition.

## Aspect et partage

Le panneau **Aspect** propose le métal brossé, le chrome, le plastique, le carbone et le néon. Ajustez la couleur, la rugosité, l’opacité, l’aspect métallique, les reflets spéculaires et l’émission. Les préréglages utilisent les matériaux de Qt Quick 3D. Pour un modèle GLB ou glTF, le remplacement s’applique à tout le modèle. Cochez **Matériaux d’origine** pour retrouver ses couleurs et ses textures.

**Enregistrer sous…** et **Dupliquer le projet…** créent un projet avec un nouvel identifiant. **Exporter en .atelier** crée un fichier de partage avec miniature, auteur, version, description et licence. Vérifiez vos droits sur les modèles et les images avant de confirmer l’export.

## Compatibilité et limites

- La visionneuse conserve le format v1 de la 1.2.7 pour un modèle unique. Le Studio lit la v1 et demande un nouveau fichier pour enregistrer la scène v2. Les projets v2 nécessitent Conky Atelier 1.2.8 ou une version compatible.
- L’archive v2 contient `theme.json`, `scene.json`, `preview.png`, `LICENSE`, `animations.json`, `bindings.json` et les ressources utilisées sous `assets/`. Les deux tableaux d’animations et de liaisons sont vides dans cette version. Voir la [description complète](format-atelier-v2.md). Les modèles sont intégrés en GLB et les images en PNG. Les ressources identiques sont stockées une seule fois.
- À l’ouverture, Atelier vérifie la structure, les empreintes SHA-256, les types, les plages de valeurs et les ressources avant de remplacer la scène. Les empreintes vérifient l’intégrité du contenu sans garantir son origine. Utilisez des fichiers de confiance.
- Une scène accepte 64 objets dont 6 lumières ponctuelles au maximum, 24 ressources, 128 Mio de ressources et deux millions de triangles importés, copies comprises. Les images ajoutées séparément sont limitées à 16 mégapixels chacune et 32 mégapixels au total. Les modèles conservent les contrôles de l’importateur glTF.
- Si le rendu ralentit, désactivez les ombres et réduisez le nombre de particules, de lumières ou de modèles détaillés.
