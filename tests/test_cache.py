# test_cache.py
# Checks that downloaded files are saved, reused, and replaced when they get old.
# monkeypatch.chdir works in an empty folder, so your real cache isn't touched.

import os
import time

from src.cache import MAX_AGE_DAYS, read_cache, save_cache


# What comes out is exactly what went in
def test_save_then_read(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    save_cache("52.204-21.dita", b"clause text")
    assert read_cache("52.204-21.dita") == b"clause text"


# Nothing has been saved yet
def test_nothing_saved(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert read_cache("52.204-21.dita") is None


# A copy older than the limit is ignored, so a fresh one gets downloaded
def test_old_copy_is_ignored(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    save_cache("52.204-21.dita", b"old text")

    # Pretend the file was saved one day past the limit
    old_time = time.time() - (MAX_AGE_DAYS + 1) * 24 * 60 * 60
    os.utime(os.path.join("cache", "52.204-21.dita"), (old_time, old_time))

    assert read_cache("52.204-21.dita") is None