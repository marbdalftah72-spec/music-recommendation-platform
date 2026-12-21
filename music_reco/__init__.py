"""Music Recommendation Platform — content, collaborative and hybrid reco."""
from .api import MusicPlatformAPI
from .catalog import Catalog
from .models import ListeningEvent, Playlist, Rating, Track, User
from .recommender import Recommendation, Recommender

__version__ = "1.0.0"
__all__ = ["MusicPlatformAPI", "Catalog", "Track", "User", "Rating",
           "ListeningEvent", "Playlist", "Recommender", "Recommendation",
           "__version__"]
