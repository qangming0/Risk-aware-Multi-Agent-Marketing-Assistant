import pytest

from evaluation.live.runner import _acquire_run_lock, _release_run_lock


def test_experiment_lock_excludes_another_handle_and_releases(tmp_path):
    path=tmp_path/'run.lock'
    with path.open('a+b') as first:
        _acquire_run_lock(first)
        first_locked=True
        try:
            with path.open('a+b') as second:
                with pytest.raises(BlockingIOError):
                    _acquire_run_lock(second)
            _release_run_lock(first)
            first_locked=False
            with path.open('a+b') as second:
                _acquire_run_lock(second)
                _release_run_lock(second)
        finally:
            if first_locked:
                _release_run_lock(first)
