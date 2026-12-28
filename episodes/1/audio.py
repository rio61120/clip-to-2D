"""Voices, sounds and music on the clock of timing.json -> sound.wav (40 s)."""
import json, subprocess, wave, numpy as np
from pathlib import Path
d = Path(__file__).resolve().parent; R = 48000; N = R*40; rg = np.random.default_rng(7)
T = json.loads((d/"timing.json").read_text())["lines"]
def load(p, af=None): return np.frombuffer(subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(p), *(["-af", af] if af else []), "-ac", "1", "-ar", str(R), "-f", "f32le", "-"]), np.float32).copy()
sfx = lambda n, af=None: load(f"assets/sfx/{n}.ogg", af)
V, F, M = (np.zeros(N, np.float32) for _ in range(3))
def add(tr, t, a, g=1., cut=None, fade=.02):
    a = np.array(a[:int(cut*R)] if cut else a, np.float32); n = min(len(a), int(fade*R)); a[-n:] *= np.linspace(1, 0, n); i = int(t*R); k = min(len(a), N-i)
    if k > 0: tr[i:i+k] += a[:k]*g
x = lambda s: np.arange(int(s*R))/R
def norm(a, p=.9): return a*p/max(1e-6, np.abs(a).max())
def filt(a, lo, hi):
    f = np.fft.rfftfreq(len(a), 1/R); A = np.fft.rfft(a); A *= 1/(1+(lo/np.maximum(f, 1))**4)*1/(1+(f/hi)**4); return np.fft.irfft(A, len(a))
noise = lambda s, lo, hi: norm(filt(rg.standard_normal(int(s*R)), lo, hi), 1)
def boom(s=.55, f0=120, f1=42, dirt=.5): t = x(s); return norm(np.sin(2*np.pi*(f1*t+(f0-f1)*.05*(1-np.exp(-t/.05))))*np.exp(-t*7)+dirt*noise(s, 60, 2400)*np.exp(-t*24))
def vut(s=.3, lo=500, hi=4200, up=True):
    t = x(s); u = t/s; a = noise(s, 200, 9000); out = np.zeros_like(a); K = 14
    for k in range(K): c = lo*(hi/lo)**((k+.5)/K if up else 1-(k+.5)/K); w = np.exp(-((u-(k+.5)/K)*K/1.3)**2); out += filt(a, c*.7, c*1.4)*w
    return norm(out*np.sin(np.pi*u)**.7)
def ring(f, s=.5, k=9, h=(1, 2.76, 5.4)): t = x(s); return norm(sum(np.sin(2*np.pi*f*q*t)*np.exp(-t*k*(1+i))/(i+1) for i, q in enumerate(h)))
def click(f=1800, s=.05): t = x(s); return norm(np.sin(2*np.pi*f*t)*np.exp(-t*140)+.5*noise(s, 1000, 8000)*np.exp(-t*300))
heart = lambda: np.concatenate([norm(np.sin(2*np.pi*62*x(.13))*np.exp(-x(.13)*24)), np.zeros(int(.05*R)), .7*norm(np.sin(2*np.pi*52*x(.16))*np.exp(-x(.16)*24))])
def siren(s): t = x(s); f = 620+260*np.sin(2*np.pi*1.1*t-1.57); p = 2*np.pi*np.cumsum(f)/R; return norm(filt(np.tanh(2.2*np.sin(p))+.35*np.sin(2*p), 300, 3200))
def horn(f, s): t = x(s); fr = f*(1-.05*t/s)*(1+.012*np.sin(2*np.pi*6*t)); p = 2*np.pi*np.cumsum(fr)/R; a = sum(np.sin(k*p)/k for k in range(1, 14)); wah = .5-.5*np.cos(2*np.pi*t/s); return norm((filt(a, 200, 700)*(1-wah)+filt(a, 300, 2600)*wah)*np.minimum(1, t/.02)*np.minimum(1, (s-t)/.06))
crick = sfx("ambience/crickets"); door = sfx("house/door"); thud = sfx("house/thud"); knock = sfx("house/knock")
# --- voices
for i, l in T.items():
    a = load(d/f"voice/{i}.wav")
    if i == "m39":      # "ơiiii": the last sound is held
        k = int((l["letters"][3][2]+.10)*R) if len(l["letters"]) > 3 else len(a)//2; a = np.concatenate([a[:k], load(d/"voice/m39.wav", f"atrim=start_sample={k*1},asetpts=PTS-STARTPTS,atempo=0.5,atempo=0.85")]); 
    if i in ("m0", "m22"): a = load(d/f"voice/{i}.wav", "atempo=0.62")
    if i in ("n36", "n37"): a = a+.35*load(d/f"voice/{i}.wav", "highpass=f=500,lowpass=f=3000")[:len(a)]; a = np.concatenate([a, np.zeros(R//5)]); a[int(.09*R):] += .22*a[:-int(.09*R)]      # through the microphone
    add(V, l["at"], a, {"dan": 1.05, "man": 1.0}.get(l["who"], 1.0)*(1.22 if i in ("n15", "n16", "n18", "n20", "c21", "m0", "m22", "m39") else 1))
# --- 1 bedroom
add(F, 0, crick, .10, .2); add(F, .17, boom(.7), .75); add(F, .17, thud, .5); add(F, .2, vut(.45, 250, 1800), .4); add(F, .72, vut(.3, 300, 1200, False), .22)
for t in (1.0, 1.42, 1.84): add(F, t, heart(), .55)
add(F, 2.1, crick, .28, 1.9, .3); [add(F, 2.3+.22*k, noise(.09, 1500, 5000)*np.sin(np.pi*x(.09)/.09), .06) for k in range(4)]
for t in (3.08, 3.3, 3.52): add(F, t, noise(.2, 500, 3200)*np.sin(np.pi*x(.2)/.2)**2, .16)
add(F, 4.5, vut(.55, 300, 6000), .45)
# --- 2 closing time
add(F, 6.0, click(1300, .06), .4); add(F, 6.05, thud, .25); add(F, 7.02, vut(.14), .14); [add(F, 8.12+.16*k, noise(.13, 900, 6000)*np.sin(np.pi*x(.13)/.13), .10) for k in range(3)]
[add(F, 5.95+.5*k, sfx("squeak/squeaky-toy"), .05) for k in range(1)]
add(F, 9.02, sfx("whistle/swanee-up"), .10, .3); add(F, 9.28, vut(.34, 500, 5200), .6); add(F, 9.6, boom(.5, 150, 60, .9), .65); add(F, 9.6, thud, .6)
# --- 3 the gauge
[add(F, 10.0+k/7+.06, click(2200-120*k), .30) for k in range(7)]; add(F, 11.0, ring(410, .35, 14), .34); add(F, 11.0, click(900, .08), .5)
[add(F, 12.35+.2+.4*k-.2, a, .8, .2) for k, a in enumerate([knock[:int(.2*R)]]*0)]; [add(F, 12.42+.2*k, ring(760, .16, 40, (1, 2.1, 3.3)), .30) for k in range(3)]; [add(F, 12.42+.2*k, thud, .22, .12) for k in range(3)]
[add(F, 13.0+.25*k, click(2600 if k % 2 else 2000), .22) for k in range(4)]
t = x(1.0); buzz = filt(np.sign(np.sin(2*np.pi*np.cumsum(70+130*t**2)/R)), 90, 2600)*t**1.6+.25*noise(1., 2000, 7000)*t**2; add(F, 14.0, norm(buzz), .24)
th = sfx("weather/thunder"); k = int(np.argmax(np.abs(th) > .5*np.abs(th).max())); add(F, 15.0, norm(th[max(0, k-400):]), .55, 1.0, .25); add(F, 15.0, boom(.6, 170, 45, 1.), .5)
# --- 4 alarm
for t, g in ((16.12, .8), (16.4, .6), (16.68, .55)): add(F, t, sfx("impact/cartoon-bonk"), g*.6); add(F, t, boom(.3, 180, 80, .6), g*.55)
s = siren(2.9); add(F, 16.14, s, .13); s2 = siren(1.55); add(F, 20.12, s2, .13)
add(F, 17.02, boom(.4, 150, 60, .9), .55); add(F, 17.02, door, .25, .5); add(F, 17.12, vut(.28, 400, 2600), .3); add(F, 17.36, sfx("scratch/record-scratch"), .16, .3)
add(F, 19.05, crick, .42, 1.04, .08); add(F, 21.0, vut(.35, 300, 1200, False), .22); add(F, 21.48, norm(noise(.55, 60, 900)*np.linspace(.1, 1, int(.55*R))**1.5+.7*np.sin(2*np.pi*np.cumsum(90+260*x(.55))/R)*np.linspace(0, 1, int(.55*R))), .6)
# --- 5 again
add(F, 22.04, boom(.8), .85); add(F, 22.04, thud, .6); add(F, 22.1, vut(.5, 250, 2400), .45)
for t in (22.95, 23.3, 23.65): add(F, t, heart(), .6)
[add(F, 23.05+k*.6, noise(.26, 500, 2600)*np.sin(np.pi*x(.26)/.26)**2, .07) for k in range(2)]
for k in range(13): add(F, 22.75+k*.25, filt(noise(.12, 80, 1500)*np.exp(-x(.12)*30), 80, 1500), .42 if 1 < k*.25+22.75-22 < 3 else .24)
add(F, 25.0, crick, .22, 1.0, .1)
# --- 6 the truth
add(F, 28.16, vut(.12), .16); add(F, 29.0, click(1500, .07), .45); [add(F, 29.04+.172*k, click(700+90*k, .06), .42) for k in range(5)]; add(F, 29.5, vut(.12), .12)
def drop(f=900): t = x(.12); return norm(np.sin(2*np.pi*np.cumsum(f+900*t/.12)/R)*np.exp(-t*26))
add(F, 30.35, drop(), .24); add(F, 30.8, drop(760), .2); add(F, 32.35, crick, .42, .68, .06); [add(F, 32.0+.2*k, click(3000, .02), .08) for k in range(5)]
add(F, 33.04, boom(.4, 140, 60, .5), .5); add(F, 33.08, sfx("boing/boing-short"), .16, .5)
# --- 7 night shift
sn = x(.62); snore = lambda: norm(filt(np.sign(np.sin(2*np.pi*34*sn))+.6*noise(.62, 80, 900), 70, 700)*np.sin(np.pi*sn/.62)**1.5); add(F, 34.12, snore(), .26); add(F, 34.68, noise(.3, 900, 2500)*np.sin(np.pi*x(.3)/.3), .05)
add(F, 35.0, ring(1760, .8, 5), .30); add(F, 35.75, vut(.2), .14); t = x(.3); add(F, 35.86, np.sin(2*np.pi*2350*t)*np.sin(np.pi*t/.3)*.5+noise(.3, 1500, 5000)*.4*np.exp(-t*12), .10)
for k in range(6):
    for j in range(3): a = load(d/f"voice/ha{k}.wav", f"asetrate={int(48000*(.86+.11*j+.03*k))},aresample=48000"); add(F, 37.86+.045*((k*5+j*7) % 9), a, .16, 1.3, .4)
add(F, 38.06, boom(1., 110, 36, .7), .9); add(F, 38.06, sfx("street/gong"), .10, .8, .5)
for k in range(8): add(F, 39.02+k*.089, boom(.2, 130, 70, .6), .42); 
add(F, 39.02, horn(311, .42), .26); add(F, 39.45, horn(233, .55), .28); add(F, 39.71, click(1200, .08), .4)
# --- music
def tune(n, a, b, g, start=0., af=None):
    m = load(f"assets/music/{n}.ogg", af)[int(start*R):]; m = norm(m, .5); k = int((b-a)*R); m = m[:k].copy(); n_ = int(.04*R); m[:n_] *= np.linspace(0, 1, n_); m[-n_:] *= np.linspace(1, 0, n_); add(M, a, m, g)
tune("tung-tang", 5.05, 11.0, .20); tune("cuong-quit", 16.14, 19.03, .17); tune("cuong-quit", 20.12, 21.95, .19, 4); tune("tung-tang", 26.05, 31.1, .13, 8); tune("ren-ren", 35.9, 38.0, .24)
# music steps back under the voices
e = np.sqrt(np.convolve(V**2, np.ones(4800)/4800, "same")); M *= 2.6; M *= 1-.5*np.clip(e/.06, 0, 1); air = noise(40, 100, 700)*.0022
mix = V*1.55+F*.62+M+air; mix = np.tanh(mix*1.05)/1.02
with wave.open(str(d/"mix.wav"), "wb") as w: w.setparams((1, 2, R, 0, "NONE", "")); w.writeframes((np.clip(mix, -1, 1)*32000).astype("<i2").tobytes())
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(d/"mix.wav"), "-af", "loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,apad,atrim=0:40", "-ac", "2", str(d/"sound.wav")], check=True)
print({k: round(float(np.sqrt(np.mean(v**2))), 4) for k, v in dict(V=V*1.55, F=F*.62, M=M).items()})
