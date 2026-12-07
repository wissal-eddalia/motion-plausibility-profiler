# Motion Plausibility Profiler

**Problem:** Volunteered geographic data (e.g., geotagged wildlife observations) can contain
errors and biases: edited locations, wrong timestamps, or batch uploads.
**Approach:** For each user, I compute the speed implied between consecutive observations,
classify points into plausibility classes, visualize them interactively, and rank users
with an unsupervised anomaly detector.
**Goal:** Turn visual red flags into a machine-readable plausibility signal, and evaluate it
honestly using injected anomalies.

> This is an independent, small-scale project inspired by the idea of motion plausibility
> profiles in Isenberg et al., 2022 (*Do you believe your (social media) data?*, IEEE TVCG).
> It is not a reproduction of that work.

## Live demo
[Link to GitHub Pages demo]

## Data
iNaturalist public API, one region and one taxon group. Obscured/blurred locations are
excluded. See `docs/data.md` for details and license.

## Method
1. Collect and clean observations
2. Compute implied speed (haversine distance / time gap)
3. Assign plausibility classes (0 km/h, <5, <10, <25, <80, <200, ≥200 km/h, Δt = 0)
4. Interactive profile view (Altair)
5. Per-user features and Isolation Forest scoring
6. Evaluation with injected anomalies

## Results
*(add screenshots and key numbers here)*

## Limitations
- No ground truth for real errors
- Thresholds chosen by hand
- One platform only
- Flags are red flags, not proof of error

## Run it
```bash
pip install -r requirements.txt
jupyter notebook notebooks/01_collect_data.ipynb
```

## Repository structure
```
data/        raw and processed data (not committed if large)
notebooks/   analysis notebooks
src/         reusable code
docs/        notes and figures
```
