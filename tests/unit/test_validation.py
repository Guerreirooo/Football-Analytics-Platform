import sys
import pandas as pd
import pytest

from processing import validation
from processing.transform import matches_to_dataframe, teams_to_dataframe
from processing.validation import validate_matches, validate_teams
from tests.factories import MATCHES_2024, MATCHES_2025, TEAMS, make_team

TEAM_IDS = set(TEAMS)

@pytest.fixture
def matches():
    return matches_to_dataframe({"matches": MATCHES_2024 + MATCHES_2025})

@pytest.fixture
def teams():
    return teams_to_dataframe({"teams": [make_team(t, *TEAMS[t]) for t in TEAMS]})

def test_valid_dataset_has_no_rejections(matches):
    result = validate_matches(matches, TEAM_IDS)
    assert result.rejected.empty
    assert len(result.valid) == len(matches)

def test_unplayed_matches_are_valid(matches):
    result = validate_matches(matches, TEAM_IDS)
    assert (result.valid["status"] == "TIMED").sum() == 1

def _set(column, value):
    def mutate(df):
        df.loc[df.index[0], column] = value
    return mutate

@pytest.mark.parametrize("rule, mutate", [
    ("winner_mismatch", _set("winner", "AWAY_TEAM")),
    ("unknown_team", _set("home_team_id", 999)),
    ("same_home_and_away_team", _set("away_team_id", 1)),
    ("negative_goals", _set("home_goals", -1)),
    ("halftime_exceeds_fulltime", _set("home_goals_ht", 5)),
    ("missing_required_field", _set("status", None)),
    ("finished_without_score", _set("home_goals", pd.NA)),
])

def test_each_rule_rejects_the_broken_match(matches, rule, mutate):
    mutate(matches)
    result = validate_matches(matches, TEAM_IDS)
    assert len(result.rejected) == 1
    assert rule in result.rejected.iloc[0]["reject_reason"]
    assert len(result.valid) == len(matches) - 1

def test_duplicate_match_ids_reject_both_copies(matches):
    duplicated = pd.concat([matches, matches.iloc[[0]]], ignore_index=True)
    result = validate_matches(duplicated, TEAM_IDS)
    assert len(result.rejected) == 2
    assert result.rejected["reject_reason"].str.contains("duplicate_match_id").all()

def test_unseen_status_is_accepted_with_a_warning(matches, caplog):
    matches.loc[matches.index[1], "status"] = "POSTPONED"
    with caplog.at_level("WARNING", logger="processing.validation"):
        result = validate_matches(matches, TEAM_IDS)
    assert result.rejected.empty
    assert "POSTPONED" in caplog.text

def test_valid_teams_pass(teams):
    assert validate_teams(teams).rejected.empty

def test_duplicate_team_ids_are_rejected(teams):
    result = validate_teams(pd.concat([teams, teams.iloc[[0]]], ignore_index=True))
    assert len(result.rejected) == 2

def test_team_without_a_name_is_rejected(teams):
    teams.loc[0, "name"] = None
    result = validate_teams(teams)
    assert len(result.rejected) == 1
    assert "missing_required_field" in result.rejected.iloc[0]["reject_reason"]

@pytest.fixture
def workspace(tmp_path, monkeypatch):
    for name in ("PROCESSED_DIR", "VALIDATED_DIR", "QUARANTINE_DIR"):
        monkeypatch.setattr(validation, name, tmp_path / name.split("_")[0].lower())
    source = tmp_path / "processed" / "PL"
    source.mkdir(parents=True)
    teams_to_dataframe({"teams": [make_team(t, *TEAMS[t]) for t in TEAMS]}).to_parquet(
        source / "teams.parquet", index=False)
    matches_to_dataframe({"matches": MATCHES_2024}).to_parquet(source / "matches.parquet", index=False)
    for name in validation.PASS_THROUGH:
        pd.DataFrame({"x": [1]}).to_parquet(source / f"{name}.parquet", index=False)
    return tmp_path

def run_step(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["validation", *args])
    return validation.main()

def corrupt_first_match(workspace):
    path = workspace / "processed" / "PL" / "matches.parquet"
    df = pd.read_parquet(path)
    df.loc[df.index[0], "winner"] = "AWAY_TEAM"
    df.to_parquet(path, index=False)

def test_clean_data_is_published(workspace, monkeypatch):
    assert run_step(monkeypatch) == 0
    published = {p.name for p in (workspace / "validated" / "PL").iterdir()}
    assert published == {"teams.parquet", "matches.parquet", "competitions.parquet",
                         "seasons.parquet", "standings.parquet"}

def test_rejected_rows_block_publication_and_go_to_quarantine(workspace, monkeypatch):
    corrupt_first_match(workspace)
    assert run_step(monkeypatch) == 1
    assert not (workspace / "validated" / "PL").exists()
    csv = (workspace / "quarantine" / "matches_rejected.csv").read_text(encoding="utf-8")
    assert "winner_mismatch" in csv

def test_a_failed_validation_removes_the_previous_output(workspace, monkeypatch):
    assert run_step(monkeypatch) == 0
    corrupt_first_match(workspace)
    assert run_step(monkeypatch) == 1
    assert not (workspace / "validated" / "PL").exists()

def test_max_rejected_tolerates_a_few_rows(workspace, monkeypatch):
    corrupt_first_match(workspace)
    assert run_step(monkeypatch, "--max-rejected", "1") == 0
    published = pd.read_parquet(workspace / "validated" / "PL" / "matches.parquet")
    assert len(published) == 5
    assert (workspace / "quarantine" / "matches_rejected.csv").exists()

def test_if_the_old_output_cannot_be_removed_the_step_fails_loudly(workspace, monkeypatch):
    assert run_step(monkeypatch) == 0

    def deny(path, *args, **kwargs):
        raise PermissionError("sem permissão")

    monkeypatch.setattr(validation.shutil, "rmtree", deny)
    with pytest.raises(PermissionError):
        run_step(monkeypatch)