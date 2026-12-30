from neon_serpent.core.high_scores import HighScoreRepository


def test_missing_file_starts_at_zero_and_record_creates_it(tmp_path):
    path = tmp_path / "scores.json"
    repository = HighScoreRepository(path)
    assert repository.best("classic") == 0
    assert repository.scores == {}
    assert repository.record("classic", 50) is True
    assert path.exists()
    assert HighScoreRepository(path).best("classic") == 50


def test_only_a_strictly_better_score_is_recorded(tmp_path):
    repository = HighScoreRepository(tmp_path / "scores.json")
    assert repository.record("classic", 50) is True
    assert repository.record("classic", 50) is False
    assert repository.record("classic", 49) is False
    assert repository.record("classic", 51) is True
    assert repository.best("classic") == 51


def test_scores_for_different_difficulties_are_independent(tmp_path):
    repository = HighScoreRepository(tmp_path / "scores.json")
    repository.record("easy", 30)
    repository.record("hard", 90)
    assert repository.best("easy") == 30
    assert repository.best("classic") == 0
    assert repository.best("hard") == 90
    assert repository.scores == {"easy": 30, "hard": 90}


def test_corrupt_or_non_object_json_is_ignored(tmp_path):
    path = tmp_path / "scores.json"
    path.write_text("{ broken json", encoding="utf-8")
    assert HighScoreRepository(path).best("classic") == 0

    path.write_text("[1, 2, 3]", encoding="utf-8")
    assert HighScoreRepository(path).best("classic") == 0

    repository = HighScoreRepository(path)
    assert repository.record("classic", 20) is True
    assert HighScoreRepository(path).best("classic") == 20
