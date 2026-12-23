import QtQuick
import QtQuick3D
import QtQuick3D.AssetUtils

Rectangle {
    id: root
    property url modelUrl
    readonly property string failure: asset.status === RuntimeLoader.Error ? asset.errorString : ""
    readonly property bool ready: asset.status === RuntimeLoader.Success && radius > 0 && isFinite(radius)
    readonly property vector3d low: asset.bounds.minimum
    readonly property vector3d high: asset.bounds.maximum
    readonly property real radius: high.minus(low).length() / 2
    readonly property real factor: ready ? 100 / radius : 1
    property real yaw: 0
    property real pitch: 0
    property real zoom: 1
    property real panX: 0
    property real panY: 0
    function resetView() {
        yaw = pitch = panX = panY = 0
        zoom = 1
    }
    function magnify(ratio) {
        zoom = Math.min(12, Math.max(0.2, zoom * ratio))
    }
    gradient: Gradient {
        GradientStop { position: 0; color: "#203538" }
        GradientStop { position: 1; color: "#0d181b" }
    }
    Canvas {
        anchors.fill: parent
        onPaint: {
            const ctx = getContext("2d")
            ctx.clearRect(0, 0, width, height)
            ctx.fillStyle = "#425958"
            for (let x = (width / 2) % 28; x < width; x += 28)
                for (let y = (height / 2) % 28; y < height; y += 28)
                    ctx.fillRect(x, y, 1, 1)
        }
    }
    View3D {
        id: viewport
        anchors.fill: parent
        camera: camera
        environment: SceneEnvironment {
            backgroundMode: SceneEnvironment.Transparent
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.High
        }
        Node {
            eulerRotation: Qt.vector3d(root.pitch, root.yaw, 0)
            PerspectiveCamera {
                id: camera
                fieldOfView: 38
                fieldOfViewOrientation: viewport.width >= viewport.height
                                        ? PerspectiveCamera.Vertical : PerspectiveCamera.Horizontal
                clipNear: 0.1
                clipFar: 10000
                position: Qt.vector3d(root.panX, root.panY, 350 / root.zoom)
            }
            DirectionalLight {
                eulerRotation: Qt.vector3d(-28, -32, 0)
                brightness: 1.15
                ambientColor: "#737b83"
            }
            DirectionalLight {
                eulerRotation: Qt.vector3d(15, 123, 0)
                brightness: 0.85
            }
        }
        Node {
            scale: Qt.vector3d(root.factor, root.factor, root.factor)
            Node {
                position: root.ready ? root.low.plus(root.high).times(-0.5) : Qt.vector3d(0, 0, 0)
                RuntimeLoader {
                    id: asset
                    source: root.modelUrl
                }
            }
        }
    }
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
        property point last
        onPressed: mouse => last = Qt.point(mouse.x, mouse.y)
        onPositionChanged: mouse => {
            const dx = mouse.x - last.x
            const dy = mouse.y - last.y
            if (mouse.buttons & Qt.LeftButton) {
                root.yaw -= dx * 0.45
                root.pitch = Math.max(-89.5, Math.min(89.5, root.pitch - dy * 0.45))
            } else {
                const unit = 241 / Math.min(width, height) / root.zoom
                root.panX -= dx * unit
                root.panY += dy * unit
            }
            last = Qt.point(mouse.x, mouse.y)
        }
        onWheel: wheel => root.magnify(Math.pow(1.15, wheel.angleDelta.y / 120))
        onDoubleClicked: root.resetView()
    }
}
