// Sky: the vertical gradient behind everything, plus a soft haze at the horizon.
// The palette drifts slowly between a morning and a midday blue so the sky is never static.
const Sky = {
  // [top, horizon] colours as RGB triples for the two moods we blend between.
  morning: [[120, 180, 235], [255, 224, 190]],
  midday:  [[70, 150, 230],  [200, 235, 250]],

  /** Linear blend of two RGB triples, returned as a CSS colour string. */
  mix(a, b, k) {
    return `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * k)).join(',')})`;
  },

  /** Paint the sky into a W x H area. `time` is seconds since start. */
  draw(ctx, W, H, time) {
    const k = 0.5 + 0.5 * Math.sin(time * 0.05); // 0..1, a ~2 minute cycle
    const g = ctx.createLinearGradient(0, 0, 0, H * 0.78);
    g.addColorStop(0, this.mix(this.morning[0], this.midday[0], k));
    g.addColorStop(1, this.mix(this.morning[1], this.midday[1], k));
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, W, H);
  },
};
