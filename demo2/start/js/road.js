// Road: grass verge, asphalt, kerb, dashed centre line and roadside posts.
// Everything here scrolls at factor 1.0, i.e. exactly as fast as the bicycle travels.
const Road = {
  top: 440,        // y where the asphalt starts
  contactY: 492,   // y where the wheels touch the ground (middle of the lane)

  /** Paint the road from `top` down to the bottom of the canvas. */
  draw(ctx, W, H, distance) {
    ctx.fillStyle = '#4a4f57';                // asphalt
    ctx.fillRect(0, this.top, W, H - this.top);
    ctx.fillStyle = '#d9d9d2';                // kerb on the far edge
    ctx.fillRect(0, this.top, W, 5);

    // Dashed centre line. The pattern repeats every `period` px; shifting by distance scrolls it.
    const dash = 64, period = 120, y = this.contactY + 36;
    ctx.fillStyle = '#f2f2e6';
    for (let x = -(distance % period); x < W; x += period) ctx.fillRect(x, y, dash, 6);

    // Roadside posts: they pass in front of the trees, giving a strong sense of speed.
    const gap = 240;
    ctx.fillStyle = '#e8e4d8';
    for (let x = -(distance % gap); x < W + gap; x += gap) {
      ctx.fillRect(x, this.top - 26, 6, 28);
      ctx.fillRect(x - 1, this.top - 26, 8, 4);
    }
  },
};
