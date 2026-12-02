"""Record one run of the game as a sped-up video: python3 record.py  ->  game.mp4

Draws every round of seed 0 (run #1 of 100) in headless Chrome, then joins the frames with ffmpeg.
"""
import base64
import json
import os
import re
import subprocess
import sys
import tempfile

import sim

CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
FPS = 4  # 4 rounds per second: the 60 rounds take 15 seconds
SEED = 0

def ring_gap(a, b):  # groups sit on a ring, so group 49 is next to group 0
    d = abs(a // sim.GROUP - b // sim.GROUP)
    return min(d, sim.N // sim.GROUP - d)


data = {'rounds': sim.ROUNDS, 'group': sim.GROUP, 'excited': sim.EXCITED_FOR, 'tv_round': sim.TV_ROUND, 'worlds': {}}
for world in sim.WORLDS:
    curve, _, joined_at, friends = sim.simulate(world, SEED)
    far = [(a, b) for a in range(sim.N) for b in friends[a] if a < b and ring_gap(a, b) > 1]
    hubs = [p for p in range(sim.N) if len(friends[p]) >= 40]
    data['worlds'][world] = {'label': sim.WORLDS[world], 'joined_at': joined_at, 'far': far, 'hubs': hubs, 'curve': curve}

here = os.path.dirname(os.path.abspath(__file__))
html = open(os.path.join(here, 'game.html')).read().replace('/*DATA*/null', json.dumps(data))
out = tempfile.mkdtemp()
page = os.path.join(out, 'game.html')
open(page, 'w').write(html)
for t in range(sim.ROUNDS + 1):
    dom = subprocess.run([CHROME, '--headless=new', f'--user-data-dir={out}/chrome', '--virtual-time-budget=3000',
                          '--dump-dom', f'file://{page}#{t}'], check=True, capture_output=True, text=True).stdout
    png = re.search(r'data-png="data:image/png;base64,([^"]+)"', dom)
    assert png, f'frame {t} did not render'
    open(f'{out}/f{t:03d}.png', 'wb').write(base64.b64decode(png.group(1)))
    print(f'round {t}/{sim.ROUNDS}', end='\r', file=sys.stderr)
# Hold the first frame 1 s and the last frame 3 s so people can read them.
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{out}/f%03d.png',
                '-vf', 'tpad=start_mode=clone:start_duration=1:stop_mode=clone:stop_duration=3,format=yuv420p',
                '-r', '30', '-c:v', 'libx264', '-crf', '18', os.path.join(here, 'game.mp4')], check=True)
print('\nwrote game.mp4, frames in', out)
