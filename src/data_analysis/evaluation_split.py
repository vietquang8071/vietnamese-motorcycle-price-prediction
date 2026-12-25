"""Offline evaluation utilities."""

import csv
import hashlib
import io
import json
import math
import platform
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd
import sklearn
from sklearn.model_selection import GroupShuffleSplit

from src.data_cleaning.motorcycles import OUTPUTS, OWNERS, SCHEMA
from src.data_collection.kaggle_motorcycles import RAW, SOURCE_SHA256

PREDICTORS = list(SCHEMA)[:-1]
CORE = PREDICTORS[:4]
IDENTITY = ["source_id", "eligible_position"]
MANIFEST = IDENTITY + ["group_id", "partition"]
REPORT_SHA256 = "926ffbf1f44b09457d7545a3aafcc32572a22bedcaefa68903be36699bfa1b50"


GROUPING_SHA256 = "7a75b826f2c7ea3719814184714cafea0893ca6a0073bc8d4c31d21091afef01"
EXPECTED_GROUPS = {"development": 5731, "test": 1433}
MANIFEST_PATH = Path("data/processed/splits/evaluation_split_v1.csv")
REPORT_PATH = Path("docs/data_analysis/evaluation_split_report.json")


def _verified_bytes(path: Path, digest: str) -> bytes:
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected checksum for {path.name}")
    return data


def read_artifact(path: Path, spec: dict) -> pd.DataFrame:
    """Read a verified TASK-03 snapshot using only empty fields as nulls."""
    data = _verified_bytes(path, spec["sha256"])
    frame = pd.read_csv(io.BytesIO(data), dtype=spec["dtypes"],
                        keep_default_na=False, na_values=[""])
    if (list(frame) != spec["columns"] or len(frame) != spec["rows"]
            or frame.dtypes.astype(str).to_dict() != spec["dtypes"]):
        raise ValueError(f"Schema or count mismatch for {path.name}")
    return frame


def record_identities(audit: pd.DataFrame, metadata: pd.DataFrame,
                      eligible: pd.DataFrame) -> pd.DataFrame:
    """Reconcile one-based source ordinals, exclusion reasons and eligible rows."""
    keep = audit.price_inr.notna()
    ids = [f"used_bikes_india:1:{i}" for i in range(1, len(audit) + 1)]
    positions = keep.cumsum().where(keep).astype("Int64")
    reasons = pd.Series(pd.NA, index=audit.index, dtype="string")
    reasons.loc[~keep] = "ZERO_TARGET"
    if (audit.source_id.isna().any() or audit.source_id.tolist() != ids
            or not metadata.source_id.equals(audit.source_id)
            or not metadata.eligible.equals(keep)
            or not metadata.eligible_position.equals(positions)
            or not metadata.exclusion_reason.equals(reasons)
            or not metadata.price_inr_reason.equals(reasons)
            or not audit.loc[keep, list(SCHEMA)].reset_index(drop=True).equals(eligible)
            or not all(math.isfinite(v) and v > 0 for v in eligible.price_inr)):
        raise ValueError("Invalid audit mapping or eligible population")
    return metadata.loc[keep, IDENTITY].reset_index(drop=True)


def _derived_path(root: Path, relative: Path) -> Path:
    path = root.resolve() / relative
    if path.resolve() != path:
        raise ValueError(f"Unsafe derived input: {relative}")
    return path


def _cleaning_report(root: Path) -> dict:
    path = _derived_path(root, OUTPUTS["report"])
    return json.loads(_verified_bytes(path, REPORT_SHA256))


def verify_raw(root: Path) -> None:
    """Explicitly verify the raw release only when raw access is authorized."""
    report = _cleaning_report(root)
    raw = _verified_bytes(root / RAW, SOURCE_SHA256)
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if (next(rows, None) != report["input_columns"]
            or sum(1 for _ in rows) != report["input_rows"]):
        raise ValueError("Raw CSV contract mismatch")


def load_verified_derived(root: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return predictors and identities from verified TASK-03 outputs only."""
    return _derived(root, _cleaning_report(root))


# Keep the original entry point derived-only. Raw verification requires opt-in.
load_verified = load_verified_derived


def _derived(root: Path, report: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    frames = {key: read_artifact(_derived_path(root, Path(spec["path"])), spec)
              for key, spec in report["artifacts"].items()}
    identities = record_identities(**frames)
    return frames["eligible"][PREDICTORS], identities


def _check_predictors(x: pd.DataFrame) -> None:
    if (list(x) != PREDICTORS or x.empty
            or not x.index.equals(pd.RangeIndex(len(x)))):
        raise ValueError("Expected canonical predictors in eligible order")


def _valid_core(x: pd.DataFrame) -> pd.Series:
    return (x.model_name.str.strip().ne("") & x.model_year.gt(0)
            & x.kms_driven.ge(0) & x.kms_driven.lt(math.inf)
            & x.owner.isin(OWNERS)).fillna(False)


def candidates(x: pd.DataFrame) -> pd.DataFrame:
    """Label each group by its first eligible position within this fixed release."""
    _check_predictors(x)
    position = pd.Series(range(1, len(x) + 1))
    exact = position.groupby([x[k] for k in PREDICTORS], dropna=False).transform("min")
    core = position.groupby([x[k] for k in CORE], dropna=False).transform("min")
    valid = _valid_core(x)
    # Core validity is constant within every exact group.
    return pd.DataFrame({
        "A": exact,
        "A_complete": exact.where(x.notna().all(axis=1), position),
        "B": core.where(valid, position),
        "C": core.where(valid, exact),
    })


def _pairs(labels: pd.Series) -> int:
    sizes = labels.value_counts()
    return int((sizes * (sizes - 1) // 2).sum())


def diagnostics(x: pd.DataFrame) -> dict:
    """Summarize group sizes and unordered record pairs without disclosing keys."""
    groups = candidates(x)
    policies = {}
    for name, labels in groups.items():
        sizes = labels.value_counts()
        repeated = labels.duplicated(keep=False)
        missing = x[CORE if name in ("B", "C") else PREDICTORS].isna().any(axis=1)
        single = int(sizes.eq(1).sum())
        policies[name] = {
            "records": len(x), "groups": len(sizes),
            "singleton_groups": single, "singleton_records": single,
            "multi_groups": len(sizes) - single, "grouped_records": len(x) - single,
            "grouped_percent": round(100 * (len(x) - single) / len(x), 4),
            "missing_key": int(missing.sum()),
            "grouped_with_missing_key": int((missing & repeated).sum()),
            "size_histogram": {str(k): int(v) for k, v in sizes.value_counts().items()},
            "size_quantiles": {str(q): float(sizes.quantile(q))
                               for q in (.5, .9, .95, .99)},
            "maximum": int(sizes.max()), "pairs": _pairs(labels),
        }
    shared = groups.groupby(["A", "B"]).ngroup()
    return {
        "policies": policies,
        "core_ineligible": int((~_valid_core(x)).sum()),
        "shared_pairs_A_B": _pairs(shared),
        "groups_crossing_C": {
            key: int(groups.groupby(key).C.nunique().gt(1).sum())
            for key in ("A", "A_complete", "B")
        },
    }


def partition(x: pd.DataFrame, groups: pd.Series, fraction: float = .20,
              seed: int = 42) -> pd.Series:
    """Draw a single group-aware partition without a response variable."""
    _check_predictors(x)
    if (type(seed) is not int or not 0 <= seed < 2**32
            or not groups.index.equals(x.index) or groups.isna().any()
            or not 0 < fraction < 1 or groups.nunique() < 2
            or math.ceil(fraction * groups.nunique()) >= groups.nunique()):
        raise ValueError("Invalid groups or infeasible test fraction")
    splitter = GroupShuffleSplit(n_splits=1, test_size=fraction, random_state=seed)
    _, test = next(splitter.split(x, groups=groups))
    result = pd.Series("development", index=x.index, dtype="string")
    result.iloc[test] = "test"
    return result


def validate(manifest: pd.DataFrame, identities: pd.DataFrame, groups: pd.Series,
             bounds: tuple[float, float] = (.18, .22)) -> None:
    """Compare in eligible order against verified identities and required groups."""
    if (list(manifest) != MANIFEST or manifest.isna().any().any()
            or not manifest[IDENTITY].equals(identities)
            or not identities.source_id.is_unique
            or identities.eligible_position.tolist() != list(range(1, len(manifest) + 1))
            or not manifest.group_id.equals(groups)
            or set(manifest.partition) != {"development", "test"}
            or manifest.groupby("group_id").partition.nunique().max() != 1
            or not 0 <= bounds[0] <= manifest.partition.eq("test").mean() <= bounds[1] <= 1):
        raise ValueError("Invalid partition, identities, group isolation or ratio")


def publish_manifest(root: Path, manifest: pd.DataFrame, identities: pd.DataFrame,
                     groups: pd.Series, bounds: tuple[float, float] = (.18, .22)) -> str:
    """Freeze a previously validated private CSV without replacing existing bytes."""
    validate(manifest, identities, groups, bounds)
    return _freeze_bytes(root.resolve() / MANIFEST_PATH, _csv_bytes(manifest))


def _csv_bytes(manifest: pd.DataFrame) -> bytes:
    return manifest.to_csv(index=False, lineterminator="\n").encode()


def _freeze_bytes(path: Path, data: bytes) -> str:
    if path.resolve() != path or path.is_symlink():
        raise ValueError("Unsafe split destination")
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent) as temp:
        temp.write(data)
        temp.flush()
        try:
            path.hardlink_to(temp.name)
        except FileExistsError:
            if path.read_bytes() != data:
                raise
    return hashlib.sha256(data).hexdigest()


def prepare_v1(root: Path) -> tuple[bytes, bytes]:
    """Validate the approved draw in memory using only derived TASK-03 inputs."""
    cleaning = _cleaning_report(root)
    evidence = root / REPORT_PATH.with_name("grouping_investigation.json")
    reference = json.loads(_verified_bytes(evidence, GROUPING_SHA256))
    x, ids = _derived(root, cleaning)
    summary = diagnostics(x)
    if (any(reference[key] != value for key, value in summary.items())
            or any(summary["groups_crossing_C"].values())):
        raise ValueError("Stage A grouping regression")

    groups = candidates(x).C
    labels = partition(x, groups, fraction=.20, seed=42)
    manifest = ids.assign(group_id=groups, partition=labels)
    validate(manifest, ids, groups)
    partitions = {}
    contained = 0
    for name, expected in EXPECTED_GROUPS.items():
        selected = groups[labels == name]
        if selected.nunique() != expected:
            raise ValueError(f"Unexpected {name} group count")
        contained += _pairs(selected)
        partitions[name] = {
            "records": len(selected), "groups": expected,
            "record_ratio": len(selected) / len(x),
            "group_ratio": expected / groups.nunique(),
        }
    stats = summary["policies"]["C"]
    if contained != stats["pairs"]:
        raise ValueError("Linked pairs cross partitions")

    data = _csv_bytes(manifest)
    report = {
        "dataset": cleaning["dataset_id"], "version": cleaning["source_version"],
        "cleaning_report_sha256": REPORT_SHA256, "grouping_report_sha256": GROUPING_SHA256,
        "artifact_sha256": {k: v["sha256"] for k, v in cleaning["artifacts"].items()},
        "grouping": {
            "strategy": "Candidate C V1", "complete_valid_key": CORE,
            "fallback": PREDICTORS, "null_equality": "same field only in fallback",
            "label": "first eligible position", "statistics": stats,
        },
        "split": {"algorithm": "GroupShuffleSplit", "n_splits": 1,
                  "random_state": 42, "test_size": .20, "record_bounds": [.18, .22]},
        "partitions": partitions,
        "validation": {
            "complete_eligible_coverage": True, "identity_mapping_verified": True,
            "excluded_records_present": 0, "record_overlap": 0, "group_overlap": 0,
            "contained_pairs": contained, "record_ratio_accepted": True,
        },
        "manifest_sha256": hashlib.sha256(data).hexdigest(),
        "environment": {"python": platform.python_version(), "pandas": pd.__version__,
                        "scikit_learn": sklearn.__version__},
        "limitations": [
            "Grouping proxies may merge distinct vehicles or miss related records.",
            "Earlier quality reports included full-population target summaries.",
            "Historical portal coverage and observation dates are uncertain.",
        ],
    }
    payload = json.dumps(report, sort_keys=True, indent=2, allow_nan=False)
    return data, (payload + "\n").encode()


def freeze_v1(root: Path) -> None:
    """Publish a reproducible V1 pair or verify an identical existing freeze."""
    root = root.resolve()
    outputs = prepare_v1(root)
    if outputs != prepare_v1(root):
        raise ValueError("V1 reproduction mismatch")
    paths = (root / MANIFEST_PATH, root / REPORT_PATH)
    for path in paths:
        if path.resolve() != path or path.is_symlink():
            raise ValueError("Unsafe split destination")
    if any(path.exists() for path in paths):
        if not all(path.is_file() and path.read_bytes() == data
                   for path, data in zip(paths, outputs)):
            raise FileExistsError("Incomplete or conflicting V1 freeze")
        return
    for path, data in zip(paths, outputs):
        _freeze_bytes(path, data)
        _verified_bytes(path, hashlib.sha256(data).hexdigest())
