import QtQuick
import Quickshell
import Quickshell.Io

Scope {
    id: session
    required property bool reading
    required property bool canShowBubble
    required property string prompt
    // The public build shows an offline placeholder and never starts the local backend.
    readonly property bool modelEnabled: false
    readonly property string defaultPrompt: "Ты Юкино, собеседница на рабочем столе. Говори по-русски, естественно и кратко, с лёгкой иронией. Обычно достаточно одного-трёх предложений. Пиши без разметки."
    readonly property ListModel turns: ListModel {}
    property bool busy: false
    property string status: modelEnabled ? "" : "Локальная модель не подключена. Чат недоступен в этой версии."
    property bool ready: false
    property int limit: 0
    property int tokens: 0
    property real speed: 0
    property string answer: ""
    signal spoken(string fragment)
    property string unread: ""
    readonly property bool speaking: busy || unread.length > 0
    readonly property string phrase: reading || !canShowBubble ? "" : page || (busy ? "…" : "")

    // Keep the current page stable as more tokens arrive. Split long words
    // only when necessary and never between UTF-16 surrogate halves.
    readonly property string page: {
        if (unread.length <= 104) return unread
        const cut = unread.lastIndexOf(" ", 104)
        if (cut > 48) return unread.slice(0, cut)
        return unread.slice(0, /[\uD800-\uDBFF]/.test(unread[103]) ? 103 : 104)
    }

    onReadingChanged: {
        if (!modelEnabled) return
        if (reading) {
            unread = ""
            if (!worker.running) {
                status = "Загружаю переписку…"
                worker.running = true
            }
        }
        else if (busy) {
            // Include the last few words when closing mid-sentence.
            const tail = answer.slice(-56).replace(/\s+/g, " ")
            unread = answer.length > 56 ? tail.slice(tail.indexOf(" ") + 1) : tail
        }
    }
    Timer {
        running: !session.reading && session.canShowBubble && session.page.length > 0
                 && (!session.busy || session.unread.length > session.page.length)
        interval: Math.max(2900, session.page.length * 58)
        repeat: true
        onTriggered: session.unread = session.unread.slice(session.page.length).replace(/^\s+/, "")
    }

    function send(text) {
        text = text.trim()
        if (!modelEnabled || !text || busy || !ready) return
        if (turns.count && turns.get(turns.count - 1).error) turns.remove(turns.count - 1)
        turns.append({question: text, reply: "", error: ""})
        tokens = speed = 0
        status = "Подключаюсь…"
        answer = ""
        unread = ""
        busy = true
        worker.write(JSON.stringify({prompt: prompt.trim() || defaultPrompt, text}) + "\n")
    }
    function receive(event) {
        if (event.history) {
            turns.clear()
            for (let i = 0; i < event.history.length; i += 2)
                turns.append({question: event.history[i].content, reply: event.history[i+1].content, error: ""})
            limit = event.limit
            ready = true
            status = ""
        }
        if (!busy) {
            if (event.error) status = event.error
            return
        }
        if (event.tokens !== undefined) tokens = event.tokens
        if (event.speed !== undefined) speed = event.speed
        if (event.status) status = event.status
        if (event.delta) {
            answer += event.delta
            turns.setProperty(turns.count - 1, "reply", answer)
            status = "Отвечаю…"
            if (reading) spoken(event.delta)
            else unread = (unread + event.delta).replace(/\s+/g, " ").replace(/^\s+/, "")
        }
        if (event.done || event.error) {
            if (event.error) {
                turns.setProperty(turns.count - 1, "error", event.error)
                if (!reading) unread = (unread + " " + event.error).trim()
            } else if (turns.count > 5) turns.remove(0)
            busy = false
            status = ""
        }
    }
    Process {
        id: worker
        command: ["python3", "-ISu", Quickshell.shellPath("chat/gemma.py")]
        stdinEnabled: true
        stdout: SplitParser {
            onRead: line => session.receive(JSON.parse(line))
        }
        onExited: {
            if (session.ready || !session.status)
                session.receive({error: "Связь с Gemma прервалась. Откройте чат заново."})
            session.ready = false
        }
    }
}
