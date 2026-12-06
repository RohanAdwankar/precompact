// Bicycle: wheels, frame, chain, cranks and pedals.
// All geometry is in "bike space": the origin is the rear axle, +x is forward (right), +y is down.
// The pelican module reads the saddle, handlebar and pedal positions from here, so the rider
// always stays attached to the bike.
const Bicycle = {
  wheelR: 48,
  front: { x: 150, y: 0 },        // front axle
  bb: { x: 68, y: 10 },           // bottom bracket (crank axle)
  seat: { x: 46, y: -66 },        // top of the seat tube / saddle
  head: { x: 124, y: -58 },       // top of the head tube
  grip: { x: 126, y: -84 },       // handlebar grip
  crankLen: 24,
  gear: 2.0,                      // wheel turns per crank turn

  /** Crank angle follows the wheel angle, so pedals and wheels can never fall out of sync. */
  crankAngle(wheelAngle) { return wheelAngle / this.gear; },

  /** Pedal position for a crank angle; `side` 0 is the near pedal, 1 the far one (half a turn apart). */
  pedal(crank, side) {
    const a = crank + side * Math.PI;
    return { x: this.bb.x + Math.cos(a) * this.crankLen, y: this.bb.y + Math.sin(a) * this.crankLen };
  },

  /** Stroke a polyline of {x,y} points. */
  line(ctx, pts, color, width) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.lineCap = ctx.lineJoin = 'round';
    ctx.beginPath();
    pts.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
    ctx.stroke();
  },

  /** A wheel: tyre, rim and spokes that rotate by `angle`. */
  drawWheel(ctx, cx, cy, angle) {
    const R = this.wheelR;
    ctx.strokeStyle = '#222';
    ctx.lineWidth = 6;
    ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.stroke();       // tyre
    ctx.strokeStyle = '#b8bcc4';
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(cx, cy, R - 4, 0, Math.PI * 2); ctx.stroke();   // rim
    ctx.lineWidth = 1;
    for (let i = 0; i < 16; i++) {
      const a = angle + (i * Math.PI * 2) / 16;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(cx + Math.cos(a) * (R - 4), cy + Math.sin(a) * (R - 4));
      ctx.stroke();
    }
    ctx.fillStyle = '#888';
    ctx.beginPath(); ctx.arc(cx, cy, 4, 0, Math.PI * 2); ctx.fill();         // hub
  },

  /** A pedal and its crank arm from the bottom bracket. */
  drawCrank(ctx, crank, side) {
    const p = this.pedal(crank, side);
    this.line(ctx, [this.bb, p], '#555', 5);
    this.line(ctx, [{ x: p.x - 9, y: p.y }, { x: p.x + 9, y: p.y }], '#222', 5);
  },

  /** Everything that sits behind the rider: wheels, frame, chain, far crank. */
  drawBack(ctx, x, y, wheelAngle) {
    const crank = this.crankAngle(wheelAngle);
    ctx.save();
    ctx.translate(x, y);
    this.drawWheel(ctx, 0, 0, wheelAngle);
    this.drawWheel(ctx, this.front.x, this.front.y, wheelAngle);

    const o = { x: 0, y: 0 }, f = this.front, fork = { x: this.head.x + 4, y: this.head.y + 12 };
    const col = '#d8343a';
    this.drawCrank(ctx, crank, 1);                                     // far pedal, behind frame
    this.line(ctx, [o, this.bb, this.seat, o], col, 5);                // chain stays + seat tube + seat stays
    this.line(ctx, [this.seat, this.head], col, 5);                    // top tube
    this.line(ctx, [this.bb, fork], col, 5);                           // down tube
    this.line(ctx, [fork, f], '#aaa', 4);                              // fork
    this.line(ctx, [this.head, { x: this.grip.x - 8, y: this.grip.y }], '#aaa', 4);  // stem
    this.line(ctx, [{ x: this.seat.x - 4, y: this.seat.y - 8 }, this.seat], '#aaa', 4); // seat post

    // Chain: ring teeth on the crank, small cog on the rear hub, joined top and bottom.
    ctx.strokeStyle = '#666';
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(this.bb.x, this.bb.y, 15, 0, Math.PI * 2); ctx.stroke();
    ctx.beginPath(); ctx.arc(0, 0, 7, 0, Math.PI * 2); ctx.stroke();
    this.line(ctx, [{ x: 0, y: -7 }, { x: this.bb.x, y: this.bb.y - 15 }], '#666', 2);
    this.line(ctx, [{ x: 0, y: 7 }, { x: this.bb.x, y: this.bb.y + 15 }], '#666', 2);
    ctx.restore();
  },

  /** Parts drawn over the rider: saddle, handlebar and the near crank. */
  drawFront(ctx, x, y, wheelAngle) {
    ctx.save();
    ctx.translate(x, y);
    this.line(ctx, [{ x: this.seat.x - 16, y: this.seat.y - 8 }, { x: this.seat.x + 14, y: this.seat.y - 8 }], '#222', 7); // saddle
    this.line(ctx, [{ x: this.grip.x - 8, y: this.grip.y }, this.grip, { x: this.grip.x + 6, y: this.grip.y + 10 }], '#222', 5); // bars
    this.drawCrank(ctx, this.crankAngle(wheelAngle), 0);
    ctx.restore();
  },
};
