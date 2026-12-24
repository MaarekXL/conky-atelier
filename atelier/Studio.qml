import QtQuick
import QtQuick3D
import QtQuick3D.AssetUtils

Rectangle {
    id: root
    property string payload: ""
    readonly property var doc: payload ? JSON.parse(payload) : null
    readonly property var layers: doc ? doc.objects : []
    readonly property var cam: doc ? doc.camera : ({pitch:0,yaw:0,panX:0,panY:0,zoom:1})
    property int current: -1
    property string tool: "move"
    property bool clean: false
    property bool grid: true
    property string stamp: ""
    property string dateText: ""
    property real drift: 0  // particle rotation, advanced by the same timer
    // Rendering quality, set by performance.py.
    property int samples: 2
    property bool shadowsAllowed: true
    property int particleCount: 48
    property real nudge: 0
    signal modelLoaded()
    readonly property real unit: Math.min(width,height) / 241 * cam.zoom
    signal beginEdit(int row, string mode, string axis, bool extend)
    signal motion(real dx, real dy)
    signal endEdit()
    color: doc ? doc.background : "#0f1b24"
    function rotationXYZ(rx, ry, rz) {
        const a = rx*Math.PI/360, b = ry*Math.PI/360, c = rz*Math.PI/360
        const x = Math.sin(a), y = Math.sin(b), z = Math.sin(c)
        const i = Math.cos(a), j = Math.cos(b), k = Math.cos(c)
        return Qt.quaternion(i*j*k+x*y*z, x*j*k-i*y*z, i*y*k+x*j*z, i*j*z-x*y*k)
    }
    function movable(row) {
        // Object whose movement properties are written by visual_editor.py.
        return layers[row].overlay ? labels.itemAt(row) : nodes.objectAt(row)
    }
    function project(o, dx, dy, dz) {
        // Camera bindings are dependencies even when the object stays in place.
        const cameraState = cam
        const size = width + height
        return stage.mapFrom3DScene(Qt.vector3d(o.x+dx, o.y+dy, o.z+dz))
    }
    function hit(x,y) {
        for (let i = labels.count - 1; i >= 0; --i) {
            let item = labels.itemAt(i)
            if (item && item.visible && item.contains(item.mapFromItem(root,x,y))) return i
        }
        let picked = stage.pick(x,y).objectHit
        while (picked) {
            if (picked.layerIndex !== undefined) return picked.layerIndex
            picked = picked.parent
        }
        return -1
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
        onPaint: {
            let c = getContext("2d")
            c.clearRect(0,0,width,height)
            c.fillStyle="#365055"
            for(let x=width/2%24; x<width; x+=24)
                for(let y=height/2%24; y<height; y+=24) c.fillRect(x,y,1,1)
            c.fillStyle="#14394950"
            c.fillRect(width/2,0,1,height)
            c.fillRect(0,height/2,width,1)
        }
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
                fieldOfView: 38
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
                property string tint: ""
                property real glow: -1  // negative keeps the emission of the object
                property real gain: 1
                readonly property quaternion pose: root.rotationXYZ(obj.rx||0, obj.ry||0, obj.rz||0)
                readonly property color paintColor: tint || obj.color || "#ffffff"
                readonly property bool loaded: asset.status===RuntimeLoader.Success && asset.radius>0
                readonly property bool shape: ["Cube","Sphere","Cylinder","Cone","Plane","Ring"].includes(obj.kind)
                visible: !!obj.visible
                position: Qt.vector3d((obj.x||0)+shiftX,(obj.y||0)+shiftY,(obj.z||0)+shiftZ)
                // Motion turns the object around its own axes.
                rotation: pose.times(root.rotationXYZ(turnX,turnY,turnZ))
                scale: Qt.vector3d(obj.sx||1,obj.sy||1,obj.sz||1).times(swell)
                opacity: fade
                Texture { id: tex; source: node.obj.texture || "" }
                PrincipledMaterial {
                    id: coating
                    baseColor: node.paintColor
                    baseColorMap: node.obj.texture ? tex : null
                    metalness: (node.obj.metal||0)/100
                    roughness: (node.obj.rough||0)/100
                    specularAmount: (node.obj.reflection||0)/100
                    opacity: (node.obj.opacity||0)/100
                    emissiveFactor: Qt.vector3d(baseColor.r,baseColor.g,baseColor.b).times((node.glow<0 ? node.obj.emission||0 : node.glow)/100)
                    cullMode: Material.NoCulling
                }
                Model {
                    visible: node.shape
                    pickable: visible
                    source: !node.shape || node.obj.kind==="Ring" ? "" :
                            "#" + (node.obj.kind==="Plane" ? "Rectangle" : node.obj.kind)
                    castsShadows: !!node.obj.shadow
                    materials: [coating]
                }
                Repeater3D {
                    // Each ring owns its mesh. Qt frees a shared one with the first ring removed.
                    model: node.obj.kind==="Ring" ? 1 : 0
                    delegate: Model {
                        id: band
                        geometry: meshes.ring(band)
                        pickable: true
                        castsShadows: !!node.obj.shadow
                        materials: [coating]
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
                                        else child.materials = [coating]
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
    Repeater {
        id: labels
        model: root.layers.length
        delegate: Item {
            id: tag
            required property int index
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
            readonly property real amount: missing ? 0 : isNaN(reading) ? (obj.value ?? 0) : reading
            readonly property real level: Math.max(0,Math.min(100,amount))
            readonly property string series: missing ? "" : (columns || obj.text || "")
            readonly property point pos: Qt.point(projected.x,projected.y)
            readonly property vector3d projected: root.project(obj,shiftX,shiftY,shiftZ)
            readonly property real factor: Math.min(20,swell * root.unit * (350/root.cam.zoom) / Math.max(1,projected.z))
            readonly property color ink: tint || obj.color || "#ffffff"
            visible: !!obj.visible && !!obj.overlay && projected.z>0
            x: pos.x-width/2; y: pos.y-height/2
            rotation: -(obj.rz||0)-turnZ
            opacity: (obj.opacity||0)/100*fade
            width: Math.min(2048, Math.max(1, factor * (obj.sx||1) * (kind==="Image" || kind==="Gauge" ? 50 : 86)))
            height: Math.min(2048, Math.max(1, factor * (obj.sy||1) * (kind==="Image" || kind==="Gauge" ? 50 :
                                            kind==="Chart" ? 24 : kind==="Bar" ? 6 : 16)))
            Image {
                anchors.fill: parent
                visible: tag.kind==="Image"
                source: visible ? tag.obj.texture : ""
                fillMode: Image.PreserveAspectFit
            }
            Text {
                anchors.fill: parent
                visible: ["Clock","Date","Counter","Text","Gauge"].includes(tag.kind)
                color: tag.ink
                textFormat: Text.PlainText
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                font.pixelSize: Math.min(256,Math.max(1,parent.height * (tag.kind==="Gauge" ? .26 : .88)))
                font.weight: Font.DemiBold
                fontSizeMode: Text.Fit
                minimumPixelSize: 1
                text: tag.kind==="Clock" ? root.stamp : tag.kind==="Date" ? root.dateText :
                      (tag.kind==="Counter" || tag.kind==="Gauge") ? (tag.missing ? "—" : tag.amount + (tag.obj.text||"")) :
                      tag.missing ? "—" : (tag.columns || tag.obj.text || "")
            }
            Rectangle {
                visible: tag.kind==="Bar"
                anchors.fill: parent; radius: height/2; color: "#405361"
                Rectangle { width: parent.width*tag.level/100; height: parent.height; radius: height/2; color: tag.ink }
            }
            Canvas {
                visible: tag.kind==="Chart" || tag.kind==="Gauge"
                anchors.fill: parent
                property var settings: tag.obj
                property string moving: [tag.amount,tag.ink,tag.series].join("|")
                onSettingsChanged: requestPaint()
                onMovingChanged: requestPaint()
                onVisibleChanged: if (visible) requestPaint()
                onPaint: {
                    if (!visible) return
                    const c = getContext("2d")
                    c.clearRect(0,0,width,height)
                    if (tag.kind==="Gauge") {
                        c.lineWidth=Math.min(width,height)*.08
                        c.lineCap="round"
                        for (let layer of [0,1]) {
                            const v=layer ? tag.level : 100
                            c.beginPath()
                            c.strokeStyle = !layer ? "#41515a" : tag.ink
                            c.arc(width/2,height/2, Math.min(width,height)*.43,Math.PI*.75, Math.PI*(.75+1.5*v/100))
                            c.stroke()
                        }
                    } else {
                        c.fillStyle=tag.ink
                        let values=tag.series.split(",")
                        for(let i=0;i<values.length;i++) {
                            let h=height*Math.max(0, Math.min(100,Number(values[i])||0))/100
                            c.fillRect(width*i/values.length,height-h,width*.72/values.length,h)
                        }
                    }
                }
            }
        }
    }
    Item {
        id: handles
        property var obj: root.layers[root.current]
        property vector3d center: obj ? root.project(obj,0,0,0) : Qt.vector3d(0,0,0)
        x: center.x; y: center.y
        visible: !root.clean && root.tool!=="camera" && !!obj && !!obj.visible && center.z>0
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
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
        property point start
        onPressed: mouse => {
            start=Qt.point(mouse.x,mouse.y)
            let mode=mouse.button===Qt.RightButton ? "camera" : mouse.button===Qt.MiddleButton ? "pan" : root.tool
            let axis=""
            if (handles.visible && mouse.button===Qt.LeftButton) {
                const px=mouse.x-handles.x, py=mouse.y-handles.y
                if (Math.hypot(px-60,py)<15) axis="x"
                else if (Math.hypot(px,py+60)<15) axis="y"
                else if (Math.hypot(px+42,py-42)<15) axis="z"
                else if (Math.hypot(px,py)<10) axis="center"
            }
            const i = axis || mode==="camera" || mode==="pan" ? root.current : root.hit(mouse.x,mouse.y)
            root.beginEdit(i,mode,axis==="center" ? "" : axis,!!(mouse.modifiers & Qt.ControlModifier))
        }
        onPositionChanged: mouse => root.motion(mouse.x-start.x,mouse.y-start.y)
        onReleased: root.endEdit()
        onCanceled: root.endEdit()
        onWheel: wheel => {
            root.beginEdit(root.current,"zoom","",false)
            root.motion(0,wheel.angleDelta.y/120)
            root.endEdit()
        }
    }
}
