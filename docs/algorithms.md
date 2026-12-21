# Algorithms

## Audio-feature vectors

Each track maps to a 6-D vector in [0,1]^6: energy, danceability, valence,
acousticness, normalised tempo ((bpm−40)/160 clamped), and popularity.
`track_similarity` blends cosine similarity (0.65) with same-genre (0.15),
same-artist (0.10), and tag Jaccard overlap (0.10).

## Content-based filtering

The centroid of the user's liked-track vectors is the taste profile.
Candidates score `0.7 · cos(centroid, track)` plus bonuses for liked genres,
liked/followed artists, and favorite genres. Users with no likes fall back
to cold-start.

## Collaborative filtering

User similarity is mean-centred cosine (Pearson) over co-rated tracks.
Rating prediction is the user's mean plus the similarity-weighted average of
neighbours' deviations, clamped to [1,5], with track-mean / user-mean /
global fallbacks. Predicted ratings are normalised to [0,1] for blending.

## Hybrid blending

Each strategy's scores are min-max normalised, then combined with weights
(default content 0.5, collaborative 0.3, popularity 0.2; weights are
renormalised). Reasons from all strategies are merged per track.

## Diversity (MMR)

Maximal marginal relevance reranking greedily picks the track maximising
`(1−λ)·score − λ·max_similarity_to_already_selected` (λ = 0.3), preventing
near-duplicate recommendations.

## Cold start

Favorite-genre bonus (0.35) + mood-target fit on energy/valence (0.20) +
popularity (0.45).

## Playlist sequencing

Mood presets filter on feature thresholds; tracks are then ordered along an
energy arc — `rise`, `fall`, `peak` (low→high→low interleave), `valley`, or
`flat` — and optionally greedily filled to a target duration.

## Search

Field-weighted token scoring (title 3, artist 2, tags 1.5, album/genre 1)
with exact (1.0), prefix (0.7), and one-edit fuzzy (0.5, Levenshtein) token
matches, plus a small popularity tie-breaker.
