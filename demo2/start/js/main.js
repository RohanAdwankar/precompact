// Main: owns the canvas, the clock and the animation loop. It advances one number, the distance
// travelled, and every other module derives its motion from that, so wheels, pedals and
// scenery stay in step.
const WIDTH = 960, HEIGHT = 540;       // logical drawing size; scaled to fit the window
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');

const CRUISE_SPEED = 300;              // px/s of road at full speed
const BIKE_X = 300;                    // rear axle screen x
let distance = 0, speed = 0, time = 0, last = performance.now();

/** Match the canvas bitmap to the window (crisp on HiDPI) and letterbox the logical area. */
function resize() {
  const dpr = window.devicePixelRatio || 1;
  canvas.width = canvas.clientWidth * dpr;
  canvas.height = canvas.clientHeight * dpr;
}
window.addEventListener('resize', resize);
resize();

/** Draw one frame at the current state. */
function render() {
  const scale = Math.min(canvas.width / WIDTH, canvas.height / HEIGHT);
  ctx.setTransform(scale, 0, 0, scale, (canvas.width - WIDTH * scale) / 2, (canvas.height - HEIGHT * scale) / 2);
  ctx.save();
  ctx.beginPath(); ctx.rect(0, 0, WIDTH, HEIGHT); ctx.clip();   // clip the letterbox bars

  const wheelAngle = distance / Bicycle.wheelR;                  // rolling without slipping
  const bikeY = Road.contactY - Bicycle.wheelR;
  const crank = Bicycle.crankAngle(wheelAngle);

  Sky.draw(ctx, WIDTH, HEIGHT, time);
  Scenery.draw(ctx, WIDTH, Road.top - 4, distance, time);
  Road.draw(ctx, WIDTH, HEIGHT, distance);
  Bicycle.drawBack(ctx, BIKE_X, bikeY, wheelAngle);
  Pelican.draw(ctx, BIKE_X, bikeY, crank);
  Bicycle.drawFront(ctx, BIKE_X, bikeY, wheelAngle);
  ctx.restore();
}

/** requestAnimationFrame loop: dt is clamped so a background tab does not cause a jump. */
function frame(now) {
  const dt = Math.min((now - last) / 1000, 0.05);
  last = now;
  time += dt;
  speed += (CRUISE_SPEED - speed) * Math.min(dt * 1.5, 1);        // ease up to cruising speed
  distance += speed * dt;
  render();
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
