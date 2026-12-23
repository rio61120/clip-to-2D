# Acting moves: the library, pose changes, walking, props

Open in **step 5** when the owner wants a person to do something the clip does not show. Never use a move on a tracked performance: the clip's acting is better than ours.

## Playing a move

```json
{"person": "P1", "start": 0, "end": 239, "field": "still", "value": "hold", "reason": "..."},
{"person": "P1", "start": 0, "end": 239, "field": "stand", "value": "200 1180 700", "reason": "..."},
{"person": "P1", "start": 30, "end": 77, "field": "move", "value": "laugh_hard", "reason": "..."}
```

A `move` needs a `still` over the same frames. It comes in over 8 frames and goes out over 8: the arms and legs are mixed joint by joint, or, when the move turns the body to another view, the body dips, the eyes shut and the view changes at the bottom.

| Group | Moves |
|---|---|
| Idle | `stand_idle` `breathing` `blinking` `look_around` `scratch_head` |
| Travel (give an `x`) | `walk` `run` `sneak` |
| On the spot | `jump` `land` `turn_around` |
| Doing | `wave` `point` `talk` `hold_object` `pick_up` `throw` `push` `pull` `sit_down` `stand_up` |
| Comedy | `slip` `fall` `dramatic_surprise` `laugh_hard` `angry_tantrum` `facepalm` `panic` `embarrassed` |

Watch them in `assets/toon/characters/<id>/previews/animations.mp4`; lengths are in that folder's `character.json`.

## Rules

- **Length.** Give a one-off move its whole length or longer (it holds its last pose); a looping one any length over 1 s. `direct` warns when it is cut short.
- **Chains.** Two moves that touch (`end` 71, next `start` 72) join without a pause: `sit_down` then `stand_up`. Otherwise leave at least 20 frames between them.
- **Walking.** `"walk 520"` walks until the head is above x 520 and the person stays there. The steps follow the distance, so feet never slide. At usual sizes a second covers about 150–250 px walking, three times that running, 60–100 sneaking; a longer way in the same time reads as a scurry, a shorter one as slow motion.
- **Direction.** Moves face the way the person faces; `view` turns them.
- **Reaction.** Let the other person answer 6–12 frames later. One primary action at a time.
- **Cane.** Ông Cộc keeps it in the idle moves, `walk`, `sneak`, `wave`, `point` and `talk`. In the others it is gone, and `direct` says so.
- **Hands on people.** Use `contacts`, not a move.
- **Never** blend two drawings yourself, scale one axis, or leave someone upright in mid-air.
- `turn_around` shows the back for a moment; use it only when the owner asks.

## Check

- [ ] `review` lists no `pops`, or each one is explained in `critic.md`.
- [ ] The first and last frame of every move look like the frames beside them (`review/strips/`).
