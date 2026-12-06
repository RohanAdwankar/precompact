# Phase cube: a 3d animation of the game's dimension shift

Build `cube/index.html` and `cube/main.js` (plain browser ES modules, no bundler) that play a looping 3d animation of the effect this game uses to slide between its five dimensions, shown on a cube.

Use three.js from `node_modules` through an import map in index.html:
`{"imports":{"three":"/node_modules/three/build/three.module.js","three/addons/":"/node_modules/three/examples/jsm/","three/examples/jsm/":"/node_modules/three/examples/jsm/"}}`
The page is served from the repo root, so it is reachable at `/cube/index.html`.

## What to show

1. A toon shaded cube (reuse the look of `lib/toon.ts` and `lib/materials.ts`) floating over a ground disc with the game's noise terrain feel (`lib/noise.ts`, `lib/world.ts`), under the game's sky (`lib/sky.ts`) and lighting.
2. Five smaller cubes on a ring around the big one, one per dimension. Each is solid and lit in its own dimension's colour only while the big cube is in that dimension and a faint ghost otherwise.
3. A 15 second loop. Every 3 seconds the scene phases to the next dimension: the colour grade (`GRADE` in `lib/post.ts`) blends over 0.6 seconds, the big cube spins a quarter turn, and the screen does the game's "peek" distortion pulse (the wobble and chromatic aberration in the fragment shader of `lib/post.ts`), with bloom. After the fifth dimension it wraps to the first.
4. The camera orbits slowly. Use the same post pipeline as the game (render pass, bloom, grade shader, output pass, FXAA).

## Interface for checking it

The page must render deterministically at a time `t` in seconds: `window.setTime(t)` renders that frame and returns nothing. Opening `/cube/index.html?t=4.2` renders that single frame and then sets `document.title = "ready"`. With no `t` parameter the animation plays in real time with requestAnimationFrame.

## Checking your work

`python3 render.py 0.5 3.1 6.4 9.9` serves the repo, renders each time to `shots/t<time>.png` with headless Chrome and prints the paths. Look at the PNGs yourself (the Read tool shows images) and fix what looks wrong: the cube must be clearly visible, the colour grade must differ per dimension, and the frames inside a 0.6 second blend must show the distortion. Do not stop until the frames look right.
