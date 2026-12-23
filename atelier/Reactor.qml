import QtQuick
import QtQuick3D

Item {
    id: root
    width: 382
    height: 566
    property color accent: "#48efdc"
    property color paper: "#ecf6f7"
    property color background: "#071218"
    property real panelOpacity: 0.98
    property string typeface: "Cantarell"
    property bool french: true
    property bool particles: true
    property int fps: 24
    property int acInterval: 1
    property int batteryInterval: 3
    property real phase: 0
    property int cpu: 38
    property int ram: 54
    property int charge: 78
    property string clockText: "10:08"
    property var history: [17,19,21,18,16,19,24,31,34,32,28,21,20,19,25,48,61,40,28,25,22,23,21,24,32,34,28,38,53,69,55,43,33,35,38]
    readonly property color warm: "#ff9452"
    readonly property color muted: Qt.tint(background, Qt.alpha(paper, .70))
    readonly property color rule: Qt.tint(background, Qt.alpha(paper, .17))
    readonly property real loadFactor: cpu / 100
    component Label: Text {
        color: root.muted
        font.family: "DejaVu Sans Mono"
        font.pixelSize: 10
        font.letterSpacing: 1.5
    }
    component Value: Text {
        color: root.paper
        font.family: root.typeface
        font.weight: Font.DemiBold
        font.pixelSize: 28
    }

    Rectangle {
        anchors.fill: parent
        color: root.background
        opacity: root.panelOpacity
        border.color: Qt.alpha(root.accent, .38)
        radius: 15
    }
    Item {
        id: panel
        width: 382
        height: 566
        transformOrigin: Item.TopLeft
        scale: root.width/382
        Row {
            x: 25; y: 22; spacing: 4
            Repeater {
                model: 3
                Rectangle {
                    required property int index
                    width: 5; height: 16; color: root.accent
                    rotation: 20; opacity: 1-index*.25
                }
            }
        }
        Label { x: 60; y: 20; text: "REACTOR"; color: root.paper; font.pixelSize: 15; font.bold: true; font.letterSpacing: 3 }
        Value { x: 200; y: 13; width: 159; horizontalAlignment: Text.AlignRight; text: root.clockText; font.pixelSize: 25 }
        Rectangle { x: 23; y: 58; width: 336; height: 1; color: root.rule }
        Canvas {
            id: reticle
            x: 5; y: 58; width: 372; height: 338
            onPaint: {
                const c = getContext("2d")
                c.reset()
                c.translate(186, 168)
                let fog = c.createRadialGradient(0,0,14,0,0,171)
                fog.addColorStop(0, Qt.alpha(root.warm,.30))
                fog.addColorStop(.4, Qt.alpha(root.accent,.11))
                fog.addColorStop(1, Qt.alpha(root.accent,0))
                c.fillStyle = fog
                c.fillRect(-186,-168,372,338)
                c.fillStyle = Qt.alpha(root.accent,.14)
                for(let i=-16;i<=16;i++) for(let j=-13;j<=13;j++)
                    c.fillRect(i*10,j*11,1,1)
                for(let n=0;n<120;n++) {
                    c.fillStyle = Qt.alpha(root.accent, n%10===0?.85:n%5===0?.56:.19)
                    c.fillRect(-.65,-154,1.3,n%10===0?10:4)
                    c.rotate(Math.PI/60)
                }
                c.strokeStyle = Qt.alpha(root.accent,.25)
                c.beginPath()
                c.arc(0,0,140,0,Math.PI*2)
                c.stroke()
            }
        }
        Repeater {
            model: 4
            Item {
                required property int index
                x: index%2 ? 359:23
                y: index<2 ? 81:372
                Rectangle { width: 8; height: 1; x:-4; color: root.muted }
                Rectangle { width: 1; height: 8; y:-4; color: root.muted }
            }
        }
        Rectangle { x: 23; y: 394; width: 336; height: 1; color: root.rule }
        Label { x:23; y:410; text: root.french ? "PROCESSEUR" : "PROCESSOR" }
        Value { x:21; y:423; text: root.cpu + " %"; color: root.accent; font.pixelSize: 34 }
        Canvas {
            id: graph
            x:144; y:409; width:215; height:52
            onPaint: {
                let c = getContext("2d")
                c.reset()
                c.fillStyle = Qt.alpha(root.paper,.13)
                for(let i=0;i<3;i++) c.fillRect(0,i*25,215,1)
                c.beginPath()
                const data = root.history
                let y = 0
                let x = 0
                for(let j=0;j<data.length;++j) {
                    x = 211-(data.length-1-j)*6.1
                    y = 48-data[j]*.44
                    if(j===0) c.moveTo(x,y)
                    else c.lineTo(x,y)
                }
                c.lineWidth=1.6
                c.strokeStyle=root.accent
                c.stroke()
                c.lineTo(211,51)
                c.lineTo(211-(data.length-1)*6.1,51)
                c.closePath()
                const gradient=c.createLinearGradient(0,0,0,52)
                gradient.addColorStop(0, Qt.alpha(root.accent,.43))
                gradient.addColorStop(1, Qt.alpha(root.accent,.01))
                c.fillStyle=gradient
                c.fill()
                c.beginPath()
                c.arc(x,y,2.7,0,Math.PI*2)
                c.fillStyle=root.accent
                c.fill()
            }
        }
        Rectangle { x: 23; y: 478; width: 336; height: 1; color: root.rule }
        Repeater {
            model: 2
            Item {
                required property int index
                property int amount: index===0 ? root.ram : root.charge
                x: 23+index*180; y:492
                Label { text: index===0 ? (root.french?"MÉMOIRE":"MEMORY") : (root.french?"BATTERIE":"BATTERY") }
                Value { y:11; text: amount<0 ? "—" : amount+" %"; font.pixelSize: 24 }
                Rectangle { y:46; width:156; height:4; color: root.rule
                    Rectangle { width: 1.56*Math.max(0,amount); height:4; color: index===0 ? root.accent:root.warm }
                }
            }
        }
    }

    View3D {
        id: scene
        x: 0; y: 60*panel.scale
        // Render fine bevels at higher resolution at the smaller desktop sizes.
        readonly property real ratio: root.width <= 440 ? 1.65 : 1
        transformOrigin: Item.TopLeft
        scale: 1/ratio
        width: parent.width*ratio; height: 332*panel.scale*ratio
        environment: SceneEnvironment {
            backgroundMode: SceneEnvironment.Transparent
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.Medium
        }
        PerspectiveCamera { z: 442; fieldOfView: 44; clipNear: 10; clipFar: 1000 }
        DirectionalLight { eulerRotation: Qt.vector3d(-35,-35,0); brightness: 1.65; color: "#e9fcff"; ambientColor: "#364654" }
        DirectionalLight { eulerRotation: Qt.vector3d(35,145,0); brightness: 2.4; color: root.accent }
        PointLight { color: root.warm; brightness: 5+root.loadFactor*5; quadraticFade: 2 }
        PrincipledMaterial { id: steel; baseColor: "#7996aa"; metalness: .24; roughness: .21 }
        PrincipledMaterial { id: ceramic; baseColor: "#465b6b"; metalness: .36; roughness: .25 }
        DefaultMaterial { id: light; diffuseColor: root.accent; lighting: DefaultMaterial.NoLighting }
        DefaultMaterial { id: ember; diffuseColor: root.warm; lighting: DefaultMaterial.NoLighting }
        Node {
            eulerRotation.z: -28+8*Math.sin(root.phase*.011)
            Node {
                eulerRotation.x: 44+11*Math.sin(root.phase*.016)
                Node {
                    eulerRotation.z: root.phase
                    Model { geometry: chassis; materials: [steel] }
                    Model { geometry: rail; materials: [light] }
                    Model { geometry: panels; materials: [light] }
                    Model { geometry: stripes; materials: [light] }
                    Model { geometry: ridges; materials: [ceramic] }
                    Model { geometry: edgeRail; materials: [light] }
                }
            }
        }
        Node {
            eulerRotation.z: 41+10*Math.sin(root.phase*.012)
            Node {
                eulerRotation.x: -46+10*Math.sin(root.phase*.024)
                Node {
                    eulerRotation.z: -root.phase*1.6
                    Model { geometry: rotor; materials: [ceramic] }
                    Model { geometry: coils; materials: [ember] }
                }
            }
        }
        Node {
            eulerRotation.y: 20+11*Math.cos(root.phase*.018)
            eulerRotation.z: root.phase*2.1
            Model { geometry: inner; materials: [light] }
            Model { geometry: filament; materials: [ember] }
        }
        Model {
            source: "#Sphere"
            property real r: .83 + root.loadFactor*.13 + .023*Math.sin(root.phase*.15)
            scale: Qt.vector3d(r,r,r)
            eulerRotation.y: root.phase
            materials: CustomMaterial {
                shadingMode: CustomMaterial.Unshaded
                property real rotationTime: root.phase*.02
                property real power: root.loadFactor
                vertexShader: "plasma.vert"
                fragmentShader: "plasma.frag"
            }
        }
        Node {
            visible: root.particles
            eulerRotation: Qt.vector3d(25, root.phase*.4, root.phase*.8)
            Repeater3D {
                model: 48
                Model {
                    required property int index
                    property real radius: 84+(index*37)%65
                    property real size: .009+.006*(index%4)
                    source: "#Cube"
                    position: Qt.vector3d(radius*Math.cos(index*2.4), radius*Math.sin(index*2.4), (index*31)%145-72)
                    scale: Qt.vector3d(size,size,size)
                    materials: index%3===0 ? [ember] : [light]
                }
            }
        }
    }
    Canvas {
        id: flare
        x: (root.width-width)/2; y: 226*panel.scale-height/2
        width: 218*panel.scale
        height: width
        opacity: .76+.19*root.loadFactor+.05*Math.sin(root.phase*.15)
        onPaint: {
            const c = getContext("2d")
            c.reset()
            const r = width/2
            let glow = c.createRadialGradient(r,r,0,r,r,r)
            glow.addColorStop(0, "#fffad5")
            glow.addColorStop(.14, "#ecfff2a1")
            glow.addColorStop(.29, "#54ffb039")
            glow.addColorStop(.40, "#9fff8935")
            glow.addColorStop(.51, "#51ff6927")
            glow.addColorStop(.74, "#0bff7355")
            glow.addColorStop(1, "#00ff6517")
            c.fillStyle = glow
            c.fillRect(0,0,width,width)
        }
    }
    onHistoryChanged: graph.requestPaint()
    onAccentChanged: { graph.requestPaint(); reticle.requestPaint() }
}
