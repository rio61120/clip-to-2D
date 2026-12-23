# Steps 0–1 · Setup and intake

## Setup

`bash install.sh` first checks what the machine must already have (Python 3.11–3.14, Node.js 22.19+, FFmpeg with libx264, Google Chrome) and stops with the commands to install what is missing, before any download. Ask the owner before you install those on their machine. Then it creates `$CLIP2D_WORKSPACE/tools` (about 500 MB): a Python venv with the versions of `requirements.lock` and the newest yt-dlp, HyperFrames 0.10.41 + GSAP from `package-lock.json`, and three MediaPipe models (sha256-pinned in `assets/models.json`), and ends with `doctor --net`. It is safe to run again: after an interrupted install, or when a site stops downloading.

The workspace is `$CLIP2D_WORKSPACE` when set (set it for every later command too). Otherwise it is `workspace/clip2d` in the project that holds `.claude/skills` or `.agents/skills`; for a skill in the home folder that is `~/workspace/clip2d`. On a network that re-signs TLS, the installer exports the macOS keychain roots to `tools/ca.pem` and uses them; it never disables verification. `doctor --net` must PASS.

## Intake

`$C2D new <url-or-file> [--cookies cookies.txt]` creates a job and runs intake; `$C2D intake JOB` reruns it.

- Download: yt-dlp, best video with its sound. Cookies only from a file the owner gives. A photo/slideshow post, a private post or a login wall stops with BLOCKED and says which.
- Probe: phone videos stored as landscape + rotation are read as portrait.
- Work copy `source/work.mp4`: 30 fps, long side 1280, `floor(duration × 30)` frames. Every later frame number refers to it. It has no sound track: the clip's own sound goes to `sound.flac`, counted from the same zero ([sound](sound.md)).
- Shots: one decode, sampled frames (4 fps) catch dissolves, every frame catches flashes and places the cut. A candidate scoring 0.15–0.3 counts only if the colour histogram changes (a fast handheld zoom is not a cut). Cuts closer than 0.5 s merge.
- Clips over 90 s warn (code 10).

Look at `shots/Sxx/keyframes/k1–k3.jpg`: one shot per camera setup. A wrong split or a missed cut is fixed before tracking (edit `clip.json` shots, keep `start`/`end` contiguous).
