# Motion Plausibility Profiler

Which volunteered bird records deserve a second look, and how can a map show that honestly?

A small project on iNaturalist bird records in France, inspired by the motion plausibility profiles in Isenberg et al. (2022). It is **not** a reproduction of that work.

## What is inside
| Page (`Docs/demo/`) | What it does |
|---|---|
| `map.html` | Map, filters, coverage grid, motion profile, per-record verdicts, expert notes |
| `report.html` | Method step by step, EDA, comparison and references |
| `index.html` | Data quality checks, statistics, speed rule vs Isolation Forest |
| `study.html` | Pilot study: map only vs map with speed profile |

## Data
5,202 records, 999 users, 373 species. The map shows 3,187 openly licensed, non-obscured records from users with at least two. Users are pseudonymised, not anonymised.

## Method
1. Load, deduplicate and label records (no time, no location, obscured).
2. Compute the implied speed between consecutive records of one user, allowing for GPS accuracy. Gaps over 24 h are "cannot be judged".
3. Flag with a speed rule, Isolation Forest, Local Outlier Factor, One-Class SVM, Robust Mahalanobis, Random Forest and a rule + forest hybrid.
4. Evaluate by injecting errors into 5% of assessable records (10 random runs).

## Results (average precision, random = 0.05)
| Injected error | Best method | AP | Best unsupervised AI | AP |
|---|---|---|---|---|
| Moved location | Speed rule (min of neighbours) | 0.72 | Robust Mahalanobis | 0.29 |
| Wrong clock | Random Forest (supervised) | 0.49 | Robust Mahalanobis | 0.13 |

The Random Forest learned from the same type of injected errors, so it has an advantage.

## Run it
Python 3.10+.
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m http.server -d Docs/demo   # open http://localhost:8000/map.html
```
The demo works from the included files and needs internet for map tiles and libraries.

To rebuild the results, put the `batch_*.json` files in `Data/raw/` (not included because of size), then:
```bash
python scripts/run_pipeline.py
python scripts/report.py
python -m pytest tests
```

## Pilot study
`study.html` gives 2 practice trials and two sets of 8, counterbalanced over 4 groups. **It has not been run with participants yet.** Analyse the saved answers with:
```bash
python scripts/analyze_study.py folder_with_answer_files
```
Do not commit participant files.

## Limitations
- A flag is a reason to check, not proof of error. Cars, trains and planes can explain high speeds.
- There is no ground truth. Injected errors may differ from real ones.
- The data is heavily biased: most records are from May, and a few users contribute a large share.
- The 25 and 200 km/h thresholds are design choices and have not been tuned.
- In the study, unchanged records are only assumed correct, and changed ones were selected to give speeds above 25 km/h.

## Credits and references
Bird data: iNaturalist contributors, each record under its own Creative Commons licence. Map: © OpenStreetMap contributors.

- Isenberg et al. (2022). Do you believe your (social media) data? IEEE TVCG. doi:10.1109/TVCG.2022.3141605
- Full reference list: `Docs/demo/report.html`

Parts of the code were written with AI assistance (Claude).
