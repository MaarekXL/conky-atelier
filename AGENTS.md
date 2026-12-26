# Conky Atelier

Commencer par `./harness` pour identifier la version, les changements, les vérifications précédentes et les tâches ouvertes. La demande en cours fixe le périmètre. [Le plan 1.4](docs/plan-1.4.md) décrit ce qui est fait et ce qui reste à faire. Cocher uniquement les tâches dont le résultat a été vérifié.

## Où intervenir

| Composant | Sources | Tests à consulter |
|---|---|---|
| Bibliothèque, import, processus, restauration | `atelier/library.py`, `atelier/app.py` | `test_regressions.py`, `test_studio.py` |
| Accueil au premier lancement | `atelier/welcome.py`, `atelier/app.py`, `atelier/library.py` | `test_welcome.py`, `test_language.py`, `./harness render` |
| Profils, migrations, rendu Cairo | `atelier/studio.py`, `dashboard.lua`, `materiel.lua`, `conky.conf` | `test_studio.py`, `test_upgrade.py` |
| Éditeur, placement | `atelier/editor.py`, `atelier/placement.py` | `test_studio.py`, `test_reactor.py` |
| Textes français et anglais, guides, format documenté | `atelier/language.py`, `docs/guide*.md`, `docs/*tutor*.md`, `docs/*format*.md`, `README*.md` | `test_language.py` |
| Import et aperçu glTF | `atelier/model_import.py`, `atelier/model_viewer.py`, `atelier/ModelView.qml` | `test_models.py`, `./harness fixtures` |
| Projets portables | `atelier/portable.py`, `atelier/project_dialog.py`, `docs/format-atelier-v1.md`, `docs/format-atelier-v2.md` | `test_portable.py`, `test_transfer.py`, `./harness render` |
| Studio 3D et projets v2 | `atelier/visual_editor.py`, `atelier/Studio.qml`, `atelier/scene_actions.py`, `atelier/scene_store.py`, `atelier/examples/`, `docs/studio-1.2.8.md`, `docs/tutoriel-ventilateur.md` | `test_visual_editor.py`, `./harness render` |
| Tableaux de bord : assistant, blocs, palettes, vue 2D | `atelier/assistant.py`, `atelier/blocks.py`, `atelier/scene_actions.py`, `atelier/visual_editor.py` | `test_dashboard.py`, `test_language.py`, `./harness render` |
| Studio 2D : cadre, alignement, calques, éléments | `atelier/visual_editor.py`, `atelier/scene_actions.py`, `atelier/layers.py`, `atelier/elements.py`, `atelier/fold.py`, `atelier/Studio.qml` | `test_studio_2d.py`, `test_language.py`, `./harness render` |
| Galerie, modèles et modèles de la communauté | `atelier/gallery.py`, `atelier/templates*.py`, `atelier/kit.py`, `atelier/desk.py`, `atelier/forms.py`, `atelier/community.py`, `atelier/examples/gallery/` | `test_gallery.py`, `test_community.py`, `test_language.py`, `./harness render` |
| Dessin des scènes et styles des widgets | `atelier/scene_canvas.py`, `atelier/Studio.qml`, `atelier/Widgets.js`, `atelier/pictures.py`, `atelier/effect.vert`, `atelier/shader.vert`, `atelier/*.frag` sauf `plasma.frag`, `atelier/Pixel.ttf`, `tools/pixel_font.py` | `test_styles.py`, `test_shaders.py`, `test_moving.py`, `test_effects.py`, `test_performance.py`, `./harness render` |
| Services en ligne, météo, adresse publique et musique | `atelier/online.py`, `atelier/background.py`, `atelier/weather.py`, `atelier/weather_dialog.py`, `atelier/media.py` | `test_weather.py` |
| Couleurs du fond d’écran | `atelier/wallpaper.py`, `atelier/blocks.py`, `atelier/assistant.py` | `test_wallpaper.py`, `test_dashboard.py` |
| Polices de Google Fonts | `atelier/google_fonts.py`, `atelier/font_dialog.py`, `atelier/scene_store.py`, `atelier/Studio.qml` | `test_fonts.py`, `test_shaders.py` |
| Capteurs par fabricant | `atelier/metrics.py`, `atelier/nvidia.py`, `atelier/drm.py`, `atelier/drivers.py`, `atelier/metric_picker.py`, `docs/capteurs.md`, `docs/sensors.md` | `test_motion.py`, `test_language.py` |
| Animations et données système | `atelier/motion.py`, `atelier/motion_panel.py`, `atelier/metrics.py`, `docs/animations-1.2.9.md` | `test_motion.py`, `test_keyframes.py`, `test_visual_editor.py`, `./harness render` |
| Scène du Studio sur le bureau | `atelier/scene_player.py`, `atelier/library.py`, `atelier/app.py` | `test_desktop_scene.py`, `test_regressions.py` |
| Choix de l’écran | `atelier/screens.py`, `atelier/placement.py`, `atelier/reactor.py`, `atelier/scene_player.py` | `test_screens.py` avec xrandr, `test_wayland.py` |
| Plans, estompe et règles | `atelier/fading.py`, `atelier/rules.py`, `atelier/Veil.qml`, `atelier/veil.frag`, `atelier/layers.py`, `atelier/scene_store.py` | `test_fading.py` avec picom, `test_studio_2d.py`, `./harness render` |
| Clics sur le bureau | `atelier/actions.py`, `atelier/clicks.py`, `atelier/click_dialog.py` | `test_clicks.py` avec xdotool, `test_wayland.py` |
| Bureau Wayland | `atelier/wayland.py`, `atelier/Layer.qml`, `docs/compatibilite.md` | `test_wayland.py`, avec Sway, Weston et grim installés |
| Flatpak d’essai | `atelier/sandbox.py`, `atelier/autostart.py`, `packaging/flatpak/`, `packaging/build-flatpak.sh`, `packaging/flatpak-repo.sh`, `docs/compatibilite.md`, `docs/depot-flatpak.md` | `test_sandbox.py`, `test_autostart.py`, puis construction locale |
| Qualité, pause en plein écran, mesures | `atelier/performance.py`, `tools/benchmark.py`, `docs/performances-1.2.10.md` | `test_performance.py`, `./harness bench` |
| Reactor 3D | `atelier/reactor.py`, `atelier/Reactor.qml`, `atelier/plasma.*` | `test_reactor.py` |
| Outillage et paquet Debian | `tools/`, `harness`, `packaging/`, `.github/workflows/debian.yml` | `test_harness.py`, `test_hygiene.py`, `./packaging/check-deb.sh` |

## Boucle de travail

1. Reproduire le défaut ou préciser le résultat attendu. Ajouter un test de régression quand c’est pertinent.
2. Itérer avec `./harness test --changed` ou `./harness test -k nom_du_test`. Pour une branche déjà commitée, ajouter `--base origin/main` à `test --changed` si la référence existe.
3. Vérifier le paquet avec `./harness check`. Examiner les captures pour un changement visuel. Après une modification de la chaîne Debian, lancer aussi `./packaging/check-deb.sh` avec Docker.
4. Relire le diff et communiquer les contrôles réellement exécutés, les limites et les points restant à valider. Les rapports locaux restent sous `.harness/`.

## Comportements à préserver

- L’activation directe remplace le thème précédent. Un échec restaure la sélection et le bureau. Un profil peut restaurer un groupe explicite.
- Préserver les réglages, placements, imports et thèmes modifiés lors des migrations. Maintenir les interfaces française et anglaise.
- Pour les essais automatisés, utiliser le bureau virtuel. Simuler les appels aux services de session. L’installation sur le bureau réel, la fusion et la publication sont des opérations distinctes.
- Les modules Python sont chargés à plat. Vérifier que les nouvelles ressources sont embarquées par `packaging/build-deb.sh`.

Voir le [guide du harness](docs/harness.md) pour les cas de test 3D et le diagnostic des échecs.
