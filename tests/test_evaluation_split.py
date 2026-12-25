"""Synthetic TASK-04.1 checks. No local release required."""

import hashlib
import json
import os
import stat
from pathlib import Path

import pandas as pd
import pytest

from src.data_analysis import evaluation_split as split
from src.data_cleaning.motorcycles import FIELDS, SCHEMA, clean_records


def example():
    row = ["X", 2019, 0, "first owner", "NA", 30, 10]
    rows = [row, row, [*row[:4], "Y", 30, 10]]
    rows += [["X", 2019, None, "first owner", place, 30, 10]
             for place in [None, None, "<NA>", "NA"]]
    rows += [[name, *row[1:]] for name in "ABC"]
    return pd.DataFrame(rows, columns=list(SCHEMA)[:-1]).astype(
        {key: value for key, value in SCHEMA.items() if key != "price_inr"}
    )


def identities():
    return pd.DataFrame({
        "source_id": [f"used_bikes_india:1:{i}" for i in range(2, 12)],
        "eligible_position": range(1, 11),
    })


def test_groups_and_union():
    x = example()
    groups = split.candidates(x)
    assert groups.A.tolist() == [1, 1, 3, 4, 4, 6, 7, 8, 9, 10]
    assert groups.A_complete.tolist() == [1, 1, 3, 4, 5, 6, 7, 8, 9, 10]
    assert groups.B.tolist() == [1, 1, 1, 4, 5, 6, 7, 8, 9, 10]
    assert groups.C.tolist() == [1, 1, 1, 4, 4, 6, 7, 8, 9, 10]
    for i in x.index:
        assert (groups.C.eq(groups.C[i]) ==
                (groups.A.eq(groups.A[i]) | groups.B.eq(groups.B[i]))).all()
    assert groups.equals(split.candidates(x.copy()))


@pytest.mark.parametrize("column,value", [
    ("model_name", None), ("model_year", None), ("owner", None),
    ("owner", "Other"), ("kms_driven", -1), ("model_year", 0),
])
def test_b_requires_valid_key(column, value):
    x = example()
    x.loc[:2, column] = value
    g = split.candidates(x)
    assert g.B.is_unique
    assert g.C.equals(g.A)


def test_aggregate():
    result = split.diagnostics(example())
    c = result["policies"]["C"]
    assert c["size_histogram"] == {"1": 5, "2": 1, "3": 1}
    assert c["grouped_percent"] == 50
    assert result["shared_pairs_A_B"] == 1
    assert result["policies"]["A"]["grouped_with_missing_key"] == 2
    assert json.loads(json.dumps(result, allow_nan=False)) == result


def test_target_excluded_and_reproducible():
    x = example()
    groups = split.candidates(x).C
    first = split.partition(x, groups)
    assert first.equals(split.partition(x.copy(), groups.copy()))
    assert set(first) == {"development", "test"}
    assert first.groupby(groups).nunique().max() == 1
    assert groups[first == "test"].nunique() == 2
    with pytest.raises(ValueError):
        split.candidates(x.assign(price_inr=1))
    with pytest.raises(ValueError):
        split.partition(x.assign(price_inr=0), groups)


@pytest.mark.parametrize("kwargs", [
    {"fraction": 0}, {"fraction": 1}, {"fraction": .99}, {"seed": -1}, {"seed": None},
])
def test_invalid_configuration(kwargs):
    x = example()
    with pytest.raises(ValueError):
        split.partition(x, split.candidates(x).C, **kwargs)


def test_bad_groups():
    x = example()
    for groups in [pd.Series(1, index=x.index), pd.Series([1, 2])]:
        with pytest.raises(ValueError):
            split.partition(x, groups)


def manifest():
    m = identities()
    m["group_id"] = split.candidates(example()).C
    m["partition"] = ["development"] * 8 + ["test"] * 2
    return m


def test_validate():
    split.validate(manifest(), identities(), split.candidates(example()).C)
    with pytest.raises(ValueError):
        split.validate(manifest(), identities(), split.candidates(example()).C,
                       bounds=(.21, .25))


@pytest.mark.parametrize("field,value", [
    ("source_id", "used_bikes_india:1:3"), ("eligible_position", 2),
    ("source_id", "used_bikes_india:1:1"), ("partition", "unknown"),
    ("group_id", 42), ("partition", "test"), ("partition", None),
])
def test_invalid_manifest(field, value):
    m = manifest()
    m.loc[0, field] = value
    with pytest.raises(ValueError):
        split.validate(m, identities(), split.candidates(example()).C, bounds=(0, 1))


def test_incomplete():
    with pytest.raises(ValueError):
        split.validate(manifest().iloc[:-1], identities(), split.candidates(example()).C)


def test_freeze(tmp_path):
    m = manifest()
    def publish(frame):
        return split.publish_manifest(tmp_path, frame, identities(), split.candidates(example()).C)

    digest = publish(m)
    path = tmp_path / "data/processed/splits/evaluation_split_v1.csv"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    assert publish(m) == digest
    with pytest.raises(FileExistsError):
        publish(m.assign(partition=["development"] * 7 + ["test", "test", "development"]))
    with pytest.raises(ValueError):
        publish(m.assign(price_inr=1))
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest


def test_artifact(tmp_path):
    path = tmp_path / "synthetic.csv"
    x = example()
    x.to_csv(path, index=False)
    spec = dict(columns=list(x), dtypes=x.dtypes.astype(str).to_dict(), rows=10,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    assert split.read_artifact(path, spec).equals(x)
    with pytest.raises(ValueError):
        split.read_artifact(path, dict(spec, columns=list(x)[::-1]))
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="checksum"):
        split.read_artifact(path, spec)
    with pytest.raises(FileNotFoundError):
        split.read_artifact(tmp_path / "missing", spec)


@pytest.mark.parametrize("fault", [None, "source_id", "eligible_position",
                                   "exclusion_reason", "eligible", "target"])
def test_traceability(fault):
    row = ["X", "2019", "0 Km", "first owner", "NA", "30 kmpl", "10 bhp"]
    frames, _ = clean_records(pd.DataFrame([row + [p] for p in ["1", "0", "2"]],
                                           columns=FIELDS, dtype="string"))
    if fault is None:
        ids = split.record_identities(**frames)
        assert ids.eligible_position.tolist() == [1, 2]
        assert ids.source_id.tolist() == ["used_bikes_india:1:1", "used_bikes_india:1:3"]
        return
    if fault == "target":
        frames["eligible"].loc[0, "price_inr"] = float("inf")
        frames["audit"].loc[0, "price_inr"] = float("inf")
    else:
        frames["metadata"].loc[1, fault] = frames["metadata"].loc[0, fault]
    with pytest.raises(ValueError):
        split.record_identities(**frames)


@pytest.fixture
def synthetic_release(tmp_path, monkeypatch):
    from src.data_cleaning import motorcycles

    raw = tmp_path / split.RAW
    raw.parent.mkdir(parents=True)
    raw.write_text(",".join(FIELDS) + "\n"
                   "X,2010,1 Km,first owner,NA,30 kmpl,10 bhp,1\n"
                   "X,2010,1 Km,first owner,,30 kmpl,10 bhp,0\n")
    digest = hashlib.sha256(raw.read_bytes()).hexdigest()
    monkeypatch.setattr(motorcycles, "SOURCE_SHA256", digest)
    monkeypatch.setattr(motorcycles, "_verify_release", lambda report: None)
    motorcycles.run(raw, tmp_path)
    report = tmp_path / motorcycles.OUTPUTS["report"]
    monkeypatch.setattr(split, "SOURCE_SHA256", digest)
    monkeypatch.setattr(split, "REPORT_SHA256", hashlib.sha256(report.read_bytes()).hexdigest())
    return tmp_path


@pytest.mark.parametrize("loader", ["load_verified_derived", "load_verified"])
def test_derived_loading_never_opens_raw(synthetic_release, monkeypatch, loader):
    raw = synthetic_release / split.RAW
    original_open = Path.open

    def guard(path, *args, **kwargs):
        if path == raw:
            pytest.fail("Derived loading opened the raw release")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guard)
    x, ids = getattr(split, loader)(synthetic_release)
    assert list(x) == list(SCHEMA)[:-1]
    assert x.location.tolist() == ["NA"]
    assert ids.eligible_position.tolist() == [1]


@pytest.mark.parametrize("key", ["report", "audit", "metadata", "eligible"])
def test_derived_loader_rejects_corruption(synthetic_release, key):
    (synthetic_release / split.OUTPUTS[key]).write_bytes(b"drift")
    with pytest.raises(ValueError, match="checksum"):
        split.load_verified_derived(synthetic_release)


def test_derived_loader_rejects_redirect_to_raw(synthetic_release):
    path = synthetic_release / split.OUTPUTS["eligible"]
    path.unlink()
    path.symlink_to(synthetic_release / split.RAW)
    with pytest.raises(ValueError, match="Unsafe"):
        split.load_verified_derived(synthetic_release)


def test_optional_raw_verification(synthetic_release):
    raw = synthetic_release / split.RAW
    split.verify_raw(synthetic_release)
    raw.write_bytes(b"drift")
    with pytest.raises(ValueError, match="checksum"):
        split.verify_raw(synthetic_release)
    raw.unlink()
    x, ids = split.load_verified_derived(synthetic_release)
    assert len(x) == len(ids) == 1


@pytest.mark.skipif(os.name != "posix", reason="Requires POSIX permission bits")
def test_private_manifest_permissions(tmp_path):
    split.publish_manifest(tmp_path, manifest(), identities(), split.candidates(example()).C)
    assert stat.S_IMODE((tmp_path / split.MANIFEST_PATH).stat().st_mode) == 0o600


def test_combined_closure_with_two_repeated_exact_groups():
    x = example()
    x.loc[7] = x.loc[2]
    g = split.candidates(x)
    assert g.A.tolist() == [1, 1, 3, 4, 4, 6, 7, 3, 9, 10]
    assert g.C.tolist() == [1, 1, 1, 4, 4, 6, 7, 1, 9, 10]
    result = split.diagnostics(x)
    assert result["shared_pairs_A_B"] == 2
    assert result["policies"]["C"]["pairs"] == 7
    assert result["groups_crossing_C"] == {"A": 0, "A_complete": 0, "B": 0}


def test_aggregate_report_closure():
    path = Path(__file__).resolve().parents[1] / "docs/data_analysis/grouping_investigation.json"
    report = json.loads(path.read_bytes())
    policies = report["policies"]
    assert report["population"] == "eligible"
    assert report["groups_crossing_C"] == {"A": 0, "A_complete": 0, "B": 0}
    for policy in policies.values():
        sizes = {int(k): v for k, v in policy["size_histogram"].items()}
        assert sum(sizes.values()) == policy["groups"]
        assert sum(k * v for k, v in sizes.items()) == policy["records"] == 7826
        assert sum(k * (k - 1) // 2 * v for k, v in sizes.items()) == policy["pairs"]
    assert policies["C"]["pairs"] == (
        policies["A"]["pairs"] + policies["B"]["pairs"] - report["shared_pairs_A_B"]
    )


def test_symlink(tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    (tmp_path / "data").symlink_to(other)
    with pytest.raises(ValueError):
        split.publish_manifest(tmp_path, manifest(), identities(), split.candidates(example()).C)
    assert not list(other.iterdir())


def test_freeze_derived_only(tmp_path, monkeypatch):
    from src.data_cleaning import motorcycles

    raw = tmp_path / "synthetic.csv"
    raw.write_text(",".join(FIELDS) + "\n" + "".join(
        f"X{i},2010,1 Km,first owner,NA,30 kmpl,10 bhp,{i}\n" for i in range(6)
    ))
    monkeypatch.setattr(motorcycles, "SOURCE_SHA256", hashlib.sha256(raw.read_bytes()).hexdigest())
    monkeypatch.setattr(motorcycles, "_verify_release", lambda report: None)
    cleaning = motorcycles.run(raw, tmp_path)
    data = (tmp_path / motorcycles.OUTPUTS["report"]).read_bytes()
    monkeypatch.setattr(split, "REPORT_SHA256", hashlib.sha256(data).hexdigest())
    spec = cleaning["artifacts"]["eligible"]
    x = split.read_artifact(tmp_path / spec["path"], spec)[split.PREDICTORS]
    evidence = tmp_path / "docs/data_analysis/grouping_investigation.json"
    evidence.parent.mkdir(parents=True)
    evidence.write_text(json.dumps(split.diagnostics(x)))
    monkeypatch.setattr(split, "GROUPING_SHA256", hashlib.sha256(evidence.read_bytes()).hexdigest())
    monkeypatch.setattr(split, "EXPECTED_GROUPS", {"development": 4, "test": 1})

    split.freeze_v1(tmp_path)
    csv_path = tmp_path / "data/processed/splits/evaluation_split_v1.csv"
    report_path = evidence.with_name("evaluation_split_report.json")
    first = csv_path.read_bytes(), report_path.read_bytes()
    report = json.loads(first[1])
    assert report["manifest_sha256"] == hashlib.sha256(first[0]).hexdigest()
    assert report["partitions"]["test"]["records"] == 1
    assert list(pd.read_csv(csv_path)) == split.MANIFEST
    split.freeze_v1(tmp_path)
    assert first == (csv_path.read_bytes(), report_path.read_bytes())

    report["split"]["random_state"] = 43
    report_path.write_text(json.dumps(report))
    with pytest.raises(FileExistsError):
        split.freeze_v1(tmp_path)
    assert json.loads(report_path.read_bytes()) == report
    assert csv_path.read_bytes() == first[0]
    report_path.unlink()
    with pytest.raises(FileExistsError):
        split.freeze_v1(tmp_path)
    assert not report_path.exists()
