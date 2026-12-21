"""JSON persistence for catalog, users, ratings and events."""
from __future__ import annotations

import json
import os
from typing import List

from .catalog import Catalog
from .models import ListeningEvent, Rating, Track, User
from .users import UserRegistry


def save_json(data, path: str) -> str:
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False, sort_keys=True)
    return path


def load_json(path: str):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def catalog_to_data(catalog: Catalog) -> List[dict]:
    return [t.to_dict() for t in catalog.all()]


def catalog_from_data(data: List[dict]) -> Catalog:
    return Catalog(Track.from_dict(item) for item in data)


def export_state(catalog: Catalog, users: UserRegistry,
                 ratings: List[Rating], events: List[ListeningEvent]) -> dict:
    return {
        "version": 1,
        "tracks": catalog_to_data(catalog),
        "users": [u.to_dict() for u in users.all()],
        "ratings": [r.to_dict() for r in ratings],
        "events": [e.to_dict() for e in events],
    }


def save_state(path: str, catalog: Catalog, users: UserRegistry,
               ratings: List[Rating], events: List[ListeningEvent]) -> str:
    return save_json(export_state(catalog, users, ratings, events), path)


def load_state(path: str) -> dict:
    """Return {'catalog', 'users', 'ratings', 'events'} rebuilt objects."""
    data = load_json(path)
    users = UserRegistry()
    for item in data.get("users", []):
        users.register(User.from_dict(item))
    return {
        "catalog": catalog_from_data(data.get("tracks", [])),
        "users": users,
        "ratings": [Rating(**r) for r in data.get("ratings", [])],
        "events": [ListeningEvent(**e) for e in data.get("events", [])],
    }
