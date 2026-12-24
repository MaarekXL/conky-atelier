# Format .atelier v1

**Première version compatible** — Conky Atelier 1.2.7 sous Debian 13. Les scènes du Studio utilisent le [format v2](format-atelier-v2.md). Le type MIME est `application/x-conky-atelier`.

Un projet v1 contient un objet 3D autonome et une vue de cet objet. Il garde les matériaux, les textures et les animations intégrés au GLB. Les projets s’ouvrent dans **Modèles 3D**. L’import ne lance aucun thème sur le bureau.

## Créer et transférer un projet

1. Ouvrir un GLB ou un glTF local de confiance. Retrouver les ressources manquantes si nécessaire, puis régler la vue.
2. Choisir **Exporter en .atelier**. Renseigner les métadonnées et les conditions de redistribution, y compris les crédits des ressources. Vérifier les droits de chaque élément avant de cocher la confirmation.
3. Enregistrer hors de la bibliothèque et transférer le seul fichier `.atelier`.
4. Sur le poste destinataire, double-cliquer sur le fichier ou le déposer sur Conky Atelier. Vérifier le cadrage, le nom et les **Détails du projet**. Cliquer sur **Ajouter à la bibliothèque** pour conserver le projet.
5. Pour une nouvelle version, ouvrir le projet enregistré, modifier la vue et réexporter avec une version actualisée. Le nouveau cadrage est écrit dans le fichier exporté. La copie locale reste identique jusqu’à une mise à jour explicite.

## Conteneur

Archive ZIP classique sur un volume, sans chiffrement, commentaire global ni ZIP64. Les méthodes acceptées sont le stockage direct et Deflate. L’exporteur utilise le stockage direct. Le fichier complet est limité à 132 Mio et le répertoire central à 8 Kio. Les sept fichiers réguliers ci-dessous sont obligatoires, chacun en un seul exemplaire. Aucun autre membre n’est permis, y compris les entrées de répertoire ou les liens. Les chemins sont sensibles à la casse. Les noms de clés JSON sont uniques et les textes encodés en UTF-8.

| Fichier | Limite décompressée | Contenu |
|---|---:|---|
| `theme.json` | 16 Kio | Métadonnées et empreintes des six autres fichiers |
| `scene.json` | 16 Kio | Un objet racine et les cinq valeurs de caméra |
| `models/object.glb` | 128 Mio | Modèle glTF 2.0 autonome |
| `preview.png` | 2 Mio | Miniature PNG de 640 × 480 pixels au maximum, proportions conservées |
| `LICENSE` | 64 Kio | Texte non vide précisant les droits et crédits |
| `animations.json` | 4 Kio | Tableau vide `[]` réservé aux futures commandes d’animation |
| `bindings.json` | 4 Kio | Tableau vide `[]` réservé aux futures liaisons système |

### Métadonnées

Tous les champs du tableau sont obligatoires. Les valeurs par défaut s’appliquent à la création. L’import ne complète pas les champs absents et refuse les champs inconnus.

| Clé dans `theme.json` | Règle et valeur initiale |
|---|---|
| `formatVersion` | Entier `1`. Une autre version nécessite un lecteur compatible. |
| `minAtelier` | Version minimale de l’application, initialement `1.2.7`. Une version supérieure à celle du lecteur bloque l’import. |
| `id` | Identifiant du projet, 32 caractères hexadécimaux minuscules, généré à la création. |
| `name`, `author` | Deux textes de 1 à 100 caractères. Le nom proposé reprend le nom du fichier. L’auteur est à renseigner. |
| `version` | Version du projet, initialement `1.0.0`. Comme `minAtelier`, trois entiers décimaux de 1 à 6 chiffres séparés par des points. |
| `category` | Texte non vide de 60 caractères maximum, initialement `3D`. |
| `description` | Texte de 1 000 caractères maximum, vide par défaut. |
| `resolution` | Largeur et hauteur du rendu à l’export dans un tableau de deux entiers entre 1 et 16 384. Valeur indicative. |
| `parameters` | Objet vide `{}` en v1. |
| `license` | Chaîne fixe `LICENSE` désignant le fichier de licence. |
| `sha256` | Objet reliant chacun des six autres noms de fichier au SHA-256 hexadécimal minuscule de ses octets décompressés. |

### Scène et ressources

`scene.json` contient uniquement `objects` et `camera`. Le tableau `objects` contient un objet avec son propre `id` de 32 caractères hexadécimaux minuscules et `model` égal à `models/object.glb`. La hiérarchie, les transformations et les matériaux internes sont ceux du modèle. La visionneuse fournit l’éclairage. Renommer un projet par réexport conserve les deux identifiants.

La caméra utilise cinq nombres finis. Le centrage et l’échelle uniforme sont calculés à partir des dimensions du modèle.

| Clé | Plage | Valeur initiale |
|---|---|---:|
| `yaw` | −360 à 360 degrés | 0 |
| `pitch` | −89,5 à 89,5 degrés | 0 |
| `panX`, `panY` | −100 000 à 100 000 unités de vue | 0 |
| `zoom` | 0,2 à 12 | 1 |

La visionneuse convertit les glTF et leurs ressources en GLB avant l’export. La v1 exclut les URI dans le GLB et limite les extensions de rendu à `KHR_materials_unlit`, `KHR_texture_transform` et `KHR_materials_emissive_strength`. L’import vérifie notamment les limites de deux millions de triangles, 256 images et 32 mégapixels de textures PNG ou JPEG cumulés. Aucun chemin de l’archive n’est utilisé pour extraire librement des fichiers. Les scènes QML, scripts, commandes et shaders fournis par un projet ne sont pas pris en charge.

### Intégrité et doublons

L’archive est contrôlée dans un répertoire temporaire, puis le modèle est affiché avant l’ajout. Le projet est enregistré sous `$XDG_DATA_HOME/conky-atelier/models/<id>.atelier`, par défaut sous `~/.local/share`. Une collision d’identifiant propose trois choix.

- **Garder une copie** attribue un nouvel identifiant au projet et conserve l’identifiant de l’objet dans cette copie.
- **Mettre à jour** remplace la copie locale par écriture atomique après préparation complète. Le choix reste explicite, même pour une version antérieure.
- **Annuler** laisse la bibliothèque inchangée.

Les empreintes aident à détecter une corruption. Elles ne prouvent ni l’identité de l’auteur ni les droits de redistribution. L’application recueille une déclaration de l’exportateur. Ouvrir des modèles de confiance, car la visionneuse Qt séparée conserve les droits du compte utilisateur.

## Vérification

Sous Debian 13 avec les dépendances du paquet, Xvfb et xauth, lancer `./harness test -k test_portable`, puis `./harness check`. Le rapport de contrôle contient une turbine de démonstration `Turbine.atelier` et les captures de son export et de sa réouverture.
