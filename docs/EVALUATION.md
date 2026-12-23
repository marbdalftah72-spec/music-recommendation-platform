# Evaluation

<p align="center">
  <img src="../assets/logo.svg" alt="Music Recommendation Platform logo" width="120" />
</p>

## Offline leave-one-out check

`examples/evaluate.py` builds one deterministic synthetic user per genre
(each liking four same-genre tracks from a 64-track seed catalog), holds out
one liked track at a time, and measures whether each strategy ranks the
held-out track back into its top 5 / top 10. Run it with:

```bash
python3 examples/evaluate.py
```

Measured output (32 hold-out cases, 2026-12-23):

| Strategy | Cases | Hit@5 | Hit@10 | MRR |
|---|---:|---:|---:|---:|
| content | 32 | 1.000 | 1.000 | 0.268 |
| collaborative | 32 | 0.156 | 0.344 | 0.095 |
| popularity | 32 | 0.094 | 0.188 | 0.061 |
| cold_start | 32 | 1.000 | 1.000 | 0.420 |
| hybrid | 32 | 0.781 | 1.000 | 0.336 |

## How to read this

- This is a small deterministic regression fixture, not a benchmark claim:
  the catalog and users are synthetic seed data, and same-genre likes make
  the content and cold-start signals strong by construction.
- Collaborative filtering scores lowest here because the fixture gives it no
  ratings to learn from — its signal is co-rating overlap, which this setup
  does not provide. That gap is exactly what the hybrid blend covers.
- Every strategy beats the popularity baseline on Hit@10, and hybrid reaches
  Hit@10 = 1.000 while keeping explanations and MMR diversity available.

## Test suite

```bash
python3 -m unittest discover -s tests   # 86 tests
```
