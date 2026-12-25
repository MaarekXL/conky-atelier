// Drawing styles of the bars, gauges, charts and dials. Studio.qml calls paint() when a reading changes.
// p goes from 0 to 1. ink is the color of the object, track the one of the empty part.

const TURN = 2 * Math.PI, TOP = -Math.PI / 2, LEFT = Math.PI * .75, SWEEP = Math.PI * 1.5

function clear(color, share) { return Qt.rgba(color.r, color.g, color.b, color.a * share) }

function stroke(c, color, width, draw) {
    c.beginPath(); c.strokeStyle = color; c.lineWidth = width; draw(); c.stroke()
}

function fill(c, color, draw) {
    c.beginPath(); c.fillStyle = color; draw(); c.fill()
}

function arc(c, x, y, radius, from, sweep, width, color, cap) {
    if (Math.abs(sweep) < .001) return
    c.lineCap = cap || "butt"
    stroke(c, color, width, () => c.arc(x, y, radius, from, from + sweep))
}

function pill(c, x, y, w, h, r) {
    const k = Math.max(0, Math.min(r, w / 2, h / 2))
    c.moveTo(x + k, y)
    c.arcTo(x + w, y, x + w, y + h, k); c.arcTo(x + w, y + h, x, y + h, k)
    c.arcTo(x, y + h, x, y, k); c.arcTo(x, y, x + w, y, k)
    c.closePath()
}

function shade(c, x0, y0, x1, y1, stops) {
    const g = c.createLinearGradient(x0, y0, x1, y1)
    stops.forEach(([at, color]) => g.addColorStop(at, color))
    return g
}

function glow(c, color, width, draw) {
    c.lineCap = c.lineJoin = "round"
    for (const [grow, share] of [[3.6, .1], [2.3, .2], [1, 1]]) stroke(c, clear(color, share), width * grow, draw)
}

// Green, then yellow, then red, as on a sound meter.
function heat(at) { return at < .6 ? "#46d66b" : at < .82 ? "#ffd043" : "#ff4d4d" }

const BARS = {
    Flat(c, w, h, p, ink, track) {
        c.fillStyle = track; c.fillRect(0, 0, w, h)
        c.fillStyle = ink; c.fillRect(0, 0, w * p, h)
    },
    Segments(c, w, h, p, ink, track) { cells(c, w, h, p, 24, .28, () => ink, track) },
    Meter(c, w, h, p, ink, track) { cells(c, w, h, p, 24, .22, heat, track) },
    Blocks(c, w, h, p, ink) {
        const edge = Math.max(1, h * .07), room = w - 6 * edge, count = Math.max(4, Math.round(room / (h * .62)))
        fill(c, "#ffffff", () => pill(c, edge / 2, edge / 2, w - edge, h - edge, h * .2))
        stroke(c, "#7f7f7f", edge, () => pill(c, edge / 2, edge / 2, w - edge, h - edge, h * .2))
        c.fillStyle = shade(c, 0, 0, 0, h, [[.1, Qt.lighter(ink, 1.75)], [.42, ink], [.6, ink], [1, Qt.lighter(ink, 1.6)]])
        for (let i = 0; i < Math.round(count * p); ++i)
            c.fillRect(3 * edge + i * room / count, 3 * edge, room / count * .8, h - 6 * edge)
    },
    Gloss(c, w, h, p, ink) {
        const edge = Math.max(1, h * .06), r = h * .16
        fill(c, shade(c, 0, 0, 0, h, [[0, "#f4f4f4"], [.48, "#d5d5d5"], [.5, "#bcbcbc"], [1, "#dedede"]]), () => pill(c, 0, 0, w, h, r))
        if (p > 0) fill(c, shade(c, 0, 0, 0, h, [[0, Qt.lighter(ink, 1.7)], [.48, Qt.lighter(ink, 1.25)], [.5, ink], [1, Qt.lighter(ink, 1.35)]]),
                        () => pill(c, edge, edge, (w - 2 * edge) * p, h - 2 * edge, r))
        stroke(c, "#8b8f94", edge, () => pill(c, edge / 2, edge / 2, w - edge, h - edge, r))
    },
    Gel(c, w, h, p, ink, track) {
        fill(c, track, () => pill(c, 0, 0, w, h, h / 2))
        const long = Math.max(h, w * p)
        if (p <= 0) return
        fill(c, shade(c, 0, 0, 0, h, [[0, Qt.darker(ink, 1.25)], [.55, ink], [1, Qt.lighter(ink, 1.5)]]), () => pill(c, 0, 0, long, h, h / 2))
        fill(c, shade(c, 0, 0, 0, h * .5, [[0, Qt.rgba(1, 1, 1, .85)], [1, Qt.rgba(1, 1, 1, .12)]]),
             () => pill(c, h * .22, h * .06, long - h * .44, h * .42, h * .21))
    },
    Gradient(c, w, h, p, ink, track) {
        fill(c, track, () => pill(c, 0, 0, w, h, h / 2))
        if (p > 0) fill(c, shade(c, 0, 0, w, 0, [[0, clear(ink, .35)], [.6, ink], [1, Qt.lighter(ink, 1.5)]]),
                        () => pill(c, 0, 0, Math.max(h, w * p), h, h / 2))
    },
    Dots(c, w, h, p, ink, track) {
        const count = Math.max(4, Math.floor(w / (h * 1.45))), step = w / count
        for (let i = 0; i < count; ++i)
            fill(c, i < Math.round(p * count) ? ink : track, () => c.arc(step * (i + .5), h / 2, h * .46, 0, TURN))
    },
    Stairs(c, w, h, p, ink, track) {
        const count = 20, step = w / count
        for (let i = 0; i < count; ++i) {
            const high = h * (.16 + .84 * i / (count - 1))
            c.fillStyle = i < Math.round(p * count) ? ink : track
            c.fillRect(i * step, h - high, step * .68, high)
        }
    },
    Slanted(c, w, h, p, ink, track) {
        const lean = h * .6, count = Math.max(4, Math.round((w - lean) / (h * .75))), step = (w - lean) / count
        for (let i = 0; i < count; ++i) fill(c, i < Math.round(p * count) ? ink : track, () => {
            c.moveTo(i * step, h); c.lineTo(i * step + lean, 0)
            c.lineTo(i * step + lean + step * .62, 0); c.lineTo(i * step + step * .62, h)
        })
    },
    Outline(c, w, h, p, ink) {
        const edge = Math.max(1, h * .12), r = h * .3
        stroke(c, ink, edge, () => pill(c, edge / 2, edge / 2, w - edge, h - edge, r))
        if (p > 0) fill(c, ink, () => pill(c, 2 * edge, 2 * edge, (w - 4 * edge) * p, h - 4 * edge, r * .5))
    },
    Marker(c, w, h, p, ink, track) {
        const r = h / 2, x = r + (w - 2 * r) * p
        fill(c, track, () => pill(c, 0, h * .4, w, h * .2, h * .1))
        fill(c, ink, () => pill(c, 0, h * .4, x, h * .2, h * .1))
        fill(c, ink, () => c.arc(x, r, r * .92, 0, TURN))
        fill(c, Qt.rgba(1, 1, 1, .8), () => c.arc(x, r, r * .36, 0, TURN))
    },
    Glow(c, w, h, p, ink, track) {
        const thin = h * .2, line = end => () => { c.moveTo(h / 2, h / 2); c.lineTo(h / 2 + (w - h) * end, h / 2) }
        c.lineCap = "round"
        stroke(c, track, thin, line(1))
        if (p > 0) glow(c, ink, thin, line(p))
    },
    Pixel(c, w, h, p, ink, track) {
        // The bar of an old video game: eight squares high, with a light and a dark edge.
        const s = h / 8, long = Math.round((w - 4 * s) * p / s) * s
        c.fillStyle = "#10131c"; c.fillRect(s, 0, w - 2 * s, h); c.fillRect(0, s, w, h - 2 * s)
        c.fillStyle = track; c.fillRect(2 * s, 2 * s, w - 4 * s, h - 4 * s)
        c.fillStyle = ink; c.fillRect(2 * s, 2 * s, long, h - 4 * s)
        c.fillStyle = Qt.lighter(ink, 1.5); c.fillRect(2 * s, 2 * s, long, s)
        c.fillStyle = Qt.darker(ink, 1.6); c.fillRect(2 * s, h - 3 * s, long, s)
    },
    Hearts(c, w, h, p, ink, track) {
        // Each heart takes nine squares and shows two halves.
        const count = Math.max(1, Math.round(w / (h * 1.12))), step = w / count, s = Math.min(step / 9, h / 8)
        const rows = ["0110110", "1111111", "1111111", "1111111", "0111110", "0011100", "0001000"]
        for (let i = 0; i < count; ++i) {
            const left = i * step + (step - 7 * s) / 2, top = (h - 7 * s) / 2, halves = Math.round(p * count * 2) - 2 * i
            rows.forEach((row, y) => { for (let x = 0; x < 7; ++x) if (row[x] === "1") {
                const full = halves > 1 || (halves === 1 && x < 4)
                c.fillStyle = !full ? track : (y === 1 && x === 1) || (y === 2 && x === 1) || (y === 1 && x === 2) ? Qt.lighter(ink, 1.7) : ink
                square(c, left, top, x, y, s)
            } })
        }
    }
}

// One or more squares of a drawing on a grid. Rounded edges leave no line between them.
function square(c, x, y, i, j, s, many) {
    const left = Math.round(x + i * s), top = Math.round(y + j * s), more = many || 1
    c.fillRect(left, top, Math.round(x + (i + more) * s) - left, Math.round(y + (j + more) * s) - top)
}

function cells(c, w, h, p, count, space, color, track) {
    const step = w / count
    for (let i = 0; i < count; ++i) {
        c.fillStyle = i < Math.round(p * count) ? color(i / count) : track
        c.fillRect(i * step, 0, step * (1 - space), h)
    }
}

// x, y: center. r: half of the smallest side.
const GAUGES = {
    Ring(c, x, y, r, p, ink, track) {
        arc(c, x, y, r * .9, 0, TURN, r * .12, track)
        arc(c, x, y, r * .9, TOP, TURN * p, r * .12, ink, "round")
    },
    Thin(c, x, y, r, p, ink, track) {
        arc(c, x, y, r * .9, 0, TURN, r * .03, track)
        arc(c, x, y, r * .9, TOP, TURN * p, r * .05, ink, "round")
        fill(c, ink, () => c.arc(x + r * .9 * Math.cos(TOP + TURN * p), y + r * .9 * Math.sin(TOP + TURN * p), r * .09, 0, TURN))
    },
    Thick(c, x, y, r, p, ink, track) {
        arc(c, x, y, r * .82, 0, TURN, r * .3, track)
        arc(c, x, y, r * .82, TOP, TURN * p, r * .3, ink)
    },
    Segments(c, x, y, r, p, ink, track) {
        const count = 27, step = SWEEP / count
        for (let i = 0; i < count; ++i)
            arc(c, x, y, r * .84, LEFT + i * step + step * .14, step * .72, r * .2, i < Math.round(p * count) ? ink : track)
    },
    Dots(c, x, y, r, p, ink, track) {
        const count = 30
        for (let i = 0; i < count; ++i) {
            const a = TOP + TURN * i / count
            fill(c, i < Math.round(p * count) ? ink : track, () => c.arc(x + r * .88 * Math.cos(a), y + r * .88 * Math.sin(a), r * .062, 0, TURN))
        }
    },
    Ticks(c, x, y, r, p, ink, track) {
        const count = 72
        for (let i = 0; i < count; ++i) ray(c, x, y, r, TURN * i / count, .76, .96, .022, i < Math.round(p * count) ? ink : track)
    },
    Rays(c, x, y, r, p, ink, track) {
        const count = 48
        for (let i = 0; i < count; ++i) {
            const wave = .5 + .28 * Math.sin(i * 1.7) + .22 * Math.sin(i * .61 + 2)
            ray(c, x, y, r, TURN * i / count, .56, .6, .045, track)
            ray(c, x, y, r, TURN * i / count, .56, .6 + .38 * wave * p, .045, ink)
        }
    },
    Pie(c, x, y, r, p, ink, track) {
        fill(c, track, () => c.arc(x, y, r * .82, 0, TURN))
        if (p > 0) fill(c, clear(ink, .75), () => { c.moveTo(x, y); c.arc(x, y, r * .82, TOP, TOP + TURN * p); c.closePath() })
        arc(c, x, y, r * .92, 0, TURN, r * .05, ink)
    },
    Half(c, x, y, r, p, ink, track) {
        arc(c, x, y + r * .4, r * .86, Math.PI, Math.PI, r * .22, track)
        arc(c, x, y + r * .4, r * .86, Math.PI, Math.PI * p, r * .22, ink)
    },
    Needle(c, x, y, r, p, ink, track) {
        for (let i = 0; i <= 40; ++i) ray(c, x, y, r, LEFT - TOP + SWEEP * i / 40, i % 5 ? .84 : .74, .95, i % 5 ? .02 : .04, i > 32 ? "#ff5a4f" : track)
        ray(c, x, y, r, LEFT - TOP + SWEEP * p, -.16, .7, .05, ink)
        fill(c, ink, () => c.arc(x, y, r * .1, 0, TURN))
    },
    Spiral(c, x, y, r, p, ink, track) {
        const draw = share => () => {
            for (let i = 0; i <= 160 * share; ++i) {
                const far = r * (.93 - .46 * i / 160), a = TOP + TURN * 2.5 * i / 160
                c.lineTo(x + far * Math.cos(a), y + far * Math.sin(a))
            }
        }
        c.lineCap = "round"
        stroke(c, track, r * .07, draw(1))
        if (p > 0) stroke(c, ink, r * .1, draw(p))
    },
    Liquid(c, x, y, r, p, ink, track) {
        c.save()
        c.beginPath(); c.arc(x, y, r * .84, 0, TURN); c.clip()
        c.fillStyle = track; c.fillRect(x - r, y - r, 2 * r, 2 * r)
        const top = y + r * .84 * (1 - 2 * p)
        for (const [phase, share] of [[2.2, .45], [0, .85]]) fill(c, clear(ink, share), () => {
            c.moveTo(x - r, y + r)
            for (let i = 0; i <= 40; ++i) c.lineTo(x - r + i * r / 20, top + r * .06 * Math.sin(i * .32 + phase))
            c.lineTo(x + r, y + r)
        })
        c.restore()
        arc(c, x, y, r * .93, 0, TURN, r * .05, ink)
    },
    Double(c, x, y, r, p, ink, track) {
        arc(c, x, y, r * .92, 0, TURN, r * .03, track)
        arc(c, x, y, r * .92, TOP, TURN * p, r * .07, ink)
        for (let i = 0; i < 36; ++i) arc(c, x, y, r * .74, TOP + TURN * i / 36, TURN / 36 * .5, r * .09, i < Math.round(36 * p) ? clear(ink, .6) : track)
    },
    Glow(c, x, y, r, p, ink, track) {
        arc(c, x, y, r * .8, 0, TURN, r * .06, track)
        if (p > 0) glow(c, ink, r * .08, () => c.arc(x, y, r * .8, TOP, TOP + TURN * p))
    },
    Pixel(c, x, y, r, p, ink, track) {
        const half = 11, s = r / half
        for (let i = -half; i < half; ++i) for (let j = -half; j < half; ++j) {
            const u = i + .5, v = j + .5, far = Math.hypot(u, v)
            if (far > half || far < half - 3.2) continue
            const turn = (Math.atan2(u, -v) / TURN + 1) % 1
            c.fillStyle = turn >= p ? track : far > half - 1.1 ? Qt.lighter(ink, 1.35) : ink
            square(c, x, y, i, j, s)
        }
    }
}

// a turns clockwise from the top.
function ray(c, x, y, r, a, from, to, width, color) {
    const dx = Math.sin(a) * r, dy = -Math.cos(a) * r
    c.lineCap = "butt"
    stroke(c, color, r * width, () => { c.moveTo(x + dx * from, y + dy * from); c.lineTo(x + dx * to, y + dy * to) })
}

function trail(c, w, h, v, line) {
    const step = w / Math.max(1, v.length - 1), low = h - line / 2, high = h - line
    v.forEach((p, i) => c.lineTo(i * step, low - high * p))
}

const CHARTS = {
    Line(c, w, h, v, ink) {
        c.lineJoin = c.lineCap = "round"
        const line = Math.max(1.5, Math.min(h * .05, w * .025))
        stroke(c, ink, line, () => trail(c, w, h, v, line))
    },
    Area(c, w, h, v, ink) {
        fill(c, shade(c, 0, 0, 0, h, [[0, clear(ink, .65)], [1, clear(ink, .05)]]),
             () => { c.moveTo(0, h); trail(c, w, h, v, 0); c.lineTo(w, h) })
        CHARTS.Line(c, w, h, v, ink)
    },
    Grid(c, w, h, v, ink) {
        const step = Math.max(6, h / 6)
        stroke(c, clear(ink, .3), 1, () => {
            for (let x = w; x >= 0; x -= step) { c.moveTo(x, 0); c.lineTo(x, h) }
            for (let y = h; y >= 0; y -= step) { c.moveTo(0, y); c.lineTo(w, y) }
        })
        CHARTS.Line(c, w, h, v, ink)
    },
    Glow(c, w, h, v, ink) {
        const line = Math.max(1.2, h * .035)
        glow(c, ink, line, () => trail(c, w, h, v, line * 4))
    },
    Steps(c, w, h, v, ink) {
        const step = w / v.length, line = Math.max(1.5, h * .05), at = p => h - line / 2 - (h - line) * p
        c.lineJoin = "miter"
        stroke(c, ink, line, () => v.forEach((p, i) => { c.lineTo(i * step, at(p)); c.lineTo((i + 1) * step, at(p)) }))
    },
    Dots(c, w, h, v, ink) {
        const step = w / v.length, r = Math.min(step * .34, h * .12)
        v.forEach((p, i) => fill(c, ink, () => c.arc((i + .5) * step, h - r - (h - 2 * r) * p, r, 0, TURN)))
    },
    Mirror(c, w, h, v, ink) {
        const step = w / v.length
        v.forEach((p, i) => fill(c, ink, () => pill(c, i * step, h / 2 * (1 - p) - .5, step * .6, h * p + 1, step * .3)))
    },
    Meter(c, w, h, v, ink, track) {
        const step = w / v.length, rows = 12
        v.forEach((p, i) => {
            for (let k = 0; k < rows; ++k) {
                c.fillStyle = k < Math.round(p * rows) ? heat(k / rows) : track
                c.fillRect(i * step, h - (k + 1) * h / rows, step * .78, h / rows * .7)
            }
        })
    },
    Pixel(c, w, h, v, ink) {
        const step = w / v.length, rows = Math.max(4, Math.round(h / step * 2)), s = h / rows
        v.forEach((p, i) => {
            const high = Math.max(1, Math.round(p * rows)) * s
            const left = Math.round(i * step), long = Math.round((i + 1) * step) - left, top = Math.round(h - high)
            c.fillStyle = clear(ink, .38); c.fillRect(left, top, long, h - top)
            c.fillStyle = ink; c.fillRect(left, top, long, Math.round(s))
        })
    }
}

const DIALS = {
    Numbers(c, x, y, r, ink) {
        arc(c, x, y, r * .95, 0, TURN, r * .05, ink)
        c.fillStyle = ink; c.textAlign = "center"; c.textBaseline = "middle"
        c.font = "bold " + Math.max(1, Math.round(r * .23)) + "px sans-serif"
        for (let i = 1; i <= 12; ++i) c.fillText(String(i), x + r * .74 * Math.sin(TURN * i / 12), y - r * .74 * Math.cos(TURN * i / 12))
        return [ink, .46, .66, .055]
    },
    Station(c, x, y, r) {
        fill(c, "#f7f7f4", () => c.arc(x, y, r * .97, 0, TURN))
        arc(c, x, y, r * .95, 0, TURN, r * .05, "#8d9499")
        for (let i = 0; i < 60; ++i) ray(c, x, y, r, TURN * i / 60, i % 5 ? .82 : .7, .88, i % 5 ? .022 : .065, "#16191c")
        return ["#16191c", .56, .82, .09]
    },
    Glass(c, x, y, r, ink) {
        const face = c.createRadialGradient(x, y - r * .3, r * .1, x, y, r)
        face.addColorStop(0, "#fdfefe"); face.addColorStop(1, "#c3d3df")
        fill(c, face, () => c.arc(x, y, r * .96, 0, TURN))
        arc(c, x, y, r * .92, 0, TURN, r * .12, shade(c, 0, y - r, 0, y + r, [[0, "#5b6a77"], [.5, "#12181d"], [1, "#6f8291"]]))
        for (let i = 0; i < 12; ++i) ray(c, x, y, r, TURN * i / 12, i % 3 ? .74 : .66, .82, .035, "#26323b")
        fill(c, Qt.rgba(1, 1, 1, .35), () => { c.arc(x, y, r * .85, Math.PI, 0); c.quadraticCurveTo(x, y - r * .35, x - r * .85, y) })
        return ["#1c2a34", .46, .7, .05]
    },
    Minimal(c, x, y, r, ink, track) {
        for (let i = 0; i < 4; ++i) ray(c, x, y, r, TURN * i / 4, .86, .97, .035, ink)
        return [ink, .5, .82, .035]
    },
    Pixel(c, x, y, r, ink, track) {
        const s = r / 12
        for (let i = -12; i < 12; ++i) for (let j = -12; j < 12; ++j) {
            const far = Math.hypot(i + .5, j + .5)
            if (far > 12) continue
            c.fillStyle = far > 10.6 ? ink : track
            square(c, x, y, i, j, s)
        }
        c.fillStyle = ink
        for (const [i, j] of [[-1, -10], [-1, 8], [-10, -1], [8, -1]]) square(c, x, y, i, j, s, 2)
        return [ink, .42, .66, .1, s]
    }
}

function clock(c, x, y, r, style, stamp, ink, track) {
    const [hour, minute] = stamp.split(":").map(Number), hands = (DIALS[style] || ticks)(c, x, y, r, ink, track)
    const [color, short, long, width, size] = hands
    if (size) {
        // Hands made of squares.
        for (const [turn, far] of [[(hour % 12 + minute / 60) / 12, short], [minute / 60, long]])
            for (let k = 0; k <= far * 12; k += .5) {
                const i = Math.round(k * Math.sin(TURN * turn)), j = Math.round(-k * Math.cos(TURN * turn))
                c.fillStyle = color; square(c, x - size / 2, y - size / 2, i, j, size)
            }
        return
    }
    ray(c, x, y, r, TURN * (hour % 12 + minute / 60) / 12, -.1, short, width * 1.35, color)
    ray(c, x, y, r, TURN * minute / 60, -.1, long, width, color)
    fill(c, color, () => c.arc(x, y, r * width * 1.3, 0, TURN))
}

function ticks(c, x, y, r, ink, track) {
    arc(c, x, y, r * .95, 0, TURN, r * .04, track)
    for (let i = 0; i < 12; ++i) ray(c, x, y, r, TURN * i / 12, i % 3 ? .8 : .72, .88, i % 3 ? .03 : .05, ink)
    return [ink, .48, .72, .055]
}

function arcs(c, x, y, r, p, ink, track) {
    arc(c, x, y, r * .86, LEFT, SWEEP, r * .16, track, "round")
    arc(c, x, y, r * .86, LEFT, SWEEP * p, r * .16, ink, "round")
}

function columns(c, w, h, v, ink) {
    c.fillStyle = ink
    v.forEach((p, i) => c.fillRect(w * i / v.length, h - Math.max(1, h * p), w * .72 / v.length, Math.max(1, h * p)))
}

function paint(c, w, h, tag, stamp, plain) {
    const r = Math.min(w, h) / 2, style = tag.obj.style, p = tag.level / 100
    const track = style ? clear(tag.ink, .24) : plain  // suits every background
    c.reset()
    if (tag.kind === "Dial") clock(c, w / 2, h / 2, r, style, stamp, tag.ink, track)
    else if (tag.kind === "Gauge") (GAUGES[style] || arcs)(c, w / 2, h / 2, r, p, tag.ink, track)
    else if (tag.kind === "Bar") (BARS[style] || BARS.Flat)(c, w, h, p, tag.ink, track)
    else (CHARTS[style] || columns)(c, w, h, tag.series.split(",").map(v => Math.max(0, Math.min(100, Number(v) || 0)) / 100), tag.ink, track)
}
