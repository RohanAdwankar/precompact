# pelican on a bicycle

A canvas animation of a pelican pedalling a bicycle past scrolling scenery. No libraries and no build step: open `index.html` in a browser.

## structure

```
index.html     page and canvas; loads the scripts in order
js/sky.js      sky gradient that slowly shifts between morning and midday blues
js/scenery.js  sun, clouds, far hills, near hills and trees
js/road.js     asphalt, kerb, dashed centre line and roadside posts
js/bicycle.js  wheels, frame, chain, cranks and pedals, plus the attachment points the rider uses
js/pelican.js  the rider: body, neck, beak, legs and wing
js/main.js     canvas setup, the clock and the animation loop (loaded last)
```

Each module is a classic script that declares one global object (`Sky`, `Scenery`, `Road`, `Bicycle`, `Pelican`). ES modules are avoided on purpose because browsers block them on `file://`, which would break opening `index.html` directly.

## how it moves

`main.js` advances one number, `distance`, and everything else derives from it.

- Wheels: `wheelAngle = distance / wheelRadius`, which is rolling without slipping.
- Pedals: the crank angle is `wheelAngle / gear`, so cranks and wheels cannot drift out of sync.
- Legs: two-bone inverse kinematics puts each foot on its pedal and bends the knee forward. The wing uses the same solver to reach the handlebar grip.
- Scenery parallax: each layer scrolls by `distance * factor`. Clouds 0.04, far hills 0.12, near hills 0.28, trees 0.6, road and posts 1.0. Smaller factors read as farther away.
- Clouds also drift with time, and the pelican bobs twice per pedal revolution.

The drawing area is 960x540 and is scaled and letterboxed to fit the window, with the bitmap sized for the device pixel ratio.

## drawing order

sky, scenery (sun, clouds, hills, trees), road, bicycle back (wheels, frame, far pedal), pelican, bicycle front (saddle, handlebar, near pedal).
