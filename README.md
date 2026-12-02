# youth-trend-sim

A small computer model of how a youth trend (a song, a slang word, a style) spreads from friend to friend. I wrote it for a school presentation on how online communities changed British youth culture.

It is a model, not a survey. Nobody real was asked anything, and no AI pretends to be a teenager. It is a short set of rules that anyone can run again and check.

![Share of people who joined the trend in each world](chart.svg)

## The rules

- 1,000 people live in 50 friend groups of 20 (a school, a club, an estate). Each person has about 8 friends.
- 5 people in one group start the trend.
- Each round, every person who hasn't joined yet has a 6% chance of copying it from each friend who is excited about it right now. More excited friends means a bigger chance.
- People stay excited for 4 rounds, then move on.
- The game runs for 60 rounds, 100 times per world, with fixed random seeds, so every number can be reproduced.

Only one thing changes between the three worlds: who is connected to whom. Every world has the same number of friendships (4,100).

| World | What's different |
|---|---|
| A · 1976, local only | Friends only inside your own group, plus 2 links to the next group |
| B · 1976 + TV shock | Same as A, but on round 15, 10% of people see the trend on TV and join |
| C · online today | 10% of friendships go to someone anywhere in the country, plus 5 big accounts with 60 followers each |

## Results (average of 100 runs)

| World | People reached |
|---|---|
| A · local only | 3% (never more than 8%) |
| B · TV shock | 68% |
| C · online | 63% |

Without any long-distance links, the trend never leaves its home area. A TV show or an online network both let it escape.

Which of B and C ends up bigger depends on settings I chose, so `sim.py` also checks them:

| Setting | Values tried | Reach |
|---|---|---|
| Share of people who see the TV show (B) | 2% / 5% / 10% / 20% | 29% / 52% / 68% / 81% |
| Share of far-away friendships (C) | 0% / 5% / 10% / 20% | 44% / 55% / 63% / 69% |

## Run it

You need Python 3 and nothing else.

```sh
python3 sim.py      # prints the results, writes results.json and chart.svg (about 1 second)
python3 sim.py --people 100000   # the same game with 100,000 people (about 2 minutes)
python3 record.py   # records one run as game.mp4 (needs Google Chrome and ffmpeg, about 1 minute)
python3 record.py --people 100000 --fps 10   # records game_100k.mp4, 10 rounds per second (about 1.5 minutes)
```

[game.mp4](game.mp4) shows one run of all three worlds side by side, sped up to 4 rounds per second.

## 100,000 people

For fun, the same rules with 100 times more people: 5,000 friend groups of 20, about 410,000 friendships per world. The 5 big accounts in world C scale up too, so each one still reaches 6% of everyone (6,000 followers). The settings check only runs for the 1,000-person model.

![Share of 100,000 people who joined the trend in each world](chart_100k.svg)

| World | People reached (average of 100 runs) |
|---|---|
| A · local only | 26 people out of 100,000 (68 at most) |
| B · TV shock | 67,700 (68%) |
| C · online | 63,000 (63%) |

[game_100k.mp4](game_100k.mp4) shows one run at this size, sped up to 10 rounds per second. At this size every person is one tiny dot, and each friend group is a thin slice of the ring.

The shares barely move from the 1,000-person model, so the result isn't a side effect of the model being small.

## Limits

The numbers come from rules I picked, not from measuring real people. The model shows a mechanism: a trend needs links that reach outside its home scene. It doesn't predict how many real teenagers will pick up a real trend.

The idea of long-distance "weak ties" comes from Granovetter (1973), "The strength of weak ties", and the rewired small-world network from Watts and Strogatz (1998), "Collective dynamics of 'small-world' networks".
