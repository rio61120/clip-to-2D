# Steps 0–1 · Setup and intake

## Setup

`bash install.sh` creates `$CLIP2D_WORKSPACE/tools`: a Python venv, HyperFrames 0.10.41 + GSAP, and three MediaPipe models (sha256-pinned in `assets/models.json`). On a network that re-signs TLS, the installer exports the macOS keychain roots to `tools/ca.pem` and uses them; it never disables verification. `doctor --net` must PASS.

## Intake

`$C2D new <url-or-file> [--cookies cookies.txt]` creates a job and runs intake; `$C2D intake JOB` reruns it.

- Download: yt-dlp, best video with its sound (kept in `source/orig.*` for `render --sound`; the work copy has none). Cookies only from a file the owner gives. A photo/slideshow post, a private post or a login wall stops with BLOCKED and says which.
- Probe: phone videos stored as landscape + rotation are read as portrait.
- Work copy `source/work.mp4`: 30 fps, long side 1280, `floor(duration × 30)` frames. Every later frame number refers to it.
- Shots: one decode, sampled frames (4 fps) catch dissolves, every frame catches flashes and places the cut. A candidate scoring 0.15–0.3 counts only if the colour histogram changes (a fast handheld zoom is not a cut). Cuts closer than 0.5 s merge.
- Clips over 90 s warn (code 10).

Look at `shots/Sxx/keyframes/k1–k3.jpg`: one shot per camera setup. A wrong split or a missed cut is fixed before tracking (edit `clip.json` shots, keep `start`/`end` contiguous).
