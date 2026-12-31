# cache.py

# Keeps a copy of every downloaded clause file in the cache folder,
# so the same clause isn't downloaded again on every run.

import os
import time

CACHE_FOLDER = "cache"
MAX_AGE_DAYS = 30  # the FAR and DFARS get updated, so older copies are downloaded again

# Returns a saved file, or None if there isn't one or it's too old.
# With max_age_days=None, a file never gets too old.
def read_cache(name: str, max_age_days: int | None = MAX_AGE_DAYS):
    path = os.path.join(CACHE_FOLDER, name)
    if not os.path.isfile(path):
        return None

    age_in_seconds = time.time() - os.path.getmtime(path)
    if max_age_days is not None and age_in_seconds > max_age_days * 24 * 60 * 60:  # days -> hours -> minutes -> seconds
        return None

    # "rb" reads the file exactly as it was downloaded
    with open(path, "rb") as file:
        return file.read()


# Saves a downloaded file for next time
def save_cache(name: str, content: bytes):
    os.makedirs(CACHE_FOLDER, exist_ok=True) # makes the folder the first time around

    with open(os.path.join(CACHE_FOLDER, name), "wb") as file:
        file.write(content)