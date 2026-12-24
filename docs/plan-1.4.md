# Conky Atelier 1.4 · Galerie, studio rapide et mesures complètes

**Statut** — Étape 1 publiée dans la 1.3.1. Étape 2 publiée dans la 1.3.2. Étape 3 publiée dans la 1.4.0. Étape 4 commencée dans la 1.5.0, publication à faire. Cocher uniquement les tâches dont le résultat a été vérifié.

## Objectif

Un nouvel utilisateur choisit un beau tableau de bord, l’adapte et l’affiche en moins de deux minutes, sans lire de guide. Un utilisateur avancé y affiche n’importe quelle mesure de son système.

## Point de départ · 1.3.0

| Domaine | Aujourd’hui | Manque |
|---|---|---|
| Modèles | Six thèmes, dont cinq classiques et Reactor 3D, une planète de démonstration et un exemple modifiable | Une galerie de modèles modifiables |
| Mesures | 21, pour l’ordinateur entier | Détail par cœur, disque, interface, processus et capteur |
| Studio | Objets ajoutés et reliés un par un | Blocs déjà reliés, assistant, édition 2D |
| Bureaux | Debian 13 avec X11 | Wayland et autres distributions |

## Étape 1 · Toutes les mesures

Cette étape passe en premier : les modèles de la galerie en dépendent.

- [x] Choisir l’élément mesuré : cœur, disque, point de montage, interface réseau, ventilateur ou sonde.
- [x] Processeur : charge et fréquence par processeur, charge moyenne, temps d’attente. Le noyau réserve la puissance à l’administrateur.
- [x] Mémoire : swap, cache, pression mémoire.
- [x] Disques : lecture, écriture, activité, espace par point de montage. La température est dans les sondes, quand le disque la fournit.
- [x] Réseau : total échangé, adresse locale, débit par interface.
- [x] Capteurs : toutes les températures, tous les ventilateurs et toutes les tensions de `/sys/class/hwmon`.
- [ ] Vérifier un ventilateur sur un ordinateur qui en déclare un.
- [x] Cartes graphiques : fréquence et temps d’éveil Intel, plus de mesures AMD, lecture par la bibliothèque NVIDIA.
- [ ] Vérifier AMD et NVIDIA sur de vraies cartes.
- [x] Système : programmes les plus actifs, nombre de processus, services en échec, nom et version.
- [x] Mises à jour disponibles sur Debian, Ubuntu et Linux Mint, avec `apt`.
- [x] Afficher la valeur en direct dans une liste avec recherche, et signaler les capteurs absents de cet ordinateur.
- [x] Vérifier qu’une mesure non utilisée ne coûte rien.

## Étape 2 · Studio facile et rapide

- [x] Blocs prêts à poser, déjà reliés et stylés : processeur, mémoire, disque, réseau, batterie, horloge, processus.
- [x] Glisser une mesure sur la scène pour créer le widget qui convient.
- [x] Changer toutes les couleurs et la police de la scène en un clic, avec des palettes.
- [x] Mode 2D : vue de face, grille, alignement automatique, sans profondeur à gérer.
- [x] Assistant : disposition, couleurs, mesures, puis **Activer**.
- [x] Adapter la taille de la scène à l’écran.
- [ ] Mesurer le parcours : du premier lancement au bureau personnalisé en moins de deux minutes.

## Étape 3 · Galerie de douze modèles

Chaque modèle est une scène modifiable, créée pour Atelier, avec sa miniature et une licence claire. Il est composé à l’ouverture, pour s’adapter à l’ordinateur et à la langue, puis s’enregistre en `.atelier`.

| 2D | Idée | 3D | Idée |
|---|---|---|---|
| Minimal | Heure, date et trois valeurs | Réacteur | Cœur lumineux et anneaux du processeur |
| Aiguilles | Compteurs de voiture | Système solaire | Une planète par mesure |
| Terminal | Texte vert et barres | Ville | Un immeuble par cœur |
| Colonne | Barre latérale complète | Turbine | Ventilateurs réels du PC |
| Flux | Graphiques réseau et disque | Cristal | Mémoire et pression |
| Verre | Cartes translucides | Horloge mécanique | Engrenages et heure |

- [x] Réaliser les douze modèles.
- [x] Ouvrir une galerie avec aperçu animé, recherche et bouton **Activer**.
- [x] Tester chaque modèle en trois tailles d’écran, sans batterie, sans carte graphique mesurable et hors réseau.
- [x] Mesurer le coût de chaque modèle et l’afficher dans la galerie. La mesure se fait dans l’aperçu, sur l’ordinateur de l’utilisateur.
- [x] Mesurer la consommation des douze modèles sur un vrai bureau. Résultats dans [Performances](performances-1.2.10.md#modèles-de-la-galerie).
- [ ] Refaire cette mesure sur batterie.

## Étape 4 · Atteindre le public

- [ ] Rendre le dépôt public, avec des captures et une courte vidéo. Décision du propriétaire.
- [x] Étudier Wayland avec un prototype : KDE et les bureaux compatibles `layer-shell`, puis GNOME, qui demande une autre solution. Résultats dans [Compatibilité](compatibilite.md).
- [x] Prendre en charge Wayland dans l’application pour les bureaux `layer-shell`, à titre expérimental.
- [ ] Vérifier Wayland sur un vrai bureau KDE et sur GNOME.
- [x] Vérifier Debian, Ubuntu et Linux Mint, puis choisir un format pour les autres distributions. Résultats dans [Compatibilité](compatibilite.md).
- [x] Construire un Flatpak d’essai et vérifier les mesures et les thèmes. Résultats dans [Compatibilité](compatibilite.md#flatpak).
- [x] Rétablir le thème à l’ouverture de session depuis le Flatpak, essayé avec une session simulée.
- [ ] Confirmer ce retour après une vraie reconnexion, sur Cinnamon, GNOME et KDE.
- [x] Essayer le Flatpak sur Ubuntu 24.04 et Linux Mint 22, avec les fichiers ouverts par le portail, dans des conteneurs.
- [ ] Publier le Flatpak.
- [x] Accepter les modèles de la communauté, avec contrôle du fichier et licence obligatoire.
- [ ] Ouvrir un catalogue en ligne de ces modèles. Demande un dépôt public.

## Versions proposées

| Version | Contenu |
|---|---|
| 1.3.1 | Étape 1, mesures complètes |
| 1.3.2 | Étape 2, studio rapide |
| **1.4.0** | Étape 3, douze modèles et galerie. La 1.3.3 prévue avec six modèles n’est pas nécessaire. |
| **1.5.0** | Étape 4, modèles de la communauté et Wayland `layer-shell` |
| **1.5.1** | Étape 4, Flatpak d’essai. Paquet Debian sans nouveauté visible, non publié |
| **1.5.2** | Étape 1, mises à jour disponibles. Non publié |

Les images clés et les effets holographiques, prévus pour la 1.3.1 et la 1.3.2 dans le [plan 1.3](plan-1.3.md), passent après la 1.4.0. Ils apportent moins à un nouvel utilisateur.
