# applied-data-exploration
DSA 210 (Sabancı University) term project: **Does my League of Legends play depend on tilt, the clock, and the exam calendar?**

The dataset is my own League of Legends match history (Riot ID `1nvest#1415`), downloaded through the official Riot Games API (match-v5).

## Hypotheses
1. **Tilt:** after a losing streak, my probability of losing the next game goes up.
2. **Late night:** I perform worse (win rate, KDA, CS/min, damage/min) in games that start late at night.
3. **Exam weeks:** during Sabancı University midterm and final periods, my play volume and performance change compared to normal weeks.

## Data
| Source | How | File |
|---|---|---|
| Match history (personal) | Riot API, match-v5 via `src/collect_matches.py` | `data/raw/` (local only, gitignored) |
| My per-game stats | `src/build_dataset.py` | `data/processed/matches.csv` |
| Sabancı academic calendar | public calendar, entered by hand | `data/external/` |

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

## Methods (planned)
EDA and visualization, hypothesis testing (chi-square, permutation tests), logistic regression for win probability, classification, clustering of play sessions, PCA on performance metrics.
