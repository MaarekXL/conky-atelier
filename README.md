# Conky Atelier

Animated dashboards for your Linux desktop: clock, weather, music and system readings, in 2D or 3D. Pick a model, or compose your own without programming. [Français](README.fr.md)

**[Download version 1.13.1](https://github.com/MaarekXL/conky-atelier/releases/latest)** · [Guide](docs/guide.md) · [Report a problem](https://github.com/MaarekXL/conky-atelier/issues)

![Choosing a model, matching the wallpaper, then changing the colors and the font in the Studio](docs/images/demo-en.webp)

Filmed without cuts on a virtual desktop.

| ![Cherry trees](atelier/examples/gallery/en-Cherry%20trees.jpg) | ![Rings](atelier/examples/gallery/en-Rings.jpg) | ![Campfire](atelier/examples/gallery/en-Campfire.jpg) |
|:---:|:---:|:---:|
| Cherry trees | Rings | Campfire |
| ![Planets](atelier/examples/gallery/en-Planets.jpg) | ![Glass](atelier/examples/gallery/en-Glass.jpg) | ![Hyperspace](atelier/examples/gallery/en-Hyperspace.jpg) |
| Planets | Glass | Hyperspace |
| ![Equalizer](atelier/examples/gallery/en-Equalizer.jpg) | ![Crystal](atelier/examples/gallery/en-Crystal.jpg) | ![Summer sky](atelier/examples/gallery/en-Summer%20sky.jpg) |
| Equalizer | Crystal | Summer sky |

Nine of the 36 models in the gallery, with sample readings.

## Install

| Your system | Package |
|---|---|
| Debian 13, Ubuntu 26.04 | [Debian package](#debian-package) |
| Ubuntu 24.04, Linux Mint 22 and others | [Flatpak](#flatpak) |

Cinnamon on X11 is the reference desktop. GNOME, KDE Plasma, Xfce and MATE were tried in virtual machines. Wayland support is experimental. See the [compatibility notes](docs/compatibilite.md) in French.

### Debian package

Download the [Debian package](packages/conky-atelier_1.13.1-1_all.deb) and run this command from the download directory.

```sh
sudo apt install ./conky-atelier_1.13.1-1_all.deb
```

### Flatpak

This command installs Atelier from its [Flatpak repository](https://maarekxl.github.io/flatpak/). The first installation also downloads the KDE runtime from Flathub, more than 1 GB.

```sh
flatpak install --user https://maarekxl.github.io/flatpak/conky-atelier.flatpakref
```

The next versions arrive with `flatpak update`. A Flatpak installed from a downloaded file must be [removed first](https://maarekxl.github.io/flatpak/); your themes are kept.

The Flatpak cannot read the busiest programs, the failed services or the available updates. Its desktop buttons only control the music. It was tried on Ubuntu 24.04 and Linux Mint 22 in containers, not on real desktops yet.

### First launch

Open **Conky Atelier** from the applications menu. The manager also starts at sign-in and is available from the system tray. On first use, it adds six official themes to the library and offers six models to try with one click. Choose **Settings → Language** for English, French or the desktop language.

After upgrading, quit the manager from the system tray and reopen it. The upgrade keeps imports, placements and sign-in preferences. The unmodified 1.1.1 dashboard becomes Canopée. If you edited the configuration or scripts, your copy stays in the library alongside the six official themes.

## What you can do

![Studio 2D with the Neon model](docs/images/studio-2d-en.jpg)

- **Start from a model.** Each one adapts to your computer, and you can add [models made by other people](docs/community-models.md).
- **Compose in Studio 2D**, with ready-made elements, layers and groups, or use **New dashboard…** to build one in a single window.
- **Show any reading:** processor, memory, disks, sensors, battery, network, weather, music, or a single disk or fan.
- **Animate without programming,** with keyframes, nine animated backgrounds and five 3D effects.
- **Match your desktop:** colors of your wallpaper, about 1,800 fonts from Google Fonts, and the screen of your choice.
- **Put buttons on the desktop** for applications, folders, music, sound and session.
- **Fade an element** depending on the time, the music or the processor load.

Atelier contacts no weather, font or public address service before you ask for it. The [release notes](https://github.com/MaarekXL/conky-atelier/releases) list the changes of each version.

## Studio 3D

![Studio 3D with the Planets model](docs/images/studio-3d-en.jpg)

Open **Studio 3D** to edit the sample planet or choose **File → New scene** to start from scratch. Add shapes, GLB or glTF models, lights and widgets. Place them with the mouse and change their materials. **Desktop test** opens a temporary preview. Press **Esc** to return to Studio.

The [guide](docs/guide.md) covers Studio step by step, lists the shortcuts and helps with common problems.

Start from the fan example and follow its [tutorial](docs/fan-tutorial.md).

## Portable projects

In **3D models**, open a model, adjust the camera and select **Export .atelier**. Fill in the author, version and license and confirm permission to share. The file includes the model, textures, camera settings and a thumbnail.

On another installation, double-click the file, drop it on the application or choose **Import → Atelier project…**. Review **Project details** and select **Add to library**. For a duplicate, keep a copy, update the existing project or cancel. Version 1 of the [format](docs/atelier-format.md) holds one model and version 2 holds a Studio scene. The active desktop remains unchanged.

## 3D models

1. Choose **Import → 3D model (GLB, glTF)…** or drop a local file on the main window. **3D models** also opens the library.
2. For glTF, keep binary buffers and PNG or JPEG textures alongside the file or in subfolders. Locate missing resources in the file picker or cancel without adding the model.
3. Drag with the left button to orbit or the right button to pan. Use the wheel or **−** and **+** to zoom. Double-click or select **Fit view** to reset the camera.
4. Select **Add to library**. Atelier packs geometry and textures into a standalone GLB under `$XDG_DATA_HOME/conky-atelier/models` (default `~/.local/share/conky-atelier/models`). Duplicate names get a number. Deletion affects only the library copy.

The preview shows the size of the file and its resources, mesh triangle count and declared animation clips. Importing a model leaves the active theme unchanged. Choose **Edit in Studio** to start a scene with the model and current camera settings.

Use trusted files. The viewer runs in a separate process with your account permissions. Import supports glTF 2.0 triangle meshes, embedded data and local relative paths. Remote URLs and unknown required extensions are rejected. Export without Draco or Meshopt compression. Initial limits are 128 MiB, two million triangles and 32 megapixels across all textures.

From a checkout, run `./harness fixtures` for an animated fan, a logo and two glTF examples including one missing texture.

## Reactor 3D

Select **Reactor 3D → Activate**. CPU load controls three spinning rings and a glowing core. The panel also displays the clock, CPU history, memory usage and battery level when available.

Under **Customize**, change the colors, font, size and opacity. Hide the particles, choose a still image or select a frame rate from 10 to 60 FPS. The default is 24 FPS with a 10 FPS cap on battery. Intervals in seconds control data sampling. The preview is a still frame with sample data.

Qt Quick 3D requires a compatible graphics driver. The manager waits for the renderer’s first frame before committing activation. Placement and profiles work as they do for classic themes. Upgrading preserves the current selection. The bundled scene in `atelier/Reactor.qml` uses local Linux system metrics.

## Customize a classic theme

Select **Canopée** (green dial), **Boréal** (analog), **Solaire** (light), **Nébuleuse** (orbital rings) or **Carbone** (terminal). Choose **Customize** to change three colors, font, size, background opacity and refresh intervals on AC and battery power. Select the sections to display. The panel adjusts its height automatically.

The preview uses the dashboard’s Cairo renderer with sample data. **Save** updates an active theme or stores the settings for the next launch. Choose **Activate** in the library or tray to replace the current desktop with one theme. If startup fails, Atelier tries to restore the previous desktop. Third-party themes retain their own settings and preview images.

## Desktop profiles

Use **Profiles** to switch between your original desktop, **Mobile** (clock and battery) and **Presentation** (no themes). Profiles are also available in the system tray. Initial names reflect the language at first launch.

1. Activate a theme and place its components using **Options → Position on desktop**.
2. Choose **Profiles → Save desktop as…** to capture the active themes, their positions and official theme settings.
3. An asterisk marks differences from the saved profile. Choose **Update current profile** before switching to keep those changes in the profile.

In **Settings**, choose optional profiles for plugging in and unplugging the charger. This is off by default. When enabled, Atelier checks power every 15 seconds and switches on a detected transition only if the desktop still matches the saved profile.

## Import themes

Import a folder, a ZIP or tar archive, or the URL of a public GitHub repository. The manager copies the files into your library and groups a theme’s configurations into one entry. Use **Activate** to switch themes. Under **Options**, choose an anchor point and margins, or drag an active component into position. Settings can restore the last selection, start a fixed selection, or start without themes.

The bundled dashboard shows the clock, battery, CPU load and temperature, memory, local disk usage and network activity. By default, it refreshes every second on AC and battery power. Disk totals refresh about every ten seconds and count each local storage device once. The dashboard reads Linux hardware sensors and labels fallback AMD temperature readings. Imported themes retain their own text.

## Create a skin with ConkyForge

Design your skin in [ConkyForge](https://github.com/Tasarte66/ConkyForge) and use **Forge Conky** to export it. In Atelier, select **Import → ConkyForge ZIP…**, open the export and click **Activate**. Atelier loads the supplied Lua file from the theme library and keeps the animation and text layers aligned when you move the skin.

If Forge downloads `weather.sh` separately, extract the ZIP, put the script next to the configuration files and import the folder. Widgets that reference external images, fonts or commands still need those resources on your machine.

## License

Conky Atelier is free software under the [GNU GPL version 3](LICENSE) or any later version. You may use, change and share it under the same license. It comes without warranty. The projects you create with Atelier remain yours.

## Build the package

From the repository root on Debian, run `./packaging/build-deb.sh`. The resulting architecture-independent package is written to `packages/`. The standalone dashboard configuration is in `conky.conf`. Its `scale`, `gap_x`, `gap_y`, `ac_interval` and `battery_interval` settings control size, position and refresh rate.

For development, run `./harness` and `./harness doctor`. With the package dependencies, Xvfb and xauth installed, `./harness check` tests the rebuilt package and captures the themes on a virtual display. Run `./packaging/check-deb.sh` for the Debian 13 check with Docker. See the [development guide](docs/harness.md) and [1.4 roadmap](docs/plan-1.4.md) in French.
