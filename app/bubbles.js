// Draws a letter out of bubbles, like the L in Lysley's logo. Every script gets its own letter.
//
//   pack(letter, font)   where the bubbles of a letter go. Always the same for the same letter
//   new Bubbles(canvas)  shows a letter, turns one into another, makes room for the mouse, and fills up with colour

const SIZE = 440        // the letter is packed on a square of so many pixels, and drawn at any size
const MARGIN = 14
const packed = new Map()

export function pack(letter, font) {
  const name = `${letter} ${font}`
  if (!packed.has(name)) packed.set(name, document.fonts.load(`800 100px ${font}`, letter).catch(() => {}).then(() => fit(letter, font)))
  return packed.get(name)
}

function fit(letter, font) {
  const inside = depths(letter, font)
  const widest = inside.reduce((most, depth) => Math.max(most, depth), 0)
  const random = dice(letter)
  const spots = []
  inside.forEach((depth, spot) => { if (depth > 2) spots.push(spot) })
  const bubbles = []
  // The big bubbles come first. The small ones go where there is still room, and make the edges clear
  for (let r = Math.min(widest * 0.72, 23); r >= 2.6; r *= 0.9) {
    for (let tries = 0; tries < 900; tries++) {
      const spot = spots[Math.floor(random() * spots.length)]
      const x = spot % SIZE, y = Math.floor(spot / SIZE)
      if (inside[spot] < r * 0.86) continue
      if (bubbles.every(one => (one.x - x) ** 2 + (one.y - y) ** 2 > (one.r + r + 1.9) ** 2)) bubbles.push({ x, y, r })
    }
  }
  return bubbles.map(({ x, y, r }) => ({ x: x / SIZE, y: y / SIZE, r: r / SIZE }))
}

// For every pixel of the letter, how far it is from the edge. Two passes over the picture are enough
function depths(letter, font) {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = SIZE
  const pen = canvas.getContext('2d', { willReadFrequently: true })
  pen.font = `800 200px ${font}`
  const box = pen.measureText(letter)
  const width = box.actualBoundingBoxLeft + box.actualBoundingBoxRight, height = box.actualBoundingBoxAscent + box.actualBoundingBoxDescent
  const scale = (SIZE - 2 * MARGIN) / Math.max(width, height)
  pen.translate(SIZE / 2, SIZE / 2)
  pen.scale(scale, scale)
  pen.fillText(letter, box.actualBoundingBoxLeft - width / 2, box.actualBoundingBoxAscent - height / 2)
  const picture = pen.getImageData(0, 0, SIZE, SIZE).data
  const depth = new Float32Array(SIZE * SIZE)
  for (let i = 0; i < depth.length; i++) depth[i] = picture[i * 4 + 3] > 127 ? 1e4 : 0
  const look = (i, neighbours) => { for (const [by, far] of neighbours) depth[i] = Math.min(depth[i], depth[i + by] + far) }
  for (let y = 1; y < SIZE - 1; y++) for (let x = 1; x < SIZE - 1; x++) look(y * SIZE + x, [[-1, 1], [-SIZE, 1], [-SIZE - 1, 1.414], [-SIZE + 1, 1.414]])
  for (let y = SIZE - 2; y; y--) for (let x = SIZE - 2; x; x--) look(y * SIZE + x, [[1, 1], [SIZE, 1], [SIZE + 1, 1.414], [SIZE - 1, 1.414]])
  return depth
}

// The same numbers for the same letter each time, so that a letter looks the same everywhere
function dice(text) {
  let seed = [...text].reduce((sum, sign) => Math.imul(sum ^ sign.codePointAt(0), 16777619), 2166136261)
  return () => {
    seed = seed + 0x6D2B79F5 | 0
    let n = Math.imul(seed ^ seed >>> 15, 1 | seed)
    n = n + Math.imul(n ^ n >>> 7, 61 | n) ^ n
    return ((n ^ n >>> 14) >>> 0) / 4294967296
  }
}

const calm = matchMedia('(prefers-reduced-motion: reduce)')

export class Bubbles {
  // colour, full: names of CSS colours. A bubble has the first one, and the second one once it is full
  constructor(canvas, { colour = '--letter', full = '--full', some = 0 } = {}) {
    Object.assign(this, { canvas, colour, full, some, all: [], share: 0, mouse: null, moving: false, last: 0 })
    this.pen = canvas.getContext('2d')
    new ResizeObserver(() => this.measure()).observe(canvas)
    const room = canvas.closest('[data-room]') || canvas
    room.addEventListener('pointermove', event => {
      if (event.pointerType === 'touch' || calm.matches) return
      const box = canvas.getBoundingClientRect(), side = Math.min(box.width, box.height)
      this.mouse = { x: (event.clientX - box.left - box.width / 2) / side + 0.5, y: (event.clientY - box.top - box.height / 2) / side + 0.5 }
      this.wake()
    })
    room.addEventListener('pointerleave', () => { this.mouse = null; this.wake() })
  }

  measure() {
    const box = this.canvas.getBoundingClientRect(), sharp = Math.min(devicePixelRatio || 1, 2.5)
    this.canvas.width = Math.round(this.canvas.clientWidth * sharp)
    this.canvas.height = Math.round(this.canvas.clientHeight * sharp)
    const style = getComputedStyle(this.canvas)
    this.paint = [style.getPropertyValue(this.colour), style.getPropertyValue(this.full)]
    if (box.width) this.draw()
  }

  // Turn into these bubbles. Each one takes the nearest old bubble, so that the letter flows and doesn't blink
  show(bubbles, { at_once = false } = {}) {
    const old = [...this.all]
    const next = [...bubbles].sort((a, b) => b.r - a.r).map((goal, number) => {
      let best = -1, near = Infinity
      old.forEach((one, i) => { const far = (one.x - goal.x) ** 2 + (one.y - goal.y) ** 2; if (far < near) [best, near] = [i, far] })
      const one = best < 0 ? { x: goal.x, y: goal.y, r: 0, vx: 0, vy: 0, vr: 0, in: 0, vin: 0 } : old.splice(best, 1)[0]
      return Object.assign(one, { goal, wait: at_once ? 0 : goal.x * 0.16 + goal.y * 0.1 + (number % 7) * 0.012, leaving: false })
    })
    old.forEach(one => Object.assign(one, { goal: { x: one.x, y: one.y, r: 0 }, wait: 0, leaving: true }))
    this.all = [...next, ...old]
    this.order = [...next].sort((a, b) => (b.goal.y - a.goal.y) || (a.goal.x - b.goal.x))
    this.fill(this.share, at_once)
  }

  // How much of the letter is full, from 0 to 1. It fills up from the bottom
  fill(share, at_once = false) {
    this.share = share
    this.order?.forEach((one, i) => { one.fullness = this.some ? +(i % Math.round(1 / this.some) === 5) : +(i < Math.round(share * this.order.length)) })
    if (at_once || calm.matches) {
      this.all = this.all.filter(one => !one.leaving)
      this.all.forEach(one => Object.assign(one, { ...one.goal, in: one.fullness, vx: 0, vy: 0, vr: 0, vin: 0, wait: 0 }))
      this.measure()
    } else this.wake()
  }

  wake() {
    if (this.moving) return
    this.moving = true
    this.last = performance.now()
    requestAnimationFrame(now => this.step(now))
  }

  step(now) {
    // On a slow computer, more time passes between two pictures. Then we count in several small steps, so that nothing becomes slower or jumps
    const passed = Math.min((now - this.last) / 1000, 0.3), parts = Math.max(1, Math.ceil(passed * 60))
    this.last = now
    let busy = false
    for (let part = 0; part < parts; part++) busy = this.move(passed / parts)
    this.all = this.all.filter(one => !(one.leaving && one.r < 5e-4))
    this.draw()
    if (busy && this.canvas.isConnected) requestAnimationFrame(later => this.step(later))
    else this.moving = false
  }

  // Every bubble hangs on a spring that pulls it to its place. True as long as something still moves
  move(time) {
    let busy = false
    for (const one of this.all) {
      if (one.wait > 0) { one.wait -= time; busy = true; continue }
      let { x, y, r } = one.goal
      if (this.mouse) {
        const dx = x - this.mouse.x, dy = y - this.mouse.y, far = Math.hypot(dx, dy) || 1e-3, reach = 0.17
        if (far < reach) { const push = (1 - far / reach) ** 2 * 0.085; x += dx / far * push; y += dy / far * push }
      }
      const pull = (at, speed, to, strong, soft) => { const v = speed + ((to - at) * strong - speed * soft) * time; return [at + v * time, v] }
      ;[one.x, one.vx] = pull(one.x, one.vx, x, 120, 15)
      ;[one.y, one.vy] = pull(one.y, one.vy, y, 120, 15)
      ;[one.r, one.vr] = pull(one.r, one.vr, r, 150, 16)
      ;[one.in, one.vin] = pull(one.in, one.vin, one.leaving ? 0 : one.fullness, 110, 14)
      busy ||= Math.abs(one.x - x) + Math.abs(one.y - y) + Math.abs(one.r - r) + Math.abs(one.vx) + Math.abs(one.vy) > 4e-4 || Math.abs(one.in - one.fullness) > 4e-3
    }
    return busy
  }

  draw() {
    const { pen, canvas: { width, height } } = this, side = Math.min(width, height)
    pen.clearRect(0, 0, width, height)
    const left = (width - side) / 2, top = (height - side) / 2
    const circles = (paint, size) => {
      pen.fillStyle = paint
      pen.beginPath()
      for (const one of this.all) {
        const r = Math.max(size(one), 0) * side
        if (r < 0.2) continue
        const x = left + one.x * side, y = top + one.y * side
        pen.moveTo(x + r, y)
        pen.arc(x, y, r, 0, Math.PI * 2)
      }
      pen.fill()
    }
    circles(this.paint?.[0], one => one.r)
    circles(this.paint?.[1], one => one.r * Math.min(one.in, 1))
  }
}
