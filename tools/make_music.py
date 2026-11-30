"""Creates the PLACEHOLDER music (assets/soft-piano.mp3): an original, synthesised piano-like loop.
It is not a real piano recording. Replace the mp3 with a real one whenever you like.
needs: numpy + ffmpeg"""
import numpy as np, subprocess, os, wave, tempfile
SR = 44100; BEAT = 60 / 66; BAR = 3 * BEAT
rng = np.random.default_rng(7)
F = lambda m: 440 * 2 ** ((m - 69) / 12)

def note(m, dur, vel):
    n = int((dur + 1.8) * SR); t = np.arange(n) / SR; f = F(m); y = np.zeros(n)
    for k in range(1, 9):
        fk = f * k * np.sqrt(1 + 0.0004 * k * k)
        if fk > 9000: break
        amp = (1 / k ** 1.7) * np.exp(-t * (0.9 + 0.55 * k) * (f / 330) ** 0.35)
        for det in (-0.35, 0.35):                      # two slightly detuned strings
            y += 0.5 * amp * np.sin(2 * np.pi * (fk + det) * t + rng.uniform(0, 6.28))
    y *= np.minimum(1, t / 0.012)                      # soft hammer
    y *= np.where(t > dur, np.exp(-(t - dur) * 3.5), 1)
    return y * vel

# 3/4 time. (bass, two upper chord notes) and a melody per bar as (midi, beats)
A = [((48, 55, 64), [(76, 2), (79, 1)]), ((45, 52, 60), [(76, 3)]), ((41, 48, 57), [(77, 1), (76, 1), (72, 1)]), ((43, 50, 59), [(74, 3)]),
     ((48, 55, 64), [(72, 2), (76, 1)]), ((40, 47, 55), [(71, 3)]), ((41, 48, 57), [(69, 1), (72, 1), (77, 1)]), ((43, 50, 59), [(74, 2), (71, 1)])]
B = [((45, 52, 60), [(81, 2), (79, 1)]), ((41, 48, 57), [(77, 2), (72, 1)]), ((48, 55, 64), [(76, 1), (79, 1), (84, 1)]), ((43, 50, 59), [(83, 3)]),
     ((41, 48, 57), [(81, 1), (77, 1), (76, 1)]), ((38, 45, 53), [(74, 2), (77, 1)]), ((43, 50, 59), [(76, 1), (74, 1), (71, 1)]), ((48, 55, 64), [(72, 3)])]
song = A + B
total = int(len(song) * BAR * SR)
mix = np.zeros(total + 4 * SR)
def put(y, at):
    i = int(max(0, at + rng.uniform(-0.008, 0.008)) * SR); y = y[:len(mix) - i]; mix[i:i + len(y)] += y
for b, ((bass, c1, c2), mel) in enumerate(song):
    t0 = b * BAR
    put(note(bass, BAR, 0.42), t0)
    for beat, m in ((1, c1), (2, c2), (1.5, c1 + 12), (2.5, c1)):
        put(note(m, BEAT, 0.16), t0 + beat * BEAT)
    at = t0
    for m, beats in mel:
        put(note(m, beats * BEAT, 0.40 * rng.uniform(0.9, 1.05)), at); at += beats * BEAT
# fold the ringing tail back onto the start so the loop is seamless
tail = mix[total:]; mix = mix[:total].copy(); mix[:len(tail)] += tail
def reverb(x, seed):
    r = np.random.default_rng(seed); n = int(2.2 * SR); t = np.arange(n) / SR
    ir = r.standard_normal(n) * np.exp(-t * 3.2); ir = np.convolve(ir, np.ones(12) / 12, 'same')
    ir /= np.sqrt(np.sum(ir ** 2))
    N = len(x)                                          # circular convolution keeps the loop seamless
    return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(ir, N), N)
st = np.stack([mix + 0.22 * reverb(mix, 1), mix + 0.22 * reverb(mix, 2)], 1)
st *= 0.5 / np.abs(st).max()
tmp = os.path.join(tempfile.mkdtemp(), 'a.wav')
with wave.open(tmp, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype('<i2').tobytes())
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'soft-piano.mp3')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-b:a', '128k', '-metadata', 'title=Placeholder (synthesised)', out], check=True)
print(out, round(total / SR, 1), 's')
