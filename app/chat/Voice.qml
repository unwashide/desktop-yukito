pragma ComponentBehavior: Bound
import QtQuick
import QtMultimedia

QtObject {
    id: voice
    required property bool enabled
    required property string speech
    property string pending: ""
    property string previous: ""
    property int last: -1
    readonly property Instantiator notes: Instantiator {
        model: 5
        delegate: SoundEffect {
            required property int index
            source: Qt.resolvedUrl("voice" + index + ".wav")
            volume: .22
            muted: !voice.enabled
        }
    }
    onEnabledChanged: if (!enabled) pending = ""
    function enqueue(fragment) {
        if (!enabled) return
        pending += fragment
        if (!beat.running && pending) beat.start()
    }
    onSpeechChanged: {
        // Append only the new text during streaming. Don't play a backlog
        // after a fast reply or when the user returns to the window.
        if (!speech || !speech.startsWith(previous)) pending = ""
        enqueue(speech.startsWith(previous) ? speech.slice(previous.length) : speech)
        previous = speech
    }
    readonly property Timer beat: Timer {
        interval: 110
        onTriggered: {
            const text = voice.pending.replace(/^\s+/, "")
            if (!text || !voice.enabled) return
            const part = text.slice(0, Math.max(3, Math.ceil(text.length / 14)))
            voice.pending = text.slice(part.length)
            if (/[а-яёa-z0-9]/i.test(part)) {
                const note = /[.!]/.test(part) ? 3 : /\?/.test(part) ? 4
                         : (voice.last + 1 + Math.floor(Math.random() * 4)) % 5
                const sound = voice.notes.objectAt(note) as SoundEffect
                if (sound) sound.play()
                voice.last = note
            }
            interval = /[.!?…]/.test(part) ? 240 : /[,—\n]/.test(part) ? 165 : 108
            if (voice.pending) start()
        }
    }
}
