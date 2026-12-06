// Scenery: sun, clouds, two hill ranges and trees, each scrolling at its own speed.
// Parallax rule: a layer's screen offset = distance travelled * its factor, so far things
// (small factor) crawl and near things (factor close to the road's 1.0) rush past.
const Scenery = {
  // Parallax factors, relative to the road which moves 1:1 with the bicycle.
  speed: { clouds: 0.04, farHills: 0.12, nearHills: 0.28, trees: 0.6 },

  /** Deterministic pseudo-random number in [0,1) from an integer, so layers are stable per cell. */
  hash(n) {
    const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
    return x - Math.floor(x);
  },

  /** The sun: a glow, slowly rotating rays and a disc. It does not scroll, only breathes. */
  drawSun(ctx, time) {
    const x = 770, y = 105, r = 44;
    const glow = ctx.createRadialGradient(x, y, r * 0.5, x, y, r * 4);
    glow.addColorStop(0, 'rgba(255,240,170,0.85)');
    glow.addColorStop(1, 'rgba(255,240,170,0)');
    ctx.fillStyle = glow;
    ctx.fillRect(x - r * 4, y - r * 4, r * 8, r * 8);

    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(time * 0.1);
    ctx.strokeStyle = 'rgba(255,230,120,0.7)';
    ctx.lineWidth = 5;
    ctx.lineCap = 'round';
    for (let i = 0; i < 14; i++) {
      ctx.rotate((Math.PI * 2) / 14);
      ctx.beginPath();
      ctx.moveTo(r + 10, 0);
      ctx.lineTo(r + 22 + 5 * Math.sin(time * 2 + i), 0);
      ctx.stroke();
    }
    ctx.restore();

    ctx.fillStyle = '#ffe36a';
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  },

  /** Puffy clouds placed on a coarse grid; they also drift on their own with time. */
  drawClouds(ctx, W, distance, time) {
    const cell = 330;
    const off = distance * this.speed.clouds + time * 9;
    const first = Math.floor(off / cell) - 1;
    ctx.fillStyle = 'rgba(255,255,255,0.92)';
    for (let i = first; i * cell - off < W + cell; i++) {
      const x = i * cell - off + this.hash(i) * 160;
      const y = 40 + this.hash(i + 50) * 120;
      const s = 0.7 + this.hash(i + 99) * 0.8;
      ctx.beginPath();
      // Five overlapping circles make one cloud with a flat bottom.
      for (const [dx, dy, r] of [[0, 0, 24], [26, -12, 30], [58, -2, 26], [84, 6, 18], [-24, 8, 16]]) {
        ctx.moveTo(x + dx * s + r * s, y + dy * s);
        ctx.arc(x + dx * s, y + dy * s, r * s, 0, Math.PI * 2);
      }
      ctx.fill();
    }
  },

  /** A rolling hill silhouette made from three summed sines, filled down to `bottom`. */
  drawHills(ctx, W, bottom, offset, { base, amp, freq, phase, color }) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.moveTo(0, bottom);
    for (let x = 0; x <= W; x += 6) {
      const u = (x + offset) * freq + phase;
      const y = base - amp * (0.6 * Math.sin(u) + 0.3 * Math.sin(u * 2.3 + 1.7) + 0.1 * Math.sin(u * 5.1));
      ctx.lineTo(x, y);
    }
    ctx.lineTo(W, bottom);
    ctx.closePath();
    ctx.fill();
  },

  /** A round-topped or pine tree whose trunk base sits at (x, y). */
  drawTree(ctx, x, y, size, kind) {
    ctx.fillStyle = '#6b4a2f';
    ctx.fillRect(x - 4 * size, y - 30 * size, 8 * size, 30 * size);
    if (kind < 0.5) {            // round tree
      ctx.fillStyle = '#4f9a4a';
      ctx.beginPath();
      ctx.arc(x, y - 52 * size, 28 * size, 0, Math.PI * 2);
      ctx.arc(x - 16 * size, y - 40 * size, 18 * size, 0, Math.PI * 2);
      ctx.arc(x + 16 * size, y - 40 * size, 18 * size, 0, Math.PI * 2);
      ctx.fill();
    } else {                     // pine: three stacked triangles
      ctx.fillStyle = '#2f7a4f';
      for (let t = 0; t < 3; t++) {
        const w = (30 - t * 6) * size, top = y - (46 + t * 24) * size, bot = y - (14 + t * 22) * size;
        ctx.beginPath();
        ctx.moveTo(x, top);
        ctx.lineTo(x + w, bot);
        ctx.lineTo(x - w, bot);
        ctx.closePath();
        ctx.fill();
      }
    }
  },

  /** Trees placed on a grid (with jitter and gaps) standing on the grass line `groundY`. */
  drawTrees(ctx, W, groundY, distance) {
    const cell = 190;
    const off = distance * this.speed.trees;
    const first = Math.floor(off / cell) - 1;
    for (let i = first; i * cell - off < W + cell; i++) {
      if (this.hash(i + 7) < 0.3) continue; // leave some gaps
      const x = i * cell - off + this.hash(i + 13) * 90;
      this.drawTree(ctx, x, groundY + this.hash(i + 21) * 10, 0.8 + this.hash(i + 31) * 0.6, this.hash(i + 41));
    }
  },

  /** Draw every background layer back to front. `groundY` is where grass meets the road. */
  draw(ctx, W, groundY, distance, time) {
    this.drawSun(ctx, time);
    this.drawClouds(ctx, W, distance, time);
    this.drawHills(ctx, W, groundY, distance * this.speed.farHills,
      { base: groundY - 120, amp: 60, freq: 0.004, phase: 2, color: '#9cc4b4' });
    this.drawHills(ctx, W, groundY, distance * this.speed.nearHills,
      { base: groundY - 55, amp: 45, freq: 0.007, phase: 5, color: '#6fae6a' });
    ctx.fillStyle = '#5da05a';                       // grass strip under the trees
    ctx.fillRect(0, groundY, W, 40);
    this.drawTrees(ctx, W, groundY + 10, distance);
  },
};
