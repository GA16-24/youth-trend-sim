"""How a youth trend spreads in 3 network worlds. Standard library only.

Run:  python3 sim.py                  -> 1,000 people: results.json and chart.svg
      python3 sim.py --people 100000   -> 100,000 people: results_100k.json and chart_100k.svg

The model (agent-based, SIR-style):
  * 1,000 people live in 50 friend groups of 20 (school, club, estate).
  * Every world has the SAME number of friendships. Only who is linked to whom changes.
  * Each round, every grey person gets a 6% chance to copy the trend from each friend
    who is "excited" about it right now. The more excited friends, the more likely they copy.
  * Once someone joins, they stay excited (and pass it on) for 4 rounds, then move on.
  * 5 people in one group start the trend. 60 rounds. 100 runs per world, fixed seeds.
"""
import argparse
import json
import random
import statistics

N, GROUP, LOCAL_DEGREE = 1000, 20, 8
BRIDGES = 2          # links from each group to the next group ("the next town")
COPY = 0.06          # chance per excited friend per round
EXCITED_FOR = 4      # rounds a person keeps talking about it
SEEDS, ROUNDS, RUNS = 5, 60, 100
TV_ROUND, TV_SHARE = 15, 0.10    # world B: on round 15, 10% of people see it on TV
REWIRE = 0.10                    # world C: 10% of friendships go to someone anywhere
HUBS, FOLLOWERS = 5, 60          # world C: 5 big accounts, 60 followers each


def configure(people, runs):
    """Scale the model. Groups stay at 20; big accounts keep reaching 6% of people each."""
    global N, RUNS, FOLLOWERS
    assert people % GROUP == 0 and people >= 10 * GROUP, 'people must be a multiple of 20, at least 200'
    N, RUNS, FOLLOWERS = people, runs, people * 6 // 100

WORLDS = {
    'local': 'A: 1976, local only',
    'tv': 'B: 1976 + TV shock',
    'online': 'C: online today',
}


def local_links(rng):
    links = set()
    groups = N // GROUP
    for g in range(groups):
        pairs = [(a, b) for a in range(g * GROUP, (g + 1) * GROUP) for b in range(a + 1, (g + 1) * GROUP)]
        links.update(rng.sample(pairs, GROUP * LOCAL_DEGREE // 2))  # 8 friends each on average
        nxt = ((g + 1) % groups) * GROUP
        for _ in range(BRIDGES):
            a, b = g * GROUP + rng.randrange(GROUP), nxt + rng.randrange(GROUP)
            links.add((min(a, b), max(a, b)))
    return links


def build(world, rng):
    links = local_links(rng)
    target = len(links)
    if world == 'online':
        links = list(links)
        rng.shuffle(links)
        cut = int(REWIRE * len(links))
        # Rewire some friendships to random people anywhere in the country.
        kept = set(links[cut:])
        for a, _ in links[:cut]:
            b = rng.randrange(N)
            if a != b:
                kept.add((min(a, b), max(a, b)))
        # Big accounts: people 0..HUBS-1 in their groups become followed by people everywhere.
        hubs = [rng.randrange(N) for _ in range(HUBS)]
        for h in hubs:
            for f in rng.sample(range(N), FOLLOWERS):
                if f != h:
                    kept.add((min(h, f), max(h, f)))
        # Same number of friendships as the local world: drop random local ones to match.
        extra = len(kept) - target
        local_only = [l for l in kept if l[0] // GROUP == l[1] // GROUP and l[0] not in hubs and l[1] not in hubs]
        for l in rng.sample(local_only, extra):
            kept.discard(l)
        links = kept
    friends = [[] for _ in range(N)]
    for a, b in links:
        friends[a].append(b)
        friends[b].append(a)
    return friends, len(links)


def simulate(world, seed):
    """One run. Returns the curve, link count, and who joined when (for the video)."""
    rng = random.Random(seed)
    friends, n_links = build(world, rng)
    joined_at = [None] * N
    for p in rng.sample(range(GROUP), SEEDS):   # all 5 starters in group 0
        joined_at[p] = 0
    curve = [SEEDS]
    for t in range(1, ROUNDS + 1):
        excited = [p for p in range(N) if joined_at[p] is not None and t - joined_at[p] <= EXCITED_FOR]
        new = set()
        for p in excited:
            for f in friends[p]:
                if joined_at[f] is None and rng.random() < COPY:
                    new.add(f)
        if world == 'tv' and t == TV_ROUND:
            new.update(p for p in range(N) if joined_at[p] is None and rng.random() < TV_SHARE)
        for p in new:
            joined_at[p] = t
        curve.append(sum(1 for j in joined_at if j is not None))
    return curve, n_links, joined_at, friends


def run(world, seed):
    return simulate(world, seed)[:2]


def first_round(curve, share):
    return next((t for t, c in enumerate(curve) if c >= share * N), None)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--people', type=int, default=1000)
    ap.add_argument('--runs', type=int, default=100)
    args = ap.parse_args()
    configure(args.people, args.runs)
    suffix = '' if N == 1000 else f'_{N // 1000}k'
    results = {'people': N, 'runs': RUNS}
    for world, label in WORLDS.items():
        curves, links = zip(*(run(world, seed) for seed in range(RUNS)))
        # Self-check: worlds are compared fairly and curves only go up.
        assert all(all(a <= b for a, b in zip(c, c[1:])) for c in curves)
        finals = sorted(c[-1] for c in curves)
        halves = [first_round(c, 0.5) for c in curves]
        mean_curve = [round(statistics.mean(c[t] for c in curves) / N * 100, 1) for t in range(ROUNDS + 1)]
        results[world] = {
            'label': label,
            'links_mean': round(statistics.mean(links)),
            'reach_mean_pct': round(statistics.mean(finals) / N * 100, 1),
            'reach_p10_p90_pct': [round(finals[RUNS // 10] / N * 100, 1), round(finals[RUNS * 9 // 10] / N * 100, 1)],
            'runs_reaching_half': sum(h is not None for h in halves),
            'median_rounds_to_half': statistics.median(h for h in halves if h is not None) if any(halves) else None,
            'rounds_to_10pct_mean_curve': first_round([x * N / 100 for x in mean_curve], 0.10),
            'mean_curve_pct': mean_curve,
        }
    lk = [results[w]['links_mean'] for w in WORLDS]
    assert max(lk) - min(lk) <= 0.01 * max(lk), f'worlds must have the same number of friendships: {lk}'
    if N == 1000:  # the settings check only runs for the main model
        results['sensitivity'] = sensitivity()
    with open(f'results{suffix}.json', 'w') as f:
        json.dump(results, f, indent=1)
    for r in (results[w] for w in WORLDS):
        print({k: v for k, v in r.items() if k != 'mean_curve_pct'})
    write_svg(results, f'chart{suffix}.svg')


def sensitivity():
    """Do the answers survive if my two guessed settings are smaller or bigger?"""
    global TV_SHARE, REWIRE
    base, out = (TV_SHARE, REWIRE), {}
    for name, world, values in (('tv_share', 'tv', (0.02, 0.05, 0.10, 0.20)), ('rewire', 'online', (0.0, 0.05, 0.10, 0.20))):
        for v in values:
            TV_SHARE, REWIRE = (v, base[1]) if name == 'tv_share' else (base[0], v)
            finals = [run(world, seed)[0][-1] for seed in range(RUNS)]
            out[f'{name}={v}'] = round(statistics.mean(finals) / N * 100, 1)
    TV_SHARE, REWIRE = base
    print('sensitivity (mean reach %):', out)
    return out


def write_svg(results, path):
    # Deck style: Shantell Sans, plain black axes, blue / rose / grey lines.
    W, H, X0, Y0, X1, Y1 = 1320, 560, 120, 470, 1220, 60
    colour = {'local': '#767B84', 'tv': '#D45B6E', 'online': '#2F80C8'}
    dash = {'local': ' stroke-dasharray="10 8"', 'tv': '', 'online': ''}
    sx = lambda t: X0 + (X1 - X0) * t / ROUNDS
    sy = lambda pct: Y0 - (Y0 - Y1) * pct / 100
    out = [f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" aria-label="Simulation: share of {N:,} people who joined the trend per round, in three network worlds">',
           f'<line x1="{X0}" y1="{Y0}" x2="{X1}" y2="{Y0}" stroke="#1A1A1A" stroke-width="2.2"/>',
           f'<line x1="{X0}" y1="{Y0}" x2="{X0}" y2="{Y1 - 10}" stroke="#1A1A1A" stroke-width="2.2"/>']
    for pct in (25, 50, 75, 100):
        out.append(f'<line x1="{X0}" y1="{sy(pct)}" x2="{X1}" y2="{sy(pct)}" stroke="#E4E6EA" stroke-width="1.5"/>')
        out.append(f'<text x="{X0 - 14}" y="{sy(pct) + 8}" text-anchor="end" font-family="Shantell Sans" font-size="22" fill="#767B84">{pct}%</text>')
    for t in range(0, ROUNDS + 1, 10):
        out.append(f'<text x="{sx(t)}" y="{Y0 + 34}" text-anchor="middle" font-family="Shantell Sans" font-size="22" fill="#767B84">{t}</text>')
    out.append(f'<text x="{(X0 + X1) / 2}" y="{Y0 + 76}" text-anchor="middle" font-family="Shantell Sans" font-size="24" fill="#1A1A1A">rounds (days)</text>')
    out.append(f'<text x="{X0 - 84}" y="{(Y0 + Y1) / 2}" text-anchor="middle" transform="rotate(-90 {X0 - 84} {(Y0 + Y1) / 2})" font-family="Shantell Sans" font-size="24" fill="#1A1A1A">people who joined</text>')
    out.append(f'<line x1="{sx(TV_ROUND)}" y1="{Y0}" x2="{sx(TV_ROUND)}" y2="{Y1 + 30}" stroke="#D45B6E" stroke-width="2" stroke-dasharray="6 6"/>')
    out.append(f'<text x="{sx(TV_ROUND)}" y="{Y1 + 18}" text-anchor="middle" font-family="Shantell Sans" font-size="22" fill="#D45B6E">TV show</text>')
    # Label each line at its right end: TV above its line, online below, local above.
    offset = {'local': -14, 'tv': -14, 'online': 34}
    name = {'local': 'A · local only', 'tv': 'B · TV shock', 'online': 'C · online'}
    for world, r in ((w, results[w]) for w in WORLDS):
        pts = ' '.join(f'{sx(t):.1f},{sy(p):.1f}' for t, p in enumerate(r['mean_curve_pct']))
        out.append(f'<polyline points="{pts}" stroke="{colour[world]}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"{dash[world]}/>')
        end = r['mean_curve_pct'][-1]
        out.append(f'<text x="{X1}" y="{sy(end) + offset[world]}" text-anchor="end" font-family="Shantell Sans" font-size="26" font-weight="700" fill="{colour[world]}">{name[world]} · {end:.0f}%</text>')
    out.append('</svg>')
    with open(path, 'w') as f:
        f.write('\n'.join(out))


if __name__ == '__main__':
    main()
