// Pelican: a rider drawn in bike space (same coordinates as bicycle.js).
// Legs and wing are solved with two-bone inverse kinematics, so the feet always land on the
// pedals and the wing always reaches the handlebar while the cranks turn.
const Pelican = {
  hip: { x: 46, y: -76 },
  shoulder: { x: 60, y: -122 },
  thigh: 56, shin: 58,            // leg bone lengths
  upper: 40, fore: 44,            // wing bone lengths

  /**
   * Two-bone IK: find the joint between points a and b for bones l1, l2.
   * `bend` (+1/-1) picks which side of the a-b line the joint bulges to.
   */
  joint(a, b, l1, l2, bend) {
    let dx = b.x - a.x, dy = b.y - a.y;
    const d = Math.min(Math.max(Math.hypot(dx, dy), Math.abs(l1 - l2) + 0.01), l1 + l2 - 0.01);
    const ux = dx / Math.hypot(dx, dy), uy = dy / Math.hypot(dx, dy);
    const along = (l1 * l1 - l2 * l2 + d * d) / (2 * d);
    const h = Math.sqrt(Math.max(l1 * l1 - along * along, 0));
    return { x: a.x + ux * along - uy * h * bend, y: a.y + uy * along + ux * h * bend };
  },

  /** Stroke a polyline with a dark outline underneath for a cartoon look. */
  limb(ctx, pts, color, width, outline = '#8a8f99') {
    Bicycle.line(ctx, pts, outline, width + 3);
    Bicycle.line(ctx, pts, color, width);
  },

  /** One leg: hip to knee to the pedal, ending in a flat webbed foot. */
  drawLeg(ctx, pedal) {
    const knee = this.joint(this.hip, pedal, this.thigh, this.shin, -1); // knee bulges forward
    this.limb(ctx, [this.hip, knee, pedal], '#f0a030', 7, '#c27a10');
    ctx.fillStyle = '#f0a030';
    ctx.strokeStyle = '#c27a10';
    ctx.lineWidth = 1.5;
    ctx.beginPath();                        // webbed foot: triangle pointing forward
    ctx.moveTo(pedal.x - 4, pedal.y - 3);
    ctx.lineTo(pedal.x + 22, pedal.y + 1);
    ctx.lineTo(pedal.x - 2, pedal.y + 5);
    ctx.closePath();
    ctx.fill(); ctx.stroke();
  },

  /** The wing as an arm: shoulder to elbow to the handlebar grip, with a dark feathered tip. */
  drawWing(ctx, bob) {
    const sh = { x: this.shoulder.x, y: this.shoulder.y + bob };
    const elbow = this.joint(sh, Bicycle.grip, this.upper, this.fore, 1); // elbow bulges downward
    this.limb(ctx, [sh, elbow, Bicycle.grip], '#fafafa', 15);
    this.limb(ctx, [elbow, Bicycle.grip], '#4a4f5a', 9, '#4a4f5a');         // flight feathers
  },

  /** Draw the whole pelican. `crank` is the crank angle; it drives pedalling and head bobbing. */
  draw(ctx, x, y, crank) {
    const bob = Math.sin(crank * 2) * 2;          // body bounces twice per pedal revolution
    const headBob = Math.sin(crank * 2 - 0.8) * 3;
    ctx.save();
    ctx.translate(x, y);

    this.drawLeg(ctx, Bicycle.pedal(crank, 1));   // far leg first

    // Tail feathers, then body.
    ctx.fillStyle = '#e9ebef';
    ctx.strokeStyle = '#8a8f99';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(14, -98 + bob); ctx.lineTo(-24, -84 + bob); ctx.lineTo(10, -76 + bob);
    ctx.closePath(); ctx.fill(); ctx.stroke();

    ctx.fillStyle = '#fafafa';
    ctx.beginPath();
    ctx.ellipse(44, -104 + bob, 44, 29, -0.2, 0, Math.PI * 2);
    ctx.fill(); ctx.stroke();

    // Neck: an S-curve from the chest up to the head, swaying with the pedalling.
    const head = { x: 100 + headBob, y: -170 + bob };
    this.neck(ctx, head, bob);
    this.drawHead(ctx, head);

    this.drawLeg(ctx, Bicycle.pedal(crank, 0));   // near leg over the body
    this.drawWing(ctx, bob);
    ctx.restore();
  },

  /** Neck: bezier with a double stroke (outline then fill). */
  neck(ctx, head, bob) {
    for (const [w, c] of [[17, '#8a8f99'], [13, '#fafafa']]) {
      ctx.strokeStyle = c;
      ctx.lineWidth = w;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(78, -118 + bob);
      ctx.bezierCurveTo(112, -120 + bob, 64, -150 + bob, head.x - 2, head.y + 6);
      ctx.stroke();
    }
  },

  /** Head with the huge beak: orange upper bill with a hooked tip and a sagging pouch. */
  drawHead(ctx, h) {
    // Pouch under the beak.
    ctx.fillStyle = '#f2b468';
    ctx.strokeStyle = '#c27a10';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(h.x + 10, h.y + 6);
    ctx.quadraticCurveTo(h.x + 44, h.y + 44, h.x + 78, h.y + 14);
    ctx.lineTo(h.x + 10, h.y + 6);
    ctx.fill(); ctx.stroke();

    // Head.
    ctx.fillStyle = '#fafafa';
    ctx.strokeStyle = '#8a8f99';
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(h.x, h.y, 14, 0, Math.PI * 2); ctx.fill(); ctx.stroke();

    // Upper bill, long and flat with a hook at the tip.
    ctx.fillStyle = '#f5cf55';
    ctx.strokeStyle = '#c27a10';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(h.x + 6, h.y - 8);
    ctx.lineTo(h.x + 76, h.y + 3);
    ctx.quadraticCurveTo(h.x + 84, h.y + 6, h.x + 80, h.y + 12);
    ctx.lineTo(h.x + 8, h.y + 6);
    ctx.closePath();
    ctx.fill(); ctx.stroke();

    // Eye with a highlight, and a small crest tuft.
    ctx.fillStyle = '#111';
    ctx.beginPath(); ctx.arc(h.x + 5, h.y - 4, 3.2, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#fff';
    ctx.beginPath(); ctx.arc(h.x + 6, h.y - 5, 1, 0, Math.PI * 2); ctx.fill();
    Bicycle.line(ctx, [{ x: h.x - 8, y: h.y - 10 }, { x: h.x - 17, y: h.y - 20 }], '#8a8f99', 3);
  },
};
