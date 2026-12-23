# Contributing

<p align="center">
  <img src="assets/logo.svg" alt="Music Recommendation Platform logo" width="96" />
</p>

Thanks for your interest in the Music Recommendation Platform.

## Ground rules

- Pure Python 3 standard library — no third-party dependencies.
- Keep every `MusicPlatformAPI` method returning JSON-serialisable dicts.
- New behaviour needs a test; the suite must stay green.

## Development

```bash
python3 -m unittest discover -s tests   # 86 tests
python3 -m music_reco demo
python3 examples/evaluate.py            # offline strategy evaluation
```

## Pull requests

- One focused change per pull request, with the tests that cover it.
- Describe the recommendation signal or behaviour you changed and why.
- Do not commit generated state files (`state.json`) or caches.
