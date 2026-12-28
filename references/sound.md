# Sound

## The clip's own sound

`final.mp4` carries the sound of the clip, at its own level and in step with the picture. This is the default and needs no flag:

1. `new` (intake) takes the sound out of the clip into `sound.flac`, counted from the same zero as the work copy, so frame N of the picture and N/30 s of the sound belong together. It warns when the clip has no sound track.
2. `render` puts it under the joined shots, exactly as long as the picture.
3. `review` stops when `final.mp4` does not have the sound the job asks for, and `compare.mp4` plays it.
4. `finish` exports `sound.flac` with the job, so a restored job still has it.

`$C2D render JOB --clip-sound off` leaves it out; the job remembers the choice until `--clip-sound on`. Neither draws a shot again.

- Never slide, stretch or cut the sound by hand: tracked movement keeps the clip's timing, which is why the two match. Someone restaged with `still` no longer moves on the clip's beats; tell the owner when that shows.
- Rights: when you hand over the video, say once that the music and voices in it belong to someone else, that TikTok or YouTube may mute or claim it, and that the owner is responsible for the right to post something made from the clip.

## The voices of a script

`voice` mixes `sound.flac` from the spoken lines, levelled for phones, over a faint hiss; `render` takes it as it is. How the lines are made: [voices](film.md#voices).

## Music and the air of a place

For a script. **The air comes by itself** from the [`when`](world.md#places) of the film or shot: birds on a fine day, crickets at night, wind before a storm, rain, and through a wall when the place is indoors. At the first shot of a storm there is lightning and a moment later its thunder. The music you choose, in `film.json`, for the whole film or for one shot (which then wins; `"none"` is silence):

```json
{"music": "tung-tang", "shots": [{"id": "S04", "music": "none"}, {"id": "S06", "air": "sizzle"}]}
```

| `music` | When |
|---|---|
| `tung-tang` | Everyday, bouncy: openings, chatter, bragging |
| `ren-ren` | On tiptoe: hiding something, a trick, about to be found out |
| `cuong-quit` | In a panic: chases, late for school, all goes wrong |
| `lang-xa` | Warm: something said from the heart, a gentle ending |
| `ngay-tet` | Tết, a feast, good news |

| `air` | Comes with `when` |
|---|---|
| `sparrows` | `ngay`, and when nothing is said |
| `cicadas` | `trua`: a hot summer noon |
| `night` | `dem` |
| `wind` | `giong` |
| `rain` | `mua`, also at night |
| `sizzle` | Only by hand: something is frying in the kitchen |

Write `air` only for something else than the hour gives, as in S06 above, or `"none"` where it must be dead quiet; that also takes the thunder away.

1. **One tune for a film**, two at most: the second where the mood turns. It goes on over the cuts.
2. **Cut it off for the punchline**: `"music": "none"` on the shot of the last blow, or of the awkward silence. It comes back in time by itself. This is worth more than any effect.
3. They dip under the voices by themselves. Louder or softer only when the owner asks: `"music_gain"` (−6 dB).
4. Only these tunes: they are ours (`assets/music/compose.py` plays them), so no platform claims them. Another piece only when the owner gives one with the right to use it. A new tune: write it in `PIECES`, run the script.

Changing them needs only `render` and `review`.

## Sound effects

For a clip only when the owner asks; for a script the few the approved storyboard names. They come only from `assets/sfx/` (free in monetised videos too; `manifest.json` gives the use and length of each, `LICENSES.md` the credits) and play over the clip's sound or the voices, which dips under each one and comes back.

In a script they stand in `sfx` of the shot in `film.json`, `at` a word like everything there. For a clip `$C2D retarget JOB` prints the **beats** of each shot (frame: who does what); place effects on them in `shot.json`:

```json
"sfx": [
  {"sound": "boing-short", "at": 70, "gain": -8, "reason": "P1 nods"},
  {"sound": "rimshot", "at": 403, "gain": -4, "reason": "closes the joke"}
]
```

`at` is the frame of the shot where the effect starts, `gain` is −30…0 dB (−6 when left out). No `sfx`, no effects.

### Choosing

1. **A sound needs something on screen that makes it.** Hit, touch, nod, wink, fall, a face changing. No visible cause, no sound; but somebody may hear what happens outside, and look that way.
2. **Few.** About one every 2–4 seconds, and leave the quiet before the punchline. Two starts within 8 frames blur into one (render warns).
3. **On the frame of the hit**, not of the wind-up: for a touch the first frame of contact, for a fall the whistle on the way down and the splat on landing.
4. **Small action, small sound.** Nods and winks −10…−7, hits and falls −6…−3, one closing sting −6…−3. Quieter than this is lost on a phone. The clip already has voice or music, so place few and never over a word that carries the joke.
5. **Do not wear one out.** The same sound at most three times in a clip; of a double nod only the first gets one.
6. **Long ones need room:** `sad-trombone` and `dun-dun-dun` last 5 s, `crickets` 3 s. An effect still ringing at the end is faded out, so start a closing sting early enough to finish.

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
| the camera whips, a cloth is pulled away | `swish` |
| reveal · success · failure · joke lands | `dun-dun-dun` · `tada` · `sad-trombone` · `rimshot` |
| the cat: complains · answers · is stroked, gloats | `meow` · `meow-short` · `purr` |
| at the door | `knock` · `door` (creaks and slams) |
| a thing falls, somebody drops down | `thud`; of metal `pot` |
| eating and drinking | `cutlery` (chopsticks put down) · `munch` · `pour-tea` |
| outside, also unseen | `bike-bell` · `motorbike` · `scooter-horn` · `bread-seller` · `rooster` (early morning) · `thunder` (another clap: the first comes by itself) |
| the ward's loudspeakers | `ward-hello` (good morning, this is the ward's radio) · `ward-speaker` (calls everybody to the meeting) · `ward-storm` (heavy rain is coming, take the washing in) |
| a call, an alarm · mock enlightenment | `phone` · `gong` |

`bread-seller` and the loudspeakers say words: into a pause, never under a line.

Changing only `sfx` does not draw the shot again: rerun `direct`, `render` (it only mixes and joins again) and `review`.
