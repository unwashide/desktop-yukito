import QtQuick
import Quickshell
import Quickshell.Wayland
import "../physics/World.js" as World

Scope {
    id: actor
    required property var prefs
    required property var bridge
    required property var animation
    required property int viewWidth
    required property int viewHeight
    required property bool shown
    // Settings are one-based and append-only. Existing installations store 5 for 1024.
    readonly property var savedSizes: [96,192,288,512,1024,768]
    readonly property var sizes: prefs.anime ? savedSizes.slice().sort((a,b)=>a-b) : savedSizes.slice(0,3)
    readonly property int nativeSize: Math.min(sizes[sizes.length-1],
        savedSizes[World.clamp(prefs.magnification-1,0,savedSizes.length-1)])
    function selectSize(index) {
        prefs.magnification = savedSizes.indexOf(sizes[index])+1
    }
    readonly property int extent: prefs.anime ? 39 : 34
    readonly property int displaySize: World.fitSize(nativeSize,bridge.monitor,viewWidth,viewHeight,extent)
    readonly property real zoom: displaySize / 96
    property bool menuOpen: false
    property bool pressed: false
    property bool dragging: false
    property bool hovering: false
    property bool initialized: false
    property bool near: false
    property bool right: false
    property real center: 0
    property real feet: 0
    property real vx: 0
    property real vy: 0
    property var support: null
    property var target: null
    property string departed: ""
    property string movement: ""
    property string nextMove: ""
    property real destination: 0
    property real lastTime: 0
    property real restUntil: 0
    property real lastResponse: 0
    property real lastSpeech: Date.now()
    property real nearUntil: 0
    property string words: ""
    property real startX: 0
    property real startY: 0
    property real offsetX: 0
    property real offsetY: 0
    property real sampleX: 0
    property real sampleY: 0
    property real sampled: 0
    readonly property int level: World.clamp(prefs.activity,0,2)
    // The outstretched arms in the detailed fall occupy 78 logical pixels.
    readonly property var bounds: World.bounds(bridge.monitor,viewWidth,viewHeight,zoom,extent)
    readonly property var edges: World.platforms(bridge.monitor,bounds,zoom)
    readonly property bool onWindow: !!support && support.key !== "floor"
    readonly property bool quiet: idle.isIdle
    readonly property bool active: shown && initialized && !menuOpen
    readonly property bool still: movement==="" && !pressed
    readonly property bool tracking: active && still && !shortIdle.isIdle && !hovering
    readonly property bool moving: movement==="walk" || movement==="run" || movement==="air"
    readonly property real gravity: 1550 * zoom
    readonly property var phrases: [
        "Ты снова отвлёкся.\nЯ тут ни при чём.",
        "Чай остынет раньше,\nчем ты закончишь.",
        "Это был план?\nКакая смелая гипотеза.",
        "Ещё одна вкладка.\nРазумеется.",
        "Я дочитаю главу.\nНе спеши.",
        "Пять минут тишины.\nРедкая роскошь."
    ]
    property int lastLine: -1

    function place() {
        if (!shown || viewWidth<1 || viewHeight<1 || !bridge.monitor) return
        if (!initialized) {
            center = World.clamp(viewWidth-112*zoom,bounds.left,bounds.right)
            feet = bounds.floor
            support = edges[0]
            initialized=true
            schedule()
            scheduleBlink()
            return
        }
        center=World.clamp(center,bounds.left,bounds.right)
        if (dragging) return
        if (support) {
            let candidates = edges.filter(e=>e.key===support.key)
            if (candidates.length===0) {
                if (menuOpen) {
                    // The chosen size may no longer fit above this ledge.
                    support=edges[0]
                    feet=support.y
                    reset()
                    return
                }
                drop(0,0)
                return
            }
            const adjusted = center + candidates[0].origin - support.origin
            const edge = candidates.find(e=>e.left<=adjusted && adjusted<=e.right)
                      ?? candidates.sort((a,b)=>Math.abs(World.clamp(adjusted,a.left,a.right)-adjusted)
                                               -Math.abs(World.clamp(adjusted,b.left,b.right)-adjusted))[0]
            center=World.clamp(adjusted,edge.left,edge.right)
            feet=edge.y
            support=edge
            if (movement==="walk" || movement==="run")
                destination=World.clamp(destination,edge.left,edge.right)
        } else {
            feet=World.clamp(feet,bounds.top,bounds.floor)
        }
    }

    function reset() {
        movement=""
        nextMove=""
        vx=0
        vy=0
        right=false
        target=null
        departed=""
        restUntil=0
        animation.play("idle")
        schedule()
        scheduleBlink()
    }
    function pauseForMenu() {
        if (moving || movement==="turn" || movement==="crouch") {
            if (!support) {
                support=World.hit(edges,center,feet,bounds.floor) ?? edges[0]
                feet=support.y
            }
            reset()
        }
        words=""
        near=false
    }
    function schedule() {
        decision.stop()
        if (!active) return
        const delay = [92000,47000,22000][level]
        decision.interval = quiet ? 6500 : Math.round(delay*(.7+Math.random()*.9))
        decision.start()
    }
    function scheduleBlink() {
        blink.stop()
        if (!active) return
        blink.interval=3000+Math.floor(Math.random()*4400)
        blink.start()
    }
    function say() {
        if (!prefs.speech || !active || quiet || words || !still || animation.state==="sleep") return
        let pick = Math.floor(Math.random()*phrases.length)
        if (pick===lastLine) pick=(pick+1)%phrases.length
        lastLine=pick
        words=phrases[pick]
        lastSpeech=Date.now()
        speechEnd.restart()
    }
    function rest(name,duration) {
        right=false
        restUntil=Date.now()+duration
        animation.play(name)
        decision.interval=duration
        decision.restart()
    }
    function decide() {
        if (!active || !still) return
        if (restUntil>0) {
            restUntil=0
            animation.play("idle")
            schedule()
            return
        }
        if (animation.state!=="idle") {
            schedule()
            return
        }
        const r=Math.random()
        if (quiet) {
            if (r<.44) rest("read",41000)
            else if (r<.82) rest("sleep",75000)
            else animation.play("tea")
            return
        }
        if (Date.now()-lastSpeech>540000 && Math.random()<.48 && prefs.speech) {
            say()
            if (words) {
                schedule()
                return
            }
        }
        if (onWindow && r<.28) {
            rest("sit",13000+Math.round(Math.random()*21000))
            return
        }
        if (level>0 && prefs.gravity && edges.length>1 && support && r>.72) {
            const choices=World.destinations(edges,support,zoom,bounds.top)
            if (choices.length) {
                const edge=choices[Math.floor(Math.random()*choices.length)]
                const margin=Math.min(12*zoom,(edge.right-edge.left)/2)
                const x=World.clamp(center,edge.left+margin,edge.right-margin)
                if (Math.abs(x-center)<450*zoom && edge.key!=="floor") {
                    jumpTo(edge,World.clamp(x+(Math.random()-.5)*120*zoom,edge.left+margin,edge.right-margin))
                    return
                }
                if (onWindow) {
                    const left= support.left - 42*zoom
                    const rightEdge= support.right + 42*zoom
                    if (left>bounds.left || rightEdge<bounds.right) {
                        jumpTo(edges[0],left>bounds.left ? left : rightEdge)
                        return
                    }
                }
            }
        }
        if (r>.45 && support && !near && level>0) {
            const step=(Math.random()<.5 ? -1:1)*(65+Math.random()*125)*zoom
            let x=World.clamp(center+step,support.left,support.right)
            if (Math.abs(x-center)<40*zoom) x=World.clamp(center-step,support.left,support.right)
            if (Math.abs(x-center)>30*zoom) {
                walkTo(x,Math.random()<(level===2 ? .25 : .05))
                return
            }
        }
        const names=["hair","arms","smile","tea","hair","tea","read"]
        const name=names[Math.floor(Math.random()*names.length)]
        if (name==="read") rest("read",25000)
        else animation.play(name)
    }
    function walkTo(x,fast) {
        decision.stop()
        destination=x
        right=x>center
        nextMove=fast?"run":"walk"
        movement="turn"
        animation.play("turn")
    }
    function jumpTo(edge,x) {
        decision.stop()
        target=edge
        destination=x
        movement="crouch"
        animation.play("crouch")
    }
    function drop(xspeed,yspeed) {
        support=null
        restUntil=0
        decision.stop()
        right=false
        if (!prefs.gravity) {
            reset()
            return
        }
        lastTime=Date.now()
        vx=xspeed
        vy=yspeed
        movement="air"
        animation.play(yspeed<0 ? "jump" : "fall")
    }
    function tick(now) {
        const dt=World.clamp((now-lastTime)/1000,0,.05)
        lastTime=now
        if (movement==="air") {
            const surfaces=departed ? edges.filter(e=>e.key!==departed) : edges
            const p=World.step(center,feet,vx,vy,dt,bounds,gravity,surfaces)
            center=p.x
            feet=p.y
            vx=p.vx
            vy=p.vy
            if (p.support || feet>=bounds.floor) {
                support=p.support ?? edges[0]
                feet=support.y
                movement="landing"
                animation.play("land")
            } else if (vy>=0 && animation.state!=="fall") animation.play("fall")
        } else if (movement==="walk" || movement==="run") {
            const dist=(movement==="walk" ? 3/.088 : 5/.054)*zoom*dt
            const delta=destination-center
            center+=World.clamp(delta,-dist,dist)
            if (Math.abs(delta)<=dist || near) {
                movement="stop"
                animation.play("stop")
            }
        }
    }
    function finished(name) {
        if (pressed) return
        if (name==="turn" && movement==="turn") {
            lastTime=Date.now()
            movement=nextMove
            animation.play(movement)
        } else if (name==="crouch" && movement==="crouch") {
            const landing=edges.find(e=>e.key===target.key && destination>=e.left && destination<=e.right)
            if (!landing) {
                reset()
                return
            }
            target=landing
            const jump=World.leap(center,feet,destination,target.y,bounds.top,gravity)
            departed=target.y>feet && onWindow ? support.key : ""
            drop(jump.vx,jump.vy)
        } else if (name==="jump" && movement==="air") {
            if (vy>=0) animation.play("fall")
        } else if (!moving) {
            if (name==="blink" || name==="left" || name==="right") {
                animation.play("idle")
                if (!decision.running) schedule()
            } else reset()
        }
    }

    function cursor(x,y) {
        if (!active || !still || quiet) return
        const dx=x-center
        const dy=y-(feet-(animation.anchor-(prefs.anime ? 14 : 27))*zoom)
        const dist=Math.hypot(dx,dy)/zoom
        const now=Date.now()
        if (dist>145) {
            near=false
            return
        }
        if (now>nearUntil+5000) nearUntil=now+3600
        near=now<nearUntil
        if (dist>110 || !near || Math.abs(dx)<4*zoom || now-lastResponse<380) return
        if (["idle","left","right"].includes(animation.state)) {
            const look=dx>0?"right":"left"
            if (animation.state!==look) {
                animation.play(look)
                lastResponse=now
            }
        }
    }
    function press(x,y) {
        if (menuOpen) menuOpen=false
        pressed=true
        startX=sampleX=x
        startY=sampleY=y
        offsetX=x-center
        offsetY=y-feet
        sampled=Date.now()
        vx=vy=0
    }
    function drag(x,y) {
        if (!pressed) return
        if (!dragging && Math.hypot(x-startX,y-startY)<5) return
        if (!dragging) {
            departed=""
            dragging=true
            movement=""
            support=null
            right=false
            decision.stop()
            words=""
            animation.play("drag")
        }
        center=World.clamp(x-offsetX,bounds.left,bounds.right)
        feet=World.clamp(y-offsetY,bounds.top,bounds.floor)
        const now=Date.now(), ms=now-sampled
        if (ms>=12) {
            vx=(x-sampleX)*1000/ms
            vy=(y-sampleY)*1000/ms
            sampled=now
            sampleX=x
            sampleY=y
        }
    }
    function release() {
        if (!pressed) return
        pressed=false
        if (dragging) {
            dragging=false
            const fresh=Date.now()-sampled<100
            drop(fresh ? World.clamp(vx*.24,-230,230):0,fresh?World.clamp(vy*.18,-230,170):0)
        } else if (movement==="air") {
            drop(0,0)
        } else {
            movement=""
            restUntil=0
            right=false
            animation.play(Date.now()-lastResponse<1800?"annoyed":"smile")
            lastResponse=Date.now()
        }
    }
    function togglePhysics() {
        prefs.gravity=!prefs.gravity
        if (prefs.gravity && !support && !moving) drop(0,0)
    }
    onShownChanged: {
        if (!shown) {
            words=""
            menuOpen=false
            pressed=dragging=false
        } else Qt.callLater(place)
    }
    onBoundsChanged: Qt.callLater(place)
    onEdgesChanged: Qt.callLater(place)
    onMenuOpenChanged: if (menuOpen) pauseForMenu()
    onActiveChanged: {
        if (!active) {
            blink.stop()
            decision.stop()
            speechEnd.stop()
            words=""
            near=false
        } else {
            lastTime=Date.now()
            if (!support && !moving && prefs.gravity && !pressed) drop(0,0)
            schedule()
            if (restUntil>0) {
                decision.interval=Math.max(250,restUntil-Date.now())
                decision.restart()
            }
            scheduleBlink()
        }
    }
    onQuietChanged: {
        if (!active || !still) return
        if (!quiet && restUntil>0 && animation.state!=="sit") reset()
        else schedule()
    }
    IdleMonitor { id: idle; enabled: actor.shown; timeout: 100; respectInhibitors: false }
    IdleMonitor {
        id: shortIdle
        enabled: actor.shown
        timeout: 8
        respectInhibitors: false
        onIsIdleChanged: {
            if (isIdle) actor.near=false
            else if (actor.active) actor.bridge.refresh()
        }
    }
    Timer { id: decision; onTriggered: actor.decide() }
    Timer {
        id: blink
        onTriggered: {
            if (actor.still && actor.animation.state==="idle") actor.animation.play("blink")
            actor.scheduleBlink()
        }
    }
    Timer { id: speechEnd; interval: 4800; onTriggered: actor.words="" }
    Timer {
        running: actor.active && actor.moving && !actor.pressed
        interval: 16
        repeat: true
        onTriggered: actor.tick(Date.now())
    }
}
