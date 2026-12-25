# The .atelier file format

An `.atelier` file is a ZIP archive with the MIME type `application/x-conky-atelier`. [Français](format-atelier-v2.md)

- **Version 2** holds a Studio 3D scene: objects, camera, lighting, animations, links and assets. It needs Conky Atelier 1.2.8 or later.
- **Version 1** holds a single 3D model and its view. It needs 1.2.7 or later. See [Version 1](#version-1).

The file only contains data. No field accepts a script, command, shader, URL or path outside the archive.

## Container

A single-volume ZIP archive without encryption, global comment or ZIP64. Stored and Deflate members are accepted. Atelier writes stored members. The file is at most 132 MiB and its central directory 8 KiB. Each member is a regular, non-empty file that appears once.

| Member | Limit | Content |
|---|---:|---|
| `theme.json` | 16 KiB | Metadata and digests |
| `scene.json` | 256 KiB | Objects, camera and lighting |
| `animations.json` | 64 KiB | Array of animations, `[]` if empty |
| `bindings.json` | 64 KiB | Array of links, `[]` if empty |
| `preview.png` | 2048 KiB | PNG thumbnail, 640 × 480 pixels at most |
| `LICENSE` | 64 KiB | Rights and credits, non-empty UTF-8 text |
| `assets/<sha256>.glb` | 128 MiB in total | Standalone glTF 2.0 models |
| `assets/<sha256>.png` | with the models | PNG images |
| `assets/<sha256>.ttf` | 4 MiB each | TrueType or OpenType files of the font (1.12.1) |

The first six members are required. A scene uses at most 96 assets, 24 before 1.9.0. The name of an asset is the SHA-256 of its content, as 64 lowercase hexadecimal characters. The archive contains exactly the assets named in `scene.json`. Any other member is rejected.

JSON files use UTF-8 and unique keys. Every field described here is required, except `font`, `size`, `align`, `style`, `number`, `scroll`, `frames`, `rate`, `pixels`, `locked`, `action`, `plane`, `blur`, `feather`, `sides`, `groups`, `backdrop`, `planes`, `veils` and `rules`, and unknown fields are rejected. Numbers are finite. A boolean is not accepted in place of a number.

## theme.json

| Key | Rule |
|---|---|
| `formatVersion` | Integer `2` |
| `minAtelier` | Minimum application version. Atelier writes `1.2.8` for a still scene and `1.2.9` once there is an animation or link, and `1.3.1` once a source added in that version is used. It writes `1.3.2` if the scene holds `font`, `size`, `align` or a `Card` object, `1.5.2` if it uses `system.updates`, and `1.6.0` if it holds `style`, `number`, a `Dial` object, the weather or the music player, and `1.7.0` if it holds `scroll`, `frames`, `rate`, an effect in `finish`, or an optional animation field. It writes `1.8.0` if it holds a `Shader` object, the `Pixel` font, or a `Pixel` or `Hearts` style, and `1.9.0` if it holds `groups`, `locked`, a style of card, image or text, more than 64 objects or more than 24 assets. It writes `1.10.0` if an object holds `action`, and `1.11.0` if the scene uses planes, fading or `time.clock`. It writes `1.12.1` if the scene holds `typeface` or uses `cpu.power`, `gpu.fan` or `net.public`. Versions compare number by number: `1.10.0` follows `1.9.0`. |
| `id` | Project identifier, 32 lowercase hexadecimal characters |
| `name` | 1 to 100 characters |
| `author` | 1 to 100 characters |
| `version` | Project version, three integers of 1 to 6 digits separated by dots |
| `category` | 1 to 60 characters |
| `description` | 0 to 1000 characters |
| `resolution` | Width and height of the view on export, two integers from 1 to 16384. Informative. |
| `parameters` | Empty object `{}` |
| `license` | String `LICENSE` |
| `sha256` | Digest of every other member, including assets |

Text values do not accept control characters, so they have no line breaks.

## scene.json

| Key | Rule | Studio value |
|---|---|---:|
| `objects` | Array of at most 200 objects, including 6 lights. 64 before 1.9.0 | `[]` |
| `camera` | Object described below | |
| `background` | Color `#rrggbb` | `#0f1b24` |
| `light` | Key light intensity, 0 to 10 | 1.2 |
| `azimuth` | −180 to 180 degrees | -38 |
| `elevation` | −90 to 90 degrees | -35 |
| `shadows` | Scene shadows, boolean | `false` |
| `groups` | Optional (1.9.0). Names of the groups: an object in which each key is the `group` of at least one object and each value a name of 1 to 120 characters | `{}` |
| `backdrop` | Optional (1.11.0). Opacity of the background, 0 to 100%. At 0, only the objects remain | 100 |
| `planes` | Optional (1.11.0). Hidden or locked planes: `Background`, `Middle` or `Foreground`, each with the booleans `visible` and `locked` | `{}` |
| `veils` | Optional (1.11.0). Fading of a group, a plane or the theme, see below | `{}` |
| `rules` | Optional (1.11.0). Array of at most 64 rules, see below | `[]` |
| `font` | Optional. Font of the widgets: `Sans`, `Thin`, `Serif`, `Monospace` or `Pixel` | `Sans` |
| `typeface` | Optional (1.12.1). Font that comes with the project, in place of `font`. See below | `{}` |
| `size` | Optional. Width and height of the desktop window in pixels, two integers from 120 to 3840 | `[460, 524]` |

| Key of `camera` | Range | Studio value |
|---|---|---:|
| `yaw` | −360 to 360 degrees | 0 |
| `pitch` | −89.5 to 89.5 degrees | 0 |
| `panX` | −100000 to 100000 | 0 |
| `panY` | −100000 to 100000 | 0 |
| `zoom` | 0.2 to 12 | 1 |

X points right, Y points up and Z points towards the viewer. The camera looks at the origin from a distance of 350 divided by `zoom`. At scale 1, a cube is 100 units wide. An imported model is centered, then resized to a half-diagonal of 100 units.

The size `[460, 524]` is fixed. The others are meant for a 1920 × 1080 screen and follow its size. One scene unit is 460 / 241 pixels on the plane Z = 0.

### Font of the project

Since 1.12.1, `typeface` holds the font chosen in Google Fonts. Its files travel with the project: opening it downloads nothing.

| Key of `typeface` | Value |
|---|---|
| `family` | Name of the font, at most 120 characters |
| `license` | `ofl` (SIL Open Font License 1.1), `apache2` (Apache License 2.0) or `ufl` (Ubuntu Font Licence 1.0) |
| `author` | Authors of the font, at most 120 characters, possibly empty |
| `files` | One or two different assets that end in `.ttf`: the regular letters, then the bold ones |

The files are those of Google Fonts, unchanged, with their copyright notice. Keep the four keys if you share the project.

### Objects

The array order is the layer order. For widgets, the last one is drawn on top. Every object has all the fields below, including those its kind does not use.

| Key | Rule |
|---|---|
| `id` | 32 lowercase hexadecimal characters, unique in the scene |
| `kind` | Kind of object, see the next table |
| `name` | 1 to 120 characters |
| `group` | Empty string, or 32 hexadecimal characters shared by the objects of the group |
| `visible`, `shadow`, `original` | Booleans. Visibility, cast shadow, original materials of the model |
| `x`, `y`, `z` | Position, −2000 to 2000 |
| `rx`, `ry`, `rz` | Rotation, −360 to 360 degrees |
| `sx`, `sy`, `sz` | Scale, 0.01 to 20 |
| `power` | Intensity of a light, 0 to 20 |
| `value` | Value of a widget, 0 to 100 |
| `opacity`, `metal`, `rough`, `reflection`, `emission` | Opacity and material, 0 to 100% |
| `color` | Color `#rrggbb` |
| `finish` | Starting material, see below |
| `text` | 0 to 120 characters |
| `align` | Optional. Place of the text in its frame: `left`, `center` or `right` |
| `style` | Optional, empty by default. Drawing of the object, see below |
| `number` | Optional, `true` by default. A gauge shows its value |
| `locked` | Optional, `false` by default (1.9.0). In Studio, a click on the scene passes through the object |
| `action` | Optional, empty by default (1.10.0). What a click on the desktop does, see below |
| `plane` | Optional (1.11.0). Plane of the object: `Background`, `Middle` by default, or `Foreground` |
| `blur`, `feather` | Optional, zero by default (1.11.0). Blur and soft edges of a widget, 0 to 100. Always zero for a 3D object |
| `sides` | Optional, `All` by default (1.11.0). Edges that fade, see below |
| `scroll` | Optional, zero by default. Speed of a `Text` wider than its frame, 0 to 200 units per second |
| `frames` | Optional. Number of frames of an animated `Image`, 1 to 240. Integer |
| `rate` | Optional. Frames per second, 0.1 to 60, and 12 by default |
| `pixels` | Optional, zero by default. Height of a `Shader` in large pixels, 0 to 400. Integer. 0 draws it smooth |
| `texture` | Empty string or path of a PNG asset |
| `model` | Path of a GLB asset for `Model`, empty string for other kinds |

| `kind` | Rendering |
|---|---|
| `Cube`, `Sphere`, `Cylinder`, `Ring`, `Cone`, `Plane` | 3D shapes |
| `Model` | The model in `model` |
| `Light` | Point light set by `power` and `color` |
| `Particles` | Cloud of dots. Their number depends on the quality chosen on the computer. |
| `Text` | The content of `text` |
| `Clock`, `Date` | Time `HH:mm` and date `dd/MM/yyyy` of the computer |
| `Counter`, `Gauge` | `value` followed by `text`, such as `%` |
| `Bar` | `value` from 0 to 100 |
| `Dial` | Clock with hands, at the time of the computer |
| `Chart` | `text` holds comma-separated heights from 0 to 100 |
| `Shader` | Moving picture computed by the graphics card. `value` sets its strength. Up to four in a scene |
| `Card` | Rectangle with rounded corners, to place under other widgets |
| `Image` | The image in `texture`, required for this kind |

Styles accepted since 1.6.0, besides the usual drawing:

| Object | `style` |
|---|---|
| `Bar` | `Flat`, `Segments`, `Meter`, `Blocks`, `Gloss`, `Gel`, `Gradient`, `Dots`, `Stairs`, `Slanted`, `Outline`, `Marker`, `Glow`, `Pixel`, `Hearts` |
| `Gauge` | `Ring`, `Thin`, `Thick`, `Segments`, `Dots`, `Ticks`, `Rays`, `Pie`, `Half`, `Needle`, `Spiral`, `Liquid`, `Double`, `Glow`, `Pixel` |
| `Chart` | `Line`, `Area`, `Grid`, `Glow`, `Steps`, `Dots`, `Mirror`, `Meter`, `Pixel` |
| `Dial` | `Numbers`, `Station`, `Glass`, `Minimal`, `Pixel` |
| `Shader` | `Clouds`, `Stars`, `Rain`, `Snow`, `Petals`, `Waves`, `Fire`, `Plasma` |
| `Card` | `Square`, `Round`, `Outline`, `Glass`, `Raised`, `Sunken` |
| `Image` | `Stretch` |
| `Text`, `Counter`, `Clock`, `Date` | `Thin`, `Regular`, `Bold`, `Italic`, `Shadow` |

| `action` | Effect of a click |
|---|---|
| `program:` + `browser`, `mail`, `files`, `editor`, `player`, `photos`, `terminal`, `calculator`, `monitor`, `settings`, `printers` | Usual application of the computer |
| `folder:` + `home`, `desktop`, `documents`, `pictures`, `music`, `videos`, `downloads`, `computer`, `trash` | Personal folder or place of the desktop |
| `media:` + `play`, `previous`, `next` | Current music player |
| `volume:` + `up`, `down`, `mute` | Sound of the computer |
| `session:` + `lock`, `logout`, `shutdown` | Locks, or opens the confirmation window of the desktop |
| `app:` + identifier of a `.desktop` file, 1 to 121 characters among `A-Z a-z 0-9 _ . + -` | Installed application |

Any other value is rejected. A project cannot hold a command, an argument or an address.

`Pixel`, `Hearts` and the styles of `Shader` date from 1.8.0. Those of `Card`, `Image`, `Text`, `Counter`, `Clock` and `Date` date from 1.9.0. Without a style, a `Shader` draws an aurora. A project chooses one of these pictures but cannot contain code.

An animated `Image` uses a PNG sheet of equal cells, filled from left to right then downward. The number of columns is the square root of `frames`, rounded up, and the number of rows is `frames` divided by the columns, rounded up. Each cell keeps a clear pixel on its edges.

Widgets, from `Text` to `Image`, are drawn facing the screen. They only use `rz` for rotation and are hidden behind the camera. 3D objects do not cover them.

`finish` keeps the name of the last material chosen in Studio. Rendering uses the values of the object, not this name, except for the effects `Glass`, `Crystal`, `Hologram`, `Energy` and `Lava`.

| `finish` | `color` | `metal` | `rough` | `reflection` | `emission` |
|---|---|---:|---:|---:|---:|
| `Brushed metal` | `#9eb6c4` | 75 | 38 | 65 | 0 |
| `Chrome` | `#e0ebf4` | 82 | 9 | 100 | 0 |
| `Plastic` | `#32ccb2` | 5 | 32 | 45 | 0 |
| `Carbon` | `#263c4b` | 48 | 65 | 27 | 0 |
| `Neon` | `#44f5d1` | 10 | 25 | 30 | 75 |
| `Glass` | `#cfeeff` | 0 | 0 | 80 | 0 |
| `Crystal` | `#b7a4ff` | 0 | 0 | 90 | 10 |
| `Hologram` | `#46d9ff` | 0 | 0 | 0 | 60 |
| `Energy` | `#7d5cff` | 0 | 0 | 0 | 70 |
| `Lava` | `#ff5a14` | 0 | 0 | 0 | 70 |

The last five date from 1.7.0 and suit shapes and `Model` only. A shader shipped with Atelier draws them when `original` is false. `Glass` and `Crystal` use `color`, `opacity`, `rough`, `reflection` and `emission`. `Hologram`, `Energy` and `Lava` use `color`, `opacity` and `emission`, and move on their own. `texture` is then ignored. A project cannot bring its own shader.

### Planes and fading

Since 1.11.0. The objects of the array are sorted by plane: `Background`, then `Middle`, then `Foreground`. All the objects of a group are in the same plane. 3D objects stay behind the widgets of every plane.

Each key of `veils` is the identifier of an existing group, a plane, or `Scene` for the whole theme. Its value has four fields, applied to the whole as to a single picture.

| Field of `veils` | Rule |
|---|---|
| `opacity` | Opacity of the whole, 0 to 100% |
| `blur`, `feather` | Blur and soft edges, 0 to 100 |
| `sides` | `All`, `Left`, `Right`, `Top`, `Bottom`, `Left and right` or `Top and bottom` |

A 3D object only takes the opacity of its group, its plane and the theme.

A rule of `rules` fades its target while a condition holds, then gives its opacity back at once.

| Field of `rules` | Rule |
|---|---|
| `id` | 32 lowercase hexadecimal characters, unique among the rules |
| `target` | Identifier of an object or a group, a plane, or `Scene` |
| `source` | Reading of `bindings.json`, except a text |
| `when` | `above`, `below`, `between` or `missing`: above `level`, below it, from `level` to `until`, or reading unavailable |
| `level`, `until` | Thresholds, −1000000 to 1000000. With `time.clock`, from 22 to 7 goes through midnight |
| `opacity` | Opacity reached, 0 to 100% |
| `wait` | How long the condition holds before fading, 0 to 3600 seconds |

If several rules have the same target, the lowest opacity wins. An unavailable reading only meets `missing`. With no player open, `media.playing` is 0.

## animations.json

An array of at most 64 entries. Identifiers are unique across `animations.json` and `bindings.json`.

| Key | Rule |
|---|---|
| `id` | 32 lowercase hexadecimal characters |
| `target` | `id` of an object in the scene |
| `kind` | Animation, see the next table |
| `axis` | `x`, `y` or `z` |
| `speed` | −600 to 600 turns or cycles per minute |
| `amount` | 0 to 2000. Percentage for `Pulse`, units for `Float` and `Orbit` |
| `low`, `high` | 0 to 100%. From 1 to 500% for `Resize` |
| `duration` | 0.1 to 600 seconds |
| `repeat` | Integer from 0 to 1000. 0 repeats forever. |
| `color` | Color `#rrggbb` |
| `cx`, `cy`, `cz` | Orbit center relative to the object, −2000 to 2000. When the object already stands on the circle, the orbit starts from there (1.4.0). Otherwise it starts on the first axis |
| `direction` | Optional, `Forward` by default. `Backward` plays in reverse, `Alternate` reverses every other cycle |
| `ease` | Optional, `Usual` by default. Pace, see below |
| `delay` | Optional, zero by default. Wait before the start, 0 to 600 seconds |
| `sync` | Optional, empty by default. 32 hexadecimal characters shared by the animations that follow the same clock |
| `keys` | Keyframes, for `Keyframes` only. See below |

| `kind` | Fields used | Objects |
|---|---|---|
| `Spin` | `axis`, `speed`, `repeat`, `direction`, `ease`, `delay` | All except `Light` |
| `Pulse` | `amount`, `speed`, `repeat`, `delay` | All except `Light` |
| `Float` | `amount`, `speed`, `repeat`, `delay` | All |
| `Orbit` | `axis`, `amount`, `speed`, `cx`, `cy`, `cz`, `repeat`, `direction`, `ease`, `delay` | All |
| `Color change` | `color`, `duration`, `repeat`, `ease`, `delay` | All except `Image` |
| `Glow` | `low`, `high`, `duration`, `repeat`, `ease`, `delay` | Shapes, `Model` and `Light` |
| `Resize` | `low`, `high`, `duration`, `repeat`, `ease`, `delay` | All except `Light` |
| `Fade in` | `low`, `high`, `duration`, `repeat`, `direction`, `ease`, `delay` | All except `Light` |
| `Keyframes` | `keys`, `color`, `duration`, `repeat`, `direction`, `ease`, `delay` | All |

Unused fields are still present and within range. A round trip lasts `duration`. `Fade in` goes one way and keeps the final opacity after the last repetition. Rotations apply around the object’s own axes, after `rx`, `ry` and `rz`.

Optional fields date from 1.7.0 and are written only when they differ from their default.

`ease` accepts `Usual`, `Linear`, `Accelerate`, `Slow down`, `Smooth`, `Overshoot` and `Bounce`. `Usual` is even for `Spin`, `Orbit`, `Fade in` and `Keyframes`, and follows a sine for a round trip. A pace applies to each turn, to the way there and back, or between two keyframes. An overshoot stays within the range of the property. During `delay`, the object holds the start of the animation.

`keys` holds 2 to 12 keyframes. Each one gives `at`, its place in `duration`, from 0 to 100% in strictly increasing order, then properties of `bindings.json` with the same ranges, except `spin`, `value` and `text`. A missing property is 0 for `move`, `turn` and `color`, 100 for `scale`, `opacity` and `power`, and the emission of the object for `emission`. Before the first keyframe and after the last one, the pose does not change.

## bindings.json

An array of at most 64 entries. A link converts a reading into a property.

| Key | Rule |
|---|---|
| `id`, `target` | As for an animation |
| `source` | Reading, see the table of sources |
| `property` | Property, see the table of properties |
| `in_low`, `in_high` | −1000000 to 1000000, with `in_low` below `in_high` |
| `out_low`, `out_high` | Within the range of the property, in any order |
| `smooth` | Smoothing time constant, 0 to 10 seconds |
| `fallback` | `null`, or a value within the range of the property for a missing reading |
| `color` | Second color `#rrggbb`, used by `color` |

The conversion is linear. A reading outside the input range stays at the nearest end. With no reading and no fallback, a counter or gauge shows a dash and any other property keeps its editing value.

| `property` | Output range | Objects |
|---|---|---|
| `spin x`, `spin y` | −600 to 600 rpm | Shapes, `Model`, `Particles` |
| `spin z` | −600 to 600 rpm | All except `Light` |
| `turn x`, `turn y` | −3600 to 3600 degrees | Shapes, `Model`, `Particles` |
| `turn z` | −3600 to 3600 degrees | All except `Light` |
| `move x`, `move y`, `move z` | −2000 to 2000 units | All |
| `scale` | 1 to 500% | All except `Light` |
| `opacity` | 0 to 100% | All except `Light` |
| `emission` | 0 to 100% | Shapes and `Model` |
| `power` | 0 to 100% of the chosen intensity | `Light` |
| `color` | 0 to 100%, from the object’s color to the second one | All except `Image` |
| `value` | −1000000 to 1000000 | `Counter`, `Bar`, `Gauge`, `Chart`, `Shader` |
| `text` | 0 to 100, unused | `Text` |

The input ranges below are the ones Studio suggests.

| `source` | Unit | Suggested input |
|---|---|---|
| `cpu.load` | % | 0 to 100 |
| `cpu.temp` | °C | 30 to 95 |
| `cpu.freq` | MHz | 400 to 5000 |
| `memory.used` | % | 0 to 100 |
| `memory.free` | GiB | 0 to 16 |
| `battery.charge` | % | 0 to 100 |
| `battery.time` | hours, missing while charging | 0 to 10 |
| `battery.charging` | boolean | 0 to 1 |
| `gpu.load` | % (AMD, NVIDIA) | 0 to 100 |
| `gpu.temp` | °C | 30 to 95 |
| `gpu.memory` | % (AMD, NVIDIA) | 0 to 100 |
| `disk.used` | % | 0 to 100 |
| `disk.free` | GiB | 0 to 500 |
| `net.down` | KiB/s | 0 to 2048 |
| `net.up` | KiB/s | 0 to 2048 |
| `wifi.signal` | % | 0 to 100 |
| `time.clock` | hours, with the minutes as decimals | 0 to 24 |
| `time.hour` | hours, on a twelve-hour dial | 0 to 12 |
| `time.minute` | minutes | 0 to 60 |
| `time.second` | seconds | 0 to 60 |
| `time.day` | day of the month | 1 to 31 |
| `uptime` | hours | 0 to 720 |
| `cpu.average` | programs running or waiting | 0 to 8 |
| `cpu.pressure` | % of the time, over ten seconds | 0 to 100 |
| `memory.cache` | GiB | 0 to 16 |
| `memory.swap` | % | 0 to 100 |
| `memory.pressure` | % of the time, over ten seconds | 0 to 100 |
| `battery.power` | W | 0 to 60 |
| `gpu.active` | % (Intel) | 0 to 100 |
| `gpu.freq` | MHz | 0 to 2500 |
| `gpu.power` | W | 0 to 200 |
| `gpu.fan` | rpm | 0 to 4000 |
| `cpu.power` | W | 0 to 100 |
| `disk.read` | MiB/s | 0 to 200 |
| `disk.write` | MiB/s | 0 to 200 |
| `disk.busy` | % | 0 to 100 |
| `disk.pressure` | % of the time, over ten seconds | 0 to 100 |
| `net.received` | GiB | 0 to 50 |
| `net.sent` | GiB | 0 to 50 |
| `sensor.temp` | °C | 20 to 100 |
| `sensor.fan` | revolutions per minute | 0 to 5000 |
| `sensor.volt` | V | 0 to 20 |
| `process.count` | processes | 0 to 500 |
| `system.failed` | services | 0 to 5 |
| `system.updates` | packages to upgrade, with apt | 0 to 50 |
| `weather.temp` | °C, city chosen in the preferences | −10 to 40 |
| `weather.feels` | °C as felt | −10 to 40 |
| `weather.high` | °C, highest of the day | −10 to 40 |
| `weather.low` | °C, lowest of the day | −10 to 40 |
| `weather.humidity` | % | 0 to 100 |
| `weather.rain` | % chance of rain during the day | 0 to 100 |
| `weather.wind` | km/h | 0 to 100 |
| `media.progress` | % of the track | 0 to 100 |
| `media.playing` | boolean, music playing | 0 to 1 |

Since 1.3.1, a source can follow one element of the computer. Its name comes after a colon, with at most 120 printable characters.

| Sources | Element | Example |
|---|---|---|
| `cpu.load`, `cpu.freq` | Number of the logical processor | `cpu.load:3` |
| `disk.used`, `disk.free` | Folder of a mounted local disk | `disk.used:/home` |
| `disk.read`, `disk.write`, `disk.busy` | Physical disk | `disk.read:nvme0n1` |
| `net.down`, `net.up`, `net.received`, `net.sent`, `net.address` | Network interface | `net.down:eth0` |
| `gpu.load`, `gpu.active`, `gpu.temp`, `gpu.memory`, `gpu.freq`, `gpu.power`, `gpu.fan` | Card, by the name of its driver | `gpu.load:amdgpu` |
| `sensor.temp`, `sensor.fan`, `sensor.volt` | Driver and name of the sensor | `sensor.temp:nvme/Composite` |
| `process.cpu`, `process.memory` | Rank, from `1` to `5` | `process.cpu:2` |

A reader looks the element up in the list of the computer and never uses it as a file path. A missing element makes the reading unavailable.

Twelve sources give a text: `process.cpu`, `process.memory`, `net.address`, `net.public`, `system.host`, `system.name`, `system.kernel`, `weather.sky`, `weather.icon`, `weather.city`, `media.title` and `media.artist`. They only go with the `text` property, without a fallback. The project holds the name of the source, never the value nor the chosen city.

## Example

A cube whose speed follows the processor. The first block is `scene.json`, the second `bindings.json`. `animations.json` contains `[]`.

```json
{
  "objects": [{
    "id": "0123456789abcdef0123456789abcdef", "kind": "Cube", "name": "Cube", "group": "",
    "visible": true, "shadow": true, "original": false,
    "x": 0, "y": 0, "z": 0, "rx": 20, "ry": 30, "rz": 0, "sx": 1, "sy": 1, "sz": 1,
    "power": 2, "value": 68, "opacity": 100, "finish": "Plastic", "color": "#32ccb2",
    "metal": 5, "rough": 32, "reflection": 45, "emission": 0,
    "text": "", "texture": "", "model": ""
  }],
  "camera": {"yaw": 0, "pitch": 0, "zoom": 1, "panX": 0, "panY": 0},
  "background": "#0f1b24", "light": 1.2, "azimuth": -38, "elevation": -35, "shadows": false
}
```

```json
[{
  "id": "fedcba9876543210fedcba9876543210", "target": "0123456789abcdef0123456789abcdef",
  "source": "cpu.load", "property": "spin y", "in_low": 0, "in_high": 100,
  "out_low": 10, "out_high": 120, "smooth": 0.8, "fallback": null, "color": "#ff6d5a"
}]
```

## Checks on opening

Atelier checks the whole archive before replacing the open scene.

- A `formatVersion` above 2, or a `minAtelier` later than the application, shows “Unsupported .atelier version”. Any other error shows “Invalid or incomplete .atelier archive”, or the limit that was exceeded.
- Models follow the import rules: glTF 2.0, triangles, no URI, and only the extensions `KHR_materials_unlit`, `KHR_texture_transform` and `KHR_materials_emissive_strength`.
- The scene has at most two million triangles, counting copies. An added image has at most 16 megapixels, and all of them 32.
- Digests detect a damaged file. They prove neither the author nor the right to share.

The quality, position and playback state stay on the computer. They are never written to the project.

## Evolution

A v2 reader rejects any unknown field, kind, reading or property. An addition therefore needs a new `minAtelier`, and a structural change a new `formatVersion`. A v1 project opens in Studio and is saved as a new v2 file.

`tests/test_language.py` compares the tables on this page with the code and validates the example.

## Version 1

The container follows the same ZIP rules, with exactly seven members. The [French specification](format-atelier-v1.md) has more detail about import and duplicates.

| Member of a v1 file | Limit | Content |
|---|---:|---|
| `theme.json` | 16 KiB | Same keys as version 2, with `formatVersion` 1 and `minAtelier` 1.2.7 |
| `scene.json` | 16 KiB | `objects` with one entry, and `camera` as in version 2 |
| `models/object.glb` | 128 MiB | The model |
| `preview.png` | 2048 KiB | PNG thumbnail |
| `LICENSE` | 64 KiB | Rights and credits |
| `animations.json` | 4 KiB | Empty array `[]` |
| `bindings.json` | 4 KiB | Empty array `[]` |

The only object has two keys: `id`, 32 lowercase hexadecimal characters, and `model`, always `models/object.glb`.
