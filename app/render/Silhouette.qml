import QtQuick
import Quickshell

Region {
    id: root
    required property var sprite
    required property var menu
    readonly property var spans: sprite.animation.shape
    readonly property int px: sprite.x
    readonly property int py: sprite.y
    readonly property bool flip: sprite.facingRight
    readonly property int cell: sprite.animation.atlas.size
    readonly property real zoom: sprite.width / cell
    property bool ready: false
    property Component part: Component { Region {} }
    function update() {
        if (!ready) return
        const a=spans
        while (regions.length < a.length+1) regions.push(part.createObject(root))
        for (let n=0; n<regions.length-1; ++n) {
            const r = regions[n+1]
            if (n>=a.length) {
                r.width = 0
                r.height = 0
                continue
            }
            const b = a[n]
            const left = flip ? cell-b[0]-b[2] : b[0]
            const x = Math.round(left*zoom), y = Math.round(b[1]*zoom)
            r.x = px+x
            r.y = py+y
            r.width = Math.round((left+b[2])*zoom)-x
            r.height = Math.round((b[1]+b[3])*zoom)-y
        }
    }
    Region {
        x: root.menu.x
        y: root.menu.y
        width: root.menu.visible ? root.menu.width : 0
        height: root.menu.visible ? root.menu.height : 0
        radius: 14
    }
    onSpansChanged: Qt.callLater(update)
    onPxChanged: Qt.callLater(update)
    onPyChanged: Qt.callLater(update)
    onFlipChanged: Qt.callLater(update)
    onZoomChanged: Qt.callLater(update)
    Component.onCompleted: { ready=true; update() }
}
