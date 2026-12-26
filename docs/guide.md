# Conky Atelier guide

This guide covers version 1.13.1. Features marked **1.3** are missing from 1.2.8 and earlier. [Français](guide.fr.md)

- [Choose and adjust a theme](#choose-and-adjust-a-theme)
- [Start from a gallery model](#start-from-a-gallery-model)
- [Create a dashboard](#create-a-dashboard)
- [Compose in Studio 2D](#compose-in-studio-2d--19)
- [Create a scene in Studio 3D](#create-a-scene-in-studio-3d)
- [Animate the scene](#animate-the-scene--13)
- [Link the scene to your computer](#link-the-scene-to-your-computer--13)
- [Show the scene on your desktop](#show-the-scene-on-your-desktop--13)
- [Save and share](#save-and-share)
- [Solve a problem](#solve-a-problem)

For a first try, start with the [fan tutorial](fan-tutorial.md).

## Choose and adjust a theme

At the first launch, the **Welcome** window offers six models (1.13). Click one: it appears on the desktop right away. Try as many as you like, the library keeps only the last one. **Match the colors of my wallpaper** repaints the model, except **Cherry trees** and **Campfire**, which are drawings. A button puts the original theme back. **Done** closes this window for good: it does not come back at later launches.

1. Open Conky Atelier from the applications menu. When you close the window, the manager stays in the system tray. GNOME has no tray: open Atelier again from the menu, and stop it with **Settings → Quit manager** (1.13).
2. On the left, **Create** offers the four ways to start, and **My themes** holds your library. A green dot marks the theme on display. The search field filters the list (1.9.0).
3. Select a theme, then **Activate**, or double-click it. A right click gives the other actions. The new theme replaces the one on display. If it fails to start, Atelier tries to restore the previous desktop.
4. **Customize** changes the colors, font, size and sections of the five classic themes and Reactor 3D. For a Studio scene, it changes the quality, and **Edit in Studio** opens the scene again (1.5.3). Then click **Activate** in Studio to replace the one on the desktop.
5. **Options → Position on desktop…** sets a corner and margins, or lets you drag the theme with the mouse. With several screens, it also sets [the one of the theme](#choose-the-screen-of-a-theme--113).

**Remove from desktop** stops a theme and keeps it in the library.

**Profiles** store a whole desktop: active themes, positions and settings. **Save desktop as…** creates a profile. An asterisk marks a desktop that differs from its profile. **Update current profile** keeps your changes.

**Settings** holds the language, the themes started at sign-in and the profile to use when you plug in or unplug the charger.

**Import** accepts a Conky theme folder, a ZIP or tar archive, a ConkyForge export, a public GitHub repository, a 3D model or an `.atelier` project. A Conky theme can run commands with your account permissions. Import only from sources you trust.

## Start from a gallery model

**Choose a model…**, in the main window, or **File → Gallery…**, in Studio, offers 36 models: twelve since 1.4.0, thirteen added in 1.6.0, ten in 1.8.0 and one in 1.11.0. The preview is animated and uses the readings of your computer.

1. Search for a model, or filter with **2D** and **3D**. Try `anime`, `pixel`, `shader` or `windows`.
2. Click **Activate on desktop**, or **Edit in Studio** to adapt it.

| Model | Type | Content |
|---|---|---|
| **Minimal** | 2D | Time, date and three values |
| **Needles** | 2D | Car dials |
| **Terminal** | 2D | Green text, bars and busy programs |
| **Sidebar** | 2D | The whole computer in a column |
| **Streams** | 2D | Graphs of the network and the disks |
| **Glass** | 2D | Translucent cards |
| **XP style** | 2D | Green hill, start menu and My Computer |
| **Windows 7 style** | 2D | Start menu, glass window and gadgets |
| **95 style** | 2D | Gray start menu, submenu and system monitor |
| **Windows 11 style** | 2D | Centered start menu, widgets and quick settings |
| **Gel** | 2D | Pinstripes and gel bars |
| **Pocket** | 2D | Liquid crystal screen |
| **Rings** | 2D | Five rings around the time |
| **Neon** | 2D | Glowing circles above a sunset |
| **Equalizer** | 2D | One column for each processor |
| **Liquid** | 2D | Tanks that fill up |
| **Cockpit** | 2D | Dials and graduations |
| **Morning** | 2D | Station clock, weather and music |
| **Pixel quest** | 2D | Pixel art: hero, battery hearts, processor monster |
| **Pixel city** | 2D | Pixel art: neon signs, cat and rain |
| **System card** | 2D | Pixel art: logo of your distribution and facts about the computer |
| **Campfire** | 2D | Pixel art: the fire grows with the processor |
| **Summer sky** | 2D | Anime: clouds, fields and weather |
| **Cherry trees** | 2D | Anime: torii, petals and music |
| **Pilot** | 2D | Anime: a portrait that blinks and control screens |
| **Aurora** | 2D | Northern lights, brighter with the processor |
| **Hyperspace** | 2D | Stars, faster with the processor |
| **Fusion** | 3D | Glowing core and rings for the processor |
| **Planets** | 3D | One planet for each reading |
| **City** | 3D | One building for each processor, up to 16 |
| **Turbine** | 3D | Your fans, up to three, or the processor |
| **Crystal** | 3D | Memory used and memory shortage |
| **Clockwork** | 3D | Gears and time |
| **Helix** | 3D | Double helix and processor |
| **Globe** | 3D | Globe and network traffic |
| **Floating** | 2D | Time and readings laid on your wallpaper, which fade when all is calm |

In the four Windows styles, the start menu shows your busiest programs and your readings. Its folders and applications [open with a click](#act-with-a-click--110) on the desktop. The backgrounds, the icons and the sign of the start buttons are drawn for Atelier, without any Microsoft file or logo. Windows is a trademark of Microsoft. Atelier is neither affiliated with nor endorsed by Microsoft.

**System card** uses the logo that your distribution installs. When it finds none, it shows a penguin. The characters and landscapes of the anime and pixel art themes are original.

Each model adapts: a reading missing from your computer is removed or replaced. The time per frame is measured on your computer, in the preview. You may use, modify and share these models freely.

### Add a model you received

**Add a model…** puts an `.atelier` file you received in the gallery (1.5.0). Atelier checks the whole file and refuses a model without a license for sharing. The author and the license appear below the preview. **Added** shows only these models and **Remove from the gallery** deletes one, without touching your file.

To offer your own, see [Share a model](community-models.md).

## Create a dashboard

The assistant builds a dashboard with the readings you choose (1.3.2).

1. Click **New dashboard…** in the main window, or in the **File** menu of Studio.
2. Choose a layout: **Tiles**, **Column**, **Banner** or **Minimal**.
3. Choose the colors, the font and the **Style of the measurements** (1.6.0), then check the readings. The preview uses those of your computer.
4. Click **Activate on desktop**, or **Edit in Studio** to go on.

The dashboard opens in the **Studio 2D** tab.

- **+ Block** adds a card that is already linked: clock, processor, memory, disk, network, battery, programs, weather or music. **Compact** offers smaller ones.
- **Measurements…** opens the list of readings. Drag a line onto the scene: the widget that suits it is created and linked.
- **Colors** and **Font** change the whole scene in one click. Your images and the original materials of models stay the same.
- **My wallpaper** (1.13.0), in the **Colors** menu and in the assistant, matches the whole scene to your wallpaper.
- **Font → Google Fonts…** (1.12.1) opens about 1,800 free fonts. Click a font to see it, then **Use this font**.
- **Size on the desktop** sets the window, whose edge is visible in Studio. **Fit to the content** sets it for you. Every size follows the screen, except **Standard**.

## Compose in Studio 2D · 1.9

Studio has two tabs. **Studio 2D** is for dashboards: everything lies flat and is placed in pixels, as on a sheet. **Studio 3D** is for volumes, light and camera. You can switch between them with the same scene. The main window opens either one.

### Start from a ready-made element

**Elements…** holds the parts of every model: windows, start menus, taskbars, icons, gauges, skies and scenery. Double-click an element or drag it onto the scene. It arrives with its texts, its icons and its linked readings.

1. Choose a family, such as **Dials** or **Icons**, or a model, such as **XP style**.
2. Add a **Wallpaper**, then a **Start menu** and a **Taskbar**. You can mix several models.
3. Change each text, icon and color in the panel on the right.

To use your own composition again, select it, then choose **Keep as an element…** with a right click. It appears in the same window, under **Added**.

### Place on the sheet

| Action | Control |
|---|---|
| Move | Drag. Lines show the alignment with other objects |
| Resize | White handles. A corner keeps the proportions |
| Turn | Green handle above the frame |
| Select several objects | Ctrl + click, or draw a rectangle around them from an empty area |
| Place to the pixel | Arrow keys, Shift + arrows for 10 pixels, or the **From the left**, **From the top**, **Width** fields |
| Align, space evenly | Buttons above the scene. A single object aligns with the window |
| Copy, cut, paste | Ctrl+C, Ctrl+X, Ctrl+V, also from one scene to another |
| Group, ungroup | Ctrl+G, Ctrl+Shift+G |
| Bring forward, send backward in its plane | Ctrl+Page Up, Ctrl+Page Down |
| See every action | Right click |

A group moves as one. Double-click one of its objects to change it alone.

In **Layers**, the first line is in front. A group takes one line that you can open. Double-click to rename. The checkbox shows or hides, and the second column locks: a click on the scene then passes through the object, which is handy for a wallpaper.

### Styles of cards, images and texts

A card can be round, square, **Raised** or **Sunken**, like the windows of old systems. An image keeps its proportions, or fills its frame with **Stretch**. A text, clock, date or counter has its own weight: **Regular**, **Bold**, **Italic** or **Shadow**.

### Rebuild a Windows theme

The XP, Windows 7, 95 and 11 styles are made of about a hundred separate, named objects. Open one with **Edit in Studio**: each window, button and line of the start menu can be moved, changed or deleted. Each reading has its icon and its name.

A theme added to the library with an earlier version keeps its drawing. To get the new one, add it again from the gallery.

## Create a scene in Studio 3D

Select **Studio 3D** in the main window. **File** offers a **New scene** and two editable examples, **Orbit example** and **Fan example** (1.3).

### Add

- Six shapes: **Cube**, **Sphere**, **Cylinder**, **Ring**, **Cone** and **Plane**.
- **Light** lights up what is around it. A scene accepts six. Its marker is hidden on the desktop.
- **Particles** adds a cloud of dots.
- **+ Widget** adds a text, clock, date, counter, bar, gauge, chart, card, clock with hands or image. Widgets always face the screen.
- **Import GLB / glTF…** adds your own model. You can also drop it on the window. If a texture is missing, Atelier asks where it is.

The clock shows hours and minutes. The date is written day/month/year in both languages.

### Place

| Action | Control |
|---|---|
| Select several objects | Ctrl + click in the view or in **Layers** |
| Move, rotate, resize | **Move**, **Rotate** or **Scale**, then drag a handle |
| Use steps of 5 units, 15° or 0.1 | **Snap** |
| Turn, pan or zoom the view | Drag with the right button, drag with the middle button, wheel |
| Return to the initial view | **Fit view** |
| Duplicate, delete | Ctrl+D, Delete |
| Undo, redo | Ctrl+Z, Ctrl+Shift+Z or Ctrl+Y, for the last 80 changes |
| New scene, open | Ctrl+N, Ctrl+O |
| Save, save as | Ctrl+S, Ctrl+Shift+S |

In **Layers**, the checkbox shows or hides an object. The arrows change the order of overlapping widgets. **Group** moves several objects together. **Align** gives them the coordinate of the last selected object.

### Change the appearance

The panel on the right controls the selected object. Start from one of five materials: **Brushed metal**, **Chrome**, **Plastic**, **Carbon** and **Neon**. Then adjust the color, opacity, roughness, reflection and emission, or add an image with **Texture…**. On an imported model, the change applies to the whole model. **Original materials** restores its colors.

The same list offers five effects for shapes and models (1.7.0):

| Effect | Rendering and settings |
|---|---|
| **Glass** | Bends what stands behind it. Roughness frosts it. |
| **Crystal** | Adds facets and splits the light. Same settings as glass. |
| **Hologram** | Clear surface, lines and a bright band. Emission sets its strength. |
| **Energy** | Moving threads of light. Emission sets their brightness. |
| **Lava** | Dark crust and hot flows. Emission sets the heat. |

Color and opacity act on all of them, and so do animations. Hologram, energy and lava move on their own during playback. Glass and crystal show the opaque 3D objects behind them, but not another transparent effect. Widgets always show on top.

Bars, gauges, charts and clocks with hands have several drawings (1.6.0): choose a style in the panel. **Show the value** shows or hides the number inside a gauge.

**Image / icon…** also accepts GIF and animated PNG files (1.7.0). **Images per second** sets their speed, the same for the whole animation. Above 240 frames, Atelier keeps one out of two, three or more. A large animation is reduced.

**Scroll a long text** moves a text that does not fit its frame, instead of shrinking it (1.7.0). Choose a speed: 20 is easy to read. A short text stays in place. The title in a **Music** block scrolls this way.

### Fonts from Google Fonts · 1.12.1

Choose **Font → Google Fonts…**, then **Show the fonts**. Google sends the list, then each font you click, and sees your IP address like any website. Nothing is downloaded before this button.

- A font you have already seen opens without a connection.
- The project keeps its own copy, with the name of the authors and the license. The person who receives it downloads nothing.
- The font applies to the whole scene. The five usual fonts stay in the same menu.
- A font file is limited to 4 MiB, which leaves out some Asian fonts.

### Colors of your wallpaper · 1.13

Choose **Colors → My wallpaper**. Atelier reads the picture of your desktop and makes a background, a card color, two text colors and four accents from it. A light wallpaper gives a light palette. The colors are adjusted so that texts stay readable.

- **From a picture…** does the same with the picture of your choice.
- Cinnamon, GNOME, KDE, MATE and Xfce tell their wallpaper. Elsewhere, and with the trial Flatpak, Atelier asks you to choose the picture.
- The picture is not changed, sent or copied into the project. Only the colors are written there.
- The colors do not follow a new wallpaper: click again. With a slideshow, Atelier uses the first picture.
- **Undo** brings back the previous colors in one step.

### Backgrounds moved by a shader · 1.8

A shader is a small program that the graphics card runs for each pixel. **+ Widget → Shader** adds a moving picture computed this way. Choose its drawing in the list of styles: **Aurora**, **Clouds**, **Stars**, **Rain**, **Snow**, **Petals**, **Waves**, **Fire** or **Plasma**.

- **Value** sets the strength. It can follow a reading: the fire grows when the processor works.
- **Pixel art, lines** draws the shader as pixel art, with this number of large pixels from top to bottom. It then moves 12 times a second. **Off** makes the drawing smooth.
- **Clouds**, **Waves** and **Plasma** cover what is below them. The others are transparent and can lie on an image.

A scene accepts four shaders. You cannot add your own code, so a project that you receive cannot run any.

For a pixel art scene, also choose the **Pixel** font and the **Pixel** or **Hearts** styles of the bars, gauges, charts and dials.

The movements of this section show during playback and on the desktop. With the **Still** quality, the animation shows its first frame and the text shows in full.

For a shadow, check **Scene shadows** and **Cast shadows**, then add a surface to receive it. The background, lighting and camera settings are at the bottom of the panel.

## Animate the scene · 1.3

Select an object, then **+ Animation**.

| Animation | Effect and settings |
|---|---|
| **Spin** | Turns the object around its own axis. Speed in turns per minute, negative to reverse. |
| **Pulse** | Grows and shrinks the object. Amplitude and cycles per minute. |
| **Float** | Moves the object up and down. Height and cycles per minute. |
| **Orbit** | Moves the object around a center. Axis, radius, speed and center. |
| **Color change** | Fades to a second color and back. Duration. |
| **Glow** | Varies the emitted light. Minimum, maximum and duration. |
| **Resize** | Goes back and forth between two sizes. Duration. |
| **Fade in** | Raises the opacity, once by default. Duration. |
| **Keyframes** | Takes the object through the poses you choose (1.7.0). |

**Repetitions** set to **Endless** never stops. Studio only offers the animations that suit the object, and you can combine several. **Color change** and **Glow** turn off the original materials of a model.

### Keyframes · 1.7

1. Choose **+ Animation → Keyframes**. The proposed animation raises the object, then brings it back.
2. Choose a keyframe in the list. The scene pauses at that moment.
3. Set its position, rotation, size, opacity or tint. These values add to the pose of the object. **Moment** places the keyframe in the duration.
4. The “+” button adds one, up to 12. The “×” button removes the one shown. **Play** resumes the movement.

### Direction, pace and synchronization · 1.7

- **Direction** plays the animation forward, backward or back and forth.
- **Pace** changes the rhythm: linear, accelerate, slow down, smooth, overshoot or bounce.
- **Starts after** delays the animation. The object waits in its starting pose.
- **Synchronize the selection** gives the animation shown to every selected object, in place of one of the same kind. They follow the same clock, and changing a setting changes it for all. **Offset** starts them one after the other, in the order of the layers. Each object keeps its own **Starts after**. **Make independent** detaches the object shown.

**Play** and **Pause** control the whole scene. **Stop** returns to the editing pose, which is the one saved in the file.

## Link the scene to your computer · 1.3

The panel on the right only opens the settings in use (1.12). A title such as **Position and size** or **Fading** opens and closes with a click, and shows a summary when closed. Your choice applies to the next objects. **Range and smoothing** holds the fine settings of a link.

Select an object, choose **+ Link**, then a reading. The list shows the live values of your computer. Type a word, such as “disk”, to shorten it.

| Area | Readings |
|---|---|
| Processor | Load and frequency, overall or per processor, temperature, power (1.12.1), load average |
| Memory | Share used, space available, cache, swap |
| Disks | Space per mounted folder, read, write and activity per disk |
| Network | Download and upload per interface, total since startup, Wi-Fi signal, private and public IP address |
| Graphics card | Load, temperature, memory, frequency, power and fan, depending on the driver |
| Battery | Charge, time left, power, charging or not |
| Sensors | Every temperature, fan and voltage reported by Linux |
| Programs and system | Busiest programs or largest in memory, failed services, available updates, versions |
| Weather (1.6.0) | Temperature, feels like, lowest and highest of the day, humidity, chance of rain, wind, sky |
| Music (1.6.0) | Title, artist and progress of the track |
| Time | Hour, minute, second, day of the month, uptime |

A line that opens holds the elements of your computer, such as a disk or a sensor. The line itself covers the whole computer or chooses for you: the hottest sensor, the fastest fan, the interface connected to the internet.

**Available updates** (1.5.2) counts the packages `apt` would upgrade, from the last list your system downloaded. Atelier downloads and installs nothing. The reading is unavailable without `apt`.

**Weather** needs a city, set in **Settings** or in the assistant. Atelier then sends [Open-Meteo](https://open-meteo.com/) the name you search for, then the position of the city to about one kilometer, once every half hour while a scene shows the weather. Like any site, this service sees your IP address. Without a city, nothing is sent. The city stays on your computer and is never written to a shared project.

**Public IP address** (1.12.1) is given by a service on the internet. Atelier asks for your consent first, and you can take it back in **Settings**. [Where the readings come from](sensors.md) gives the source of each reading for AMD, Intel and NVIDIA, and the reasons why one may be missing.

**Music** follows players that use MPRIS, as most players and browsers do. Atelier reads the current title and records nothing.

A reading can control the rotation, angle, position, size, opacity, emission, intensity, color or displayed value. A **Text** object can also show a program name, an IP address or the system version.

- **Input min.** and **Input max.** set the range of the reading. **Output min.** and **Output max.** give the result at both ends. Swap the outputs to reverse the effect.
- With the **Color** property, the object keeps its color below the minimum input and takes the **Second color** from the maximum input.
- **Smoothing** softens changes. At 0, they are immediate.
- **Simulate** replaces the readings with the slider, so you can test without loading the computer. The desktop always uses real readings.
- **Unavailable** means the sensor is missing. A counter or gauge then shows a dash, and other properties keep their editing value. **Fallback if unavailable** lets you choose another value.

Gauges and bars fill from 0 to 100. For a larger reading, such as a frequency, choose an output from 0 to 100. A linked chart shows the last 24 seconds. Readings are taken every second on AC power and every three seconds on battery.

Without a link, gauges, bars, counters and charts show the values you type.

## Planes and fading · 1.11

### Sort into three planes

**Layers** holds three planes: **Front plane**, **Middle plane** and **Back plane**. Drag a line onto a plane to put it there, or choose **Plane** with a right click. New objects go to **Middle plane**, and the gallery models are already sorted.

- The checkbox of a plane shows or hides everything it contains. Its second column locks it, without changing the lock of each object.
- Click the name of a plane to set its fading or to **Select its objects**.
- A group stays whole in a single plane. 3D objects stay behind the 2D objects of every plane.

### Fade

The **Fading** panel acts on what is selected: an object, a group, a plane, or the whole theme when nothing is selected.

| Setting | Effect |
|---|---|
| **Opacity** | Makes the whole transparent, as a single picture |
| **Blur** | Softens the scenery so that the readings stand out |
| **Soft edges** | The edges disappear little by little, all around or on the chosen side |
| **Background** | In the **Scene** tab. At 0%, only the objects remain on your wallpaper |

A 3D object only takes the opacity.

### Fade by itself

Click **+ Rule**, then choose a ready-made condition: **Nothing is playing**, **The processor is quiet**, **At night, from 22:00 to 7:00**… or **Another measurement…**. Set the threshold, the opacity and the wait. The object comes back as soon as the condition ends. In Studio, the effect shows during playback.

An object that has almost disappeared no longer takes clicks. The **Floating** model, in the gallery, brings these settings together.

### On the desktop

- Transparency needs a desktop with effects, such as Cinnamon, GNOME or KDE. Without them, the background color replaces the desktop.
- Themes adapt to Cinnamon, GNOME, KDE, Xfce and MATE (1.12). On KDE, a classic Conky theme hides with “Show desktop”, unlike Studio themes.
- The blur applies to the content of the theme, not to your wallpaper or your icons.
- **Customize… → Theme opacity** fades a Studio theme without changing its project.
- A scene that uses these settings needs 1.11.0.

## Show the scene on your desktop · 1.3

**Desktop test** opens a temporary preview and leaves your theme alone. **Esc** returns to Studio.

**Activate** replaces the theme on display. Atelier copies the scene to the library, even if the project is not saved. Activate it again after a change to update that copy. The scene appears in the top right corner and lets clicks through, except on its [buttons](#act-with-a-click--110). Position it, rename it or add it to a profile like any other theme.

Set the **Desktop quality** in Studio, or later with **Customize**.

| Quality | Frames per second | Shadows | Recommended up to |
|---|---:|---|---:|
| **Still** | 0 | Yes | 2,000,000 triangles |
| **Economy** | 10 | No | 2,000,000 triangles |
| **Balanced** | 24 | Yes | 500,000 triangles |
| **Smooth** | 30 | Yes | 350,000 triangles |
| **Ultra** | 60 | Yes | 150,000 triangles |

This choice stays on your computer and does not change the project. On battery, animation is limited to 10 FPS. It pauses when a fullscreen application covers the scene, except in a Wayland session. If the computer is too slow for the chosen quality, Atelier suggests a lighter one. See the [performance measurements](performances-1.2.10.md) (in French).

### Choose the screen of a theme · 1.13

Select a Studio scene or Reactor 3D in **My themes**, then **Options → Position on desktop…**. The **Screen** list names each connected screen, with its size.

- **Main screen** follows the setting of your desktop, even when you choose another main screen.
- If the chosen screen is unplugged, the theme goes to the main screen. It comes back when you plug the screen in again, even in another socket if the screen gives its name.
- The corner and the margins are counted from the chosen screen. The size of the theme also follows that screen, except **Standard**.
- Dragging the theme to another screen with **Drag into position on the desktop…** chooses that screen.
- This choice stays on your computer and in your profiles. It is not part of a shared project.
- A classic Conky theme uses its own configuration: the list does not appear.

## Act with a click · 1.10

An object can be a button on the desktop. Select it in Studio, then open **On click** at the bottom of the **Selection** tab, or **On click** in the right-click menu.

| Choice | Effect |
|---|---|
| Usual application | Opens the browser, the mail program, the terminal, the calculator, the settings… of each computer |
| Folder | Opens Documents, Pictures, Music, Downloads, the trash… |
| Music | Play or pause, previous or next track, in the current player |
| Sound | Louder, quieter, mute |
| Session | Locks the screen, or offers to log out or shut down. Atelier always asks first, then your desktop shows its own window |
| Installed application… | Opens one application, chosen from the list |

**Elements… → Buttons** holds these buttons ready-made, with their icon. The Start menu, the icons and the taskbar of the XP, Windows 7, 95 and 11 styles already use them, and so do the **Music** blocks. Some lines, such as **Help**, are only drawn.

- Only the buttons take the click. Everywhere else it reaches your icons and the menu of your desktop, as before.
- Nothing opens while you work in Studio. **Desktop test** does not react either: activate the scene.
- A project cannot hold a command, a script or a Web address. The list above is complete. **Project details** shows what its buttons can do.
- **Customize… → Respond to clicks** turns off all the buttons of a theme.
- A scene with a button, including the **Music** block, needs 1.10.0. With the trial Flatpak, only the music responds.

## Save and share

**Save** creates an `.atelier` file with the scene, its models, images, animations and links. **Save as…** and **Duplicate project…** create a separate project.

To share it, choose **Export .atelier**. Enter the author, version and license, then confirm your rights to the models and images.

On the other computer, double-click the file, drop it on the window or use **Import → Atelier project…**. A scene opens in Studio, ready to edit or activate. It uses the readings of that computer.

An animated or linked project needs 1.2.9 or later. A still scene opens from 1.2.8. The readings added in 1.3.1 need that version. A scene with a card, another font or another size needs 1.3.2.

The shared project holds the names of the chosen readings and elements, such as a disk or a folder, but not their values. On another computer, a missing element is **Unavailable**: choose another one.

### 3D models

**3D models** shows a single model with its view and plays its built-in animations. **Add to library** keeps a copy. **Edit in Studio** starts a scene from the model. A single-model project, in format v1, opens in this window. Studio reads it too and saves a new copy.

### Limits of a scene

- 200 objects, including 6 lights. Beyond 64, the project needs 1.9.0.
- 64 animations and 64 links.
- 96 different models and images, 128 MiB in total. Beyond 24, the project needs 1.9.0.
- Two million triangles, counting copies.
- 16 megapixels per added image and 32 in total.

Models must use glTF 2.0, with triangles and PNG or JPEG textures. Export them without Draco or Meshopt compression.

## Solve a problem

| Message or symptom | What to do |
|---|---|
| Unsupported .atelier version | The project comes from a later version. Update Conky Atelier. |
| Invalid or incomplete .atelier archive | The file is damaged. Ask for a new copy. A version before 1.9.0 also shows this message for a project with more than 24 images. |
| Unsupported required extensions | Export the model again, without compression or application-specific extensions. |
| Some effects may differ | The model uses glTF effects that Atelier ignores. You can still use it. |
| A model’s own animations do not move in Studio | This is expected. Add a Studio animation instead. |
| **Unavailable** next to a reading | Your computer does not provide it, or its driver keeps it for the administrator. See [where the readings come from](sensors.md). Choose a fallback value or another reading. |
| The 3D theme could not start | The details follow the message. Try a lighter quality and check your graphics driver. |
| The scene is slow | Lower the quality, then remove shadows, particles, lights or detailed models. |
| A scene does not appear after an upgrade | Quit the manager from its tray icon, then start it again. |

The [`.atelier` file format](atelier-format.md) is documented for developers.
