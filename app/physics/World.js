// Coordinates are logical output pixels. x is the character centre, y is the contact line.
function clamp(x, lo, hi) { return Math.max(lo, Math.min(hi,x)) }

// Leave room for the crown above the contact line and for extended arms.
function fitSize(requested, m, width, height, halfWidth) {
    if (!m || width<=0 || height<=0) return requested
    const r = m.reserved
    const spaceX = (width-r[0]-r[2])*48/halfWidth
    const spaceY = (height-r[1]-r[3]-3)*96/94
    return Math.max(1,Math.floor(Math.min(requested,spaceX,spaceY)))
}

function bounds(m, width, height, scale, halfWidth = 34) {
    const r = m ? m.reserved : [0,0,0,0]
    const pad = halfWidth * scale
    return { left:r[0]+pad, top:r[1]+94*scale,
             right:width-r[2]-pad, floor:height-r[3]-3 }
}

function platforms(m, b, scale) {
    const edges = [{key:'floor', left:b.left, right:b.right, y:b.floor, origin:0}]
    if (!m) return edges
    const pad = 23*scale
    for (const w of m.windows) {
        if (w.y < b.top || w.y >= b.floor || w.w < 2*pad+2 || w.h<=0) continue
        let spans=[[Math.max(b.left,w.x+pad),Math.min(b.right,w.x+w.w-pad)]]
        for (const other of m.windows) {
            if (w === other || other.y > w.y || other.y+other.h <= w.y) continue
            const above = other.special !== w.special ? other.special :
                        other.floating !== w.floating ? other.floating : other.rank < w.rank
            if (!above) continue
            const next=[]
            const l=other.x-pad, r=other.x+other.w+pad
            for (const [a,z] of spans) {
                if (l > a) next.push([a,Math.min(z,l)])
                if (r < z) next.push([Math.max(a,r),z])
            }
            spans=next
        }
        for (const [left,right] of spans)
            if (right >= left) edges.push({key:w.key,left,right,y:w.y,origin:w.x})
    }
    return edges
}

function hit(edges, x, from, to) {
    let winner=null
    for (const e of edges)
        if (x>=e.left && x<=e.right && from<=e.y && e.y<=to && (!winner || e.y<winner.y))
            winner=e
    return winner
}

function leap(x, y, targetX, targetY, top, g) {
    // Pick a reachable apex and solve both halves of the parabola.
    const apex=Math.max(top,Math.min(y,targetY)-Math.max(45,Math.abs(x-targetX)*.18))
    const up=Math.sqrt(2*Math.max(0,y-apex)/g)
    const down=Math.sqrt(2*Math.max(0,targetY-apex)/g)
    const duration=Math.max(.15,up+down)
    return {vx:(targetX-x)/duration,vy:-g*up,duration}
}

function destinations(edges, source, scale, top) {
    return edges.filter(e=>e.key!==source.key &&
        (Math.abs(e.y-source.y)>15 || Math.min(e.y,source.y)-top>=12*scale))
}

function step(x,y,vx,vy,dt,b,g,edges) {
    // Resolve at the exact crossing time. A narrow ledge must still catch a
    // foot if a delayed Qt frame would already place it past the far end.
    let time=dt
    let support=null
    if (vy+g*dt>=0) {
        for (const edge of edges) {
            const discriminant=vy*vy+2*g*(edge.y-y)
            if (discriminant < -1e-6) continue
            const t=(Math.sqrt(Math.max(0,discriminant))-vy)/g
            if (t < -1e-7 || t > time+1e-7) continue
            const contact=clamp(x+vx*t,b.left,b.right)
            if (contact < edge.left-1e-6 || contact > edge.right+1e-6) continue
            support=edge
            time=Math.max(0,t)
        }
    }
    const nextX=clamp(x+vx*time,b.left,b.right)
    const nextY=y+vy*time+g*time*time/2
    return { x:nextX, y:support ? support.y : clamp(nextY,b.top,b.floor),
             vx:nextX===b.left || nextX===b.right ? 0 : vx,
             vy:nextY<b.top ? 0 : vy+g*time, support }
}
