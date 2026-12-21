"""Human-readable Markdown/text reports."""
from __future__ import annotations

from typing import List

from .analytics import Analytics
from .catalog import Catalog
from .models import Playlist, User
from .recommender import Recommendation
from .utils import format_duration


def catalog_report(catalog: Catalog) -> str:
    summary = Analytics(catalog).catalog_summary()
    lines = ["# Catalog Report", "",
             f"- Tracks: {summary['track_count']}",
             f"- Artists: {summary['artist_count']}",
             f"- Genres: {summary['genre_count']}",
             f"- Total duration: {format_duration(summary['total_duration_sec'])}",
             f"- Average energy: {summary['avg_energy']}",
             f"- Average valence: {summary['avg_valence']}",
             f"- Year range: {summary['year_range'][0]}-{summary['year_range'][1]}",
             "", "## Genres", ""]
    for genre, count in summary["genres"].items():
        lines.append(f"- {genre}: {count}")
    lines += ["", "## Most Popular", ""]
    for track in catalog.top_popular(10):
        lines.append(f"- {track.title} — {track.artist} "
                     f"({track.genre}, popularity {track.popularity:.2f})")
    return "\n".join(lines) + "\n"


def recommendation_report(user: User, recommendations: List[Recommendation]) -> str:
    lines = [f"# Recommendations for {user.name}", ""]
    if not recommendations:
        lines.append("No recommendations available.")
    for i, rec in enumerate(recommendations, 1):
        t = rec.track
        lines.append(f"{i}. **{t.title}** — {t.artist} ({t.genre}) "
                     f"score {rec.score:.3f}")
        for reason in rec.reasons:
            lines.append(f"   - {reason}")
    return "\n".join(lines) + "\n"


def playlist_report(catalog: Catalog, playlist: Playlist) -> str:
    lines = [f"# {playlist.name}", "", playlist.description, ""]
    total = 0.0
    for i, tid in enumerate(playlist.track_ids, 1):
        if tid in catalog:
            t = catalog.get(tid)
            total += t.duration_sec
            lines.append(f"{i}. {t.title} — {t.artist} "
                         f"[{format_duration(t.duration_sec)}] energy {t.energy:.2f}")
    lines += ["", f"Total duration: {format_duration(total)} "
                  f"({len(playlist.track_ids)} tracks)"]
    return "\n".join(lines) + "\n"


def user_report(analytics: Analytics, user: User) -> str:
    s = analytics.user_summary(user.id)
    lines = [f"# Listening Report: {user.name}", "",
             f"- Plays: {s['plays']}",
             f"- Listening time: {format_duration(s['listening_sec'])}",
             f"- Skip rate: {s['skip_rate']:.1%}",
             f"- Completion rate: {s['completion_rate']:.1%}",
             "", "## Top Genres", ""]
    lines += [f"- {g}: {c}" for g, c in s["top_genres"]] or ["- (none yet)"]
    lines += ["", "## Top Artists", ""]
    lines += [f"- {a}: {c}" for a, c in s["top_artists"]] or ["- (none yet)"]
    return "\n".join(lines) + "\n"
