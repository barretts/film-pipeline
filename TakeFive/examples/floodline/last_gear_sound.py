"""Original eight-second effects stem for Last Gear. Run from TakeFive."""
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from takefive.audio import save_wav

rate = 48000
t = np.arange(rate * 8) / rate
rng = np.random.default_rng(186)

def noise(hz):
    x = np.arange(0, 8.01, 1 / hz)
    return np.interp(t, x, rng.standard_normal(len(x)))

def pulse(start, decay):
    u = np.maximum(t - start, 0)
    return (1 - np.exp(-900*u)) * np.exp(-u/decay)

def phase(freq):
    return np.cumsum(freq) * (2*np.pi/rate)

# Engine harmonics, tire wash and gravel through the gear changes.
p = phase(72 + 12*t - 30*(t>2.47) - 23*(t>5.25) + 2*noise(9))
mix = .11*np.sin(p) + .08*np.sin(2*p) + .04*np.sin(4*p) + .025*np.sin(7*p)
mix += .07*noise(440) + .025*noise(8500) + .03*noise(1800)*noise(18)
mix *= np.interp(t,[0,2.4,2.53,5.2,5.32,8],[.35,.63,.92,.8,1,1.1])
for start in np.arange(.14, 7.69, 11/24):
    u = np.maximum(t-start,0)
    mix += (.19+.025*start)*pulse(start,.095)*(
        np.sin(2*np.pi*48*u + 5*(1-np.exp(-60*u))) + .45*noise(650))
for start, duration in [(2.69,.61),(4.17,.6),(6.18,1.53)]:
    u = np.clip((t-start)/duration,0,1)
    p = phase(54 + 42*np.sin(np.pi*u) + 7*noise(35) + 2*noise(270))
    throat = sum(np.sin(k*p)/k**.6 for k in range(1,17))
    mix += .32*np.sin(np.pi*u)**.6*np.tanh(throat + .54*noise(1500))
snap = 185/24
mix += pulse(snap,.048)*(.8*noise(5600)+.55*noise(700))
mix += .52*pulse(snap,.16)*np.sin(2*np.pi*58*t)
mix *= np.clip(t*35,0,1)*np.clip((8-t)*14,0,1)
save_wav(Path(sys.argv[1]), (.91*np.tanh(mix*1.55)).astype(np.float32))
