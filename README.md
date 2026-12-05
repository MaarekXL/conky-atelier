# Conky Atelier

Qt 6 theme manager and system dashboard for Conky on Debian 13 with X11. [Français](README.fr.md)

## Install

Download the [Debian package](packages/conky-atelier_1.1.1-1_all.deb) and run this command from the download directory.

```sh
sudo apt install ./conky-atelier_1.1.1-1_all.deb
```

Open **Conky Atelier** from the applications menu. The manager also starts at sign-in and is available from the system tray. On first use, it adds the bundled dashboard to the library. Choose **Settings → Language** for English, French or the desktop language.

## Themes

Import a folder, a ZIP or tar archive, or the URL of a public GitHub repository. The manager copies the files into your library and groups a theme’s configurations into one entry. Use **Add to desktop** or **Replace** to activate themes. Under **Options**, choose an anchor point and margins, or drag an active component into position. Settings can restore the last selection, start a fixed selection, or start without themes.

The bundled dashboard shows the clock, battery, CPU load and temperature, memory, local disk usage and network activity. It refreshes every second on AC and battery power. Disk totals refresh about every ten seconds and count each local storage device once. The dashboard reads Linux hardware sensors and labels fallback AMD temperature readings. Imported themes retain their own text.

## Create a skin with ConkyForge

Design your skin in [ConkyForge](https://github.com/Tasarte66/ConkyForge) and use **Forge Conky** to export it. In Atelier, select **Import → ConkyForge ZIP…**, open the export and click **Add to desktop**. Atelier loads the supplied Lua file from the theme library and keeps the animation and text layers aligned when you move the skin.

If Forge downloads `weather.sh` separately, extract the ZIP, put the script next to the configuration files and import the folder. Widgets that reference external images, fonts or commands still need those resources on your machine.

## Build the package

From the repository root on Debian, run `./packaging/build-deb.sh`. The resulting architecture-independent package is written to `packages/`. The standalone dashboard configuration is in `conky.conf`. Its `scale`, `gap_x`, `gap_y`, `ac_interval` and `battery_interval` settings control size, position and refresh rate.

Run the regression tests with `PYTHONPATH=atelier /usr/bin/python3 -m unittest discover -s tests`.

![Conky Dashboard](apercu-conky.png)
