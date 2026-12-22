# applied-data-exploration
DSA 210 (Sabancı University) term project: **Does my League of Legends play depend on tilt, the clock, and the exam calendar?**

The dataset is my own League of Legends match history (Riot ID `1nvest#1415`), downloaded through the official Riot Games API (match-v5).

## Hypotheses
1. **Tilt:** after a losing streak, my probability of losing the next game goes up.
2. **Late night:** I perform worse (win rate, KDA, CS/min, damage/min) in games that start late at night.
3. **Exam weeks:** during Sabancı University midterm and final periods, my play volume and performance change compared to normal weeks.

## Key findings
Full analysis: [`notebooks/analysis.ipynb`](notebooks/analysis.ipynb). 923 games (24 Apr 2025 to 20 Dec 2026) after removing remakes and 5 rotating-mode games.

| Hypothesis | Verdict | Evidence |
|---|---|---|
| H1 Tilt | **Not supported** | Win rate after a loss (50%) ≈ after a win (47%), permutation p ≈ 0.6. Within a session, each extra loss *raises* the odds of winning by ~20% (p ≈ 0.05). |
| H2 Late night | **Not supported** | Same win rate. Lower CS/damage per minute late at night disappears once role is controlled for: I just play more Top after midnight. |
| H3 Exam calendar | **Volume yes, performance no** | Class weeks: 0.6 games/day. Finals: 2.3, breaks: 2.4 (negative binomial, p < 0.001). Win rate is the same in every period. |

Context alone (time, streak, calendar) cannot predict a win: cross-validated AUC ≈ 0.50 for logistic regression and random forest.

![Play volume vs calendar](figures/h3_calendar.png)
![Tilt](figures/h1_tilt.png)

## Data
| Source | How | File |
|---|---|---|
| Match history (personal) | Riot API, match-v5 via `src/collect_matches.py` | `data/raw/` (local only, gitignored) |
| My per-game stats | `src/build_dataset.py` | `data/processed/matches.csv` |
| Sabancı academic calendar | [sabanciuniv.edu/en/academic-calendar](https://www.sabanciuniv.edu/en/academic-calendar), entered by hand | `data/external/sabanci_calendar.csv` |

Raw match JSONs contain other players' names and IDs, so only the processed file with my own rows is committed.

## Reproduce
```bash
pip install -r requirements.txt
cp .env.example .env              # paste your Riot development key into .env
python src/collect_matches.py --riot-id "1nvest#1415" --platform tr1
python src/build_dataset.py
```
Development keys expire every 24 hours; the collector is resumable, so re-run it with a fresh key if it stops.

## Repository layout
```
src/            data collection and processing scripts
data/raw/       raw API responses (gitignored)
data/processed/ tidy per-game dataset
data/external/  academic calendar and other side data
notebooks/      EDA, hypothesis tests, models
figures/        exported plots
```

## Methods
EDA and visualization; chi-square, Mann-Whitney, Kruskal-Wallis and permutation tests; logistic, OLS and negative binomial regression with controls; classification (logistic regression, random forest, 5-fold CV); PCA and k-means clustering of Summoner's Rift games.

## Limitations
One player and ~900 games; Riot keeps only about 2 years of matches; Arena `win` means a top-half finish; midterm dates are not in the official calendar, so only class weeks and finals are modeled; observational data, so calendar effects are associations, not causal effects.
