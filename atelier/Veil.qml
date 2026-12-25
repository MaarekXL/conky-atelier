import QtQuick
import QtQuick3D

// An item that can be blurred, or whose edges can fade out. Its picture is computed again only when it changes.
Item {
    id: veil
    property bool whole: false  // drawn as one picture, so that nothing shows through its own parts
    property real blur: 0       // radius in pixels
    property real feather: 0    // share of the bounds, from 0 to 1
    property string sides: "All"
    property rect bounds: Qt.rect(0,0,width,height)
    readonly property bool drawn: blur>0 || feather>0
    // Length of the fading on each side.
    readonly property vector4d ends: {
        const w = bounds.width, h = bounds.height, f = feather
        switch (sides) {
        case "Left": return Qt.vector4d(w*f,0,0,0)
        case "Top": return Qt.vector4d(0,h*f,0,0)
        case "Right": return Qt.vector4d(0,0,w*f,0)
        case "Bottom": return Qt.vector4d(0,0,0,h*f)
        case "Left and right": return Qt.vector4d(w*f/2,0,w*f/2,0)
        case "Top and bottom": return Qt.vector4d(0,h*f/2,0,h*f/2)
        }
        const all = Math.min(w,h)*f/2
        return Qt.vector4d(all,all,all,all)
    }
    layer.enabled: visible && (drawn || (whole && opacity>0 && opacity<1))
    layer.smooth: true
    // A blurred picture needs fewer pixels.
    layer.textureSize: blur>4 ? Qt.size(Math.ceil(width*4/blur),Math.ceil(height*4/blur)) : Qt.size(0,0)
    layer.effect: drawn ? cloth : null
    Component {
        id: cloth
        View3D {
            id: view
            property var source
            environment: SceneEnvironment { backgroundMode: SceneEnvironment.Transparent }
            camera: OrthographicCamera { z: 100 }
            Model {
                source: "#Rectangle"
                materials: CustomMaterial {
                    property TextureInput picture: TextureInput { texture: Texture { sourceItem: view.source } }
                    property vector2d extent: Qt.vector2d(Math.max(1,veil.width),Math.max(1,veil.height))
                    property vector4d bounds: Qt.vector4d(veil.bounds.x,veil.bounds.y,veil.bounds.x+veil.bounds.width,veil.bounds.y+veil.bounds.height)
                    property vector4d ends: veil.ends
                    property real blur: veil.blur
                    shadingMode: CustomMaterial.Unshaded
                    sourceBlend: CustomMaterial.One
                    destinationBlend: CustomMaterial.OneMinusSrcAlpha
                    cullMode: Material.NoCulling
                    vertexShader: "shader.vert"
                    fragmentShader: "veil.frag"
                }
            }
        }
    }
}
