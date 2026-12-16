import QtQuick
import Quickshell
import Quickshell.Io

Scope {
    id: anim
    required property bool active
    required property bool anime
    required property int nativeSize
    // Change the file name and its layout together. FileView can notify
    // consumers one binding later than the size selector.
    readonly property var sheet: {
        if (!anime) return {name:"atlas", individual:false}
        if (nativeSize>288) return {name:"anime/"+nativeSize, individual:true}
        return {name:"anime/"+(nativeSize/96)+"x", individual:false}
    }
    property string state: "idle"
    property int index: 0
    property string after: ""
    property bool blinkPending: false
    readonly property var atlas: JSON.parse(metadata.text())
    readonly property var clip: atlas.states[state]
    readonly property var cue: clip.frames[index] ?? clip.frames[0]
    readonly property int frame: cue[0]
    readonly property int anchor: clip.anchor
    readonly property var shape: atlas.frames[frame]
    signal finished(string name)
    FileView {
        id: metadata
        path: Quickshell.shellPath("sprites/" + (anim.sheet.name === "atlas" ? "frames" : anim.sheet.name) + ".json")
        blockLoading: true
    }
    function play(name) {
        if (!atlas.states[name]) return
        // A blink uses the resting shoulders. Wait for the end of the
        // exhale instead of cutting a breath short to close the eyes.
        if (name==="blink" && state==="idle" && index!==0) {
            blinkPending=true
            return
        }
        blinkPending=false
        timer.stop()
        const transition = name === "read" ? "openBook" :
              ["sleep","sit"].includes(name) ? "bend" :
              name === "idle" && state==="read" ? "closeBook" :
              name === "idle" && ["sleep","sit"].includes(state) ? "stand" : ""
        after = transition ? name : ""
        index = 0
        state = transition || name
        if (active) timer.restart()
    }
    onActiveChanged: {
        if (active) timer.restart()
        else timer.stop()
    }
    Component.onCompleted: { if (active) timer.start() }
    Timer {
        id: timer
        interval: anim.cue[1]
        onTriggered: {
            if (anim.index+1 < anim.clip.frames.length || anim.clip.loop) {
                anim.index = (anim.index+1) % anim.clip.frames.length
                if (anim.blinkPending && anim.index===0) {
                    anim.play("blink")
                    return
                }
                if (anim.active) restart()
            } else if (anim.after) {
                anim.index=0
                anim.state=anim.after
                anim.after=""
                if (anim.active) restart()
            } else anim.finished(anim.state)
        }
    }
}
