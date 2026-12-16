import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Io
import "animation"
import "behavior"
import "chat"
import "render"
import "settings"
import "ipc"
import "physics/World.js" as World

ShellRoot {
    id: root
    property bool hidden: false
    readonly property bool installed: Quickshell.env("YUKINO_INSTALLED")==="1"
    readonly property var display: Quickshell.screens.find(s=>s.name===hypr.chosen) ?? Quickshell.screens[0]
    function hideForAWhile() {
        yuki.menuOpen=false
        chat.visible=false
        hidden=true
        resume.restart()
    }
    function showAgain() {
        resume.stop()
        hypr.refresh()
        hidden=false
    }
    Timer { id:resume; interval:900000; onTriggered:root.showAgain() }
    Preferences { id: options }
    ChatSession {
        id: conversation
        reading: chat.visible && !chat.minimized
        canShowBubble: win.visible && !yuki.menuOpen && !yuki.dragging
        prompt: options.characterPrompt
        onSpoken: fragment => voice.enqueue(fragment)
    }
    Voice {
        id: voice
        enabled: options.voice
        speech: bubble.phrase
    }
    ChatWindow {
        id: chat
        session: conversation
        prefs: options
    }
    HyprBridge {
        id: hypr
        active: win.visible && !yuki.menuOpen
        tracking: yuki.tracking
        near: yuki.near
        onWindow: yuki.onWindow
        onCursor: (x,y)=>yuki.cursor(x,y)
    }
    Animator {
        id: anim
        active: yuki.active
        anime: options.anime
        nativeSize: yuki.nativeSize
        onFinished: name=>yuki.finished(name)
    }
    Companion {
        id: yuki
        bridge: hypr
        prefs: options
        animation: anim
        viewWidth: win.width
        viewHeight: win.height
        shown: win.visible
    }
    // Quickshell selects the concrete Wayland implementation at runtime.
    // qmllint disable uncreatable-type
    PanelWindow {
        // qmllint enable uncreatable-type
        id: win
        visible: !hypr.blocked && !root.hidden && !!root.display
        screen: root.display
        WlrLayershell.namespace: "yukino-pet"
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
        exclusionMode: ExclusionMode.Ignore
        anchors { left:true; top:true; right:true; bottom:true }
        color: "transparent"
        mask: Silhouette { sprite: pet; menu: panel }
        Sprite {
            id: pet
            animation: anim
            width: yuki.displaySize
            facingRight: yuki.right
            x: Math.round(yuki.center-width/2)
            property real visualAnchor: anim.anchor
            Behavior on visualAnchor {
                enabled: yuki.active && !yuki.dragging
                NumberAnimation { duration:185; easing.type:Easing.OutCubic }
            }
            y: Math.round(yuki.feet - visualAnchor*yuki.zoom)
            MouseArea {
                id: mouse
                anchors.fill: parent
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                hoverEnabled: true
                preventStealing: true
                cursorShape: yuki.dragging ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                onEntered: yuki.hovering=true
                onExited: yuki.hovering=false
                onPressed: e => {
                    if (e.button===Qt.RightButton) yuki.menuOpen=!yuki.menuOpen
                    else yuki.press(pet.x+e.x,pet.y+e.y)
                }
                onPositionChanged: e => {
                    const x=pet.x+e.x,y=pet.y+e.y
                    if (yuki.pressed) yuki.drag(x,y)
                    else yuki.cursor(x,y)
                }
                onReleased: e => { if (e.button===Qt.LeftButton) yuki.release() }
                onCanceled: yuki.release()
            }
        }
        Bubble {
            id: bubble
            phrase: conversation.reading || conversation.speaking ? conversation.phrase : yuki.words
            readonly property bool beside: pet.y-height-12 < (hypr.monitor?.reserved[1] ?? 0)
            readonly property real offset: beside ? (yuki.center>win.width/2 ? -1 : 1)*(width/2+panel.gap) : 0
            x: World.clamp(Math.round(yuki.center+offset-width/2),6,win.width-width-6)
            y: beside ? World.clamp(Math.round(pet.y+14*yuki.zoom),6,win.height-height-14) : pet.y-height-12
            tail: World.clamp(Math.round(yuki.center-x),16,width-16)
        }
        PetMenu {
            id: panel
            prefs: options
            actor: yuki
            installed: root.installed
            visible: yuki.menuOpen
            readonly property int gap: Math.ceil((options.anime ? 17 : 33)*yuki.zoom)
            x: World.clamp(Math.round(yuki.center > win.width/2 ? yuki.center-gap-width : yuki.center+gap),6,win.width-width-6)
            y: World.clamp(Math.round(yuki.feet-height+6),12,win.height-height-12)
            onTemporarilyHide: root.hideForAWhile()
            onOpenChat: chat.openChat()
        }
    }
    IpcHandler {
        target: "pet"
        function status(): string {
            return JSON.stringify({visible:win.visible, screen:hypr.chosen, state:anim.state, frame:anim.frame,
                x:pet.x,y:pet.y,size:pet.width,anime:anim.anime,edge:yuki.onWindow,platforms:yuki.edges.length-1,
                menu:panel.visible,chat:chat.visible,replying:conversation.busy,voice:options.voice,
                rest:yuki.quiet,gravity:options.gravity,level:yuki.level,
                pointer:yuki.hovering, tracking:yuki.tracking, auto:panel.autostart})
        }
        function hide(): void { root.hideForAWhile() }
        function restore(): void { root.showAgain() }
        function quit(): void { options.sync(); Qt.quit() }
        function menu(): void { yuki.menuOpen=!yuki.menuOpen }
    }
}
