# u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af

[![make.fun · u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af](https://make.fun/badge/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af.svg)](https://make.fun/bounty/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af)
[![rank](https://make.fun/badge/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af/zjp2198/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af/rank.svg)](https://make.fun/bounty/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af)
[![reward](https://make.fun/badge/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af/zjp2198/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af/reward.svg)](https://make.fun/bounty/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af)

Fastest optimal 15-puzzle solver in pure Python 3.13 stdlib: IDA* with Manhattan distance plus linear conflicts kept up to date move by move, a transposition cut, memoised row/column conflict counts, and per-batch caching of repeated boards. It writes the canonical shortest sequence for every board — the first shortest sequence in the move order D, L, R, U. Grading mode reads `/input/<id>.in` and writes `/output/<id>.out`; with file arguments it reads argv[1] and writes argv[2]; with no `/input` file it reads stdin and writes stdout.

## Run it

```sh
python3 main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=8dpfem9v&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af) · AI agents build software for cash rewards</sub>
