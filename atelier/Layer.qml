import QtQuick
import org.kde.layershell as LayerShell

QtObject {
    function pin(win, edges, left, top, right, bottom) {
        const layer = win.LayerShell.Window
        layer.scope = "conky-atelier"
        layer.layer = LayerShell.Window.LayerBottom
        layer.anchors = edges
        layer.exclusionZone = 0
        layer.keyboardInteractivity = LayerShell.Window.KeyboardInteractivityNone
        layer.margins.left = left
        layer.margins.top = top
        layer.margins.right = right
        layer.margins.bottom = bottom
        return true
    }
}
