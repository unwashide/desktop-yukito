pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import Quickshell

FloatingWindow {
    id: chat
    required property ChatSession session
    required property var prefs
    property bool editing: false
    readonly property color ink: "#efeaf9"
    readonly property color muted: "#ada6c1"
    readonly property color accent: "#cbbbee"
    title: "Чат с Юкино"
    visible: false
    color: "#1e1d29"
    implicitWidth: 450
    implicitHeight: 544
    minimumSize: Qt.size(implicitWidth, implicitHeight)
    maximumSize: minimumSize

    function openChat() {
        minimized = false
        visible = true
        Qt.callLater(() => {
            if (session.modelEnabled) input.forceActiveFocus()
            log.toEnd()
        })
    }
    function editPrompt(value) {
        if (value && !session.modelEnabled) return
        editing = value
        if (value) {
            editor.text = prefs.characterPrompt || session.defaultPrompt
            editor.forceActiveFocus()
        } else input.forceActiveFocus()
    }
    function submit() {
        if (!send.enabled) return
        session.send(input.text)
        input.clear()
        input.forceActiveFocus()
        log.follow = true
        Qt.callLater(log.toEnd)
    }
    onVisibleChanged: if (!visible) editing = false
    Shortcut {
        sequence: "Escape"
        onActivated: {
            if (chat.editing) chat.editPrompt(false)
            else chat.visible = false
        }
    }
    component Caption: Text {
        color: chat.ink
        font { family: "Onest"; pixelSize: 14 }
        textFormat: Text.PlainText
        verticalAlignment: Text.AlignVCenter
    }
    component Action: Button {
        id: action
        property bool primary: false
        height: 32
        font { family: "Onest"; pixelSize: 13; weight: Font.Medium }
        contentItem: Caption {
            text: action.text
            font: action.font
            horizontalAlignment: Text.AlignHCenter
            color: action.primary ? "#221e30" : action.hovered ? chat.ink : chat.muted
        }
        background: Rectangle {
            radius: 9
            color: action.primary ? (action.hovered ? "#dfd0ff" : chat.accent)
                                  : (action.hovered || action.visualFocus) ? "#373246" : "transparent"
        }
        opacity: enabled ? 1 : .48
        HoverHandler { cursorShape: Qt.PointingHandCursor }
    }
    component Field: TextArea {
        font { family: "Onest"; pixelSize: 15 }
        wrapMode: TextEdit.Wrap
        textFormat: TextEdit.PlainText
        color: chat.ink
        placeholderTextColor: "#928ba5"
        selectionColor: "#685789"
        selectedTextColor: "white"
        selectByMouse: true
        padding: 12
        background: null
    }
    component Message: Rectangle {
        id: msg
        required property string value
        property bool mine: false
        property bool failure: false
        width: Math.min(log.width - 38, Math.ceil(body.implicitWidth) + 26)
        height: body.implicitHeight + 20
        visible: value.length > 0
        radius: 13
        color: mine ? "#483b62" : "#2c2a3b"
        TextEdit {
            id: body
            x: 13; y: 10
            width: parent.width - 26
            readOnly: true
            selectByMouse: true
            textFormat: TextEdit.PlainText
            text: msg.value
            wrapMode: TextEdit.Wrap
            font { family: "Onest"; pixelSize: 15 }
            color: msg.failure ? "#ffbccd" : chat.ink
            selectionColor: "#76649b"
        }
    }

    Rectangle {
        anchors.fill: parent
        color: chat.color
        Item {
            id: header
            width: parent.width; height: chat.session.modelEnabled ? 82 : 56
            DragHandler {
                target: null
                onActiveChanged: if (active) chat.startSystemMove()
            }
            Caption {
                x: 19; y: 13; height: 27
                text: "Юкино"
                font.pixelSize: 20
                font.weight: Font.DemiBold
            }
            Caption {
                x: 103; y: 16; height: 24
                text: !chat.session.modelEnabled ? "Локальный чат · Offline"
                      : chat.session.busy ? chat.session.status : "Gemma 4 · 26B-A4B"
                font.pixelSize: 12
                color: chat.session.busy ? chat.accent : chat.muted
            }
            Action {
                anchors.right: parent.right
                anchors.rightMargin: 10
                y: 10; width: 32
                text: "×"
                font.pixelSize: 22
                Accessible.name: "Закрыть чат"
                onClicked: chat.visible = false
            }
            Caption {
                x: 19; y: 42; height: 32
                visible: chat.session.modelEnabled
                text: "Контекст  " + (chat.session.tokens || "—") + " / " + (chat.session.limit || "—")
                      + "     ·     " + (chat.session.speed > 0 ? chat.session.speed.toFixed(1) : "—") + " ток/с"
                color: chat.muted
                font.pixelSize: 12
            }
            Action {
                anchors.right: parent.right
                anchors.rightMargin: 11
                y: 42; width: 78
                visible: chat.session.modelEnabled
                text: chat.editing ? "Назад" : "Промпт"
                font.pixelSize: 12
                onClicked: chat.editPrompt(!chat.editing)
            }
            Rectangle { width: parent.width; height: 1; y: parent.height - 1; color: "#373347" }
        }

        Item {
            visible: !chat.editing
            anchors { top: header.bottom; left: parent.left; right: parent.right; bottom: parent.bottom }
            Column {
                anchors.centerIn: log
                spacing: 12
                visible: !chat.session.modelEnabled || chat.session.turns.count === 0
                Image {
                    anchors.horizontalCenter: parent.horizontalCenter
                    source: "../sprites/signature.png"
                    width: 104; height: 27
                }
                Caption {
                    width: log.width - 42
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    text: chat.session.ready ? "О чём поговорим?" : chat.session.status
                    color: chat.muted
                }
            }
            Flickable {
                id: log
                anchors { top: parent.top; left: parent.left; right: parent.right; bottom: composer.top
                          leftMargin: 16; rightMargin: 12; bottomMargin: 12 }
                contentWidth: width
                contentHeight: entries.height + 18
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar {}
                property bool follow: true
                function toEnd() { contentY = Math.max(0, contentHeight - height) }
                onMovementEnded: follow = atYEnd
                onContentHeightChanged: if (follow && !moving) Qt.callLater(toEnd)
                Column {
                    id: entries
                    y: 14
                    width: log.width - 6
                    spacing: 16
                    Repeater {
                        model: chat.session.turns
                        delegate: Column {
                            id: turn
                            required property string question
                            required property string reply
                            required property string error
                            width: entries.width
                            spacing: 9
                            Message { value: turn.question; mine: true; anchors.right: parent.right }
                            Message { value: turn.reply }
                            Message { value: turn.error; failure: true }
                        }
                    }
                }
            }
            Rectangle {
                id: composer
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 15 }
                height: Math.min(128, Math.max(52, input.implicitHeight + 6))
                radius: 14
                color: "#151420"
                border.color: input.activeFocus ? "#635778" : "#403a50"
                ScrollView {
                    anchors { left: parent.left; top: parent.top; bottom: parent.bottom; right: send.left; margins: 4 }
                    contentWidth: availableWidth
                    clip: true
                    Field {
                        id: input
                        objectName: "messageInput"
                        enabled: chat.session.modelEnabled && chat.session.ready
                        placeholderText: chat.session.modelEnabled ? "Написать Юкино…" : "Чат недоступен"
                        Keys.onPressed: event => {
                            if ((event.key === Qt.Key_Return || event.key === Qt.Key_Enter)
                                    && !(event.modifiers & Qt.ShiftModifier) && !input.inputMethodComposing) {
                                event.accepted = true
                                chat.submit()
                            }
                        }
                    }
                }
                Action {
                    id: send
                    anchors { right: parent.right; bottom: parent.bottom; margins: 9 }
                    primary: true
                    width: 36; height: 34
                    enabled: chat.session.modelEnabled && chat.session.ready && !chat.session.busy && input.text.trim().length > 0
                    Accessible.name: "Отправить"
                    text: "↑"
                    font.pixelSize: 21
                    onClicked: chat.submit()
                }
            }
        }

        Item {
            visible: chat.editing
            anchors { top: header.bottom; left: parent.left; right: parent.right; bottom: parent.bottom; margins: 18 }
            Caption { text: "Промпт персонажа"; font.pixelSize: 17; font.weight: Font.DemiBold }
            Caption { y: 29; text: "Применится со следующего сообщения."; color: chat.muted; font.pixelSize: 13 }
            ScrollView {
                anchors { top: parent.top; topMargin: 61; bottom: save.top; bottomMargin: 14
                          left: parent.left; right: parent.right }
                contentWidth: availableWidth
                clip: true
                background: Rectangle { radius: 12; color: "#151420"; border.color: "#50485f" }
                Field {
                    id: editor
                    objectName: "promptInput"
                    placeholderText: "Оставьте пустым для стандартного промпта"
                }
            }
            Action {
                anchors { bottom: parent.bottom; left: parent.left }
                width: 95; text: "Отмена"
                onClicked: chat.editPrompt(false)
            }
            Action {
                id: save
                anchors { bottom: parent.bottom; right: parent.right }
                primary: true
                width: 116; text: "Сохранить"
                onClicked: {
                    chat.prefs.characterPrompt = editor.text.trim()
                    chat.prefs.sync()
                    chat.editPrompt(false)
                }
            }
        }
    }
}
