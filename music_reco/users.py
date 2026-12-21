"""User registry and taste-profile management."""
from __future__ import annotations

from typing import Dict, List, Optional

from .errors import DuplicateError, NotFoundError
from .models import User
from .utils import dedupe_preserve_order


class UserRegistry:
    def __init__(self):
        self._users: Dict[str, User] = {}

    def __len__(self) -> int:
        return len(self._users)

    def register(self, user: User, replace: bool = False) -> User:
        if user.id in self._users and not replace:
            raise DuplicateError(f"user already exists: {user.id}")
        self._users[user.id] = user
        return user

    def get(self, user_id: str) -> User:
        try:
            return self._users[user_id]
        except KeyError:
            raise NotFoundError(f"user not found: {user_id}")

    def find(self, user_id: str) -> Optional[User]:
        return self._users.get(user_id)

    def all(self) -> List[User]:
        return list(self._users.values())

    def remove(self, user_id: str) -> User:
        user = self.get(user_id)
        del self._users[user_id]
        return user

    # -- taste actions -------------------------------------------------
    def like(self, user_id: str, track_id: str) -> User:
        user = self.get(user_id)
        if track_id not in user.liked_track_ids:
            user.liked_track_ids.append(track_id)
        if track_id in user.disliked_track_ids:
            user.disliked_track_ids.remove(track_id)
        return user

    def dislike(self, user_id: str, track_id: str) -> User:
        user = self.get(user_id)
        if track_id not in user.disliked_track_ids:
            user.disliked_track_ids.append(track_id)
        if track_id in user.liked_track_ids:
            user.liked_track_ids.remove(track_id)
        return user

    def follow_artist(self, user_id: str, artist: str) -> User:
        user = self.get(user_id)
        if artist not in user.followed_artists:
            user.followed_artists.append(artist)
        return user

    def unfollow_artist(self, user_id: str, artist: str) -> User:
        user = self.get(user_id)
        if artist in user.followed_artists:
            user.followed_artists.remove(artist)
        return user

    def set_favorite_genres(self, user_id: str, genres: List[str]) -> User:
        user = self.get(user_id)
        user.favorite_genres = dedupe_preserve_order(
            [g.strip().lower() for g in genres if g.strip()])
        return user

    def update_targets(self, user_id: str, energy=None, valence=None) -> User:
        from .utils import clamp
        user = self.get(user_id)
        if energy is not None:
            user.target_energy = clamp(energy)
        if valence is not None:
            user.target_valence = clamp(valence)
        return user
