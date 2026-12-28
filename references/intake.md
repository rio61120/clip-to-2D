# Setup and intake

## Setup

`bash install.sh` on macOS and Linux, `install.cmd` on Windows (`install.sh` from Git Bash hands over to it). It needs nothing beforehand and changes nothing on the machine: everything goes into `$CLIP2D_WORKSPACE/tools` (500 MB to 1 GB), every download pinned by sha256 in `toolchain.lock`, `package-lock.json` and `assets/models.json`:

- Python: the machine's 3.11–3.14, else its own (always its own on Windows), with the versions of `requirements.lock` and the newest yt-dlp.
- Node: always its own. FFmpeg and Chrome: the machine's when they work, else its own.
- HyperFrames 0.10.41 + GSAP and four MediaPipe models.
- **Only for films from a script:** `bash install.sh --films` (`install.cmd --films`) adds about 2.7 GB: a Vietnamese speaking model and a recogniser in a Python of their own (`voices.lock`, `assets/voices.json`), and [Blender](https://www.blender.org) 5.2, its own even when the machine has one, because another version can build the models differently. They work without the network or an account. Later installs keep them up to date by themselves. `doctor` lets Blender draw a small picture and says under `films` whether all is well. There is no Blender for Linux on ARM: clips work there, scripts do not.

It ends with `doctor --net`, which starts every program instead of only looking for it. It is safe to run again: after an interrupted install, when something of the machine it used is gone, or when a site stops downloading. `doctor` warns when the network filters a clip site: links from there will not download, ask the owner for the file.

On Windows without Git Bash, `$C2D` is `<this skill>\scripts\clip-to-2d.cmd`; everything else is the same.

The workspace is `$CLIP2D_WORKSPACE` when set (set it for every later command too). Otherwise it is `workspace/clip2d` in the project that holds `.claude/skills` or `.agents/skills` (for a skill in the home folder `~/workspace/clip2d`), and inside the skill's own folder when that lies anywhere else. On a network that re-signs TLS, the installer exports the macOS keychain roots to `tools/ca.pem` and uses them; it never disables verification. `doctor --net` must PASS, or warn only about clip sites.

## Intake

`$C2D new <url-or-file> [--cookies cookies.txt]` creates a job and runs intake; `$C2D intake JOB` reruns it.

- Download: yt-dlp, best video with its sound. Cookies only from a file the owner gives. A photo/slideshow post, a private post, a login wall or a network that filters the site stops with BLOCKED and says which.
- Probe: phone videos stored as landscape + rotation are read as portrait.
- Work copy `source/work.mp4`: 30 fps, long side 1280, `floor(duration × 30)` frames. Every later frame number refers to it. It has no sound track: the clip's own sound goes to `sound.flac`, counted from the same zero ([sound](sound.md)).
- Shots: one decode, sampled frames (4 fps) catch dissolves, every frame catches flashes and places the cut. A candidate scoring 0.15–0.3 counts only if the colour histogram changes (a fast handheld zoom is not a cut). Cuts closer than 0.5 s merge.
- Clips over 90 s warn (code 10).

Look at `shots/Sxx/keyframes/k1–k3.jpg`: one shot per camera setup. A wrong split or a missed cut is fixed before tracking (edit `clip.json` shots, keep `start`/`end` contiguous).
