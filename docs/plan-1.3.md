# Conky Atelier 1.3.0 — Plan d’action pour le Studio 3D

**Statut** — Version 1.3.0 publiée le 24 décembre 2026. La suite est dans le [plan 1.4](plan-1.4.md). Les cases cochées correspondent aux vérifications du harness sous Debian 13.

**Point de départ** — [Conky Atelier 1.2.5](https://github.com/MaarekXL/conky-atelier/releases/tag/v1.2.5), Debian 13 sous X11, PyQt6 et Qt Quick 3D.

**Dépôt** — [MaarekXL/conky-atelier](https://github.com/MaarekXL/conky-atelier)

## 1. Objectif et critère de réussite

Permettre à une personne qui ne programme pas de créer un thème 3D réactif, de l’utiliser sur son bureau et de le partager.

La version 1.3.0 sera prête quand le parcours suivant fonctionnera de bout en bout sur deux installations distinctes.

1. Importer un ventilateur au format GLB ou glTF.
2. Le positionner à la souris, ajuster sa taille et modifier son matériau.
3. Associer sa vitesse de rotation à la charge du processeur.
4. Prévisualiser le résultat, puis l’activer sur le bureau sans superposition.
5. Enregistrer le projet, le rouvrir et le modifier sans perdre ses réglages.
6. Exporter un fichier `.atelier` et le transférer sur une autre machine.
7. Importer ce fichier sur la seconde machine et vérifier que le ventilateur réagit à son propre processeur, sans retoucher les fichiers du thème.

## 2. Jalons proposés

Les numéros intermédiaires servent de repères de développement. Ils n’impliquent pas une publication à chaque étape.

| Jalon | Chantier | Résultat attendu | Difficulté estimée |
|---|---|---|---|
| 1.2.6 | Import GLB et glTF | Un modèle local s’affiche avec ses textures dans une vue interactive. | Moyenne |
| 1.2.7 | Format `.atelier` | Un thème exporté se rouvre sur une autre installation. | Moyenne |
| 1.2.8 | Éditeur visuel et matériaux | L’utilisateur compose, modifie et sauvegarde sa scène à la souris. | Élevée |
| 1.2.9 | Animations et données système | Une mesure réelle pilote une propriété de l’objet. | Élevée |
| 1.2.10 | Qualité et consommation | La scène respecte la qualité choisie et s’arrête en plein écran. | Moyenne |
| 1.2.11 | Coût processeur du Studio | Une scène animée demande moins de processeur, avec le même rendu. | Moyenne |
| 1.2.12 | Exemple et tutoriel | Un débutant refait à la souris le ventilateur piloté par le processeur. | Faible |
| 1.2.13 | Compatibilité et transfert | Un bureau 1.2.5 et un projet reçu d’un autre poste s’ouvrent sans perte. | Moyenne |
| 1.2.14 | Textes et documentation | L’interface, le guide et la description du format sont à jour en français et en anglais. | Faible |
| 1.3.0 RC | Compatibilité, sécurité et performances | Les essais sur Debian 13 et la migration depuis la 1.2.5 sont validés. | Moyenne |
| 1.3.0 | Livraison | Le paquet Debian, les exemples et la documentation sont disponibles sur GitHub. | À confirmer après la RC |

## 3. Importer et gérer les modèles 3D

**Priorité pour la 1.3.0** — Prendre en charge `.glb` et `.gltf`. Pour Blender, proposer d’abord l’export en GLB. Étudier OBJ et FBX ultérieurement.

- [x] Accepter le glisser-déposer ainsi que la sélection depuis une boîte de dialogue.
- [x] Pour un fichier glTF, retrouver les textures et les fichiers binaires associés en respectant les chemins relatifs.
- [x] Signaler chaque ressource absente et permettre de la retrouver avant de valider l’import.
- [x] Copier les ressources dans la bibliothèque locale pour rendre le projet indépendant du dossier d’origine.
- [x] Centrer le modèle et adapter le cadrage sans écraser ses proportions.
- [x] Permettre la rotation de la vue, le zoom et le déplacement de la caméra.
- [x] Afficher le poids du modèle, le nombre de triangles et les animations intégrées reconnues.
- [x] Signaler les fonctions incompatibles et les modèles trop complexes pour le profil de rendu choisi.

**État du jalon 1.2.6** — Les plafonds de poids, de géométrie et de textures sont communs à tous les modèles. Les seuils par profil de rendu sont définis dans le [guide 1.2.10](performances-1.2.10.md). L’import enregistre un GLB autonome dans la bibliothèque des modèles. Aucun modèle ne remplace le thème actif.

**Validation** — Tester un GLB autonome, un glTF avec textures externes et un glTF dont une texture manque. Après un import réussi, déplacer le dossier source puis rouvrir le projet.

## 4. Définir le format portable `.atelier`

La [spécification v1](format-atelier-v1.md) définit les sept fichiers acceptés par la 1.2.7. La [spécification v2](format-atelier-v2.md) décrit les scènes du Studio. Le tableau décrit la cible à terme. En v1, les ressources sont intégrées à un GLB autonome, la caméra est enregistrée et les tableaux de commandes et de liaisons restent vides. Les droits de redistribution sont vérifiés par la personne qui exporte et confirmés dans la fenêtre de partage.

| Élément | Rôle |
|---|---|
| `theme.json` | Identifiant stable, nom, auteur, description, catégorie, version du thème, version du format, version minimale d’Atelier, résolution conseillée, paramètres exposés et licence. |
| `preview.png` | Miniature générée par l’éditeur. |
| `scene.json` | Objets, hiérarchie, transformations, caméra, éclairage, matériaux et éléments 2D. |
| `animations.json` | Animations prédéfinies et paramètres de lecture. |
| `bindings.json` | Liens entre les mesures système et les propriétés de la scène. |
| `models/` | Modèles GLB et glTF, fichiers binaires associés. |
| `textures/`, `fonts/`, `images/` | Ressources nécessaires au rendu. |
| `LICENSE` | Conditions de redistribution du thème et mentions relatives aux ressources. |

### Importation et exportation

- [x] Documenter les champs obligatoires, les valeurs par défaut et les règles de compatibilité entre versions.
- [x] Donner à chaque objet un identifiant stable pour que le renommage ne casse pas ses animations.
- [x] Générer la miniature et regrouper les ressources nécessaires à l’export, avec des chemins relatifs.
- [x] Associer l’extension à Conky Atelier sous Debian pour ouvrir l’import par double-clic.
- [x] Détecter les doublons et proposer de conserver une copie ou de mettre à jour le thème existant.
- [x] Vérifier l’intégrité du contenu et les droits de redistribution des ressources avant le partage.

### Sécurité et récupération

- [x] Décrire les scènes et les animations par des données interprétées par le moteur intégré.
- [x] Exclure des thèmes 3D importés le QML exécutable, les scripts Python, les commandes système et les shaders arbitraires.
- [x] Limiter les ressources aux fichiers du thème. Refuser les chemins absolus, les sorties de dossier, les liens symboliques et les références réseau.
- [x] Fixer des limites de taille décompressée, de nombre de fichiers et de complexité des ressources après les essais.
- [x] Valider l’archive dans un dossier temporaire avant de modifier la bibliothèque. Conserver la version précédente si l’import échoue.

**Validation** — Réimporter une archive sur une machine dépourvue des fichiers sources. Vérifier aussi qu’une archive corrompue, incomplète ou incompatible laisse la bibliothèque intacte.

## 5. Construire l’éditeur visuel sans programmation

Le [guide du Studio 1.2.8](studio-1.2.8.md) décrit les commandes disponibles. Le tableau suivant présente la cible 1.3. Les sources de données et les animations prédéfinies relèvent des phases suivantes.

### Organisation du Studio 3D

| Zone | Contenu |
|---|---|
| Gauche | Bibliothèque, objets, calques, modèles, textures, widgets et favoris. |
| Centre | Vue 3D, grille, caméra, manipulation directe et aperçu du thème. |
| Droite | Position, rotation, dimensions, matériaux, animations et données système de la sélection. |
| Haut | Outils de manipulation, annulation, test sur le bureau, enregistrement et exportation. |
| Bas | Lecture et pause dans la 1.3.0. Frise chronologique avancée envisagée pour la 1.3.1. |

### Actions à rendre accessibles à la souris

- [x] Sélectionner, déplacer, tourner et redimensionner un objet avec des poignées et des champs numériques synchronisés.
- [x] Dupliquer, supprimer, grouper, dégrouper, aligner et activer le magnétisme.
- [x] Annuler et rétablir les modifications.
- [x] Régler la caméra et l’éclairage, puis tester le résultat sur le bureau sans perdre le thème précédent.
- [x] Enregistrer, rouvrir, dupliquer et exporter une création.

### Objets, widgets et matériaux

- [x] Proposer des primitives 3D — cube, sphère, cylindre, anneau, cône et plan.
- [x] Ajouter des modèles importés, des sources lumineuses et des particules.
- [x] Combiner la 3D avec du texte, une horloge, une date, une image, une icône, une jauge, une barre de progression, un graphique ou un compteur.
- [x] Prévoir des matériaux de base — métal brossé, chrome, plastique, carbone et néon.
- [x] Exposer les couleurs, la transparence, la réflexion, la rugosité, l’aspect métallique, l’émission lumineuse, la texture et les ombres.
- [x] Réserver les effets plus coûteux, notamment le verre réfractif, le cristal, l’hologramme, l’énergie et la lave, à une version suivante. Ajoutés dans la 1.7.0, avec leur [coût mesuré](performances-1.2.10.md#effets-3d-de-la-170).

**Validation** — Créer une scène avec un modèle importé, une lumière et une valeur numérique. Annuler une modification, la rétablir, enregistrer puis vérifier le rendu après réouverture.

## 6. Animer les objets et les relier aux données système

Le [guide 1.2.9](animations-1.2.9.md) décrit les réglages et les mesures disponibles. Les mesures GPU se limitent au pilote amdgpu.

L’étape 4 du parcours, activer la scène sur le bureau sans superposition, est vérifiée sur le bureau virtuel et sur une session réelle Debian 13 (Cinnamon, X11, Intel Iris Xe), panne volontaire et restauration comprises. Sur batterie, la scène du ventilateur utilise 4,8 % d’un cœur et 1,3 % du GPU. La [consommation électrique](performances-1.2.10.md#consommation-sur-batterie) a été mesurée le 24 décembre 2026.

### Animations prédéfinies pour la 1.3.0

| Animation | Réglages proposés |
|---|---|
| Rotation | Axe, vitesse, sens. |
| Pulsation | Amplitude, fréquence. |
| Flottement | Hauteur, vitesse. |
| Orbite | Centre, rayon, vitesse. |
| Changement de couleur | Couleurs, seuils et transition. |
| Respiration lumineuse | Intensité minimale et maximale, durée. |
| Redimensionnement | Taille minimale et maximale. |
| Apparition | Durée, opacité de départ et d’arrivée. |

- [x] Ajouter lecture, pause, durée et répétition.
- [x] Permettre de tester une animation avec une valeur simulée avant de la relier aux mesures réelles.
- [x] Prévoir les images clés, la lecture inversée, les courbes d’accélération et la synchronisation de plusieurs objets. Ajoutées dans la 1.7.0.

### Sources de données à raccorder

Commencer par la charge CPU, la mémoire et la batterie, déjà utilisées par Reactor. Étendre ensuite la liste en fonction des capteurs disponibles.

| Source | Mesures envisagées | Exemple d’effet |
|---|---|---|
| Processeur | Charge, température, fréquence | Vitesse d’un ventilateur ou couleur du réacteur. |
| GPU | Charge, température, mémoire vidéo selon le matériel | Intensité d’un halo. |
| Mémoire | Pourcentage utilisé, capacité disponible | Luminosité d’un cristal. |
| Batterie | Charge, autonomie, état | Niveau de remplissage d’une batterie 3D. |
| Stockage | Espace utilisé et libre | Progression d’un anneau. |
| Réseau | Réception, envoi, signal Wi-Fi | Vitesse d’une planète ou densité de particules. |
| Système | Heure, date, durée de fonctionnement | Position des aiguilles d’une horloge. |

- [x] Proposer des menus pour choisir la source, la mesure, la propriété cible et les plages de valeurs.
- [x] Gérer les unités, les valeurs extrêmes, le lissage des transitions et les capteurs absents.
- [x] Afficher un état indisponible lorsque la mesure manque et permettre de choisir une valeur de repli.

### Exemple de référence — Ventilateur piloté par le CPU

| Réglage | Valeur |
|---|---|
| Objet | Ventilateur |
| Source et mesure | Processeur, taux d’utilisation |
| Plage d’entrée | 0 à 100 % |
| Propriété cible | Rotation autour de l’axe Z |
| Plage de sortie | 10 à 120 tours par minute |
| Transition progressive | Activée |

**Validation** — Avec une correspondance linéaire et après stabilisation, vérifier 10 tr/min à 0 %, 65 tr/min à 50 % et 120 tr/min à 100 %. Renommer l’objet, rouvrir la scène et vérifier que le lien fonctionne toujours.

## 7. Maîtriser les performances et la consommation

Les cadences suivantes sont des cibles à mesurer sur l’Intel Iris Xe du portable de référence. La limite de 10 images/s sur batterie de la 1.2.5 sert de point de départ.

| Profil | Cadence cible | Effets |
|---|---:|---|
| Économique | 10 images/s | Réduits |
| Équilibré | 24 images/s | Standard |
| Fluide | 30 images/s | Améliorés |
| Ultra | 60 images/s | Complets, selon le matériel |

- [x] Conserver le mode image fixe et permettre le réglage des ombres, de la qualité des textures et du nombre de particules.
- [x] Réduire la cadence sur batterie et suspendre les animations lorsqu’une application plein écran masque le bureau.
- [x] Mesurer la cadence réelle, les charges CPU et GPU, la mémoire, la consommation électrique et le délai de démarrage.
- [x] Comparer un thème classique, Reactor 1.2.5 et la même scène dans le Studio 1.3.0, à réglages et conditions identiques.
- [x] Prévenir l’utilisateur si une scène dépasse les capacités mesurées. Proposer une qualité réduite ou un thème classique.
- [x] Vérifier le retour au bureau précédent si le moteur ne parvient pas à produire la première image.

**État du jalon 1.2.10** — Le [guide](performances-1.2.10.md) décrit les profils et donne les mesures sur l’Intel Iris Xe. Le mode Ultra a tenu 59,8 images/s sur la scène du ventilateur. Sur batterie, la scène limitée à 10 images/s ne se distingue pas du bruit de mesure, et Ultra sans limite ajoute environ 1 W. La [comparaison avec Reactor 1.2.5](performances-1.2.10.md#reactor-125-et-la-même-scène-dans-le-studio) donne environ deux fois plus de CPU et 1,5 fois plus de GPU pour la même scène dans le Studio 1.2.10.

**État du jalon 1.2.11** — Le Studio n’écrit plus que les propriétés modifiées à chaque image. Pour la scène de Reactor à 24 images/s, le CPU passe de 18,1 à 12,2 % d’un cœur, soit environ 1,2 fois Reactor 1.2.5. Le [guide](performances-1.2.10.md#coût-processeur-réduit-dans-la-1211) donne les mesures.

**État du jalon 1.2.14** — La [comparaison a été refaite](performances-1.2.10.md#mesures-de-la-1214) avec le paquet 1.2.14 installé. Pour la même scène, le Studio demande environ 1,1 fois le processeur de Reactor 1.2.5 et jusqu’à 1,6 fois son GPU. Refaire ces mesures si le moteur change avant la 1.3.0.

## 8. Préparer les thèmes d’exemple et la navigation

Les cinq créations suivantes sont des candidates pour accompagner le Studio. Prioriser un exemple entièrement modifiable et exportable pour la sortie, puis compléter la collection selon les résultats des tests.

| Thème | Démonstration |
|---|---|
| Reactor 2.0 | Noyau lumineux et anneaux pilotés par la charge CPU. |
| Orbital | Planète et satellites liés au trafic réseau. |
| Crystal | Cristaux lumineux liés à l’utilisation de la mémoire. |
| Mechanica | Engrenages et ventilateurs à vitesse variable. |
| Energy | Batterie holographique animée. |

**État du jalon 1.2.12** — **Fichier → Exemple Ventilateur** ouvre une scène modifiable et exportable, dérivée de Mechanica. Le [tutoriel](tutoriel-ventilateur.md) la refait à la souris. Un test suit ses étapes et obtient la même scène. Les cinq thèmes du tableau restent à créer.

La préparation de cet exemple a révélé un défaut présent dans la 1.2.10 et la 1.2.11 : supprimer un anneau rendait tous les anneaux invisibles. Chaque anneau possède maintenant son propre maillage, et un test couvre la suppression, l’annulation et la nouvelle scène.

Faire évoluer progressivement la navigation en conservant le style sombre et les accents vert citron d’Atelier.

| Rubrique | Fonction |
|---|---|
| Accueil | Thème actif et raccourcis. |
| Mes thèmes | Bibliothèque de thèmes 2D et 3D. |
| Studio 3D | Création et modification des scènes. |
| Mes ressources | Modèles, textures, images et polices. |
| Animations | Effets prédéfinis et favoris. |
| Profils | Sélections et configurations du bureau. |
| Performances | Qualité de rendu et consommation. |
| Paramètres | Préférences générales. |

## 9. Liste de validation avant publication

### Compatibilité et non-régression

- [x] Tester une installation neuve et une mise à jour depuis la 1.2.5 sur Debian 13 sous X11.
- [x] Vérifier Canopée, Boréal, Solaire, Nébuleuse, Carbone et Reactor 3D, ainsi que les imports Conky et ConkyForge.
- [x] Conserver les profils, les placements, les personnalisations, la langue et le choix de démarrage.
- [x] Confirmer que l’activation d’un thème remplace le précédent sans superposition et respecte les composants groupés.

**État du jalon 1.2.13** — `test_upgrade.py` personnalise un bureau avec le vrai code de la 1.2.5, puis l’ouvre avec la version actuelle : réglages, fichiers et positions restent identiques. Les six thèmes, un import Conky et un import ConkyForge se remplacent sans superposition, et un groupe enregistré revient entier. Le contrôle Debian met aussi à jour le paquet 1.2.5 avec `apt`.

### Création et partage

- [x] Valider le parcours du ventilateur sur deux installations distinctes.
- [x] Tester les textures manquantes, archives invalides, doublons, versions incompatibles et ressources trop lourdes.
- [x] Vérifier le glisser-déposer, l’annulation, la sauvegarde, la réouverture et l’exportation.
- [x] Tester les données simulées, réelles et indisponibles, sur secteur et sur batterie.
- [x] Consigner les résultats de performance et les limites matérielles observées.

**État du jalon 1.2.13** — `test_transfer.py` crée le ventilateur, efface la première installation, puis ouvre, modifie et active le projet sur une seconde, avant de le renvoyer. Le même parcours a réussi entre trois conteneurs Debian sans réseau, avec un rendu identique au pixel près. Un projet d’un format plus récent affiche désormais « Version .atelier incompatible » au lieu d’une erreur d’archive.

**État du jalon 1.2.14** — Sur un portable réel, les 21 mesures ont été comparées à d’autres sources, sur secteur puis sur batterie. Les capteurs absents, la valeur de repli et la simulation ont été vérifiés dans les deux cas. Le [guide des performances](performances-1.2.10.md#mesures-de-la-1214) donne les résultats et les limites du matériel.

### Livraison

- [x] Finaliser les traductions française et anglaise, le guide utilisateur et la spécification du format `.atelier`.
- [x] Préparer un exemple modifiable et un tutoriel de création sans programmation.
- [x] Étendre GitHub Actions aux tests d’import, de rendu, de sauvegarde et de compatibilité.
- [x] Construire le paquet Debian, l’installer dans un environnement propre et vérifier sa reproductibilité.
- [x] Rédiger les notes dans `releases/v1.3.0.md` et vérifier la version du paquet.
- [x] Après validation, fusionner dans `main`, contrôler le tag `v1.3.0`, la release et les fichiers Debian et `SHA256SUMS`.

**État de la 1.3.0** — Le paquet est construit deux fois dans des conditions différentes, avec le même résultat. Il est installé dans un Debian 13 neuf, testé, puis mis à jour depuis la 1.2.5 et la 1.2.8. Le [harness](harness.md#rapports-github-actions) refuse un contrôle où manque une suite d’import, de rendu, de sauvegarde ou de compatibilité. L’[exécution sur GitHub](https://github.com/MaarekXL/conky-atelier/actions/runs/51641555349) a réussi avec 136 tests, aucun ignoré.

**État du jalon 1.2.14** — Le guide ([français](guide.fr.md), [anglais](guide.md)), le tutoriel ([français](tutoriel-ventilateur.md), [anglais](fan-tutorial.md)) et la description du format ([v1](format-atelier-v1.md), [v2](format-atelier-v2.md), [anglais](atelier-format.md)) décrivent la version actuelle. `test_language.py` ouvre les fenêtres principales dans les deux langues, vérifie que les guides nomment des commandes existantes et compare la description du format au code. Les pages 1.2.8 à 1.2.10 restent en français.

## 10. Périmètre des versions suivantes

| Version cible | Priorités proposées |
|---|---|
| **1.3.0** | GLB et glTF, format `.atelier`, éditeur visuel, matériaux de base, animations prédéfinies, données système et partage local. |
| 1.3.1 | Frise chronologique avancée, images clés et synchronisation. |
| 1.3.2 | Effets holographiques et matériaux avancés, selon les performances mesurées. |
| 1.4.0 | Bibliothèque communautaire en ligne. |
| 1.5.0 | Magasin de thèmes. |

**Première action proposée** — Constituer un petit jeu de modèles de test et valider l’import GLB et glTF avec Qt Quick 3D avant de figer le format `.atelier`.
