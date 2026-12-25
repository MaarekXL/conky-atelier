import QtQuick
import QtQuick3D
import QtQuick3D.AssetUtils
import "Widgets.js" as Widgets

Rectangle {
    id: root
    property string payload: ""
    readonly property var doc: payload ? JSON.parse(payload) : null
    readonly property var layers: doc ? doc.objects : []
    readonly property var cam: doc ? doc.camera : ({pitch:0,yaw:0,panX:0,panY:0,zoom:1})
    property int current: -1
    // Groups drawn as one picture: their identifier, plane, place in the order and box.
    readonly property var knots: doc && doc.knots ? doc.knots : []
    property var dims: ({})      // opacity given by the rules to a group, a plane or the theme
    property string behind: "picture"  // what a transparent theme shows: a picture in the Studio, the desktop, or its own background
    property real strength: 1    // opacity chosen for the theme on this computer
    readonly property bool sheer: strength<1 || (!!doc && !!doc.sheer)
    readonly property color paper: doc ? doc.background : "#0f1b24"
    // What the desktop shows, inside this view.
    readonly property rect sheet: framed ? Qt.rect((width-frame[0]*base*241/460)/2,(height-frame[1]*base*241/460)/2,frame[0]*base*241/460,frame[1]*base*241/460)
                                         : Qt.rect(0,0,width,height)
    function level(key) {
        const veil = doc && doc.veils ? doc.veils[key] : null
        return (veil ? veil.opacity/100 : 1)*(dims[key] ?? 1)
    }
    property string tool: "move"
    property bool clean: false
    property bool grid: true
    property string stamp: ""
    property string dateText: ""
    property real drift: 0  // particle rotation, advanced by the same timer
    property real elapsed: 0  // seconds played, for the pictures and texts that move
    readonly property real flow: elapsed % 9000  // for the shaders, whose numbers are less precise
    readonly property vector3d sun: {
        const up = (doc ? doc.elevation : -35)*Math.PI/180, side = (doc ? doc.azimuth : -38)*Math.PI/180
        return Qt.vector3d(Math.cos(up)*Math.sin(side),-Math.sin(up),Math.cos(up)*Math.cos(side))
    }
    property int rolling: 0   // texts wider than their frame that move
    // Rendering quality, set by performance.py.
    property bool still: false
    property int samples: 2
    property bool shadowsAllowed: true
    property int particleCount: 48
    property real nudge: 0
    signal modelLoaded()
    // The desktop window of the scene. The standard one keeps the original view.
    readonly property var frame: doc && doc.size ? doc.size : [460,524]
    readonly property bool framed: flat || frame[0]!==460 || frame[1]!==524
    readonly property real fit: clean && !locked ? 1 : 0.94
    readonly property real base: framed ? Math.min(width/frame[0],height/frame[1])*fit*460/241 : Math.min(width,height)/241
    readonly property real unit: base * cam.zoom
    // The scene can bring its font: the regular letters, then the bold ones.
    readonly property var letters: doc && doc.letters ? doc.letters : []
    FontLoader { id: regularFont; source: root.letters[0] || "" }
    FontLoader { id: boldFont; source: root.letters[1] || "" }
    readonly property var typeface: letters.length && regularFont.status===FontLoader.Ready
                                    ? [regularFont.name, letters.length>1 ? Font.DemiBold : Font.Normal] : ({Sans:["",Font.DemiBold], Thin:["",Font.Light], Serif:["serif",Font.DemiBold],
                                      Monospace:["monospace",Font.DemiBold], Pixel:[pixelFont.name,Font.Normal]})[doc && doc.font ? doc.font : "Sans"]
    FontLoader { id: pixelFont; source: root.doc && root.doc.font==="Pixel" ? "Pixel.ttf" : "" }
    FontMetrics { id: ruler; font.pixelSize: 100; font.weight: root.typeface[1]; font.family: root.typeface[0] || Qt.application.font.family }
    property bool flat: false    // front view without depth
    property bool locked: false  // a picture that cannot be edited
    property string comma: "."  // decimal mark of the interface
    property var guides: []      // alignment lines: axis and position
    readonly property bool bright: paper.hslLightness > 0.6
    readonly property real dusk: 1-paper.hslLightness  // light added by an effect shows on a dark background only
    function ground(px, py) {
        // Point of the plane z = 0 under the pointer.
        const a = stage.mapTo3DScene(Qt.vector3d(px,py,1)), b = stage.mapTo3DScene(Qt.vector3d(px,py,101))
        const t = Math.abs(b.z-a.z) < 1e-6 ? -1 : a.z/(a.z-b.z)
        return t > 0 ? Qt.point(a.x+(b.x-a.x)*t, a.y+(b.y-a.y)*t) : Qt.point(0,0)
    }
    property var selection: []   // left, bottom, right and top of the chosen objects, in the front view
    property bool fixed: false   // the chosen objects are locked
    signal beginEdit(int row, string mode, string axis, bool extend)
    signal enter(int row)        // a double click reaches one object inside its group
    signal menu(int row)
    signal sweep(real left, real bottom, real right, real top)  // a rectangle drawn around objects
    signal motion(real dx, real dy)
    signal endEdit()
    color: sheer && behind==="desktop" ? "transparent" : paper
    function rotationXYZ(rx, ry, rz) {
        const a = rx*Math.PI/360, b = ry*Math.PI/360, c = rz*Math.PI/360
        const x = Math.sin(a), y = Math.sin(b), z = Math.sin(c)
        const i = Math.cos(a), j = Math.cos(b), k = Math.cos(c)
        return Qt.quaternion(i*j*k+x*y*z, x*j*k-i*y*z, i*y*k+x*j*z, i*j*z-x*y*k)
    }
    function home(plane) { return plane==="Background" ? far : plane==="Foreground" ? near : middle }
    function card(row) {
        const slot = labels.itemAt(row)
        return slot ? slot.part : null
    }
    function movable(row) {
        // Object whose movement properties are written by scene_canvas.py.
        return layers[row].overlay ? card(row) : nodes.objectAt(row)
    }
    function project(o, dx, dy, dz) {
        // Camera bindings are dependencies even when the object stays in place.
        const cameraState = cam
        const size = width + height + base
        const x = o.x+dx, y = o.y+dy, z = o.z+dz
        const point = stage.mapFrom3DScene(Qt.vector3d(x,y,z))
        // Depth along the view, so that a widget keeps its size away from the center.
        const yaw = (cam.yaw+nudge)*Math.PI/180, pitch = cam.pitch*Math.PI/180
        point.z = 350/cam.zoom - (x*Math.sin(yaw)+z*Math.cos(yaw))*Math.cos(pitch) + y*Math.sin(pitch)
        return point
    }
    function hit(x,y) {
        for (let i = labels.count - 1; i >= 0; --i) {
            let item = card(i)
            if (item && item.visible && !item.obj.locked && item.contains(item.mapFromItem(root,x,y))) return i
        }
        let picked = stage.pick(x,y).objectHit
        while (picked) {
            if (picked.layerIndex !== undefined) return layers[picked.layerIndex].locked ? -1 : picked.layerIndex
            picked = picked.parent
        }
        return -1
    }
    function zone(row, left, bottom, right, top) {
        // Rectangle of an object in the window. The box is the one of scene_store.py, for the solid shapes.
        const obj = layers[row]
        // Nothing to click on what has faded away.
        const part = movable(row)
        let shown = world.opacity*(obj.overlay || !part ? 1 : part.clarity)
        for (let up = obj.overlay ? part : null; up; up = up.parent) shown *= up===world ? 1 : up.opacity
        if (shown<.05) return Qt.rect(0,0,0,0)
        if (obj.overlay) {
            const item = card(row)
            return item && item.visible ? item.mapToItem(root,0,0,item.width,item.height) : Qt.rect(0,0,0,0)
        }
        const node = nodes.objectAt(row)
        if (!node || !node.visible) return Qt.rect(0,0,0,0)
        const xs = [], ys = [], deep = (right-left)/2
        for (const x of [left,right]) for (const y of [bottom,top]) for (const z of [obj.z-deep,obj.z+deep]) {
            const point = stage.mapFrom3DScene(Qt.vector3d(x,y,z))
            if (point.z<=0) return Qt.rect(0,0,0,0)
            xs.push(point.x)
            ys.push(point.y)
        }
        return Qt.rect(Math.min(...xs),Math.min(...ys),Math.max(...xs)-Math.min(...xs),Math.max(...ys)-Math.min(...ys))
    }
    function press(x, y, width, height) {
        flash.x=x; flash.y=y; flash.width=width; flash.height=height
        glow.restart()
    }
    function modelsReady() {
        for (let i=0; i<nodes.count; ++i) {
            const node=nodes.objectAt(i)
            if (node && node.obj.kind==="Model" && !node.loaded) return false
        }
        return true
    }
    Canvas {
        anchors.fill: parent
        visible: root.grid && !root.clean
        property string look: [root.flat,root.unit,root.cam.panX,root.cam.panY].join()
        onLookChanged: if (root.flat || visible) requestPaint()
        onPaint: {
            let c = getContext("2d")
            c.clearRect(0,0,width,height)
            c.fillStyle="#365055"
            // In the front view a dot is 10 units away from the next, like the snap grid.
            const step = root.flat ? Math.max(8,10*root.unit) : 24
            const cx = width/2 - (root.flat ? root.cam.panX*root.unit : 0), cy = height/2 + (root.flat ? root.cam.panY*root.unit : 0)
            for(let x=(cx%step+step)%step; x<width; x+=step)
                for(let y=(cy%step+step)%step; y<height; y+=step) c.fillRect(x,y,1,1)
            c.fillStyle="#14394950"
            c.fillRect(width/2,0,1,height)
            c.fillRect(0,height/2,width,1)
        }
    }
    Rectangle {
        // Stands for the wallpaper of the desktop while a transparent theme is being made.
        anchors.fill: parent
        visible: root.sheer && root.behind==="picture"
        gradient: Gradient {
            GradientStop { position: 0; color: "#5f8aa0" }
            GradientStop { position: 1; color: "#23343f" }
        }
    }
    component Sheet: Veil {
        property string key
        readonly property var veil: root.doc && root.doc.veils ? root.doc.veils[key] || null : null
        whole: true
        opacity: root.level(key)
        blur: veil ? veil.blur*.2*root.unit : 0
        feather: veil ? veil.feather/100 : 0
        sides: veil ? veil.sides : "All"
        bounds: root.sheet
    }
    Sheet {
    id: world
    key: "Scene"
    anchors.fill: parent
    opacity: root.level(key)*root.strength
    Rectangle {
        anchors.fill: parent
        visible: root.sheer
        color: root.paper
        opacity: root.doc ? root.doc.backdrop/100 : 1
    }
    View3D {
        id: stage
        anchors.fill: parent
        camera: lens
        environment: SceneEnvironment {
            backgroundMode: SceneEnvironment.Transparent
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: root.samples > 1 ? SceneEnvironment.High : SceneEnvironment.Medium
        }
        Node {
            eulerRotation: Qt.vector3d(root.cam.pitch, root.cam.yaw + root.nudge, 0)
            PerspectiveCamera {
                id: lens
                // 241 units fill the short side of a standard window at a distance of 350.
                fieldOfView: root.framed ? Math.atan(Math.min(stage.width,stage.height)/(700*root.base))*360/Math.PI : 38
                fieldOfViewOrientation: stage.width >= stage.height ? PerspectiveCamera.Vertical : PerspectiveCamera.Horizontal
                clipNear: 0.1
                clipFar: 15000
                position: Qt.vector3d(root.cam.panX, root.cam.panY, 350 / root.cam.zoom)
            }
        }
        DirectionalLight {
            eulerRotation: Qt.vector3d(root.doc ? root.doc.elevation : -35,root.doc ? root.doc.azimuth : -38,0)
            brightness: root.doc ? root.doc.light : 1
            ambientColor: "#606f7d"
            castsShadow: root.shadowsAllowed && !!root.doc && root.doc.shadows
            shadowFactor: 65
        }
        DirectionalLight {
            eulerRotation: Qt.vector3d(20,135,0)
            color: "#acdeff"
            brightness: 0.94
        }
        Repeater3D {
            id: nodes
            model: root.layers.length
            delegate: Node {
                id: node
                required property int index
                readonly property int layerIndex: index
                readonly property var obj: root.layers[index] || ({})
                // Current movement. Only the values that change are written.
                property real shiftX: 0
                property real shiftY: 0
                property real shiftZ: 0
                property real turnX: 0
                property real turnY: 0
                property real turnZ: 0
                property real swell: 1
                property real fade: 1
                // Its plane and its group fade a 3D object part by part.
                readonly property real clarity: fade*(obj.plane ? root.level(obj.plane) : 1)*(obj.group ? root.level(obj.group) : 1)
                property string tint: ""
                property real glow: -1  // negative keeps the emission of the object
                property real gain: 1
                readonly property quaternion pose: root.rotationXYZ(obj.rx||0, obj.ry||0, obj.rz||0)
                readonly property color paintColor: tint || obj.color || "#ffffff"
                readonly property bool loaded: asset.status===RuntimeLoader.Success && asset.radius>0
                readonly property bool shape: ["Cube","Sphere","Cylinder","Cone","Plane","Ring"].includes(obj.kind)
                // Materials drawn by a shader. They exist only for the objects that use one.
                readonly property string effect: (shape || obj.kind==="Model") && !obj.original &&
                    ["Glass","Crystal","Hologram","Energy","Lava"].includes(obj.finish) ? obj.finish : ""
                property CustomMaterial special: null
                readonly property Material skin: special || coating
                readonly property real lamp: (glow<0 ? obj.emission||0 : glow)/100
                readonly property matrix4x4 anchor: effect ? sceneTransform.inverted() : Qt.matrix4x4()
                readonly property vector3d ratio: {
                    const x = obj.sx||1, y = obj.sy||1, z = obj.sz||1
                    return Qt.vector3d(x,y,z).times(1/Math.max(x,y,z))
                }
                function dress() {
                    const last = special
                    const made = ({Glass:glassy, Crystal:glassy, Hologram:hologram, Energy:energy, Lava:lava})[effect]
                    special = made ? made.createObject(node) : null
                    asset.updateSurface()
                    if (last) last.destroy()
                }
                onEffectChanged: dress()
                visible: !!obj.visible
                position: Qt.vector3d((obj.x||0)+shiftX,(obj.y||0)+shiftY,(obj.z||0)+shiftZ)
                // Motion turns the object around its own axes.
                rotation: pose.times(root.rotationXYZ(turnX,turnY,turnZ))
                scale: Qt.vector3d(obj.sx||1,obj.sy||1,obj.sz||1).times(swell)
                opacity: effect ? 1 : clarity  // Qt does not apply it to these materials, their shader does
                Texture { id: tex; source: node.obj.texture || "" }
                PrincipledMaterial {
                    id: coating
                    baseColor: node.paintColor
                    baseColorMap: node.obj.texture ? tex : null
                    metalness: (node.obj.metal||0)/100
                    roughness: (node.obj.rough||0)/100
                    specularAmount: (node.obj.reflection||0)/100
                    opacity: (node.obj.opacity||0)/100
                    emissiveFactor: Qt.vector3d(baseColor.r,baseColor.g,baseColor.b).times(node.lamp)
                    cullMode: Material.NoCulling
                }
                Component {
                    id: glassy
                    CustomMaterial {
                        property matrix4x4 anchor: node.anchor
                        property vector3d ratio: node.ratio
                        property color ink: node.paintColor
                        property real dusk: root.dusk
                        property real lamp: node.lamp
                        property real sheer: coating.opacity*node.clarity
                        shadingMode: CustomMaterial.Unshaded
                        // The shader multiplies its color by its opacity.
                        sourceBlend: CustomMaterial.One
                        destinationBlend: CustomMaterial.OneMinusSrcAlpha
                        // A closed shape hides its own back. A plane has two sides.
                        cullMode: node.obj.kind==="Plane" ? Material.NoCulling : Material.BackFaceCulling
                        property color sky: root.paper
                        property vector3d sun: root.sun
                        property real sheen: coating.specularAmount
                        property real frost: coating.roughness
                        property real facets: node.effect==="Crystal" ? 1 : 0
                        property real thickness: 45*Math.min(node.scale.x,node.scale.y,node.scale.z)
                        vertexShader: "effect.vert"
                        fragmentShader: "glass.frag"
                    }
                }
                Component {
                    id: hologram
                    CustomMaterial {
                        property matrix4x4 anchor: node.anchor
                        property vector3d ratio: node.ratio
                        property color ink: node.paintColor
                        property real dusk: root.dusk
                        property real lamp: node.lamp
                        property real sheer: coating.opacity*node.clarity
                        shadingMode: CustomMaterial.Unshaded
                        // The shader multiplies its color by its opacity.
                        sourceBlend: CustomMaterial.One
                        destinationBlend: CustomMaterial.OneMinusSrcAlpha
                        cullMode: Material.NoCulling
                        property real flow: root.flow
                        vertexShader: "effect.vert"
                        fragmentShader: "hologram.frag"
                    }
                }
                Component {
                    id: energy
                    CustomMaterial {
                        property matrix4x4 anchor: node.anchor
                        property vector3d ratio: node.ratio
                        property color ink: node.paintColor
                        property real dusk: root.dusk
                        property real lamp: node.lamp
                        property real sheer: coating.opacity*node.clarity
                        shadingMode: CustomMaterial.Unshaded
                        // The shader multiplies its color by its opacity.
                        sourceBlend: CustomMaterial.One
                        destinationBlend: CustomMaterial.OneMinusSrcAlpha
                        cullMode: Material.NoCulling
                        property real flow: root.flow
                        vertexShader: "effect.vert"
                        fragmentShader: "energy.frag"
                    }
                }
                Component {
                    id: lava
                    CustomMaterial {
                        property matrix4x4 anchor: node.anchor
                        property vector3d ratio: node.ratio
                        property color ink: node.paintColor
                        property real dusk: root.dusk
                        property real lamp: node.lamp
                        property real sheer: coating.opacity*node.clarity
                        shadingMode: CustomMaterial.Shaded
                        sourceBlend: sheer<1 ? CustomMaterial.SrcAlpha : CustomMaterial.NoBlend
                        destinationBlend: sheer<1 ? CustomMaterial.OneMinusSrcAlpha : CustomMaterial.NoBlend
                        cullMode: Material.NoCulling
                        property real flow: root.flow
                        vertexShader: "effect.vert"
                        fragmentShader: "lava.frag"
                    }
                }
                Model {
                    visible: node.shape
                    pickable: visible
                    source: !node.shape || node.obj.kind==="Ring" ? "" :
                            "#" + (node.obj.kind==="Plane" ? "Rectangle" : node.obj.kind)
                    castsShadows: !!node.obj.shadow
                    materials: [node.skin]
                }
                Repeater3D {
                    // Each ring owns its mesh. Qt frees a shared one with the first ring removed.
                    model: node.obj.kind==="Ring" ? 1 : 0
                    delegate: Model {
                        id: band
                        geometry: meshes.ring(band)
                        pickable: true
                        castsShadows: !!node.obj.shadow
                        materials: [node.skin]
                    }
                }
                Node {
                    // The GLB is normalized inside its editable parent transform.
                    scale: {
                        const f = node.loaded ? 100 / asset.radius : 1
                        return Qt.vector3d(f,f,f)
                    }
                    Node {
                        position: node.loaded ? asset.bounds.minimum.plus(asset.bounds.maximum).times(-.5) : Qt.vector3d(0,0,0)
                        RuntimeLoader {
                            id: asset
                            source: node.obj.model || ""
                            readonly property real radius: bounds.maximum.minus(bounds.minimum).length()/2
                            property var originals: []
                            function paint(parentNode) {
                                for (let child of parentNode.children) {
                                    if (child instanceof Model) {
                                        child.pickable = true
                                        child.castsShadows = !!node.obj.shadow
                                        let saved = originals.find(entry => entry.model===child)
                                        if (!saved) {
                                            saved = {model:child, mats:Array.from(child.materials)}
                                            originals.push(saved)
                                        }
                                        if (node.obj.original) child.materials = saved.mats
                                        else child.materials = [node.skin]
                                    }
                                    if (child instanceof Node) paint(child)
                                }
                            }
                            Timer { id: paintTimer; interval: 0; onTriggered: asset.updateSurface() }
                            function updateSurface() {
                                if (status !== RuntimeLoader.Success) return
                                paint(asset)
                                root.modelLoaded()
                            }
                            onSourceChanged: originals = []
                            onStatusChanged: paintTimer.restart()
                            property bool overridePaint: !node.obj.original
                            onOverridePaintChanged: paintTimer.restart()
                            property bool hasShadow: !!node.obj.shadow
                            onHasShadowChanged: paintTimer.restart()
                        }
                    }
                }
                PointLight {
                    visible: node.obj.kind==="Light"
                    color: node.paintColor
                    brightness: (node.obj.power || 0) * node.gain
                    quadraticFade: 1
                }
                Model {
                    visible: node.obj.kind==="Light" && !root.clean
                    source: "#Sphere"
                    pickable: visible
                    scale: Qt.vector3d(.085,.085,.085)
                    materials: PrincipledMaterial { baseColor: node.paintColor; lighting: PrincipledMaterial.NoLighting }
                }
                Node {
                    eulerRotation.z: node.obj.kind==="Particles" ? root.drift : 0
                    Repeater3D {
                        model: node.obj.kind==="Particles" ? root.particleCount : 0
                        delegate: Model {
                            required property int index
                            property real a: index*2.39996
                            property real radius: 40 + (index*43)%59
                            position: Qt.vector3d(radius*Math.cos(a),radius*Math.sin(a),20*Math.sin(a*7))
                            scale: Qt.vector3d(1,1,1).times(.007+.004*(index%4))
                            source: "#Sphere"
                            pickable: true
                            materials: PrincipledMaterial {
                                lighting: PrincipledMaterial.NoLighting
                                baseColor: node.paintColor
                                opacity: (node.obj.opacity||0)/100
                            }
                        }
                    }
                }
            }
        }
    }
    Sheet { id: far; key: "Background"; anchors.fill: parent }
    Sheet { id: middle; key: "Middle"; anchors.fill: parent }
    Sheet { id: near; key: "Foreground"; anchors.fill: parent }
    Repeater {
        id: folds
        property int turn: 0  // counts the groups that come and go
        model: root.knots.length
        onItemAdded: turn += 1
        onItemRemoved: (index, item) => { item.part.parent = null; turn += 1 }
        delegate: Item {
            id: fold
            required property int index
            readonly property Item part: Sheet {
            readonly property var knot: root.knots[fold.index] || ({key:"", plane:"Middle", at:0, box:[0,0,0,0]})
            parent: root.home(knot.plane)
            key: knot.key
            z: knot.at
            width: root.width; height: root.height
            bounds: Qt.rect(root.width/2+(knot.box[0]-root.cam.panX)*root.unit, root.height/2-(knot.box[3]-root.cam.panY)*root.unit,
                            (knot.box[2]-knot.box[0])*root.unit, (knot.box[3]-knot.box[1])*root.unit)
            }
        }
    }
    Repeater {
        id: labels
        model: root.layers.length
        // Qt may delete it later: until then, it would still show above the new scene.
        onItemRemoved: (index, item) => { item.part.parent = null }
        delegate: Item {
            // The part lives in its plane or its group, away from the order of this list.
            id: slot
            required property int index
            readonly property Item part: Veil {
            id: tag
            readonly property int index: slot.index
            parent: {
                const again = folds.turn, i = obj.group ? root.knots.findIndex(knot => knot.key===obj.group) : -1
                return i>=0 && folds.itemAt(i) ? folds.itemAt(i).part : root.home(obj.plane)
            }
            z: index
            blur: (obj.blur||0)*.2*factor
            feather: (obj.feather||0)/100
            sides: obj.sides || "All"
            readonly property var obj: root.layers[index] || ({})
            property real shiftX: 0
            property real shiftY: 0
            property real shiftZ: 0
            property real turnZ: 0
            property real swell: 1
            property real fade: 1
            property string tint: ""
            property bool missing: false
            property real reading: NaN  // NaN keeps the value of the object
            property string columns: ""
            readonly property string kind: obj.kind || ""
            readonly property bool square: kind==="Image" || kind==="Gauge" || kind==="Dial"
            readonly property bool filled: kind==="Gauge" && (obj.style==="Pie" || obj.style==="Liquid")
            readonly property real amount: missing ? 0 : isNaN(reading) ? (obj.value ?? 0) : reading
            readonly property real level: Math.max(0,Math.min(100,amount))
            readonly property string series: missing ? "" : (columns || obj.text || "")
            readonly property point pos: Qt.point(projected.x,projected.y)
            readonly property vector3d projected: root.project(obj,shiftX,shiftY,shiftZ)
            readonly property real factor: Math.min(20,swell * root.unit * (350/root.cam.zoom) / Math.max(1,projected.z))
            readonly property color ink: tint || obj.color || "#ffffff"
            readonly property string words: missing ? "—" : (columns || obj.text || "")
            readonly property int frames: kind==="Image" ? (obj.frames || 1) : 1
            // A text that is too long moves at the size of a short one, instead of shrinking.
            readonly property real speed: kind==="Text" && !root.still ? (obj.scroll||0)*factor : 0
            readonly property int letters: speed ? Math.min(256,Math.max(1,height*Math.min(.88,100/ruler.height))) : 0
            readonly property real run: speed ? ruler.advanceWidth(words)*letters/100 : 0
            readonly property bool rolls: visible && run>width
            property real since: 0  // a new text starts from its first letter
            readonly property bool rewound: root.elapsed===0
            onWordsChanged: since = root.elapsed
            onRewoundChanged: if (rewound) since = 0
            onRollsChanged: root.rolling += rolls ? 1 : -1
            Component.onDestruction: if (rolls) root.rolling -= 1
            visible: !!obj.visible && !!obj.overlay && projected.z>0
            x: pos.x-width/2; y: pos.y-height/2
            rotation: -(obj.rz||0)-turnZ
            opacity: (obj.opacity||0)/100*fade
            width: Math.min(2048, Math.max(1, factor * (obj.sx||1) * (square ? 50 : 86)))
            height: Math.min(2048, Math.max(1, factor * (obj.sy||1) * (square ? 50 :
                                            kind==="Chart" ? 24 : kind==="Bar" ? 6 : kind==="Card" || kind==="Shader" ? 48 : 16)))
            Rectangle {
                anchors.fill: parent
                visible: tag.kind==="Card" && !["Raised","Sunken"].includes(tag.obj.style)
                radius: tag.obj.style==="Square" ? 0 : Math.min(width/2,height/2,tag.obj.style==="Round" ? 1e4 : 5*tag.factor)
                color: tag.obj.style==="Outline" ? "transparent" : tag.obj.style==="Glass" ? Qt.rgba(tag.ink.r,tag.ink.g,tag.ink.b,.62) : tag.ink
                border.width: tag.obj.style==="Outline" || tag.obj.style==="Glass" ? Math.max(1,.6*tag.factor) : 0
                border.color: tag.obj.style==="Glass" ? "#96ffffff" : tag.ink
                Rectangle {
                    // The light on the upper part of the glass.
                    visible: tag.kind==="Card" && tag.obj.style==="Glass"
                    x: parent.border.width; y: x; width: parent.width-2*x; height: Math.min(parent.height*.45,32*tag.factor)
                    radius: Math.max(0,parent.radius-x)
                    gradient: Gradient {
                        GradientStop { position: 0; color: "#66ffffff" }
                        GradientStop { position: 1; color: "#0affffff" }
                    }
                }
            }
            Loader {
                // The double edge of the windows of 1995.
                anchors.fill: parent
                active: tag.kind==="Card" && ["Raised","Sunken"].includes(tag.obj.style)
                sourceComponent: Rectangle {
                    id: edge
                    readonly property bool up: tag.obj.style==="Raised"
                    readonly property real line: Math.max(1,tag.factor*241/460)
                    color: up ? "#000000" : "#ffffff"
                    Rectangle {
                        width: parent.width-edge.line; height: parent.height-edge.line
                        color: edge.up ? "#ffffff" : "#808080"
                        Rectangle {
                            x: edge.line; y: edge.line; width: parent.width-edge.line; height: parent.height-edge.line
                            color: edge.up ? "#808080" : "#c0c0c0"
                            Rectangle { width: parent.width-edge.line; height: parent.height-edge.line; color: tag.ink }
                        }
                    }
                }
            }
            Image {
                anchors.fill: parent
                visible: tag.kind==="Image" && tag.frames===1
                source: visible ? tag.obj.texture : ""
                fillMode: tag.obj.style==="Stretch" ? Image.Stretch : Image.PreserveAspectFit
            }
            Loader {
                // One cell of the sheet made by pictures.py.
                anchors.centerIn: parent
                active: tag.frames>1
                sourceComponent: Item {
                    readonly property int columns: Math.ceil(Math.sqrt(tag.frames))
                    readonly property int rows: Math.ceil(tag.frames/columns)
                    readonly property int cell: Math.floor(root.elapsed*tag.obj.rate) % tag.frames
                    readonly property real ratio: Math.min(tag.width*columns/Math.max(1,sheet.implicitWidth), tag.height*rows/Math.max(1,sheet.implicitHeight))
                    width: sheet.width/columns; height: sheet.height/rows
                    clip: true
                    Image {
                        id: sheet
                        source: tag.obj.texture
                        width: implicitWidth*parent.ratio; height: implicitHeight*parent.ratio
                        x: -(parent.cell % parent.columns)*parent.width
                        y: -Math.floor(parent.cell/parent.columns)*parent.height
                    }
                }
            }
            Loader {
                // A picture computed for each pixel. Its own view keeps the order of the layers.
                active: tag.kind==="Shader"
                sourceComponent: View3D {
                    id: glass
                    readonly property int rows: tag.obj.pixels || 0
                    readonly property int look: Math.max(0,["","Clouds","Stars","Rain","Snow","Petals","Waves","Fire","Plasma"].indexOf(tag.obj.style||""))
                    // Large soft shapes need half of the pixels.
                    readonly property real coarse: rows ? tag.height/rows : [0,1,6,7,8].includes(look) ? 2 : 1
                    width: Math.max(1,Math.round(tag.width/coarse)); height: rows || Math.max(1,Math.round(tag.height/coarse))
                    transform: Scale { xScale: tag.width/glass.width; yScale: tag.height/glass.height }
                    smooth: !rows
                    environment: SceneEnvironment { backgroundMode: SceneEnvironment.Transparent }
                    camera: OrthographicCamera { z: 100 }
                    Model {
                        source: "#Rectangle"
                        materials: CustomMaterial {
                            property int scene: glass.look
                            // Pixel art moves twelve times a second.
                            property real flow: glass.rows ? Math.floor(root.flow*12)/12 : root.flow
                            property real level: tag.level/100
                            property real ratio: tag.width/tag.height
                            property vector2d grid: glass.rows ? Qt.vector2d(glass.width,glass.rows) : Qt.vector2d(0,0)
                            property vector3d ink: Qt.vector3d(tag.ink.r,tag.ink.g,tag.ink.b)
                            property vector3d ground: Qt.vector3d(root.paper.r,root.paper.g,root.paper.b)
                            shadingMode: CustomMaterial.Unshaded
                            sourceBlend: CustomMaterial.One
                            destinationBlend: CustomMaterial.OneMinusSrcAlpha
                            cullMode: Material.NoCulling
                            vertexShader: "shader.vert"
                            fragmentShader: "shader.frag"
                        }
                    }
                }
            }
            Loader {
                anchors.fill: parent
                active: tag.rolls
                sourceComponent: Item {
                    id: belt
                    readonly property real loop: tag.run+tag.letters*2
                    readonly property real pause: 1.5  // time to read the first words
                    readonly property real shift: Math.max(0,Math.max(0,root.elapsed-tag.since)%(loop/tag.speed+pause)-pause)*tag.speed
                    clip: true
                    Repeater {
                        model: 2
                        delegate: Text {
                            required property int index
                            x: index*belt.loop-belt.shift
                            height: belt.height
                            verticalAlignment: Text.AlignVCenter
                            textFormat: Text.PlainText
                            color: tag.ink
                            font.pixelSize: tag.letters; font.weight: ruler.font.weight; font.family: ruler.font.family
                            text: tag.words
                        }
                    }
                }
            }
            Text {
                anchors.fill: parent
                // The number leaves room for a needle or stands on the base of a half circle.
                z: 1
                anchors.topMargin: tag.kind!=="Gauge" ? 0 : parent.height*({Needle:.62, Half:.2}[tag.obj.style] || 0)
                visible: (["Clock","Date","Counter","Text"].includes(tag.kind) && !tag.rolls) || (tag.kind==="Gauge" && tag.obj.number!==false)
                color: tag.filled ? (root.bright ? "#14212b" : "#ffffff") : tag.ink
                textFormat: Text.PlainText
                horizontalAlignment: tag.obj.align==="left" ? Text.AlignLeft : tag.obj.align==="right" ? Text.AlignRight : Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                font.pixelSize: Math.min(256,Math.max(1,parent.height * (tag.kind==="Gauge" ? .26 : .88)))
                font.weight: tag.kind==="Gauge" ? root.typeface[1] : ({Thin:Font.Light, Regular:Font.Normal, Bold:Font.Bold})[tag.obj.style] || root.typeface[1]
                font.italic: tag.kind!=="Gauge" && tag.obj.style==="Italic"
                style: tag.kind!=="Gauge" && tag.obj.style==="Shadow" ? Text.Raised : Text.Normal
                styleColor: "#a0000000"
                font.family: root.typeface[0] || Qt.application.font.family
                fontSizeMode: Text.Fit
                minimumPixelSize: 1
                text: tag.kind==="Clock" ? root.stamp : tag.kind==="Date" ? root.dateText :
                      (tag.kind==="Counter" || tag.kind==="Gauge") ? (tag.missing ? "—" : String(tag.amount).replace(".",root.comma) + (tag.obj.text||"")) :
                      tag.words
            }
            Rectangle {
                visible: tag.kind==="Bar" && !tag.obj.style
                anchors.fill: parent; radius: height/2; color: root.bright ? "#cdd5d9" : "#405361"
                Rectangle { width: parent.width*tag.level/100; height: parent.height; radius: height/2; color: tag.ink }
            }
            Canvas {
                visible: tag.kind==="Chart" || tag.kind==="Gauge" || tag.kind==="Dial" || (tag.kind==="Bar" && !!tag.obj.style)
                anchors.fill: parent
                property var settings: tag.obj
                property color track: root.bright ? "#cdd5d9" : "#41515a"
                property string moving: [tag.amount,tag.ink,tag.series,tag.kind==="Dial" ? root.stamp : "",track].join("|")
                onSettingsChanged: requestPaint()
                onMovingChanged: requestPaint()
                onVisibleChanged: if (visible) requestPaint()
                onPaint: if (visible) Widgets.paint(getContext("2d"),width,height,tag,root.stamp,track)
            }
            }
        }
    }
    }
    Item {
        // Edge of the desktop window.
        anchors.centerIn: parent
        width: root.frame[0]*root.base*241/460; height: root.frame[1]*root.base*241/460
        visible: root.framed && (!root.clean || root.locked)
        Rectangle { anchors.fill: parent; anchors.margins: -1; color: "transparent"; border.width: 1; border.color: root.bright ? "#8a9aa1" : "#5d757c" }
    }
    Repeater {
        model: root.clean ? [] : root.guides
        delegate: Rectangle {
            required property var modelData
            readonly property bool upright: modelData[0]==="x"
            color: "#ff5fa2"
            x: upright ? root.width/2+(modelData[1]-root.cam.panX)*root.unit : 0
            y: upright ? 0 : root.height/2-(modelData[1]-root.cam.panY)*root.unit
            width: upright ? 1 : root.width; height: upright ? root.height : 1
        }
    }
    Item {
        id: handles
        property var obj: root.layers[root.current]
        property vector3d center: obj ? root.project(obj,0,0,0) : Qt.vector3d(0,0,0)
        x: center.x; y: center.y
        visible: !root.clean && !root.flat && root.tool!=="camera" && !!obj && !!obj.visible && !obj.locked && center.z>0
        Rectangle { x:-6; y:-6; width:12; height:12; radius:6; color:"#162933"; border.width:2; border.color:"white" }
        Repeater {
            model: ["X","Y","Z"]
            delegate: Item {
                required property int index
                required property string modelData
                property color tint: ["#ff8470","#95e7a5","#7abaff"][index]
                rotation: [0,-90,135][index]
                Rectangle { x:6; y:-1; width:54; height:2; color:parent.tint }
                Rectangle {
                    x:49; y:-11; width:22; height:22; color:parent.tint
                    radius: root.tool==="scale" ? 3 : 11
                    Text { anchors.centerIn:parent; text:modelData; rotation:-parent.parent.rotation; font.bold:true; color:"#14212b" }
                }
            }
        }
    }
    Item {
        // The frame of the chosen objects in the front view. Its handles change their size.
        id: outline; objectName: "outline"
        readonly property var box: root.selection
        readonly property bool shown: root.flat && !root.clean && !root.locked && box.length===4
        visible: shown
        x: shown ? root.width/2+(box[0]-root.cam.panX)*root.unit : 0
        y: shown ? root.height/2-(box[3]-root.cam.panY)*root.unit : 0
        width: shown ? (box[2]-box[0])*root.unit : 0
        height: shown ? (box[3]-box[1])*root.unit : 0
        function grip(px,py) {
            // Handle under the pointer: a letter for each side, or turn.
            if (!shown || root.fixed) return ""
            for (let i=0; i<grips.count; ++i) {
                const g = grips.itemAt(i)
                if (g.visible && Math.abs(px-x-g.x-g.width/2)<8 && Math.abs(py-y-g.y-g.height/2)<8) return g.modelData
            }
            return ""
        }
        Rectangle { anchors.fill: parent; anchors.margins: -1; color: "transparent"; border.width: 3; border.color: "#90101c22" }
        Rectangle { anchors.fill: parent; color: "transparent"; border.width: 1; border.color: root.fixed ? "#c3ccd0" : "#7dffd4" }
        Rectangle { x: parent.width/2; y: -20; width: 1; height: 20; color: "#7dffd4"; visible: !root.fixed }
        Repeater {
            id: grips
            model: ["nw","n","ne","e","se","s","sw","w","turn"]
            delegate: Rectangle {
                required property string modelData
                readonly property bool turn: modelData==="turn"
                readonly property bool corner: modelData.length===2
                // A small object keeps its corners only.
                visible: !root.fixed && (corner || turn || (/[ns]/.test(modelData) ? outline.width : outline.height)>34)
                width: 9; height: 9; radius: turn ? 5 : 2
                color: turn ? "#7dffd4" : "#ffffff"; border.width: 1; border.color: "#12302c"
                x: (turn ? .5 : modelData.includes("w") ? 0 : modelData.includes("e") ? 1 : .5)*outline.width-width/2
                y: turn ? -20-height/2 : (modelData.includes("n") ? 0 : modelData.includes("s") ? 1 : .5)*outline.height-height/2
            }
        }
    }
    Rectangle {
        id: net
        property bool active: false
        visible: active
        color: "#287dffd4"; border.width: 1; border.color: "#7dffd4"
    }
    Rectangle {
        // The answer to a click on the desktop.
        id: flash
        z: 1
        radius: 4
        color: "#ffffff"
        border.color: "#70101820"
        opacity: 0
        visible: opacity>0
        NumberAnimation { id: glow; target: flash; property: "opacity"; from: .5; to: 0; duration: 320; easing.type: Easing.OutQuad }
    }
    MouseArea {
        anchors.fill: parent
        enabled: !root.locked
        hoverEnabled: root.flat
        acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
        property point start
        property bool still: true  // a right click that does not move opens the menu
        readonly property string grip: root.flat && containsMouse && !pressed ? outline.grip(mouseX,mouseY) : ""
        property string held: ""
        cursorShape: ({nw:Qt.SizeFDiagCursor, se:Qt.SizeFDiagCursor, ne:Qt.SizeBDiagCursor, sw:Qt.SizeBDiagCursor, n:Qt.SizeVerCursor,
                       s:Qt.SizeVerCursor, e:Qt.SizeHorCursor, w:Qt.SizeHorCursor, turn:Qt.PointingHandCursor})[pressed ? held : grip] || Qt.ArrowCursor
        onPressed: mouse => {
            start=Qt.point(mouse.x,mouse.y)
            still=true
            held=mouse.button===Qt.LeftButton && root.flat ? outline.grip(mouse.x,mouse.y) : ""
            if (held) {
                root.beginEdit(root.current,held==="turn" ? "turn" : "size",held==="turn" ? "" : held,false)
                return
            }
            let mode=mouse.button===Qt.RightButton ? (root.flat ? "pan" : "camera") : mouse.button===Qt.MiddleButton ? "pan" : root.tool
            let axis=""
            if (handles.visible && mouse.button===Qt.LeftButton) {
                const px=mouse.x-handles.x, py=mouse.y-handles.y
                if (Math.hypot(px-60,py)<15) axis="x"
                else if (Math.hypot(px,py+60)<15) axis="y"
                else if (Math.hypot(px+42,py-42)<15) axis="z"
                else if (Math.hypot(px,py)<10) axis="center"
            }
            const i = axis || mode==="camera" || mode==="pan" ? root.current : root.hit(mouse.x,mouse.y)
            net.active = root.flat && i<0 && mouse.button===Qt.LeftButton
            root.beginEdit(i,mode,axis==="center" ? "" : axis,!!(mouse.modifiers & Qt.ControlModifier))
        }
        onPositionChanged: mouse => {
            if (!pressed) return
            let dx=mouse.x-start.x, dy=mouse.y-start.y
            if (still && Math.hypot(dx,dy)<4 && (pressedButtons & Qt.RightButton)) return
            still=false
            if (net.active) {
                net.x=Math.min(start.x,mouse.x); net.y=Math.min(start.y,mouse.y)
                net.width=Math.abs(dx); net.height=Math.abs(dy)
                return
            }
            // Shift keeps one direction in the front view.
            if (root.flat && !held && (mouse.modifiers & Qt.ShiftModifier)) { if (Math.abs(dx)>Math.abs(dy)) dy=0; else dx=0 }
            root.motion(dx,dy)
        }
        onReleased: mouse => {
            root.endEdit()
            if (net.active && net.width+net.height>6) {
                const u=root.unit, cx=root.width/2-root.cam.panX*u, cy=root.height/2+root.cam.panY*u
                root.sweep((net.x-cx)/u,(cy-net.y-net.height)/u,(net.x+net.width-cx)/u,(cy-net.y)/u)
            }
            net.active=false; net.width=0; net.height=0
            if (still && mouse.button===Qt.RightButton) root.menu(root.hit(mouse.x,mouse.y))
        }
        onDoubleClicked: mouse => {
            const i = mouse.button===Qt.LeftButton && root.flat ? root.hit(mouse.x,mouse.y) : -1
            if (i>=0) root.enter(i)
        }
        onCanceled: root.endEdit()
        onWheel: wheel => {
            root.beginEdit(root.current,"zoom","",false)
            root.motion(0,wheel.angleDelta.y/120)
            root.endEdit()
        }
    }
}
