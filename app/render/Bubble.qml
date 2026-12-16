pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: balloon
    required property string phrase
    visible: phrase!==""
    width: Math.min(324,Math.max(100,Math.ceil(caption.implicitWidth/4)*4+32))
    height: Math.ceil(caption.implicitHeight/4)*4+24
    property int tail: width/2
    Repeater {
        model: [0,2,4]
        delegate: Rectangle {
            required property int modelData
            x: 6-modelData
            y: modelData
            width: balloon.width-2*x
            height: balloon.height-2*y
            color: "#17162a"
        }
    }
    Repeater {
        model: [0,2,4]
        delegate: Rectangle {
            required property int modelData
            x: 6-modelData
            y: modelData+2
            width: balloon.width-2*x
            height: balloon.height-2*y
            color: "#f1eefe"
        }
    }
    Repeater {
        model: 5
        delegate: Rectangle {
            required property int index
            x: balloon.tail-10+index*2
            y: balloon.height-2+index*2
            width: 20-index*4
            height: 2
            color: "#17162a"
            Rectangle { x:2; width: parent.width-4; height:2; color:"#f1eefe" }
        }
    }
    Text {
        id: caption
        anchors.centerIn: parent
        text: balloon.phrase
        width: balloon.width-32
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        horizontalAlignment: Text.AlignHCenter
        color: "#222037"
        font { family:"JetBrains Mono"; pixelSize:14; weight:Font.Medium; hintingPreference:Font.PreferFullHinting }
        renderType:Text.NativeRendering
    }
}
