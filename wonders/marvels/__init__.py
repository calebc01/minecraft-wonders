"""One-of-a-kind sights. A world gets a handful of these, and never the same one twice.

Each is a function decorated with @marvel, which says where it can stand and carries the only book that will ever mention it.
"""
from .stage import CATALOGUE, build                    # noqa: F401
from . import ships, sky, crash, giants, places, follies, toys, beasts                       # noqa: F401  (each adds itself to CATALOGUE)
