# TASK-04.1 — Frozen evaluation split V1

**Complete.** The owner approved Candidate C V1, the split parameters and private publication. Stage B used only authorized derived inputs. The [aggregate report](evaluation_split_report.json) records configuration and validation results.

## Evidence and access boundary

The [acquisition evidence](../data_collection/task_02_public_dataset_acquisition.md) identifies ropali/used-bike-price-in-india version 1. Kaggle CC0 metadata leaves upstream training, redistribution, commercial and deployment rights unresolved. Keep record-level artifacts private.

The [TASK-03 report](../data_cleaning/data_quality_report.json) and all three CSVs matched their pinned SHA-256 digests, ordered columns, declared nullable types and counts. See the [aggregate investigation](grouping_investigation.json) for digests. Only empty fields decode as null. Both audit files contained 7,857 matching source ordinals. The 31 ZERO_TARGET exclusions had null eligible positions. The remaining 7,826 rows matched the eligible file in order, with unique source identities, consecutive one-based positions and finite positive targets. The pinned report records zero duplicate and outlier removals. Raw input verification remains TASK-03 evidence. Stage A used only derived files.

Prices were used only to check eligibility and projection integrity. The grouping input contained exactly seven predictors. TASK-02 and TASK-03 already summarized full-release quality and targets, so future test outcomes have some prior aggregate exposure.

## Candidate logic

A matches all seven canonical values with null equal only to null in the same field. A_complete instead assigns each incomplete row its own group. B matches present model name, positive canonical integer year, finite nonnegative distance and an accepted owner category. Preserve review years and zero distance. Nonqualifying rows are singletons in B. C uses B when valid and A otherwise. No imputation or text sentinel.

Every A class has one core tuple and therefore one validity state. A valid A class lies wholly within one B class. An invalid A class contains only B singletons. Thus every union component is either a valid B class or one fallback A class. The smaller complete-only exact relation is also contained. No graph traversal is needed. The first one-based eligible position in each class is a deterministic label for the pinned ordering. Disjoint classes cannot share a first position. Reordering invalidates this convention.

## Production sensitivity results

All policies cover 7,826 eligible records. Each singleton represents one record. Missing counts refer to the seven predictors for A variants and the four core fields before fallback for B and C. Quantiles use linear interpolation across groups, including singletons. The JSON contains full size histograms.

| Policy | Groups | Singletons | Multi groups | Grouped records | Missing key / grouped among missing | p50 / p90 / p95 / p99 | Max | Linked pairs |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| A | 7,416 | 7,139 | 277 | 687 (8.78%) | 3,054 / 576 | 1 / 1 / 1 / 2 | 8 | 641 |
| A_complete | 7,770 | 7,715 | 55 | 111 (1.42%) | 3,054 / 0 | 1 / 1 / 1 / 1 | 3 | 57 |
| B | 7,510 | 7,242 | 268 | 584 (7.46%) | 1,983 / 0 | 1 / 1 / 1 / 2 | 5 | 377 |
| C | 7,164 | 6,682 | 482 | 1,144 (14.62%) | 1,983 / 560 | 1 / 1 / 2 / 3 | 8 | 953 |

A independently reproduces TASK-03's historical 277 groups and 687 affected records using predictors alone. Requiring complete keys loses 222 repeated groups and 576 grouped records. Shared parsing failures can make unrelated records look identical. All 1,983 incomplete core keys lack distance. Of those, C links 560 records in 214 exact groups and leaves 1,423 singletons. The largest fallback group has eight records versus five for complete cores.

B joins multiple A classes in 214 of 268 repeated groups. In 212 groups there are multiple distinct observed seller locations. A can miss related observations when locations or specifications change. B can join unrelated motorcycles with common model, year, owner category and rounded odometer readings. Locations have uncertain granularity. These differences warrant caution and cannot adjudicate identity.

**Approved C with null-equal exact fallback.** A and B share 65 unordered pairs. C contains every A, A_complete and B class without a single crossing. Its 953 pairs equal 641 + 377 − 65, proving that no extra pairs were introduced beyond the union. C protects 312 links missed by A and 576 missed by B. The 7,164 groups, p99 of three and maximum of eight support a group-based draw without a dominant cluster. We prioritize keeping plausible repeats together at the cost of potentially grouping distinct vehicles. Changes in model text or distance can still evade both rules. No proxy establishes physical identity or eliminates leakage.

## Approved configuration and verified results

GroupShuffleSplit used one draw with n_splits=1, test_size=0.20 and random_state=42. It samples groups, so the test record share can vary. The predeclared inclusive range of 18–22% allows 10% relative variation around the intended share and reserves at least 78% for development. The observed count falls within 1,409–1,721. No seed search or alternative partitioning was used.

| Partition | Records | Record share | Groups | Group share |
|---|---:|---:|---:|---:|
| Development | 6,277 | 80.2070% | 5,731 | 79.9972% |
| Test | 1,549 | 19.7930% | 1,433 | 20.0028% |
| Total | 7,826 | 100% | 7,164 | 100% |

Every eligible identity and position occurs exactly once. All 31 excluded rows remain outside the split. The partitions share zero records and zero groups. All 953 linked pairs remain within one partition. Checksums for both evidence reports and all three derived inputs matched before and after publication. No test outcomes were summarized.

## Freeze and verification

The private, Git-ignored file `data/processed/splits/evaluation_split_v1.csv` contains source_id, eligible_position, group_id and partition in eligible order. Keep all four outside model inputs. Verify the digest and source mapping before consuming assignments. The manifest was published with owner-only permissions (0600).

| Output | SHA-256 |
|---|---|
| Private manifest | `b44822e15ca17c0c9606b30d8ac56eadc0d465a4580aa7f731d0e1134013e397` |
| Aggregate report | `5467373c3c2626c481a3667931ca237653955f8dfa0f6d40ec34ee2dc9d9befd` |

For routine verification, compare both files with the approved digests above without drawing a partition. From the repository root on systems with GNU sha256sum, run

```bash
sha256sum data/processed/splits/evaluation_split_v1.csv docs/data_analysis/evaluation_split_report.json
```

Stage B produced byte-identical outputs under Python hash seeds 1 and 99 with split seed 42. The original publisher recomputed the draw twice and used exclusive hard links. Identical reruns preserved inodes and modification times. It rejects conflicting bytes and incomplete pairs. Each file is published atomically on supported filesystems. An interruption between publications can leave one file missing.

### Manual recovery of an incomplete freeze

A fresh checkout normally contains only the aggregate report because the manifest is private. A missing file in the authorized evaluation workspace requires review.

1. Stop writers and downstream use. Leave the surviving file in place. Do not run `freeze_v1`, `prepare_v1` or the manifest publisher for recovery.
2. Check the surviving file against the approved SHA-256 above from a trusted revision. Confirm the pinned TASK-03 inputs and grouping report match the same release. Stop and escalate to the owner if either path is redirected, both files are missing, or any digest differs.
3. With owner approval, obtain the missing report from the reviewed Git revision or the missing manifest from an authorized private backup. Verify the candidate in a separate restricted location against the corresponding digest above. If no verified copy exists, keep evaluation blocked and request a recovery decision.
4. Have a single authorized operator restore only the absent file using exclusive creation that fails if a destination already exists. Preserve the survivor. Keep the manifest private and Git-ignored. Stop if the destination appears or the restore fails.
5. Recheck both hashes, the manifest digest recorded in the report, file permissions and the one-to-one mapping against verified eligible identities. Resume only after review. Never delete, overwrite or replace a conflicting artifact.

On POSIX filesystems the private manifest should have mode 0600. The regression test checks this on POSIX. Filesystems without hard links cannot use the publisher. On mounts with emulated modes or other access controls, verify effective permissions and directory access separately before using private data.

Stage B verification passed 37 focused tests. The full suite in an isolated copy without private data passed 319 tests, with zero failures and two optional historical Chotot snapshot skips. Synthetic fixtures verified conflicting manifests, changed configuration and incomplete freezes.

TASK-04.2 through TASK-04.7 and TASK-05 use development data only. TASK-06 and TASK-07 select models on development data with five-fold GroupKFold subject to sufficient groups, reasonable fold sizes and subgroup support. Fit all learned preprocessing within each training fold. Freeze configuration before TASK-08 evaluates the test set once using primary MAE in INR and the V2 secondary metrics.

## Stage A grouping reproduction

From the repository root with Python 3.12.16, pandas 3.1.1 and scikit-learn 1.9.1, run the following read-only comparison with assertions enabled. Use `load_verified_derived(root)` in [evaluation_split.py](../../src/data_analysis/evaluation_split.py) for the pinned cleaning report and three derived CSVs. It rejects redirected input paths and returns the seven predictors and a separate identity table. The existing `load_verified(root)` name preserves the call signature and return values but now skips raw verification. Only callers separately authorized to check raw bytes, header and row count should explicitly call `verify_raw(root)` before derived loading. The final check compares every serialized byte with the stored aggregate.

```bash
python - <<'PY'
import hashlib
import json
from pathlib import Path
from src.data_analysis import evaluation_split as s

data = s.OUTPUTS["report"].read_bytes()
assert hashlib.sha256(data).hexdigest() == s.REPORT_SHA256
specs = json.loads(data)["artifacts"]
x, ids = s.load_verified_derived(Path("."))
assert len(ids) == 7826 and ids.source_id.is_unique and ids.eligible_position.is_unique
g = s.candidates(x)
report = s.diagnostics(x)
p = report["policies"]
assert not any(report["groups_crossing_C"].values())
assert p["C"]["pairs"] == p["A"]["pairs"] + p["B"]["pairs"] - report["shared_pairs_A_B"]
report.update(
    population="eligible", dataset="ropali/used-bike-price-in-india", version=1,
    cleaning_report_sha256=s.REPORT_SHA256,
    artifact_sha256={k: v["sha256"] for k, v in specs.items()},
    missing_by_predictor=x.isna().sum().to_dict(),
    B_groups_with_multiple_A=int(g.groupby("B").A.nunique().gt(1).sum()),
    B_groups_with_multiple_known_locations=int(x.location.groupby(g.B).nunique().gt(1).sum()),
    C_missing_core_maximum=int(g.C[x[s.CORE].isna().any(axis=1)].value_counts().max()),
    C_complete_core_maximum=int(g.C[x[s.CORE].notna().all(axis=1)].value_counts().max()),
)
payload = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
path = Path("docs/data_analysis/grouping_investigation.json")
assert path.read_bytes() == payload
print(hashlib.sha256(payload).hexdigest())
PY
```

Two runs matched SHA-256 `7a75b826f2c7ea3719814184714cafea0893ca6a0073bc8d4c31d21091afef01`. The focused command `python -m pytest tests/test_evaluation_split.py -q` passed 36 tests. The full command `python -m pytest tests/ -v` ran in an isolated copy of src, tests and the aggregate JSON without private data. It passed 318 tests with zero failures and two optional Chotot snapshot skips.
