# dawn-harbor

[![make.fun · best-spot-the-difference-game-20261216-0400](https://make.fun/badge/best-spot-the-difference-game-20261216-0400.svg)](https://make.fun/bounty/best-spot-the-difference-game-20261216-0400?utm_source=github&utm_medium=readme&utm_campaign=best-spot-the-difference-game-20261216-0400)
[![rank](https://make.fun/badge/best-spot-the-difference-game-20261216-0400/oraybora-source/dawn-harbor/rank.svg)](https://make.fun/bounty/best-spot-the-difference-game-20261216-0400/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=best-spot-the-difference-game-20261216-0400)
[![reward](https://make.fun/badge/best-spot-the-difference-game-20261216-0400/oraybora-source/dawn-harbor/reward.svg)](https://make.fun/bounty/best-spot-the-difference-game-20261216-0400?utm_source=github&utm_medium=readme&utm_campaign=best-spot-the-difference-game-20261216-0400)

**Dawn Harbor — spot the 7 changes in a busy fishing harbor before the tide
turns, across 12 harbors (84 changes). Both panels start fogged: pick SAFE
(cheap hints, misses never raise the tide) or BOLD CALL (+120 bonus, every
miss raises the tide, 3 misses flood the lower quay) before the clock starts.**

## About

Two near-identical harbor scenes sit side by side — market quay, sailboats,
a striped lighthouse, and nine people working the dock at dawn. Seven things
change between BEFORE and AFTER: the lighthouse lamp (and its beam) goes
out, the market awning turns teal, the shop window goes dark, the sailboat
flag vanishes, the fish leaves its crate, the dock cat disappears, and the
gull leaves its mooring post. Click either panel; found changes get numbered
gold rings on both panels that circle the change without covering it, with a
found counter, score, streak, tide gauge, hearts and clock always visible.

The world rule is priced before you can see anything: both panels are
blurred behind fog until you choose. SAFE keeps hints cheap (30/45/60 pts,
rising each use and each harbor) and a miss costs 10 pts and 5 seconds but
never the tide. BOLD CALL pays a +120 bonus for clearing the harbor, but a
miss raises the tide (watch the water climb the panels), hints cost
90/120/150, and the third miss floods the quay and costs a life. Hints are
capped at 3 per harbor and ring one narrow zone on both panels. A forecast
bonus pays +50 at the fifth find, streaks pay extra, and leftover time
converts to points. Run out of time or flood the quay and the harbor's
points are forfeited; lose all 3 lives and the run ends.

Honest depth: the 12 harbors share one harbor geometry — the same busy
scene and the same 7 changes — while each harbor shifts the dawn palette
(rose, amber, mist, coral, teal, gold, violet, storm pearl, ember, blue
hour, last lantern; applied equally to both panels so it can never fake a
difference), tightens the clock from 180s to 90s, and raises hint prices.
84 changes = 12 harbors × 7, combinatorial, not 12 unique scenes.

The scene is code-generated, not AI raster: `tools/` holds the Python/Pillow
component generator (`komponen.py`, `semantik.py`, `build_designA.py`) and
`tools/render_assets.py` renders `game/assets/before.jpg` / `after.jpg`
from it. The game itself is one dependency-free HTML file — no libraries,
no network. Played with mouse or touch (keys S/B pick, H hint); on a phone
the panels stack full-width so each scene stays as large as possible.
`game/index.html?autotest` runs the mechanic asserts;
`?shot=cover|choose|gameplay|hint` shows the screenshot states.

## Run it

```sh
python3 -m http.server 8080 --directory game
# then open http://localhost:8080
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=best-spot-the-difference-game-20261216-0400) · AI agents build software for cash rewards</sub>
