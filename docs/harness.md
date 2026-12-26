# Développer Conky Atelier avec le harness

Depuis la racine du dépôt sous Debian 13, lancer `./harness`. Cette commande en lecture seule affiche la version du paquet, la branche, les changements, les trois prochaines cases ouvertes du [plan 1.4](plan-1.4.md) et les derniers contrôles locaux. Le compteur reflète les cases cochées dans le document.

## Choisir une commande

| Besoin | Commande | Résultat |
|---|---|---|
| Diagnostiquer le poste | `./harness doctor` | Vérifie les exécutables et les imports PyQt6. |
| Itérer après une modification | `./harness test --changed` | Lance les suites concernées depuis les sources. |
| Inclure les commits d’une branche | `./harness test --changed --base origin/main` | Compare les fichiers actuels à l’ancêtre commun avec la référence locale indiquée. |
| Reproduire un cas | `./harness test -k failed_activation` | Filtre les noms des tests. |
| Vérifier toutes les sources | `./harness test` | Découvre les fichiers `tests/test_*.py`. |
| Inspecter le rendu | `./harness render` | Enregistre les six thèmes, la bibliothèque, l’éditeur de Reactor et la visionneuse 3D en PNG. Génère aussi `Turbine.atelier` (v1), `Orbite.atelier`, `Turbine-Studio.atelier`, `Ventilateur.atelier` et `Exemple.atelier` (v2), avec les captures de partage, du Studio et du test bureau. |
| Préparer les essais 3D | `./harness fixtures` | Génère quatre cas d’import indépendants dans un nouveau dossier. |
| Valider une modification | `./harness check` | Construit et extrait le paquet dans un répertoire temporaire, puis teste et capture cette copie. |
| Reproduire le contrôle GitHub Actions | `./packaging/check-deb.sh` | Installe le paquet dans Debian 13 sous Docker, exécute `./harness installed` et compare le SHA-256 au paquet versionné. |

Le lanceur utilise `/usr/bin/python3` et sa bibliothèque standard. Pour les contrôles graphiques, prévoir les dépendances de [packaging/control](../packaging/control), Xvfb, xauth et les polices DejaVu. Docker et le réseau servent à la vérification dans Debian vierge. La visionneuse nécessite `qml6-module-qtquick3d-assetutils` et `qt6-quick3d-assetimporters-plugin`. Le contrôle local fonctionne hors ligne. Pendant le développement, le paquet reconstruit peut différer du binaire publié. Seul le contrôle Docker exige leur identité.

## Rapports GitHub Actions

Sur les pull requests vers `main`, après fusion et lors des exécutions manuelles, le workflow Debian 13 lance la suite complète sur le paquet installé. Le résumé indique le nombre de tests, de tests ignorés, de captures validées et de tests par domaine : import, rendu, sauvegarde et compatibilité. Le contrôle échoue si une suite de l’un de ces domaines manque. Les suites sont listées dans `DOMAINS`, dans `tools/atelier_harness.py`. Dans **Actions**, ouvrir l’exécution puis télécharger l’archive `atelier-debian13-…` depuis **Artifacts**. La durée de conservation est de 14 jours.

Les rapports JSON, journaux et captures déjà produits sont également collectés en cas d’échec. La somme SHA-256 du paquet est ajoutée au moment de la comparaison. Si la construction ou l’installation échoue avant le lancement du harness, consulter le journal du job directement.

Pour conserver les mêmes fichiers lors d’une vérification Docker locale, lancer `ATELIER_REPORT_DIR="$PWD/.harness/debian" ./packaging/check-deb.sh`. Le dépôt reste monté en lecture seule dans le conteneur.

## Sélection des tests

Par défaut, `--changed` compare le contenu de travail à HEAD et inclut les fichiers non suivis hors exclusions Git. Les changements de Reactor, du QML et des shaders ciblent la suite Reactor. Les changements de la visionneuse, du lecteur glTF et de `ModelView.qml` ciblent `test_models.py`. Les fichiers Lua et la configuration Conky ciblent la suite Studio. Un guide sous `docs/` ou un module Python à suite ciblée ajoute `test_language.py`. Un fichier de test modifié ajoute sa propre suite. Les composants partagés, les chemins inconnus, une sélection vide et une archive sans Git déclenchent la suite complète. Une référence explicite introuvable produit une erreur.

## Lire un échec

Dans `.harness/<horodatage UTC>-<commande>/`, ouvrir `report.json`. Il indique le statut, le périmètre, la durée de chaque étape, les problèmes et les fichiers produits. Lire ensuite le journal correspondant, par exemple `tests.log`. Le code de sortie est non nul en cas d’échec, de test ignoré, de sélection sans résultat ou de dépassement du délai de 300 secondes par étape. Pour ajuster ce délai, utiliser par exemple `./harness check --timeout 600`.

Le dernier contrôle complet est affiché séparément des tests ciblés. Une empreinte signale si les sources ont changé depuis le contrôle. L’option `--out /chemin` déplace les rapports. Utiliser alors `./harness context --out /chemin` pour les retrouver. Les rapports et les captures restent locaux. Le dossier `.harness/` peut être supprimé après consultation.

## Quatre entrées pour le Studio 3D

`./harness fixtures` imprime le chemin d’un dossier contenant deux triangles texturés avec l’icône du projet. Les trois variantes permettent de vérifier séparément le chargement du modèle et la résolution de ses ressources.

| Entrée | Comportement attendu |
|---|---|
| `Turbine.glb` | Afficher un ventilateur en volume après un premier import et reconnaître l’animation Rotation. |
| `logo.glb` | Retrouver la géométrie et la texture embarquées sans fichier voisin. |
| `external/logo.gltf` | Charger le même modèle avec `mesh.bin` et `textures/logo.png` en chemins relatifs. |
| `missing-texture/logo.gltf` | Identifier la texture absente et proposer sa localisation sans valider un import incomplet. |

Le test du générateur compare les octets de géométrie et de texture des deux variantes complètes. Les tests de la visionneuse contrôlent le rendu texturé sous Xvfb, la caméra, le changement de modèle, l’annulation, la récupération d’une texture et la réouverture sans les fichiers sources.

## Transfert de projets

Utiliser `./harness test -k test_portable` pour contrôler le [format .atelier v1](format-atelier-v1.md), les archives incorrectes et les doublons. Le test graphique exporte un modèle texturé, supprime la bibliothèque d’origine, importe la copie par glisser-déposer et vérifie le cadrage après réouverture. Les changements de la visionneuse lancent les suites de modèles et de projets.

## Compatibilité et transfert · 1.2.13

`./harness test -k test_upgrade` extrait les paquets 1.2.5, 1.2.8 et 1.3.0 du dépôt. `tools/earlier_desktop.py` y prépare un bureau personnalisé avec le code de cette version et laisse les thèmes ouverts. Le test lance ensuite la version actuelle, compare les réglages, les fichiers et les positions, puis active chaque thème et compte les fenêtres.

`tools/earlier_project.py` enregistre un modèle avec la 1.2.7 et une scène avec la 1.2.8. La version actuelle les ouvre sans différence. En sens inverse, la 1.2.8 ouvre une scène fixe récente et refuse une scène animée avec un message clair. La 1.3.1 ouvre les scènes habituelles et refuse un tableau de bord. Commande : `./harness test -k ProjectTests`.

`tools/gallery_pictures.py` dessine les vignettes de la galerie dans les deux langues, avec les mêmes mesures d’exemple. Le relancer après un changement de modèle : `PYTHONPATH=atelier xvfb-run -a python3 tools/gallery_pictures.py`.

`./harness test -k test_fan_travels` déroule `tools/transfer.py` dans deux dossiers personnels séparés. Seul le dossier d’échange est commun. Les étapes `create`, `receive` et `return` peuvent aussi être lancées sur des machines ou des conteneurs différents.

`./packaging/check-deb.sh` construit le paquet deux fois, dans deux dossiers, avec un fuseau horaire et des droits par défaut différents, puis compare les octets. Après la comparaison du SHA-256 avec le paquet versionné, il installe la 1.2.5, puis la 1.2.8, la 1.3.0, la 1.3.1 et la 1.3.2, et met chacune à jour avec `apt`. Les versions obtenues sont écrites dans `upgrade.txt`.

## Portée de l’isolation

Chaque exécution utilise un dossier personnel temporaire, des répertoires XDG privés, une adresse de bus de session inactive, Xvfb et le rendu logiciel. Le contrôle visuel vérifie les dimensions et la présence de couleurs variées. Les captures permettent de relire la composition. Les tests de bascule simulent les services de session.

Cette isolation protège le bureau pendant les tests habituels. Le code lancé conserve les droits du compte courant. Utiliser des entrées maîtrisées. Un essai sur matériel réel reste nécessaire pour évaluer la fluidité 3D, la consommation et l’intégration à la session X11.


## Studio 3D · 1.2.8

Exécuter `./harness test -k test_visual_editor` pour les gestes Qt, la sélection, les groupes, les matériaux, les limites, la reprise des projets v1 et l’enregistrement v2. Le test de transfert supprime les fichiers d’origine avant la réouverture. Le test d’aperçu vérifie le retour à l’éditeur avec Échap et l’absence d’appel aux services de thèmes.

Avec `./harness check`, contrôler les 19 captures et les cinq projets produits dans le dossier du rapport. Dans `Studio 3D.png`, vérifier les anneaux et les poignées de la planète. Dans `Studio Turbine.png`, vérifier le modèle, la jauge et le graphique après annulation, rétablissement, sauvegarde et réouverture sans les sources. Dans `Test bureau.png`, vérifier que la grille, la lumière de repérage et les poignées sont masquées.

## Animations et données système · 1.2.9

Exécuter `./harness test -k test_motion` pour le moteur d’animation, les mesures lues dans une arborescence `/proc` et `/sys` factice, le format et l’inspecteur. Le test de référence vérifie 10, 65 et 120 tr/min pour une charge de 0, 50 et 100 %. Dans `Studio Animation.png`, vérifier la jauge à 80 % et les réglages de la liaison. Dans `Studio Exemple.png`, vérifier le halo autour du ventilateur, le titre et l’heure. `test_tutorial_steps_build_the_shipped_example` suit le [tutoriel](tutoriel-ventilateur.md) avec les commandes du Studio et compare le résultat à l’exemple fourni. Exécuter `./harness test -k test_desktop_scene` pour l’activation d’une scène. Les moteurs et les fenêtres X11 sont réels. `tools/fake_session.py` remplace `systemd-run`, `systemctl` et `journalctl`. Les tests comptent les fenêtres après un remplacement, une mise à jour, un échec et une restauration de session.

Exécuter `./harness test -k test_performance` pour les profils de qualité, la réduction des textures et la pause en plein écran. `./harness bench` mesure les moteurs sur l’écran et le GPU de la session en cours, sans activer de thème. Voir [Qualité et consommation](performances-1.2.10.md).

Ces tests ne mesurent ni la fluidité ni la consommation sur un GPU réel.
