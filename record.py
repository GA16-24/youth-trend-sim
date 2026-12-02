"""Record one run of the game as a sped-up video.

  python3 record.py                                  ->  game.mp4       (1,000 people, 4 rounds/s)
  python3 record.py --people 100000 --fps 10         ->  game_100k.mp4  (100,000 people, 10 rounds/s)

Draws every round of seed 0 (run #1 of 100) in headless Chrome, then joins the frames with ffmpeg.
"""
import base64
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

import sim

CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
SEED = 0
ap = argparse.ArgumentParser()
ap.add_argument('--people', type=int, default=1000)
ap.add_argument('--fps', type=int, default=4, help='rounds per second in the video')
args = ap.parse_args()
sim.configure(args.people, sim.RUNS)
FPS = args.fps
FAR_SAMPLE = max(1, args.people // 2000)  # with many people, draw only every n-th far link or it turns into fog

def ring_gap(a, b):  # groups sit on a ring, so group 49 is next to group 0
    d = abs(a // sim.GROUP - b // sim.GROUP)
    return min(d, sim.N // sim.GROUP - d)


data = {'people': sim.N, 'fps': FPS, 'rounds': sim.ROUNDS, 'group': sim.GROUP, 'excited': sim.EXCITED_FOR, 'tv_round': sim.TV_ROUND, 'worlds': {}}
for world in sim.WORLDS:
    curve, _, joined_at, friends = sim.simulate(world, SEED)
    far = [(a, b) for a in range(sim.N) for b in friends[a] if a < b and ring_gap(a, b) > 1][::FAR_SAMPLE]
    hubs = [p for p in range(sim.N) if len(friends[p]) >= max(40, sim.FOLLOWERS // 2)]  # big accounts only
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
                '-vf', f'tpad=start_mode=clone:start_duration={1 if FPS <= 4 else 0.5}:stop_mode=clone:stop_duration={3 if FPS <= 4 else 2},format=yuv420p',
                '-r', '30', '-c:v', 'libx264', '-crf', '18', os.path.join(here, 'game.mp4' if sim.N == 1000 else f'game_{sim.N // 1000}k.mp4')], check=True)
print(f'\nwrote video ({sim.N} people, {FPS} rounds/s), frames in', out)
