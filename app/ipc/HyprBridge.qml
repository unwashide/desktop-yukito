import QtQuick
import Quickshell
import Quickshell.Io

Scope {
    id: bridge
    property bool active: false
    property bool tracking: false
    property bool near: false
    property bool onWindow: false
    property var monitors: []
    property bool blocked: true
    property string chosen: ""
    readonly property var monitor: monitors.find(m => m.name === chosen) ?? monitors[0] ?? null
    signal cursor(real x, real y)
    signal refreshed()

    function refresh() {
        if (helper.running) helper.write("refresh\n")
    }
    Process {
        id: helper
        command: ["python3", "-ISu", Quickshell.shellPath("ipc/bridge.py")]
        running: true
        stdinEnabled: true
        stdout: SplitParser {
            onRead: line => {
                const data = JSON.parse(line)
                if (data.block) bridge.blocked = true
                if (data.screens) {
                    if (!data.screens.some(s => s.name === bridge.chosen))
                        bridge.chosen = (data.screens.find(s => s.focused) ?? data.screens[0])?.name ?? ""
                    bridge.monitors = data.screens
                    bridge.blocked = !bridge.monitor || bridge.monitor.blocked
                    bridge.refreshed()
                }
                if (data.cursor && bridge.monitor)
                    bridge.cursor(data.cursor[0] - bridge.monitor.x, data.cursor[1] - bridge.monitor.y)
            }
        }
        onExited: {
            bridge.blocked = true
            reconnect.restart()
        }
    }
    Timer { id: reconnect; interval: 3500; onTriggered: helper.running = true }
    Timer {
        running: bridge.tracking && bridge.active && !bridge.blocked
        interval: bridge.near ? 230 : 1100
        repeat: true
        onTriggered: helper.write("cursor\n")
    }
    // Floating moves and manual split changes do not always emit socket2 events.
    Timer {
        running: bridge.active && !bridge.blocked && (bridge.onWindow || bridge.tracking)
        interval: bridge.onWindow ? 1600 : 6500
        repeat: true
        onTriggered: bridge.refresh()
    }
}
