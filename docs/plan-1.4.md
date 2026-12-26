# Conky Atelier 1.4 · Galerie, studio rapide et mesures complètes

**Statut** — Étape 1 publiée dans la 1.3.1. Étape 2 publiée dans la 1.3.2. Étape 3 publiée dans la 1.4.0. Étape 4 commencée dans la 1.5.0 : le dépôt est public, Flathub et le catalogue en ligne restent à faire. Étape 5 publiée dans la 1.6.0, complétée par la 1.12.1. Étapes 6 à 13 publiées dans la 1.13.0. Les autres cases ouvertes demandent du vrai matériel ou une autre personne. Cocher uniquement les tâches dont le résultat a été vérifié.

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
- [x] Mesurer le parcours : du premier lancement au bureau personnalisé en moins de deux minutes.

Mesure du 25 décembre 2026, avec la 1.5.3 en Flatpak, sans aucune donnée enregistrée, sur un bureau virtuel et avec le rendu logiciel. De vrais clics suivent chaque parcours. Le temps des gestes est une estimation : 2,65 s par clic, pour choisir, viser et cliquer.

| Parcours | Clics | Attente de la machine | Gestes estimés | Total |
|---|---|---|---|---|
| Galerie, puis **Activer sur le bureau** | 4 | 2,8 s | 11 s | 14 s |
| Assistant : disposition, couleurs, mesures | 6 | 2,7 s | 16 s | 19 s |
| Galerie, puis nouvelles couleurs dans le Studio | 8 | 3,9 s | 21 s | 25 s |

Il reste au moins 95 secondes pour lire et hésiter. Aucune personne découvrant l’application n’a encore été chronométrée.

Défauts trouvés et corrigés dans la 1.5.3 :

- Un modèle avec des pièces 3D, comme **Horlogerie**, pouvait afficher une erreur au lieu de s’activer.
- Le Studio restait ouvert devant le bureau après une activation ou une annulation. La bibliothèque revient maintenant seule.
- Une scène de la bibliothèque ne pouvait plus être modifiée. Le bouton **Modifier dans le Studio** la rouvre.
- L’image de la bibliothèque n’avait pas les jauges.
- Dans le Flatpak, les programmes ne sont pas lisibles et laissaient des lignes vides. Des informations sur le système les remplacent.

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

- [x] Rendre le dépôt public, avec des captures.
- [x] Ajouter une courte vidéo de démonstration au README, en français et en anglais.
- [x] Étudier Wayland avec un prototype : KDE et les bureaux compatibles `layer-shell`, puis GNOME, qui demande une autre solution. Résultats dans [Compatibilité](compatibilite.md).
- [x] Prendre en charge Wayland dans l’application pour les bureaux `layer-shell`, à titre expérimental.
- [ ] Vérifier Wayland sur un vrai bureau KDE et sur GNOME.
- [x] Vérifier Debian, Ubuntu et Linux Mint, puis choisir un format pour les autres distributions. Résultats dans [Compatibilité](compatibilite.md).
- [x] Construire un Flatpak d’essai et vérifier les mesures et les thèmes. Résultats dans [Compatibilité](compatibilite.md#flatpak).
- [x] Rétablir le thème à l’ouverture de session depuis le Flatpak, essayé avec une session simulée.
- [ ] Confirmer ce retour après une vraie reconnexion, sur Cinnamon, GNOME et KDE.
- [x] Essayer le Flatpak sur Ubuntu 24.04 et Linux Mint 22, avec les fichiers ouverts par le portail, dans des conteneurs.
- [x] Construire le Flatpak de la 1.13.0, puis celui de la 1.13.1, avec sa fiche et ses licences, et choisir la licence GPL-3.0-or-later.
- [x] Proposer le Flatpak en téléchargement, à côté du paquet Debian, dans le dépôt public.
- [x] Ouvrir un [dépôt Flatpak signé](depot-flatpak.md), pour installer Atelier en une commande et recevoir les mises à jour.
- [ ] Confirmer une mise à jour depuis ce dépôt, à la prochaine version.
- [ ] Déposer la demande sur Flathub, avec une recette écrite sans IA.
- [x] Accepter les modèles de la communauté, avec contrôle du fichier et licence obligatoire.
- [ ] Ouvrir un catalogue en ligne de ces modèles.

## Étape 5 · Plus de styles que ConkyForge

Comparaison du 25 décembre 2026 avec la [version 3.0.0 de ConkyForge](https://github.com/Tasarte66/ConkyForge), d’après sa documentation. ConkyForge n’a pas été installé.

| | ConkyForge 3.0.0 | Atelier 1.6.0 |
|---|---|---|
| Aperçu | Le canevas n’est pas un aperçu exact, d’après son README | Le même dessin dans le Studio et sur le bureau |
| Résultat | Archive ZIP avec un script Lua à installer | Activation en un clic, avec retour au thème précédent en cas d’échec |
| 3D | Globe dessiné en 2D | Scènes 3D, modèles GLB, ombres et animations |
| Modèles prêts | Non comparés | 25, adaptés à l’ordinateur |
| Styles | Barres, anneaux, spirales, égaliseurs | 13 styles de barres, 14 de jauges, 8 de graphiques et 4 d’horloges, en plus du dessin habituel |
| Météo, musique, horloge à aiguilles | Oui | Oui |
| Texte défilant, image animée | Oui | Oui, depuis la 1.7.0 |
| Adresse IP publique, courriels non lus | Oui | Non |

- [x] Ajouter des styles aux barres, aux jauges, aux graphiques, et une horloge à aiguilles.
- [x] Ajouter treize modèles, dont les styles XP, Windows 7 et 95, sans logo ni image de Microsoft.
- [x] Ajouter la météo et la musique. Rien n’est envoyé avant le choix d’une ville.
- [x] Auditer le code et garder les règles dans `test_hygiene.py`.
- [x] Mesurer la consommation des treize nouveaux modèles sur un vrai bureau. Résultats dans [Performances](performances-1.2.10.md#modèles-ajoutés-dans-la-160).
- [x] Ajouter l’adresse IP publique, après accord de l’utilisateur. Fait dans la 1.12.1.
- [ ] Décider des courriels non lus, qui demandent un mot de passe.

## Étape 6 · Mouvement et effets

- [x] Faire défiler un texte trop long, dont le titre de la musique. Un texte court ne coûte rien.
- [x] Afficher des GIF et des PNG animés, convertis à l’import en une planche contrôlée.
- [x] Ajouter les images clés, la lecture inversée, les courbes d’accélération et la synchronisation de plusieurs objets.
- [x] Ajouter les effets verre, cristal, hologramme, énergie et lave, avec leur [coût mesuré](performances-1.2.10.md#effets-3d-de-la-170).

## Étape 7 · Pixel art, anime et shaders

- [x] Refaire les styles XP, Windows 7 et 95 avec leur bureau, leur menu Démarrer et les logos redessinés. Ajouter Windows 11.
- [x] Ajouter quatre modèles en pixel art, avec une police et des styles de widgets.
- [x] Ajouter trois modèles anime, avec des personnages et des paysages originaux.
- [x] Ajouter neuf fonds calculés par un shader, lisses ou en pixel art, avec leur [coût mesuré](performances-1.2.10.md#modèles-et-shaders-de-la-180).
- [x] Avant toute publication, retirer les logos Windows redessinés, qui sont des marques de Microsoft. Le signe d’Atelier les remplace.

## Étape 8 · Studio 2D et thèmes à composer

- [x] Ajouter un onglet Studio 2D à côté du Studio 3D : cadre à la souris, positions en pixels, alignement, répartition, verrou, copier-coller et menu du clic droit.
- [x] Réorganiser la fenêtre principale : ce qu’on peut créer, puis les thèmes, avec une recherche et une seule action principale.
- [x] Donner un nom et une icône à chaque mesure des styles XP, Windows 7, 95 et 11.
- [x] Découper les 35 modèles en éléments nommés, et les proposer dans la fenêtre **Éléments**.
- [ ] Faire essayer le Studio 2D à une personne qui ne le connaît pas.

## Étape 9 · Boutons sur le bureau

- [x] Définir une liste fermée d’actions : applications, dossiers, musique, son, session. Aucune commande libre dans un projet partagé.
- [x] Recevoir le clic sur les boutons seulement, et le laisser au bureau partout ailleurs, sous X11 et sous Wayland `layer-shell`.
- [x] Ajouter **Au clic** au Studio, des boutons tout prêts aux éléments et un réglage **Réagir aux clics** par thème.
- [x] Relier les menus Démarrer, les barres des tâches et les commandes de musique des modèles.
- [x] Essayer les fenêtres de confirmation sur GNOME, KDE, Xfce et MATE, jusqu’à la vraie fermeture et au vrai arrêt.

## Étape 10 · Plans et estompe

- [x] Ranger les objets dans trois plans, à masquer, verrouiller ou estomper d’un geste. Trier les modèles de la galerie sans changer leur dessin.
- [x] Régler l’opacité, le flou et les bords fondus d’un objet, d’un groupe, d’un plan ou du thème.
- [x] Laisser voir le bureau derrière un thème, avec un réglage **Opacité du thème** par thème.
- [x] Estomper selon une mesure ou l’heure, avec des conditions toutes prêtes. Ajouter le modèle **Flottant**.
- [x] Mesurer le coût du flou et des bords fondus sur la carte graphique du PC.
- [x] Essayer la transparence sur GNOME, KDE, Xfce et MATE, avec leurs gestionnaires de fenêtres dans des conteneurs.

## Étape 11 · Consolidation

- [x] Adapter la fenêtre des thèmes à MATE et à KDE, où elle disparaissait après un clic sur le bureau.
- [x] Essayer le Studio sur le vrai écran : glisser un objet, changer de plan, estomper, annuler.
- [x] Essayer les boutons de **Flottant** avec un vrai lecteur de musique, et respecter l’attente des règles quand rien ne bouge.
- [x] Replier les réglages peu utilisés du panneau de droite.
- [x] Essayer Atelier dans une session complète de GNOME, KDE, Xfce et MATE. Fait dans des machines virtuelles, sous X11 et sous Wayland. Six défauts corrigés, voir [la compatibilité](compatibilite.md#sessions-complètes).
- [ ] Faire essayer le Studio 2D dix minutes à quelqu’un d’autre.

## Étape 12 · Polices et capteurs

- [x] Choisir une police de Google Fonts pour une scène, avec sa licence et sa copie dans le projet. Essayé avec Orbitron, téléchargée puis rouverte sans réseau.
- [x] Lire la charge des cartes Intel, la température et l’énergie des cartes `xe`, les ventilateurs des cartes et la puissance du processeur, et distinguer plusieurs cartes NVIDIA.
- [x] Nommer les sondes par fabricant, et écrire la page [D’où viennent les mesures](capteurs.md).
- [x] Donner l’adresse IP privée, et l’adresse publique après accord.
- [ ] Essayer les mesures sur une vraie carte AMD, NVIDIA et Intel séparée.

## Étape 13 · Accord avec le bureau

- [x] Accorder les couleurs d’une scène au fond d’écran, ou à une image choisie, avec des textes lisibles. Recherche essayée sur les vrais réglages de Cinnamon, GNOME, KDE, Xfce et MATE.
- [x] Choisir l’écran d’un thème du Studio ou de Reactor, et le suivre quand l’écran est débranché puis rebranché. Essayé sur deux écrans virtuels avec Muffin, Mutter, KWin, Xfwm4, Marco et Sway.
- [ ] Essayer le choix de l’écran avec deux vrais moniteurs.
- [x] Accueillir au premier lancement : six modèles qui s’affichent d’un clic, couleurs du fond d’écran, retour au thème précédent. Essayé dans des sessions neuves de GNOME et de KDE.

## Versions proposées

| Version | Contenu |
|---|---|
| 1.3.1 | Étape 1, mesures complètes |
| 1.3.2 | Étape 2, studio rapide |
| **1.4.0** | Étape 3, douze modèles et galerie. La 1.3.3 prévue avec six modèles n’est pas nécessaire. |
| **1.5.0** | Étape 4, modèles de la communauté et Wayland `layer-shell` |
| **1.5.1** | Étape 4, Flatpak d’essai. Paquet Debian sans nouveauté visible, non publié |
| **1.5.2** | Étape 1, mises à jour disponibles. Publié avec la 1.6.0 |
| **1.5.3** | Étape 2, parcours mesuré et corrigé. Publié avec la 1.6.0 |
| **1.6.0** | Étape 5, styles, 25 modèles, météo et musique |
| **1.7.0** | Étape 6, mouvement et effets. Publié avec la 1.13.0 |
| **1.8.0** | Étape 7, pixel art, anime, shaders et 35 modèles. Publié avec la 1.13.0 |
| **1.9.0** | Étape 8, Studio 2D, éléments et fenêtre principale. Publié avec la 1.13.0 |
| **1.10.0** | Étape 9, boutons sur le bureau. Publié avec la 1.13.0 |
| **1.11.0** | Étape 10, plans, estompe et 36 modèles. Publié avec la 1.13.0 |
| **1.12.0** | Étape 11, consolidation : MATE, KDE, règles et panneau du Studio. Publié avec la 1.13.0 |
| **1.12.1** | Étape 12, polices de Google Fonts, capteurs AMD, Intel et NVIDIA, adresses IP. Publié avec la 1.13.0 |
| **1.13.0** | Étape 13, accord avec le bureau |
| **1.13.1** | Vraies mesures dès l’affichage d’un thème, adresse du dépôt et licence dans le paquet Debian |

Les images clés et les effets holographiques, prévus pour la 1.3.1 et la 1.3.2 dans le [plan 1.3](plan-1.3.md), sont arrivés dans la 1.7.0. Ils apportaient moins à un nouvel utilisateur.
