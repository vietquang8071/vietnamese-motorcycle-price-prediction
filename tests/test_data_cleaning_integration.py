"""Exercise publication on a synthetic release in isolated directories."""

import csv
import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from src.data_cleaning import motorcycles as bikes


@pytest.fixture
def release(tmp_path, monkeypatch):
    source = tmp_path / "bikes.csv"
    row = ["X\n 125", "2017", "20 Km", "first owner", "NA", "35 kmpl", "10 bhp", "100"]
    other = ["Y", "1950", "Mileage 35 Kmpl", "Other", "", "  ", "10 PS", "200"]
    with source.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(bikes.FIELDS)
        writer.writerows([row, row, ["X 125", *row[1:]], other,
                          [*other[:-1], "0"], [*other[:-1], "300"]])
    monkeypatch.setattr(bikes, "SOURCE_SHA256", hashlib.sha256(source.read_bytes()).hexdigest())
    # Synthetic counts intentionally differ from the pinned real-release reference.
    monkeypatch.setattr(bikes, "_verify_release", lambda report: None)
    return source


def test_cli_round_trip(release, tmp_path, capsys):
    before = release.read_bytes()
    args = ["--input", str(release), "--root", str(tmp_path)]
    bikes.main(args)
    assert "Audit 6, eligible 5, excluded 1" in capsys.readouterr().out
    paths = {k: tmp_path / p for k, p in bikes.OUTPUTS.items()}
    first = {k: p.read_bytes() for k, p in paths.items()}
    report = json.loads(first["report"])
    tables = {}
    for key, artifact in report["artifacts"].items():
        assert hashlib.sha256(first[key]).hexdigest() == artifact["sha256"]
        tables[key] = pd.read_csv(paths[key], dtype=artifact["dtypes"],
                                  keep_default_na=False, na_values=[""])
    audit, metadata, eligible = tables["audit"], tables["metadata"], tables["eligible"]
    assert list(eligible) == list(bikes.SCHEMA)
    assert eligible.dtypes.astype(str).to_dict() == bikes.SCHEMA
    assert audit.source_id.tolist() == metadata.source_id.tolist() == [
        f"used_bikes_india:1:{i}" for i in range(1, 7)]
    assert metadata.eligible_position.fillna(-1).tolist() == [1, 2, 3, 4, -1, 5]
    assert metadata.loc[4, "exclusion_reason"] == "ZERO_TARGET"
    assert metadata.loc[4, "kms_driven_reason"] == "SOURCE_FIELD_CONTAMINATION"
    assert metadata.loc[4, "owner_reason"] == "INVALID_CATEGORY"
    assert metadata.loc[4, "model_year_reason"] == "YEAR_REVIEW"
    assert metadata.loc[4, "mileage_kmpl_reason"] == "WHITESPACE_ONLY"
    assert eligible.equals(audit.loc[metadata.eligible, list(bikes.SCHEMA)].reset_index(drop=True))
    assert eligible.location.iloc[0] == "NA"
    assert eligible.price_inr.tolist() == [100, 100, 100, 200, 300]
    assert report["audit_nulls"]["price_inr"] == 1
    assert report["eligible_nulls"]["kms_driven"] == 2
    assert report["population"]["exclusions"] == {"ZERO_TARGET": 1}
    assert report["reason_counts"]["power_bhp"] == {"UNSUPPORTED_UNIT": 3}
    groups = report["duplicates"]
    pair = dict(groups=1, affected=2, excess=1)
    triple = dict(groups=1, affected=3, excess=2)
    assert groups["original"] == groups["eligible_predictors"] == pair
    for key in ("normalized", "parsed", "same_price", "complete_predictors",
                "different_prices", "proxy", "constant_price_groups"):
        assert groups[key] == triple
    bikes.main(args)
    assert before == release.read_bytes()
    assert first == {k: p.read_bytes() for k, p in paths.items()}


@pytest.mark.parametrize("failure", ["absent", "checksum", "header", "broken", "empty"])
def test_cli_failure(failure, release, tmp_path, monkeypatch, capsys):
    if failure == "absent":
        release.unlink()
    elif failure == "checksum":
        release.write_bytes(b"drift")
    else:
        data = {"header": b"wrong,header\n1,2", "broken": release.read_bytes() + b'"', "empty": b""}
        release.write_bytes(data[failure])
        monkeypatch.setattr(bikes, "SOURCE_SHA256", hashlib.sha256(data[failure]).hexdigest())
    with pytest.raises(SystemExit) as error:
        bikes.main(["--input", str(release), "--root", str(tmp_path)])
    assert error.value.code == 1
    assert "Cleaning failed" in capsys.readouterr().err
    assert not any((tmp_path / path).exists() for path in bikes.OUTPUTS.values())


def test_unsafe_paths(release, tmp_path, monkeypatch):
    for path in [Path("data/raw/another.csv"), Path("bikes.csv"), bikes.OUTPUTS["metadata"]]:
        monkeypatch.setitem(bikes.OUTPUTS, "audit", path)
        with pytest.raises(ValueError, match="Unsafe|Conflicting"):
            bikes.run(release, tmp_path)


def test_rollback(release, tmp_path, monkeypatch):
    first = tmp_path / bikes.OUTPUTS["audit"]
    first.parent.mkdir(parents=True)
    first.write_bytes(b"previous")
    replace = Path.replace

    def fail_second(path, destination):
        if destination == tmp_path / bikes.OUTPUTS["metadata"]:
            raise OSError("publish failed")
        return replace(path, destination)

    monkeypatch.setattr(Path, "replace", fail_second)
    with pytest.raises(OSError, match="publish failed"):
        bikes.run(release, tmp_path)
    assert first.read_bytes() == b"previous"
    assert not (tmp_path / bikes.OUTPUTS["report"]).exists()
