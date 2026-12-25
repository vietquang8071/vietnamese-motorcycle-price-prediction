"""Offline cleaning and release verification for the Indian used bike CSV."""

import argparse
import csv
import hashlib
import io
import json
import math
import re
import unicodedata
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from src.data_collection.kaggle_motorcycles import (
    DATASET, FIELDS, SOURCE_SHA256, profile_csv,
)

SCHEMA = {
    "model_name": "string", "model_year": "Int64", "kms_driven": "Float64",
    "owner": "string", "location": "string", "mileage_kmpl": "Float64",
    "power_bhp": "Float64", "price_inr": "Float64",
}
OWNERS = {"first owner", "second owner", "third owner", "fourth owner or more"}
QUANTITY = r"([+-]?[0-9]+(?:\.[0-9]+)?)"
RPM = r"(?: (?:@|at) (?:[0-9]+|[0-9]{1,3},[0-9]{3}) rpm)?"
FLAGS = re.ASCII | re.I
PATTERNS = {
    "model_year": re.compile(r"([+-]?[0-9]+)"),
    "kms_driven": re.compile(QUANTITY + r" ?km", FLAGS),
    "mileage": re.compile(r"(?:Mileage )?" + QUANTITY + r" ?kmpl", FLAGS),
    "power": re.compile(QUANTITY + r" ?bhp" + RPM, FLAGS),
    "price": re.compile(QUANTITY),
}
INTERIM = Path("data/interim/kaggle/used_bikes_india/1")
OUTPUTS = {
    "audit": INTERIM / "cleaned_audit.csv",
    "metadata": INTERIM / "cleaning_audit.csv",
    "eligible": Path("data/processed/kaggle/used_bikes_india/1/used_bikes_india_clean.csv"),
    "report": Path("docs/data_cleaning/data_quality_report.json"),
}
REFERENCE = Path(__file__).resolve().parents[2] / "docs/data_cleaning/data_quality_investigation.json"


def normalize(value: str) -> str:
    """Preserve case and punctuation while normalizing NFC and whitespace."""
    return " ".join(unicodedata.normalize("NFC", value).split())


def _unmatched(key: str, text: str) -> str:
    if key == "kms_driven" and text.casefold().startswith("mileage "):
        return "SOURCE_FIELD_CONTAMINATION"
    if re.fullmatch(r"(?:Mileage )?[+-]?(?:nan|inf(?:inity)?)(?: ?(?:km|kmpl|bhp))?", text, FLAGS):
        return "NONFINITE_VALUE"
    if key == "price":
        return "INVALID_TARGET"
    if key == "model_year":
        return "INVALID_MODEL_YEAR"
    if re.search(r"[0-9] *- *[0-9]", text):
        return "RANGE"
    if text.casefold() == "liquid cooled":
        return "SOURCE_FIELD_CONTAMINATION"
    unit = re.fullmatch(r"(?:Mileage )?" + QUANTITY + r" ?([a-z/]+)", text, FLAGS)
    if unit or re.search(r"[0-9] *(?:kw|ps|hp|cc|kms|miles|mi|km/l)\b", text, FLAGS):
        return "UNSUPPORTED_UNIT"
    return "UNSUPPORTED_FORMAT"


def parse(key: str, raw: str) -> tuple[str | int | float | None, str]:
    """Return a cleaned scalar and one reason, retaining reviewable values."""
    text = normalize(raw)
    if not text:
        return None, "WHITESPACE_ONLY" if raw else "MISSING_SOURCE"
    if key == "owner" and text not in OWNERS:
        return text, "INVALID_CATEGORY"
    if key not in PATTERNS:
        return text, ""
    match = PATTERNS[key].fullmatch(text)
    if not match:
        return None, _unmatched(key, text)
    token = match[1]
    if key == "model_year":
        digits = token.removeprefix("+").lstrip("0")
        if not digits.isdigit() or len(digits) > 19 or int(digits) > 2**63 - 1:
            return None, "INVALID_MODEL_YEAR"
        year = int(digits)
        return year, "YEAR_REVIEW" if year < 1980 or year > 2021 else ""
    value = float(token)
    if not math.isfinite(value):
        return None, "NONFINITE_VALUE"
    if key == "price" and value <= 0:
        return None, "ZERO_TARGET" if value == 0 else "NEGATIVE_TARGET"
    if key == "kms_driven" and value == 0:
        return 0.0, "ZERO_DISTANCE_REVIEW"
    if value <= 0:
        return None, "INVALID_PHYSICAL_VALUE"
    return value, ""


def _groups(frame: pd.DataFrame, keys: list[str], mode: str = "all") -> dict:
    groups = frame.groupby(keys, dropna=False, sort=False)
    sizes = groups.size()
    if mode != "all":
        varied = groups.price_inr.nunique(dropna=False).gt(1)
        sizes = sizes[varied if mode == "different" else ~varied]
    sizes = sizes[sizes.gt(1)]
    return {"groups": len(sizes), "affected": int(sizes.sum()),
            "excess": int((sizes - 1).sum())}


def _duplicates(raw, text, clean, eligible):
    keys = list(SCHEMA)[:-1]
    proxy = ["model_name", "model_year", "kms_driven", "owner"]
    parsed = _groups(clean, list(SCHEMA))
    return {
        "original": _groups(raw, FIELDS),
        "normalized": _groups(text, FIELDS),
        "parsed": parsed,
        "original_predictors": _groups(raw, FIELDS[:-1]),
        "same_price": parsed,
        "constant_price_groups": _groups(clean, keys, "same"),
        "different_prices": _groups(clean, keys, "different"),
        "eligible_predictors": _groups(eligible, keys, "different"),
        "complete_predictors": _groups(clean.dropna(subset=keys), keys),
        "proxy": _groups(clean.dropna(subset=proxy), proxy),
    }


def clean_records(raw: pd.DataFrame) -> tuple[dict, dict]:
    """Transform decoded records in source order and return tables and diagnostics."""
    raw = raw.reset_index(drop=True)
    text = raw.apply(lambda column: column.map(normalize))
    clean = pd.DataFrame(index=raw.index)
    ids = pd.Series([f"used_bikes_india:1:{i+1}" for i in raw.index], dtype="string")
    audit = pd.DataFrame({"source_id": ids})
    reasons = {}
    numeric = {}
    for key, (name, dtype) in zip(FIELDS, SCHEMA.items()):
        values, codes = zip(*(parse(key, value) for value in raw[key]))
        clean[name] = pd.array(values, dtype=dtype)
        reason = pd.Series(codes, dtype="string").replace("", pd.NA)
        audit[f"{name}_reason"] = reason
        counts = reason.value_counts().to_dict()
        reasons[name] = counts
        if key in PATTERNS:
            missing = int(text[key].eq("").sum())
            invalid = sum(counts.get(code, 0) for code in
                          ("ZERO_TARGET", "NEGATIVE_TARGET", "INVALID_PHYSICAL_VALUE"))
            valid = int(clean[name].count())
            numeric[key] = dict(valid=valid, parsed=valid + invalid, missing=missing,
                                invalid=invalid, failed=len(raw) - valid - missing - invalid)

    keep = clean.price_inr.notna()
    eligible = clean.loc[keep].reset_index(drop=True)
    audit["eligible"] = keep
    audit["eligible_position"] = keep.cumsum().where(keep).astype("Int64")
    audit["exclusion_reason"] = audit.price_inr_reason.where(~keep)
    exclusions = audit.exclusion_reason.value_counts().to_dict()
    if (clean.dtypes.astype(str).to_dict() != SCHEMA or list(clean) != list(SCHEMA)
            or len(raw) != len(clean) or not ids.is_unique
            or len(raw) != len(eligible) + sum(exclusions.values())
            or not eligible.price_inr.map(lambda x: math.isfinite(x) and x > 0).all()):
        raise ValueError("Output reconciliation failed")

    pairs = pd.DataFrame({"raw": raw.model_name, "text": text.model_name}).drop_duplicates()
    report = {
        "original_empty": raw.eq("").sum().to_dict(),
        "normalized_empty": text.eq("").sum().to_dict(),
        "normalized_changes": text.ne(raw).sum().to_dict(),
        "model_names": {"original": raw.model_name.nunique(), "normalized": clean.model_name.nunique(),
                        "collisions": int(pairs.text.value_counts().gt(1).sum())},
        "numeric": numeric, "reason_counts": reasons,
        "accepted_rpm": int((text.power.str.endswith("rpm") & clean.power_bhp.notna()).sum()),
        "distance_mileage_prefix": int(text.kms_driven.str.startswith("Mileage ").sum()),
        "distance_yes": int(text.kms_driven.eq("Yes Km").sum()),
        "location_descriptors": int(text.location.str.contains(
            r"\b(?:district|city|road|nagar|village|dist)\b", case=False).sum()),
        "extrema": {k: [float(clean[k].min()), float(clean[k].max())]
                    if clean[k].count() else [None, None]
                    for k in SCHEMA if SCHEMA[k] != "string"},
        "duplicates": _duplicates(raw, text, clean, eligible),
        "grouping": {
            "original": "All source rows, eight decoded strings",
            "normalized": "All source rows, eight NFC whitespace-normalized strings",
            "parsed": "All audit rows, eight canonical fields",
            "original_predictors": "All source rows, seven decoded predictors",
            "same_price": "All audit rows, repeated combinations of predictors and target",
            "constant_price_groups": "Audit predictor groups with one target state",
            "different_prices": "Audit predictor groups with multiple target states including null",
            "eligible_predictors": "Eligible predictor groups with multiple prices",
            "complete_predictors": "Audit rows with all seven predictors present",
            "proxy": "Audit rows with complete model name, year, distance and owner",
        },
        "audit_nulls": clean.isna().sum().to_dict(),
        "eligible_nulls": eligible.isna().sum().to_dict(),
        "total_nulls": int(clean.isna().sum().sum()),
        "rows_with_null": int(clean.isna().any(axis=1).sum()),
        "population": dict(raw=len(raw), audit=len(clean), eligible=len(eligible),
                           excluded=sum(exclusions.values()), exclusions=exclusions,
                           duplicate_removals=0, outlier_removals=0),
    }
    clean.insert(0, "source_id", ids)
    return {"audit": clean, "metadata": audit, "eligible": eligible}, report


def _verify_release(report: dict) -> None:
    reference = json.loads(REFERENCE.read_text(encoding="utf-8"))
    if reference["sha256"] != report["sha256"] or report["input_bytes"] != 727407:
        raise ValueError("Unexpected source size or investigation checksum")
    impact = reference["impact"]
    expected = {
        "duplicates": reference["duplicates"],
        "total_nulls": impact["total_nulls"], "rows_with_null": impact["rows_with_null"],
        "audit_nulls": dict(zip(SCHEMA, (impact["nulls"][k] for k in FIELDS))),
        "eligible_nulls": dict(zip(SCHEMA, (impact["eligible_nulls"][k] for k in FIELDS))),
        "numeric": {key: {metric: reference["numeric"][key][metric] for metric in values}
                    for key, values in report["numeric"].items()},
        "population": dict(raw=7857, audit=7857, eligible=7826, excluded=31,
                           exclusions={"ZERO_TARGET": 31}, duplicate_removals=0, outlier_removals=0),
        "model_names": dict(original=1724, normalized=1718, collisions=6),
        "accepted_rpm": 11, "distance_mileage_prefix": 1985, "distance_yes": 3,
        "normalized_changes": {k: reference["profiles"][k]["normalized"] for k in FIELDS},
        "extrema": {"model_year": [1950, 2021], "kms_driven": [0, 1000000],
                    "mileage_kmpl": [5, 104], "power_bhp": [7, 197.3], "price_inr": [2000, 3000000]},
    }
    for key, value in expected.items():
        if report[key] != value:
            raise ValueError(f"Release regression in {key}. Review TASK-03.1 before publishing.")
    report["verification"] = {"expected": expected, "all_matched": True}


def _publish(root: Path, source: Path, frames: dict, report: dict) -> None:
    paths = {key: root / relative for key, relative in OUTPUTS.items()}
    raw_roots = {(root / "data/raw").resolve(), Path("data/raw").resolve(),
                 Path(__file__).resolve().parents[2] / "data/raw"}
    if len(set(paths.values())) != len(paths):
        raise ValueError("Conflicting output paths")
    for path in paths.values():
        if (path.resolve() != path or path == source or not path.is_relative_to(root)
                or any(p.name == "raw" and p.parent.name == "data" for p in path.parents)
                or any(path.is_relative_to(raw) for raw in raw_roots)
                or path.exists() and (not path.is_file() or path.samefile(source))):
            raise ValueError(f"Unsafe output destination: {path}")

    with ExitStack() as stack:
        staged = {}
        report["artifacts"] = {}
        for key, path in paths.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            directory = stack.enter_context(TemporaryDirectory(dir=path.parent))
            temp = Path(directory) / path.name
            staged[path] = temp
            if key == "report":
                temp.write_bytes((json.dumps(report, sort_keys=True, indent=2,
                                             allow_nan=False) + "\n").encode())
                continue
            frame = frames[key]
            frame.to_csv(temp, index=False, lineterminator="\n", encoding="utf-8")
            restored = pd.read_csv(temp, dtype=frame.dtypes.to_dict(), keep_default_na=False,
                                   na_values=[""])
            if not restored.equals(frame):
                raise ValueError(f"CSV round-trip failed for {key}")
            report["artifacts"][key] = {
                "path": OUTPUTS[key].as_posix(), "sha256": hashlib.sha256(temp.read_bytes()).hexdigest(),
                "rows": len(frame), "columns": list(frame), "dtypes": frame.dtypes.astype(str).to_dict(),
            }

        # Keep old files for rollback on ordinary publication errors. Report goes last.
        published = {}
        try:
            for path, temp in staged.items():
                backup = temp.with_suffix(".previous") if path.exists() else None
                if backup:
                    backup.write_bytes(path.read_bytes())
                temp.replace(path)
                published[path] = backup
        except OSError:
            for path, backup in reversed(published.items()):
                if backup:
                    backup.replace(path)
                else:
                    path.unlink(missing_ok=True)
            raise


def run(input_path: Path, root: Path = Path(".")) -> dict:
    """Validate the pinned release and publish verified local CSVs and aggregate JSON."""
    source = input_path.resolve(strict=True)
    data = source.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != SOURCE_SHA256:
        raise ValueError("Checksum mismatch. Supply the original Kaggle v1 bikes.csv.")
    profile_csv(data)
    records = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    header = next(records)
    raw = pd.DataFrame(records, columns=header, dtype="string")
    frames, report = clean_records(raw)
    report.update(dataset_id=DATASET, source_version=1, sha256=digest, rules_version=1,
                  input_bytes=len(data), input_rows=len(raw), input_columns=FIELDS,
                  governance="Offline cleaning only. Training, redistribution, commercial and deployment rights unverified.",
                  limitations=["Unknown price stage", "Repeated attributes do not establish vehicle identity",
                               "Null keys compare equal except in complete predictor and proxy diagnostics"])
    _verify_release(report)
    _publish(root.resolve(), source, frames, report)
    return report


def main(argv: list[str] | None = None) -> None:
    """Run local cleaning with an optional output project root."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args(argv)
    try:
        counts = run(args.input, args.root)["population"]
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(1, f"Cleaning failed: {error}\n")
    print("Audit {audit}, eligible {eligible}, excluded {excluded}".format(**counts))


if __name__ == "__main__":
    main()
