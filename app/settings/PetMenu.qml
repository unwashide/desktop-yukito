pragma ComponentBehavior: Bound
import QtQuick
import Quickshell.Io

Rectangle {
    id: panel
    required property var prefs
    required property var actor
    required property bool installed
    signal temporarilyHide()
    signal openChat()
    property bool autostart: false
    property bool failed: false
    readonly property color accent: "#cbbbee"
    readonly property color ink: "#efeaf9"
    readonly property color dim: "#a29db3"
    readonly property string face: "Onest"
    width: 328
    height: content.height+28
    color: "#1e1d29"
    border.color:"#50485f"
    radius:14
    Component.onCompleted: { if (installed) check.running=true }
    onVisibleChanged: {
        if (visible) {
            failed=false
            if (installed) check.running=true
            dismiss.restart()
        } else dismiss.stop()
    }
    function setAuto(value) {
        change.command=["systemctl","--user",value?"enable":"disable","yukino-pet.service"]
        change.running=true
    }
    Process {
        id: check
        command: ["systemctl","--user","is-enabled","--quiet","yukino-pet.service"]
        onExited: code => panel.autostart=code===0
    }
    Process {
        id: change
        onExited: code => {
            panel.failed=code!==0
            check.running=true
        }
    }
    HoverHandler {
        onHoveredChanged: {
            if (hovered) dismiss.stop()
            else if (panel.visible) dismiss.restart()
        }
    }
    Timer { id: dismiss; interval: 5200; onTriggered: panel.actor.menuOpen=false }
    component Label: Text {
        font.family:panel.face
        font.pixelSize:14
        color:panel.ink
        verticalAlignment:Text.AlignVCenter
    }
    component Choice: Item {
        id: choice
        required property string caption
        required property var labels
        required property int selected
        signal picked(int value)
        width: panel.width-28
        height: 42
        Label { x:6; height:parent.height; text:choice.caption }
        Rectangle {
            id: track
            anchors.right: parent.right
            anchors.verticalCenter:parent.verticalCenter
            width:Math.max(148,choice.labels.length*38+4)
            height:32; radius:9
            color:"#14141e"
            Row {
                anchors.centerIn:parent
                Repeater {
                    model:choice.labels
                    delegate: Rectangle {
                        id: option
                        required property int index
                        required property string modelData
                        readonly property bool marked: choice.selected===index
                        width:(track.width-4)/choice.labels.length
                        height:28; radius:7
                        color: marked ? "#4a405f" : pick.containsMouse ? "#322e41" : "transparent"
                        Label {
                            anchors.centerIn:parent
                            text:option.modelData
                            font.pixelSize:12
                            font.weight:Font.DemiBold
                            color: option.marked ? "#e2d6ff":panel.dim
                        }
                        MouseArea {
                            id:pick
                            anchors.fill:parent
                            hoverEnabled:true
                            cursorShape:Qt.PointingHandCursor
                            onClicked: choice.picked(option.index)
                        }
                    }
                }
            }
        }
    }
    component Action: Rectangle {
        id: row
        required property string caption
        property bool toggle:false
        property bool checked:false
        property color foreground:panel.ink
        signal chosen()
        width:panel.width-28
        height:38
        radius:8
        color: hit.containsMouse ? "#343143" : "transparent"
        Label { x:7; height:parent.height; text:row.caption; color:row.foreground }
        Rectangle {
            visible:row.toggle
            anchors { right:parent.right; rightMargin:6; verticalCenter:parent.verticalCenter }
            width:34; height:19
            radius:10
            color:row.checked ? panel.accent:"#504d60"
            Rectangle {
                x:row.checked ? 18:3
                y:3; width:13; height:13; radius:7
                color:row.checked ? "#282336":"#b8b4cb"
            }
        }
        MouseArea {
            id:hit
            anchors.fill:parent
            hoverEnabled:true
            cursorShape:Qt.PointingHandCursor
            onClicked: row.chosen()
        }
    }
    Column {
        id:content
        x:14; y:14
        Item {
            width:panel.width-28; height:36
            Label { x:6; height:parent.height; text:"Юкино"; font.pixelSize:18; font.weight:Font.DemiBold }
            Image {
                anchors { right:parent.right; rightMargin:6; verticalCenter:parent.verticalCenter }
                source:"../sprites/signature.png"
                width:70; height:18; smooth:true
            }
        }
        Choice {
            visible: false
            caption:"Облик"
            labels:["Пиксели","Аниме"]
            selected:panel.prefs.anime ? 1 : 0
            onPicked: n => panel.prefs.anime=n===1
        }
        Choice {
            caption:"Размер"
            labels:panel.actor.sizes.map(n=>String(n))
            selected:panel.actor.sizes.indexOf(panel.actor.nativeSize)
            onPicked: n => panel.actor.selectSize(n)
        }
        Choice {
            caption:"Активность"
            labels:["Тихо","Норма","Чаще"]
            selected:panel.prefs.activity
            onPicked: n => panel.prefs.activity=n
        }
        Action {
            caption:"Реплики"; toggle:true; checked:panel.prefs.speech
            onChosen: { panel.prefs.speech=!checked; panel.actor.words="" }
        }
        Action {
            caption:"Физика"; toggle:true; checked:panel.prefs.gravity
            onChosen: panel.actor.togglePhysics()
        }
        Action {
            caption:"Голос"; toggle:true; checked:panel.prefs.voice
            onChosen: panel.prefs.voice=!checked
        }
        Item {
            width:panel.width-28; height:15
            Rectangle { anchors.centerIn:parent; width:parent.width-12; height:1; color:"#403c50" }
        }
        Action {
            caption:"Чат с Юкино"; foreground:panel.accent
            onChosen: { panel.actor.menuOpen=false; panel.openChat() }
        }
        Action { caption:"Скрыть на 15 минут"; onChosen: panel.temporarilyHide() }
        Action {
            visible:panel.installed
            caption:panel.failed ? "Ошибка автозапуска" : panel.autostart ? "Отключить автозапуск" : "Включить автозапуск"
            enabled:!change.running && !check.running
            onChosen: panel.setAuto(!panel.autostart)
        }
        Action {
            caption:"Закрыть приложение"; foreground:"#edb3c7"
            onChosen: { panel.prefs.sync(); Qt.quit() }
        }
    }
}
