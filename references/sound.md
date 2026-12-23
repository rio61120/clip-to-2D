# Step 6b · Sound effects

The final video has funny sound effects and nothing else, unless the owner asks for the clip's own sound underneath (`render --sound`, [render](render.md)). Sound effects come only from `assets/sfx/` (19 CC0 one-shots; `manifest.json` gives the use and length of each, `LICENSES.md` the credits).

`$C2D retarget JOB` prints the **beats** of each shot (frame: who does what). Place sounds on them in `shot.json`:

```json
"sfx": [
  {"sound": "boing-short", "at": 70, "gain": -8, "reason": "P1 nods"},
  {"sound": "rimshot", "at": 403, "gain": -4, "reason": "closes the joke"}
]
```

`at` is the frame of the shot where the sound starts, `gain` is −30…0 dB (−6 when left out). `null` means undecided (retarget warns); `[]` is a shot that is silent on purpose.

## Choosing

1. **A sound needs something on screen that makes it.** Hit, touch, nod, wink, fall, a face changing. No visible cause, no sound.
2. **Few.** About one every 2–4 seconds, and leave the quiet before the punchline. Two starts within 8 frames blur into one (render warns).
3. **On the frame of the hit**, not of the wind-up: for a touch the first frame of contact, for a fall the whistle on the way down and the splat on landing.
4. **Small action, small sound.** Nods and winks −10…−7, hits and falls −6…−3, one closing sting −6…−3. Quieter than this is lost on a phone. With `--sound` place fewer: the clip already has voice or music.
5. **Do not wear one out.** The same sound at most three times in a clip; of a double nod only the first gets one.
6. **Long ones need room:** `sad-trombone` and `dun-dun-dun` last 5 s, `crickets` 3 s. The video fades out over its last quarter second, so start a closing sting early enough to finish.

| On screen | Sound |
|---|---|
| nod, small start, head bounce | `boing-short` |
| jump, spring up, thrown back | `cartoon-boing` |
| wink, tiptoe, a cute poke | `squeaky-toy` |
| hit or tap on the head | `cartoon-bonk` |
| slip or fall, then landing | `cartoon-fall` or `swanee-down`, then `cartoon-splat` |
| eye roll, dizzy | `dizzy-take` |
| brows up, lifted, a bright idea | `swanee-up` |
| pinch, squeeze, silly act | `bike-honk`, `clown-horn` |
| caught out, scared | `cartoon-gulp` |
| sudden stop | `record-scratch` |
| awkward silence | `crickets` |
| reveal · success · failure · joke lands | `dun-dun-dun` · `tada` · `sad-trombone` · `rimshot` |

Changing only `sfx` does not draw the shot again: rerun `direct`, `render` (it only mixes and joins again) and `review`.
