import QtQuick

Item {
    id: sprite
    required property var animation
    required property bool facingRight
    readonly property var atlas: animation.atlas
    readonly property int tile: atlas.individual ? 0 : animation.frame
    height: width
    clip: true
    // Small sizes share a sheet. Keep only the current large frame decoded.
    Image {
        id: texture
        source: "../sprites/" + sprite.animation.sheet.name
              + (sprite.animation.sheet.individual ? "/" + sprite.animation.frame : "") + ".png"
        cache: false
        // The detailed sheets are prefiltered at each menu size. At 1:1
        // a second filtering pass even changes mirrored alpha values in Qt.
        smooth: sprite.animation.anime && (Screen.devicePixelRatio !== 1 || sprite.width !== sprite.atlas.size)
        mipmap: false
        width: implicitWidth * sprite.width / sprite.atlas.size
        height: implicitHeight * sprite.height / sprite.atlas.size
        x: -sprite.width * (sprite.tile % sprite.atlas.columns)
        y: -sprite.height * Math.floor(sprite.tile / sprite.atlas.columns)
        transform: Scale {
            origin.x: sprite.width/2 - texture.x
            xScale: sprite.facingRight ? -1 : 1
        }
    }
}
