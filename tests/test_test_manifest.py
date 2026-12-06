"""lab/test_manifest.py: declarative validation, fail-closed preflight, shards, receipts and report."""
import _thread
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from lab import prereg
from lab import test_manifest as tm


ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Fixture(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "registry").mkdir()
        (self.root / "registry" / "rounds.csv").write_text(
            ",".join(tm.registry.FIELDS) + "\n", encoding="utf-8")

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def manifest(self, entries, **extra):
        return {"schema_version": 1, "entries": entries, **extra}

    def synthetic_entry(self, **overrides):
        entry = {"id": "s1", "profiles": ["synthetic"],
                 "runner": {"kind": "unittest", "target": "tests.test_lab"},
                 "data": {"mode": "synthetic"}}
        entry.update(overrides)
        return entry

    def real_entry(self, entry_id="R1", lane="r1", prereg_extra="", **overrides):
        text = (f"# PREREG: {lane} ({entry_id}). Synthetic manifest fixture\n"
                f"- **Registry id:** {entry_id}\n{prereg_extra}")
        self.write(f"experiments/{lane}/PREREG.md", text)
        entry = {
            "id": entry_id,
            "path": f"experiments/{lane}",
            "registry_id": entry_id,
            "profiles": ["full", "real"],
            "runner": {"kind": "qx_legacy"},
            "inputs": {"prereg": f"experiments/{lane}/PREREG.md"},
            "data": {"mode": "real",
                     "needs": [{"path": "data/x", "class": "REFETCH"}],
                     "read_window": {"start": "2022-01-01", "end": "2023-01-01"}},
        }
        for key, value in overrides.items():
            if key in ("data", "inputs"):
                entry[key].update(value)
            else:
                entry[key] = value
        return entry

    def freeze(self, lane="r1"):
        return prereg.freeze(self.root / "experiments" / lane / "PREREG.md")

    def register(self, entry_id="R1", lane="r1", **overrides):
        row = {name: "" for name in tm.registry.FIELDS}
        row.update({"id": entry_id, "date": "2026-01-01", "lane": lane, "title": "fixture",
                    "status": "REGISTERED", "verdict": "PENDING", "trials": "1",
                    "path": f"experiments/{lane}"})
        sidecar = self.root / "experiments" / lane / "PREREG.sha256"
        if sidecar.exists():
            # Real-data entries need the registry row to carry the frozen PREREG digest (M-18).
            row["prereg_sha"] = sidecar.read_text().strip()
        row.update(overrides)
        with (self.root / "registry" / "rounds.csv").open("a", newline="", encoding="utf-8") as stream:
            csv.DictWriter(stream, fieldnames=tm.registry.FIELDS, lineterminator="\n").writerow(row)
        return row

    def add_data(self, relative="data/x"):
        path = self.root / relative
        path.mkdir(parents=True, exist_ok=True)
        return path

    def python_entry(self, entry_id="p", code="import sys; sys.exit(0)", **overrides):
        values = dict(
            id=entry_id, profiles=("synthetic",),
            runner={"kind": "python", "argv": ["{python}", "-c", code]},
            data={"mode": "synthetic"}, resource_class="cpu_light", timeout_seconds=10,
            path="lane")
        values.update(overrides)
        return tm.Entry(**values)

    def add_qx_binary(self):
        return self.write("engine/target/release/qx", "#!/bin/sh\nexit 0\n")

    def validate(self, *entries, **extra):
        return tm.validate_manifest(self.manifest(list(entries), **extra), self.root)


class RepositoryManifestTests(unittest.TestCase):
    def test_repository_manifest_loads_and_synthetic_profile_is_ci_safe(self):
        manifest = tm.load_manifest(root=ROOT)
        self.assertEqual(manifest.path, "research/test_manifest.json")
        self.assertEqual(len(manifest.sha256), 64)
        synthetic = tm.select_entries(manifest, "synthetic")
        self.assertTrue(synthetic)
        self.assertTrue(all(entry.data["mode"] in ("none", "synthetic") for entry in synthetic))
        self.assertTrue(all("real" not in entry.profiles for entry in synthetic))
        ids = {entry.id for entry in manifest.entries}
        self.assertIn("synthetic-forecast", ids)
        self.assertIn("synthetic-test-manifest", ids)
        self.assertIn("R271", ids)

    def test_plan_exposes_shards_and_github_matrix(self):
        manifest = tm.load_manifest(root=ROOT)
        plan = tm.plan_manifest(manifest, "synthetic", ROOT, max_parallel=3)
        self.assertEqual(plan["profile"], "synthetic")
        self.assertEqual(plan["entry_count"], len(plan["entries"]))
        self.assertEqual(plan["shard_count"], len(plan["shards"]))
        self.assertEqual(plan["max_parallel"], 3)
        self.assertFalse(plan["needs_engine"])
        self.assertEqual(len(plan["matrix"]["include"]), plan["shard_count"])
        for row in plan["matrix"]["include"]:
            self.assertGreaterEqual(row["timeout_minutes"], 1)
            self.assertLessEqual(row["timeout_minutes"], 350)
            self.assertEqual(row["needs_engine"], False)

    def test_load_manifest_rejects_outside_missing_and_invalid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(tm.ManifestError, "inside"):
                tm.load_manifest("/tmp/elsewhere.json", root)
            with self.assertRaisesRegex(tm.ManifestError, "missing or unsafe"):
                tm.load_manifest(root=root)
            target = root / "research" / "test_manifest.json"
            target.parent.mkdir(parents=True)
            target.write_text("{not json", encoding="utf-8")
            with self.assertRaisesRegex(tm.ManifestError, "not valid JSON"):
                tm.load_manifest(root=root)


class ValidationTests(Fixture):
    def test_unknown_top_level_fields_and_schema_versions_are_rejected(self):
        with self.assertRaisesRegex(tm.ManifestError, "unknown top-level"):
            tm.validate_manifest({"schema_version": 1, "entries": [self.synthetic_entry()], "extra": 1},
                                self.root)
        with self.assertRaisesRegex(tm.ManifestError, "schema_version"):
            tm.validate_manifest({"schema_version": 2, "entries": [self.synthetic_entry()]}, self.root)
        with self.assertRaisesRegex(tm.ManifestError, "nonempty"):
            tm.validate_manifest({"schema_version": 1, "entries": []}, self.root)

    def test_defaults_are_validated(self):
        with self.assertRaisesRegex(tm.ManifestError, "unknown fields"):
            self.validate(self.synthetic_entry(), defaults={"bogus": 1})
        with self.assertRaisesRegex(tm.ManifestError, "timeout_seconds"):
            self.validate(self.synthetic_entry(), defaults={"timeout_seconds": 0})
        with self.assertRaisesRegex(tm.ManifestError, "resource_class"):
            self.validate(self.synthetic_entry(), defaults={"resource_class": "quantum"})
        with self.assertRaisesRegex(tm.ManifestError, "not allowed"):
            self.validate(self.synthetic_entry(), defaults={"env": {"SECRET": "x"}})
        with self.assertRaisesRegex(tm.ManifestError, "must be a string"):
            self.validate(self.synthetic_entry(), defaults={"env": {"OMP_NUM_THREADS": 1}})

    def test_duplicate_unknown_and_cyclic_dependencies_are_rejected(self):
        with self.assertRaisesRegex(tm.ManifestError, "unique"):
            self.validate(self.synthetic_entry(), self.synthetic_entry())
        with self.assertRaisesRegex(tm.ManifestError, "unknown dependency"):
            self.validate(self.synthetic_entry(depends_on=["missing"]))
        with self.assertRaisesRegex(tm.ManifestError, "cycle"):
            self.validate(self.synthetic_entry(id="a", depends_on=["b"]),
                          self.synthetic_entry(id="b", depends_on=["a"]))
        with self.assertRaisesRegex(tm.ManifestError, "itself"):
            self.validate(self.synthetic_entry(id="a", depends_on=["a"]))

    def test_unsafe_paths_are_rejected(self):
        for bad in ("../escape", "/etc/passwd", "a\\b", "~/home", ""):
            entry = self.synthetic_entry(
                data={"mode": "synthetic", "needs": [{"path": bad, "class": "REFETCH"}]})
            with self.subTest(path=bad), self.assertRaises(tm.ManifestError):
                self.validate(entry)
        self.write("real.txt", "x")
        os.symlink(self.root / "real.txt", self.root / "link.txt")
        entry = self.synthetic_entry(
            data={"mode": "synthetic", "needs": [{"path": "link.txt", "class": "REFETCH"}]})
        with self.assertRaisesRegex(tm.ManifestError, "symlink"):
            self.validate(entry)

    def test_unittest_runner_constraints(self):
        self.write("experiments/r1/PREREG.md", "fixture\n")
        with self.assertRaisesRegex(tm.ManifestError, "must not declare a lane path"):
            self.validate(self.synthetic_entry(path="experiments/r1"))
        with self.assertRaisesRegex(tm.ManifestError, r"tests\.\* target"):
            self.validate(self.synthetic_entry(runner={"kind": "unittest", "target": "tests/test_lab.py"}))
        with self.assertRaisesRegex(tm.ManifestError, "cannot declare research inputs"):
            self.validate(self.synthetic_entry(inputs={"prereg": "experiments/r1/PREREG.md"}))
        with self.assertRaisesRegex(tm.ManifestError, "never registers"):
            self.validate(self.synthetic_entry(runner={"kind": "unittest", "target": "tests.test_lab",
                                                        "register": True}))

    def test_qx_runner_requires_lane_path_and_its_own_prereg(self):
        self.write("experiments/r1/PREREG.md", "fixture\n")
        self.write("experiments/r1/OTHER.md", "fixture\n")
        with self.assertRaisesRegex(tm.ManifestError, "needs a lane path"):
            self.validate({"id": "q", "profiles": ["full"], "runner": {"kind": "qx_legacy"},
                           "data": {"mode": "synthetic"}})
        entry = {"id": "q", "path": "experiments/r1", "profiles": ["full"],
                 "runner": {"kind": "qx_legacy"}, "data": {"mode": "synthetic"},
                 "inputs": {"prereg": "experiments/r1/OTHER.md"}}
        with self.assertRaisesRegex(tm.ManifestError, "qx inputs.prereg"):
            self.validate(entry)

    def test_real_data_policy(self):
        self.write("experiments/r1/PREREG.md", "fixture\n")
        base = {"id": "R1", "path": "experiments/r1", "profiles": ["real"],
                "runner": {"kind": "python", "argv": ["{python}", "-c", "pass"]},
                "inputs": {"prereg": "experiments/r1/PREREG.md"},
                "data": {"mode": "real", "needs": [{"path": "data/x", "class": "REFETCH"}],
                         "read_window": {"start": "2022-01-01", "end": "2023-01-01"}}}
        with self.assertRaisesRegex(tm.ManifestError, "registry_id"):
            self.validate(base)
        with self.assertRaisesRegex(tm.ManifestError, "at least one data path"):
            self.validate({**base, "registry_id": "R1", "data": {**base["data"], "needs": []}})
        with self.assertRaisesRegex(tm.ManifestError, "read_window"):
            self.validate({**base, "registry_id": "R1", "data": {**base["data"], "read_window": None}})
        with self.assertRaisesRegex(tm.ManifestError, "frozen PREREG"):
            self.validate({**base, "registry_id": "R1", "inputs": {}})
        with self.assertRaisesRegex(tm.ManifestError, "real or full profile"):
            self.validate({**base, "registry_id": "R1", "profiles": ["synthetic"]})
        with self.assertRaisesRegex(tm.ManifestError, "cannot be in the real profile"):
            self.validate(self.synthetic_entry(profiles=["synthetic", "real"]))
        with self.assertRaisesRegex(tm.ManifestError, "fast profile needs a light"):
            self.validate(self.synthetic_entry(profiles=["fast"], resource_class="cpu_heavy"))

    def test_invalid_data_classes_holdout_and_tokens(self):
        with self.assertRaisesRegex(tm.ManifestError, "class"):
            self.validate(self.synthetic_entry(
                data={"mode": "synthetic", "needs": [{"path": "data/x", "class": "UNKNOWN"}]}))
        with self.assertRaisesRegex(tm.ManifestError, "holdout"):
            self.validate(self.synthetic_entry(data={"mode": "synthetic", "holdout": {"read": "yes"}}))
        with self.assertRaisesRegex(tm.ManifestError, "reserved_tokens"):
            self.validate(self.synthetic_entry(data={"mode": "synthetic", "reserved_tokens": ["NOPE"]}))
        with self.assertRaisesRegex(tm.ManifestError, "read_window"):
            self.validate(self.synthetic_entry(
                data={"mode": "synthetic", "read_window": {"start": "2024-02-01", "end": "2024-01-01"}}))


class SelectionAndShardTests(Fixture):
    def test_profile_selection_requires_dependencies_in_the_same_profile(self):
        entries = self.validate(self.synthetic_entry(id="a", depends_on=["b"]),
                                self.synthetic_entry(id="b", profiles=["full"]))
        manifest = tm.Manifest(path="m.json", sha256="0" * 64, defaults={}, entries=entries)
        with self.assertRaisesRegex(tm.ManifestError, "not in profile"):
            tm.select_entries(manifest, "synthetic")
        self.assertEqual([entry.id for entry in tm.select_entries(manifest, "full")], ["b"])

    def test_shards_keep_dependency_components_together_in_topological_order(self):
        entries = self.validate(
            self.synthetic_entry(id="a", depends_on=["b"], timeout_seconds=50),
            self.synthetic_entry(id="b", resource_class="cpu_heavy", timeout_seconds=100),
            self.synthetic_entry(id="c", timeout_seconds=25))
        shards = tm.shard_entries(entries, max_shards=10)
        self.assertEqual([shard["entries"] for shard in shards], [["b", "a"], ["c"]])
        self.assertEqual(shards[0]["resource_class"], "cpu_heavy")
        self.assertEqual(shards[0]["timeout_seconds"], 150.0)
        self.assertEqual(shards[1]["timeout_seconds"], 25.0)
        self.assertEqual(tm.shard_entries(entries, max_shards=1)[0]["entries"], ["b", "a", "c"])
        self.assertEqual(tm.shard_entries((), max_shards=2), [])

    def test_shard_count_is_bounded_and_validated(self):
        entries = self.validate(*[self.synthetic_entry(id=f"e{i}") for i in range(7)])
        shards = tm.shard_entries(entries, max_shards=3)
        self.assertEqual(len(shards), 3)
        self.assertEqual(sorted(i for shard in shards for i in shard["entries"]),
                         [f"e{i}" for i in range(7)])
        with self.assertRaises(tm.ManifestError):
            tm.shard_entries(entries, max_shards=0)
        with self.assertRaises(tm.ManifestError):
            tm.shard_entries(entries, max_shards=257)

    def test_matrix_timeout_minutes_has_a_floor_and_ceiling(self):
        rows = tm.matrix_for([{"shard": "s", "entries": [], "resource_class": "cpu_light",
                               "timeout_seconds": 1.0, "needs_engine": False}])
        self.assertEqual(rows["include"][0]["timeout_minutes"], 3)
        # Exactly at the limit is accepted: ceil(20880 / 60) + 2 == 350.
        edge = tm.matrix_for([{"shard": "e", "entries": [], "resource_class": "gpu",
                               "timeout_seconds": 20880.0, "needs_engine": True}])
        self.assertEqual(edge["include"][0]["timeout_minutes"], 350)
        self.assertEqual(edge["include"][0]["needs_engine"], True)

    def test_matrix_rejects_a_shard_over_the_job_limit_instead_of_clamping(self):
        # M-19: the old code clamped 100000 s to 350 minutes and the job was killed with no receipt.
        for seconds in (20881.0, 100000.0):
            with self.subTest(seconds=seconds), self.assertRaisesRegex(tm.ManifestError, "350-minute"):
                tm.matrix_for([{"shard": "t", "entries": [], "resource_class": "gpu",
                                "timeout_seconds": seconds, "needs_engine": True}])


class VerifyEntryTests(Fixture):
    def test_missing_prereg_sidecar_blocks_instead_of_raising(self):
        entry = self.validate(self.real_entry())[0]
        result = tm.verify_entry(entry, self.root, "real", allow_real_data=True)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("PREREG", result["reason"])

    def test_frozen_prereg_with_all_inputs_is_ready(self):
        entry = self.validate(self.real_entry())[0]
        digest = self.freeze()
        self.register()
        self.add_data()
        self.add_qx_binary()
        result = tm.verify_entry(entry, self.root, "real", allow_real_data=True)
        self.assertEqual(result, {"id": "R1", "status": "READY", "reason": None,
                                  "prereg_sha256": digest, "input_manifest_sha256": None,
                                  "data": []})

    def test_prereg_pin_mismatch_blocks(self):
        entry = self.validate(self.real_entry(inputs={"prereg_sha256": "0" * 64}))[0]
        self.freeze()
        self.register()
        self.add_data()
        self.add_qx_binary()
        result = tm.verify_entry(entry, self.root, "real", allow_real_data=True)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("pin", result["reason"])

    def test_registry_row_absent_or_mismatched_blocks(self):
        entry = self.validate(self.real_entry())[0]
        self.freeze()
        self.add_data()
        self.add_qx_binary()
        result = tm.verify_entry(entry, self.root, "real", allow_real_data=True)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("absent", result["reason"])
        self.register(path="experiments/other")
        result = tm.verify_entry(entry, self.root, "real", allow_real_data=True)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("path/lane", result["reason"])

    def test_frozen_input_hash_mismatch_blocks(self):
        self.write("experiments/r1/spec.toml", "frozen\n")
        entry = self.validate(self.real_entry(
            inputs={"files": [{"path": "experiments/r1/spec.toml", "sha256": "0" * 64}]}))[0]
        self.freeze()
        self.register()
        self.add_data()
        self.add_qx_binary()
        result = tm.verify_entry(entry, self.root, "real", allow_real_data=True)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("frozen input differs", result["reason"])

    def test_real_data_needs_allow_flag_and_every_declared_path(self):
        entry = self.validate(self.real_entry())[0]
        self.freeze()
        self.register()
        self.add_qx_binary()
        self.assertEqual(tm.verify_entry(entry, self.root, "full")["status"], "SKIPPED")
        self.assertEqual(tm.verify_entry(entry, self.root, "real")["status"], "BLOCKED")
        self.assertEqual(tm.verify_entry(entry, self.root, "full", allow_real_data=True)["status"],
                         "SKIPPED")
        self.assertEqual(tm.verify_entry(entry, self.root, "real", allow_real_data=True)["status"],
                         "BLOCKED")
        self.add_data()
        self.assertEqual(tm.verify_entry(entry, self.root, "real", allow_real_data=True)["status"],
                         "READY")

    def test_holdout_window_requires_read_flag(self):
        entry = self.validate(self.real_entry(
            data={"read_window": {"start": "2022-01-01", "end": "2025-08-01"}}))[0]
        self.freeze()
        self.register()
        self.add_data()
        self.add_qx_binary()
        result = tm.verify_entry(entry, self.root, "real", allow_real_data=True)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("holdout", result["reason"])
        entry = self.validate(self.real_entry(
            data={"read_window": {"start": "2022-01-01", "end": "2025-08-01"},
                  "holdout": {"read": True}}))[0]
        self.assertEqual(tm.verify_entry(entry, self.root, "real", allow_real_data=True)["status"],
                         "READY")

    def test_one_shot_holdout_marker_blocks(self):
        entry = self.validate(self.real_entry(
            data={"holdout": {"one_shot": True, "spent_marker": "experiments/r1/SPENT"}}))[0]
        self.freeze()
        self.register()
        self.add_data()
        self.add_qx_binary()
        self.assertEqual(tm.verify_entry(entry, self.root, "real", allow_real_data=True)["status"],
                         "READY")
        self.write("experiments/r1/SPENT", "spent\n")
        result = tm.verify_entry(entry, self.root, "real", allow_real_data=True)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("one-shot", result["reason"])

    def test_reserved_read_requires_its_token_in_the_frozen_prereg(self):
        data = {"read_window": {"start": "2020-01-01", "end": "2020-12-31"},
                "reserved_tokens": ["RESERVED-2020-READ"]}
        entry = self.validate(self.real_entry(data=data))[0]
        self.freeze()
        self.register()
        self.add_data()
        self.add_qx_binary()
        result = tm.verify_entry(entry, self.root, "real", allow_real_data=True)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("reserved", result["reason"])

        entry = self.validate(self.real_entry(
            entry_id="R2", lane="r2", prereg_extra="RESERVED-2020-READ\n", data=data))[0]
        self.freeze("r2")
        self.register("R2", "r2")
        self.assertEqual(tm.verify_entry(entry, self.root, "real", allow_real_data=True)["status"],
                         "READY")

    def test_provenance_manifest_is_verified_against_every_data_file(self):
        folder = self.add_data()
        payload = b"abc"
        (folder / "f.txt").write_bytes(payload)
        file_sha = hashlib.sha256(payload).hexdigest()
        combined = hashlib.sha256(f"f.txt\t{file_sha}\n".encode()).hexdigest()
        provenance = {"folder": "data/x", "excluded": [],
                      "file_hashes": [{"path": "f.txt", "bytes": 3, "sha256": file_sha}],
                      "files": 1, "bytes": 3, "combined_sha256": combined}
        self.write("docs/provenance/x.json", json.dumps(provenance))
        entry = self.validate(self.real_entry(
            data={"needs": [{"path": "data/x", "class": "REFETCH",
                             "provenance": "docs/provenance/x.json"}]}))[0]
        self.freeze()
        self.register()
        self.add_qx_binary()
        result = tm.verify_entry(entry, self.root, "real", allow_real_data=True)
        self.assertEqual(result["status"], "READY")
        self.assertEqual(result["data"][0]["folder"], "data/x")
        self.assertEqual(result["data"][0]["files"], 1)
        (folder / "f.txt").write_bytes(b"changed")
        result = tm.verify_entry(entry, self.root, "real", allow_real_data=True)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("data manifest", result["reason"])

    def test_qx_binary_is_required_for_legacy_runner(self):
        entry = self.validate(self.real_entry())[0]
        self.freeze()
        self.register()
        self.add_data()
        result = tm.verify_entry(entry, self.root, "real", allow_real_data=True)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("qx binary", result["reason"])


class EntryCommandTests(Fixture):
    def test_commands_are_argv_lists_with_explicit_placeholders(self):
        unittest_entry = tm.Entry(
            id="u", profiles=("synthetic",),
            runner={"kind": "unittest", "target": "tests.test_lab"},
            data={"mode": "synthetic"}, resource_class="cpu_light", timeout_seconds=1)
        self.assertEqual(tm.entry_command(unittest_entry, self.root),
                         [sys.executable, "-m", "unittest", "tests.test_lab"])
        legacy = tm.Entry(id="q", profiles=("real",), runner={"kind": "qx_legacy"},
                          data={"mode": "real"}, resource_class="cpu_heavy", timeout_seconds=1,
                          path="experiments/q")
        self.assertEqual(tm.entry_command(legacy, self.root),
                         [sys.executable, "scripts/qx_run.py", "experiments/q"])
        verified = tm.Entry(id="v", profiles=("real",), runner={"kind": "qx_verified"},
                            data={"mode": "real"}, resource_class="cpu_heavy", timeout_seconds=1,
                            path="experiments/v")
        self.assertEqual(tm.entry_command(verified, self.root),
                         [sys.executable, "scripts/qx_run_verified.py", "experiments/v"])
        python = tm.Entry(
            id="p", profiles=("synthetic",),
            runner={"kind": "python", "argv": ["{python}", "{root}/script.py", "{path}"]},
            data={"mode": "synthetic"}, resource_class="cpu_light", timeout_seconds=1,
            path="lane")
        self.assertEqual(tm.entry_command(python, self.root),
                         [sys.executable, f"{self.root}/script.py", "lane"])


class ExtractResultTests(Fixture):
    def write_result(self, relative, payload):
        self.write(relative, json.dumps(payload))
        return relative

    def test_none_adapter_uses_expected_trials(self):
        entry = tm.Entry(id="n", profiles=("synthetic",), runner={"kind": "python", "argv": ["x"]},
                         data={"mode": "synthetic"}, resource_class="cpu_light", timeout_seconds=1,
                         result={"adapter": "none"}, expected_trials=4)
        self.assertEqual(tm.extract_result(entry, self.root),
                         {"native_verdict": None, "trials": 4, "costs": None,
                          "result_path": None, "result_sha256": None})

    def test_decision_json_extracts_verdict_trials_and_costs(self):
        relative = self.write_result("decision.json", {
            "verdict": "CONFIRMED", "trials": 7,
            "primary": {"label": "s", "ann_1x_pct": 3.0, "ann_2x_pct": 2.0,
                        "ann_3x_pct": 1.0, "t": 2.5}})
        entry = tm.Entry(id="d", profiles=("real",), runner={"kind": "qx_legacy"},
                         data={"mode": "real"}, resource_class="cpu_heavy", timeout_seconds=1,
                         result={"adapter": "decision_json", "path": relative})
        result = tm.extract_result(entry, self.root)
        self.assertEqual(result["native_verdict"], "CONFIRMED")
        self.assertEqual(result["trials"], 7)
        self.assertEqual(result["costs"], {"metric": "ann_pct", "top": {
            "label": "s", "1x": 3.0, "2x": 2.0, "3x": 1.0, "t": 2.5}})
        self.assertEqual(result["result_sha256"], sha(self.root / relative))

    def test_verdict_json_handles_confirmed_boolean(self):
        relative = self.write_result("verdict.json", {"confirmed": False, "trials": 2})
        entry = tm.Entry(id="v", profiles=("real",), runner={"kind": "qx_legacy"},
                         data={"mode": "real"}, resource_class="cpu_heavy", timeout_seconds=1,
                         result={"adapter": "verdict_json", "path": relative})
        result = tm.extract_result(entry, self.root)
        self.assertEqual(result["native_verdict"], "NULL")
        self.assertEqual(result["trials"], 2)
        self.assertIsNone(result["costs"])

    def test_qx_report_extracts_strategy_costs(self):
        relative = self.write_result("report.json", {
            "verdict": "PARTIAL", "trials": 9,
            "strategies": [{"label": "a", "stats": [
                {"ann_pct": 3.0, "t_nw": 2.0}, {"ann_pct": 2.0}, {"ann_pct": 1.0}]}],
            "survivors": ["a"]})
        entry = tm.Entry(id="q", profiles=("real",), runner={"kind": "qx_legacy"},
                         data={"mode": "real"}, resource_class="cpu_heavy", timeout_seconds=1,
                         result={"adapter": "qx_report", "path": relative})
        result = tm.extract_result(entry, self.root)
        self.assertEqual(result["native_verdict"], "PARTIAL")
        self.assertEqual(result["costs"]["metric"], "ann_pct")
        self.assertEqual(result["costs"]["top"],
                         {"label": "a", "metric": "ann_pct", "1x": 3.0, "2x": 2.0, "3x": 1.0, "t": 2.0})
        self.assertEqual(result["costs"]["survivors"], ["a"])

    def test_qx_factor_report_uses_the_existing_decision_rule(self):
        report = {
            "name": "fixture", "trials": 1, "coins": 30, "dates": 2, "block": 7,
            "survivors": [], "results": [{
                "factor": "signal", "horizon_h": 24, "dates": 2, "mean_names": 30.0,
                "ic": 0.1, "rank_ic": 0.1, "rank_ic_t": 3.0, "rank_ic_ir": 0.1,
                "rank_ic_pos": 0.5, "q_mean_bp": [-0.5, 0.0, 0.0, 0.0, 0.5],
                "ls_bp": 1.0, "ls_t": 1.0, "turnover_top": 0.0, "turnover_bottom": 0.0,
                "ls_net_bp": -13.0, "ls_net_t": -1.0, "ls_net_ann_pct": -13.0 * 365 / 100,
                "p_rc": 0.01, "rc_pass": True}],
            "spec": {"step_h": 24, "cost": 0.0007, "alpha": 0.05}}
        relative = self.write_result("factor.json", report)
        entry = tm.Entry(id="f", profiles=("real",), runner={"kind": "qx_legacy"},
                         data={"mode": "real"}, resource_class="cpu_heavy", timeout_seconds=1,
                         result={"adapter": "qx_report", "path": relative})
        result = tm.extract_result(entry, self.root)
        self.assertEqual(result["native_verdict"], "NULL")
        self.assertEqual(result["costs"]["metric"], "net_bp_day")
        self.assertEqual([result["costs"]["top"][key] for key in ("1x", "2x", "3x")],
                         [-13.0, -27.0, -41.0])

    def test_missing_result_file_is_an_error(self):
        entry = tm.Entry(id="m", profiles=("real",), runner={"kind": "qx_legacy"},
                         data={"mode": "real"}, resource_class="cpu_heavy", timeout_seconds=1,
                         result={"adapter": "verdict_json", "path": "missing.json"})
        with self.assertRaises(tm.ManifestError):
            tm.extract_result(entry, self.root)


class RunEntryTests(Fixture):
    def test_successful_entry_writes_receipt_and_log(self):
        entry = self.python_entry(code="print('hello')")
        receipt = tm.run_entry(entry, self.root, "synthetic", self.root / "receipts", "run1")
        self.assertEqual(receipt["status"], "SUCCESS")
        self.assertEqual(receipt["returncode"], 0)
        self.assertEqual(receipt["command"][:3], [sys.executable, "-c", "print('hello')"])
        log = self.root / "receipts" / "run1" / "p.log"
        self.assertEqual(log.read_text(), "hello\n")
        saved = json.loads((self.root / "receipts" / "run1" / "p.json").read_text())
        self.assertEqual(saved["entry_id"], "p")
        self.assertEqual(saved["status"], "SUCCESS")
        self.assertEqual(saved["native_verdict"], None)

    def test_spawn_failure_is_a_failed_receipt_not_an_exception(self):
        entry = tm.Entry(id="bad", profiles=("synthetic",),
                         runner={"kind": "python", "argv": ["/nonexistent/executable"]},
                         data={"mode": "synthetic"}, resource_class="cpu_light",
                         timeout_seconds=1, path="lane")
        receipt = tm.run_entry(entry, self.root, "synthetic", self.root / "receipts", "run1")
        self.assertEqual(receipt["status"], "FAILED")
        self.assertIsNone(receipt["returncode"])
        self.assertIn("spawn", receipt["reason"])
        self.assertTrue((self.root / "receipts" / "run1" / "bad.json").is_file())

    def test_dry_run_plans_without_writing(self):
        entry = self.python_entry()
        receipts = self.root / "receipts"
        receipt = tm.run_entry(entry, self.root, "synthetic", receipts, "run1", dry_run=True)
        self.assertEqual(receipt["status"], "PLANNED")
        self.assertIn("command", receipt)
        self.assertFalse(receipts.exists())

    def test_failed_dependency_blocks_dependents(self):
        failing = self.python_entry("a", code="import sys; sys.exit(3)")
        dependent = self.python_entry("b", code="import sys; sys.exit(0)", depends_on=("a",))
        receipts = tm.run_entries((failing, dependent), self.root, "synthetic",
                                  self.root / "receipts", "run1")
        self.assertEqual([receipt["status"] for receipt in receipts], ["FAILED", "BLOCKED"])
        self.assertIn("dependency not satisfied: a (FAILED)", receipts[1]["reason"])
        self.assertTrue((self.root / "receipts" / "run1" / "b.json").is_file())

    def test_timeout_kills_only_its_process_group(self):
        entry = self.python_entry(code="import time; time.sleep(30)", timeout_seconds=0.2)
        receipt = tm.run_entry(entry, self.root, "synthetic", self.root / "receipts", "run1")
        self.assertEqual(receipt["status"], "TIMED_OUT")
        self.assertIsNone(receipt["returncode"])

    def test_real_entry_is_skipped_without_allow_flag(self):
        # The entry needs a frozen PREREG and a registry row carrying its digest,
        # otherwise it is BLOCKED earlier for a different reason (M-18).
        entry = self.validate(self.real_entry())[0]
        self.freeze()
        self.register()
        receipt = tm.run_entry(entry, self.root, "real", self.root / "receipts", "run1")
        self.assertEqual(receipt["status"], "BLOCKED")
        self.assertIn("allow-real-data", receipt["reason"])
        self.assertFalse((self.root / "receipts" / "run1" / "R1.log").exists())

    def test_receipts_are_never_overwritten(self):
        entry = self.python_entry()
        tm.run_entry(entry, self.root, "synthetic", self.root / "receipts", "run1")
        with self.assertRaises(FileExistsError):
            tm.write_receipt(self.root / "receipts", "run1", "p", {"entry_id": "p"})
        with self.assertRaises(tm.ManifestError):
            tm.write_receipt(self.root / "receipts", "../escape", "p", {"entry_id": "p"})


class ReportFixture(Fixture):
    def manifest(self):
        entries = (
            tm.Entry(id="s1", profiles=("synthetic",),
                     runner={"kind": "unittest", "target": "tests.test_lab"},
                     data={"mode": "synthetic"}, resource_class="cpu_light", timeout_seconds=1),
            tm.Entry(id="R1", profiles=("real",), runner={"kind": "qx_legacy"},
                     data={"mode": "real", "needs": [{"path": "data/x", "class": "REFETCH"}],
                           "read_window": {"start": "2022-01-01", "end": "2023-01-01"},
                           "holdout": {"read": False, "one_shot": False}, "reserved_tokens": []},
                     resource_class="cpu_heavy", timeout_seconds=10, path="experiments/r1",
                     registry_id="R1", result={"adapter": "qx_report",
                                               "path": "experiments/r1/results/report.json"},
                     expected_trials=7),
        )
        return tm.Manifest(path="research/test_manifest.json", sha256="0" * 64,
                           defaults={}, entries=entries)



class ReportTests(ReportFixture):
    def test_report_joins_receipts_registry_and_issues(self):
        self.register(verdict="PARTIAL", trials="7")
        receipts = self.root / "receipts"
        receipt = tm._base_receipt(self.manifest().entries[1], "run1", "real", "SUCCESS",
                                   started_at="2026-12-03T00:00:00+00:00",
                                   finished_at="2026-12-03T00:00:01+00:00")
        receipt.update({"native_verdict": "NULL", "trials": 7, "costs": None})
        tm.write_receipt(receipts, "run1", "R1", receipt)
        report = tm.build_report(self.manifest(), self.root, receipts)
        by_id = {entry["id"]: entry for entry in report["entries"]}
        self.assertEqual(by_id["s1"]["issues"], ["NOT_RUN"])
        self.assertEqual(by_id["R1"]["issues"], ["VERDICT_MISMATCH", "COSTS_NOT_STRUCTURED"])
        self.assertEqual(by_id["R1"]["native_verdict"], "NULL")
        self.assertEqual(report["program_trials"], 7)
        self.assertEqual(report["summary"]["run_status"], {"NOT_RUN": 1, "SUCCESS": 1})
        self.assertEqual(report["summary"]["issues"]["NOT_RUN"], 1)

    def test_latest_receipt_wins_and_bad_receipts_are_reported(self):
        receipts = self.root / "receipts"
        older = tm._base_receipt(self.manifest().entries[0], "run1", "synthetic", "FAILED",
                                 started_at="2026-12-01T00:00:00+00:00",
                                 finished_at="2026-12-01T00:00:01+00:00")
        newer = tm._base_receipt(self.manifest().entries[0], "run2", "synthetic", "SUCCESS",
                                 started_at="2026-12-02T00:00:00+00:00",
                                 finished_at="2026-12-02T00:00:01+00:00")
        tm.write_receipt(receipts, "run1", "s1", older)
        tm.write_receipt(receipts, "run2", "s1", newer)
        (receipts / "broken.json").write_text("{bad", encoding="utf-8")
        report = tm.build_report(self.manifest(), self.root, receipts)
        entry = next(item for item in report["entries"] if item["id"] == "s1")
        self.assertEqual(entry["run_status"], "SUCCESS")
        self.assertEqual(len(report["summary"]["receipt_errors"]), 1)

    def test_write_report_emits_json_and_markdown(self):
        report = tm.build_report(self.manifest(), self.root, self.root / "receipts")
        json_path, md_path = tm.write_report(report, self.root / "out")
        self.assertEqual(json.loads(json_path.read_text())["summary"]["entries"], 2)
        text = md_path.read_text()
        self.assertIn("# Global research test report", text)
        self.assertIn("R1", text)
        self.assertIn("NOT_RUN", text)

    def test_registry_verdict_mapping_and_clean(self):
        self.assertEqual(tm._registry_verdict("PASS-ish"), "PARTIAL")
        self.assertEqual(tm._registry_verdict("FAIL"), "NULL")
        self.assertIsNone(tm._registry_verdict("UNHEARD OF"))
        self.assertIsNone(tm._clean(float("nan")))
        self.assertEqual(tm._clean({"x": [float("inf"), 1.0]}), {"x": [None, 1.0]})


def process_alive(pid):
    """True while the pid is a live, non-zombie process."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:
        text = Path(f"/proc/{pid}/stat").read_text()
        return text[text.rindex(")") + 2:].split()[0] != "Z"
    except (OSError, ValueError):
        return True


def wait_for(predicate, seconds=10.0):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return predicate()


# A command that starts a long-lived grandchild, records its pid and then either
# sleeps (to be killed) or exits (to leave the grandchild behind).
GRANDCHILD = (
    "import subprocess, sys, time, pathlib\n"
    "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
    "pathlib.Path('child.pid').write_text(str(p.pid))\n"
    "{tail}\n")


class ProcessLifecycleTests(Fixture):
    """T-01 / M-10: the whole process group is cleaned up on every exit path."""

    def grandchild_pid(self):
        pidfile = self.root / "child.pid"
        self.assertTrue(wait_for(pidfile.exists), "grandchild never started")
        return int(pidfile.read_text())

    def test_timeout_kills_the_grandchild(self):
        entry = self.python_entry(code=GRANDCHILD.format(tail="time.sleep(60)"), timeout_seconds=1.5)
        receipt = tm.run_entry(entry, self.root, "synthetic", self.root / "receipts", "run1")
        self.assertEqual(receipt["status"], "TIMED_OUT")
        pid = self.grandchild_pid()
        self.addCleanup(lambda: os.path.exists(f"/proc/{pid}") and os.kill(pid, 9))
        self.assertTrue(wait_for(lambda: not process_alive(pid), 3), "grandchild survived the timeout")

    def test_timeout_sends_sigterm_before_sigkill(self):
        code = ("import signal, sys, time\n"
                "def stop(signum, frame):\n"
                "    open('term.txt', 'w').write('graceful')\n"
                "    sys.exit(0)\n"
                "signal.signal(signal.SIGTERM, stop)\n"
                "open('ready.txt', 'w').write('x')\n"
                "time.sleep(60)\n")
        entry = self.python_entry(code=code, timeout_seconds=1.5)
        began = time.monotonic()
        receipt = tm.run_entry(entry, self.root, "synthetic", self.root / "receipts", "run1")
        self.assertEqual(receipt["status"], "TIMED_OUT")
        self.assertEqual((self.root / "term.txt").read_text(), "graceful")
        self.assertLess(time.monotonic() - began, tm.GRACE_TIMEOUT + 1.5)

    def test_child_that_ignores_sigterm_is_killed_after_the_grace_period(self):
        code = "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)"
        entry = self.python_entry(code=code, timeout_seconds=1.0)
        began = time.monotonic()
        with mock.patch.object(tm, "GRACE_TIMEOUT", 0.3):
            receipt = tm.run_entry(entry, self.root, "synthetic", self.root / "receipts", "run1")
        self.assertEqual(receipt["status"], "TIMED_OUT")
        self.assertLess(time.monotonic() - began, 8)

    def test_leftover_grandchild_is_killed_after_a_normal_exit(self):
        entry = self.python_entry(code=GRANDCHILD.format(tail="sys.exit(0)"))
        receipt = tm.run_entry(entry, self.root, "synthetic", self.root / "receipts", "run1")
        self.assertEqual(receipt["status"], "SUCCESS")
        pid = self.grandchild_pid()
        self.addCleanup(lambda: os.path.exists(f"/proc/{pid}") and os.kill(pid, 9))
        self.assertTrue(wait_for(lambda: not process_alive(pid), 3), "grandchild outlived a normal exit")

    def test_keyboard_interrupt_terminates_the_group_and_propagates(self):
        entry = self.python_entry(code=GRANDCHILD.format(tail="time.sleep(60)"), timeout_seconds=60)
        pidfile = self.root / "child.pid"

        def interrupt():
            wait_for(pidfile.exists)
            _thread.interrupt_main()

        timer = threading.Thread(target=interrupt)
        timer.start()
        self.addCleanup(timer.join)
        with self.assertRaises(KeyboardInterrupt):
            tm.run_entry(entry, self.root, "synthetic", self.root / "receipts", "run1")
        pid = int(pidfile.read_text())
        self.addCleanup(lambda: os.path.exists(f"/proc/{pid}") and os.kill(pid, 9))
        self.assertTrue(wait_for(lambda: not process_alive(pid), 3), "grandchild survived the interrupt")

    def test_child_environment_is_an_allowlist(self):
        code = "import json, os; open('env.json', 'w').write(json.dumps(dict(os.environ)))"
        entry = self.python_entry(code=code)
        leaked = {"GITHUB_TOKEN_FAKE": "secret", "PYTHONPATH": "/tmp/evil", "LD_LIBRARY_PATH": "/tmp/evil",
                  "GIT_AUTHOR_NAME": "evil", "ACTIONS_RUNTIME_TOKEN": "secret", "PYTHONHASHSEED": "123"}
        with mock.patch.dict(os.environ, {**leaked, "LANG": "C.UTF-8"}):
            receipt = tm.run_entry(entry, self.root, "synthetic", self.root / "receipts", "run1",
                                   defaults={"env": {"OMP_NUM_THREADS": "1", "PYTHONHASHSEED": "0"}})
        self.assertEqual(receipt["status"], "SUCCESS")
        seen = json.loads((self.root / "env.json").read_text())
        for key in ("GITHUB_TOKEN_FAKE", "PYTHONPATH", "LD_LIBRARY_PATH", "GIT_AUTHOR_NAME", "ACTIONS_RUNTIME_TOKEN"):
            self.assertNotIn(key, seen)
        self.assertEqual(seen["PYTHONHASHSEED"], "0")  # only the manifest value, never the parent's
        self.assertEqual(seen["LANG"], "C.UTF-8")
        self.assertIn("PATH", seen)
        self.assertEqual(seen["RESEARCH_TEST_ENTRY"], "p")
        self.assertEqual(seen["RESEARCH_TEST_RUN_ID"], "run1")
        self.assertEqual(seen["OPENBLAS_NUM_THREADS"], "1")

    def test_child_env_ignores_manifest_keys_outside_the_allowlist(self):
        entry = self.python_entry()
        env = tm.child_env(entry, "synthetic", "r", {"env": {"SECRET": "x", "OMP_NUM_THREADS": "2"}})
        self.assertNotIn("SECRET", env)
        self.assertEqual(env["OMP_NUM_THREADS"], "2")


class RunIdAndReceiptTests(Fixture):
    def test_run_id_is_validated_before_any_file_or_process(self):
        marker = self.root / "ran.txt"
        entry = self.python_entry(code="open('ran.txt', 'w').write('x')")
        for bad in ("../../esc", "a/b", "", ".hidden", "x" * 81):
            with self.subTest(run_id=bad):
                with self.assertRaises(tm.ManifestError):
                    tm.run_entry(entry, self.root, "synthetic", self.root / "receipts" / "deep", bad)
                with self.assertRaises(tm.ManifestError):
                    tm.run_entries((entry,), self.root, "synthetic", self.root / "receipts" / "deep", bad)
        with self.assertRaises(tm.ManifestError):  # even with nothing to run
            tm.run_entries((), self.root, "synthetic", self.root / "receipts" / "deep", "../../esc")
        self.assertFalse(marker.exists())
        self.assertFalse((self.root / "receipts").exists())
        self.assertFalse((self.root / "esc").exists())

    def test_default_run_id_has_a_process_suffix_and_is_valid(self):
        run_id = tm.default_run_id()
        self.assertTrue(run_id.endswith(f"_p{os.getpid()}"))
        self.assertIsNotNone(tm._RUN_ID.fullmatch(run_id))
        receipt = tm.run_entry(self.python_entry(), self.root, "synthetic", self.root / "receipts")
        self.assertTrue(receipt["run_id"].endswith(f"_p{os.getpid()}"))

    def test_second_run_with_the_same_run_id_fails_before_executing(self):
        entry = self.python_entry(code="open('count.txt', 'a').write('x')")
        tm.run_entry(entry, self.root, "synthetic", self.root / "receipts", "run1")
        with self.assertRaises(FileExistsError):
            tm.run_entry(entry, self.root, "synthetic", self.root / "receipts", "run1")
        self.assertEqual((self.root / "count.txt").read_text(), "x")

    def test_concurrent_writers_create_exactly_one_receipt(self):
        outcomes, barrier = [], threading.Barrier(8)
        original = tm.json.dumps

        def slow_dumps(*args, **kwargs):
            time.sleep(0.05)
            return original(*args, **kwargs)

        def writer(index):
            barrier.wait()
            try:
                tm.write_receipt(self.root / "receipts", "run1", "p", {"entry_id": "p", "writer": index})
                outcomes.append("written")
            except FileExistsError:
                outcomes.append("exists")

        with mock.patch.object(tm.json, "dumps", slow_dumps):
            threads = [threading.Thread(target=writer, args=(i,)) for i in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
        self.assertEqual(sorted(outcomes), ["exists"] * 7 + ["written"])
        saved = json.loads((self.root / "receipts" / "run1" / "p.json").read_text())
        self.assertIn(saved["writer"], range(8))
        self.assertEqual([p.name for p in (self.root / "receipts" / "run1").iterdir()], ["p.json"])

    def test_receipt_is_not_written_through_a_symlink(self):
        directory = self.root / "receipts" / "run1"
        directory.mkdir(parents=True)
        target = self.root / "victim.json"
        target.write_text("keep")
        os.symlink(target, directory / "p.json")
        with self.assertRaises(FileExistsError):
            tm.write_receipt(self.root / "receipts", "run1", "p", {"entry_id": "p"})
        self.assertEqual(target.read_text(), "keep")


class ResultHandlingTests(Fixture):
    def result_entry(self, code, adapter="verdict_json", path="result.json", **overrides):
        return self.python_entry(code=code, result={"adapter": adapter, "path": path}, **overrides)

    def test_stale_result_file_is_not_reported_as_fresh(self):
        old = self.write("result.json", json.dumps({"verdict": "CONFIRMED"}))
        os.utime(old, (1_600_000_000, 1_600_000_000))
        entry = self.result_entry("pass")
        receipt = tm.run_entry(entry, self.root, "synthetic", self.root / "receipts", "run1")
        self.assertEqual(receipt["status"], "FAILED")
        self.assertIn("result not refreshed", receipt["reason"])
        self.assertIsNone(receipt["native_verdict"])
        self.assertIsNone(receipt["result_sha256"])
        self.assertTrue((self.root / "receipts" / "run1" / "p.json").is_file())

    def test_rewritten_result_file_is_accepted(self):
        old = self.write("result.json", json.dumps({"verdict": "CONFIRMED"}))
        os.utime(old, (1_600_000_000, 1_600_000_000))
        code = "import json; open('result.json', 'w').write(json.dumps({'verdict': 'NULL', 'trials': 3}))"
        receipt = tm.run_entry(self.result_entry(code), self.root, "synthetic", self.root / "receipts", "run1")
        self.assertEqual(receipt["status"], "SUCCESS", receipt["reason"])
        self.assertEqual(receipt["native_verdict"], "NULL")
        self.assertEqual(receipt["trials"], 3)

    def test_result_created_by_the_run_is_accepted(self):
        code = "import json; open('result.json', 'w').write(json.dumps({'verdict': 'NULL'}))"
        receipt = tm.run_entry(self.result_entry(code), self.root, "synthetic", self.root / "receipts", "run1")
        self.assertEqual(receipt["status"], "SUCCESS", receipt["reason"])

    def test_malformed_result_shapes_become_failed_receipts(self):
        payloads = ("[]", '{"strategies": ["a"]}', '{"strategies": [{"stats": [1, 2, 3]}]}',
                    '{"strategies": [{"stats": 5}]}', '"text"', "null")
        for index, payload in enumerate(payloads):
            with self.subTest(payload=payload):
                code = f"open('result.json', 'w').write({payload!r})"
                entry = self.result_entry(code, adapter="qx_report", entry_id=f"p{index}")
                receipt = tm.run_entry(entry, self.root, "synthetic", self.root / "receipts", "run1")
                self.assertEqual(receipt["status"], "FAILED")
                self.assertIn("result extraction failed", receipt["reason"])
                self.assertTrue((self.root / "receipts" / "run1" / f"p{index}.json").is_file())
                with self.assertRaises(tm.ManifestError):
                    tm.extract_result(entry, self.root)

    def test_unexpected_extraction_errors_are_failed_not_raised(self):
        code = "open('result.json', 'w').write('{}')"
        with mock.patch.object(tm, "extract_result", side_effect=AttributeError("boom")):
            receipt = tm.run_entry(self.result_entry(code), self.root, "synthetic",
                                   self.root / "receipts", "run1")
        self.assertEqual(receipt["status"], "FAILED")
        self.assertIn("AttributeError", receipt["reason"])
        self.assertTrue((self.root / "receipts" / "run1" / "p.json").is_file())

    def test_zero_t_statistic_is_kept(self):
        self.write("d.json", json.dumps({"verdict": "NULL", "primary": {
            "label": "s", "ann_1x_pct": 1.0, "ann_2x_pct": 0.0, "ann_3x_pct": -1.0, "t": 0.0, "t_nw": 2.5}}))
        entry = self.python_entry(result={"adapter": "decision_json", "path": "d.json"})
        self.assertEqual(tm.extract_result(entry, self.root)["costs"]["top"]["t"], 0.0)
        self.write("e.json", json.dumps({"primary": {"ann_1x_pct": 1.0, "t_nw": 2.5}}))
        entry = self.python_entry(result={"adapter": "decision_json", "path": "e.json"})
        self.assertEqual(tm.extract_result(entry, self.root)["costs"]["top"]["t"], 2.5)
        self.write("f.json", json.dumps({"primary": {"ann_1x_pct": 1.0}}))
        entry = self.python_entry(result={"adapter": "decision_json", "path": "f.json"})
        self.assertIsNone(tm.extract_result(entry, self.root)["costs"]["top"]["t"])


class DependencyTests(Fixture):
    def marker_entry(self, entry_id, **overrides):
        return self.python_entry(entry_id, code=f"open('{entry_id}.ran', 'w').write('x')", **overrides)

    def skipped_real_entry(self):
        return self.validate(self.real_entry())[0]

    def test_dependent_of_a_skipped_entry_does_not_run(self):
        real = self.skipped_real_entry()
        self.freeze()
        self.register()
        dependent = self.marker_entry("b", depends_on=("R1",))
        receipts = tm.run_entries((real, dependent), self.root, "full", self.root / "receipts", "run1")
        self.assertEqual([r["status"] for r in receipts], ["SKIPPED", "SKIPPED"])
        self.assertIn("dependency not satisfied: R1 (SKIPPED)", receipts[1]["reason"])
        self.assertFalse((self.root / "b.ran").exists())

    def test_dependent_of_a_blocked_entry_is_blocked_and_does_not_run(self):
        real = self.skipped_real_entry()
        self.freeze()
        self.register()
        dependent = self.marker_entry("b", depends_on=("R1",))
        receipts = tm.run_entries((real, dependent), self.root, "real", self.root / "receipts", "run1")
        self.assertEqual([r["status"] for r in receipts], ["BLOCKED", "BLOCKED"])
        self.assertFalse((self.root / "b.ran").exists())

    def test_skip_propagates_through_a_chain(self):
        real = self.skipped_real_entry()
        self.freeze()
        self.register()
        chain = (real, self.marker_entry("b", depends_on=("R1",)), self.marker_entry("c", depends_on=("b",)))
        receipts = tm.run_entries(chain, self.root, "full", self.root / "receipts", "run1")
        self.assertEqual([r["status"] for r in receipts], ["SKIPPED"] * 3)

    def test_successful_dependency_lets_the_dependent_run(self):
        receipts = tm.run_entries((self.marker_entry("a"), self.marker_entry("b", depends_on=("a",))),
                                  self.root, "synthetic", self.root / "receipts", "run1")
        self.assertEqual([r["status"] for r in receipts], ["SUCCESS", "SUCCESS"])

    def test_selection_must_contain_dependencies_in_order(self):
        a = self.marker_entry("a")
        b = self.marker_entry("b", depends_on=("a",))
        with self.assertRaisesRegex(tm.ManifestError, "not in the selection"):
            tm.run_entries((b,), self.root, "synthetic", self.root / "receipts", "run1")
        with self.assertRaisesRegex(tm.ManifestError, "listed before"):
            tm.run_entries((b, a), self.root, "synthetic", self.root / "receipts", "run1")
        with self.assertRaisesRegex(tm.ManifestError, "more than once"):
            tm.run_entries((a, a), self.root, "synthetic", self.root / "receipts", "run1")
        self.assertFalse((self.root / "b.ran").exists())
        self.assertEqual([e.id for e in tm.order_entries((b, a))], ["a", "b"])
        self.assertEqual([e.id for e in tm.order_entries((a, b))], ["a", "b"])


class PreflightPolicyTests(Fixture):
    def ready_real(self, **overrides):
        entry = self.validate(self.real_entry(**overrides))[0]
        self.freeze()
        self.register()
        self.add_data()
        self.add_qx_binary()
        return entry

    def verify(self, entry, profile="real"):
        return tm.verify_entry(entry, self.root, profile, allow_real_data=True)

    def test_done_lane_is_skipped_and_never_executed(self):
        entry = self.validate(self.real_entry(runner={
            "kind": "python", "argv": ["{python}", "-c", "open('ran.txt', 'w').write('x')"]}))[0]
        self.freeze()
        self.register(status="DONE", verdict="NULL")
        self.add_data()
        for profile in ("real", "full"):
            result = self.verify(entry, profile)
            self.assertEqual(result["status"], "SKIPPED", profile)
            self.assertEqual(result["reason"], "lane is DONE: frozen results are never re-run")
        receipt = tm.run_entry(entry, self.root, "real", self.root / "receipts", "run1", allow_real_data=True)
        self.assertEqual(receipt["status"], "SKIPPED")
        self.assertFalse((self.root / "ran.txt").exists())
        self.assertFalse((self.root / "receipts" / "run1" / "R1.log").exists())

    def test_done_lane_with_a_changed_prereg_is_still_blocked(self):
        entry = self.validate(self.real_entry())[0]
        self.freeze()
        self.register(status="DONE", verdict="NULL", prereg_sha="0" * 64)
        self.add_data()
        self.assertEqual(self.verify(entry)["status"], "BLOCKED")

    def test_holdout_boundary_is_inclusive_of_2025_07_01(self):
        for end, expected in (("2025-06-30", "READY"), ("2025-07-01", "BLOCKED"), ("2025-07-02", "BLOCKED")):
            with self.subTest(end=end):
                entry = self.validate(self.real_entry(
                    entry_id="R1", data={"read_window": {"start": "2022-01-01", "end": end}}))[0]
                for name in ("PREREG.sha256",):
                    (self.root / "experiments" / "r1" / name).unlink(missing_ok=True)
                self.freeze()
                (self.root / "registry" / "rounds.csv").write_text(",".join(tm.registry.FIELDS) + "\n")
                self.register()
                self.add_data()
                self.add_qx_binary()
                result = self.verify(entry)
                self.assertEqual(result["status"], expected, result["reason"])
        entry = self.validate(self.real_entry(data={"read_window": {"start": "2022-01-01", "end": "2025-07-01"},
                                                     "holdout": {"read": True}}))[0]
        self.assertEqual(self.verify(entry)["status"], "READY")

    def test_registry_prereg_sha_must_match_and_must_exist(self):
        entry = self.validate(self.real_entry())[0]
        self.freeze()
        self.add_data()
        self.add_qx_binary()
        self.register(prereg_sha="0" * 64)
        result = self.verify(entry)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("prereg_sha differs", result["reason"])
        (self.root / "registry" / "rounds.csv").write_text(",".join(tm.registry.FIELDS) + "\n")
        self.register(prereg_sha="")
        result = self.verify(entry)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("no prereg_sha", result["reason"])

    def test_synthetic_and_fast_profiles_cannot_carry_real_data_or_other_runners(self):
        self.write("experiments/r1/PREREG.md", "x\n")
        for profiles in (["fast", "full"], ["synthetic", "full"], ["fast"], ["synthetic"]):
            with self.subTest(profiles=profiles):
                with self.assertRaisesRegex(tm.ManifestError, "cannot declare real data|real or full"):
                    self.validate(self.real_entry(profiles=profiles))
        for kind in ("python", "qx_legacy", "qx_verified"):
            runner = {"kind": kind}
            if kind == "python":
                runner["argv"] = ["{python}", "-c", "pass"]
            for profile in ("synthetic", "fast"):
                with self.subTest(kind=kind, profile=profile):
                    entry = {"id": "q", "path": "experiments/r1", "profiles": [profile, "full"],
                             "runner": runner, "data": {"mode": "synthetic"}}
                    if kind != "python":
                        entry["inputs"] = {"prereg": "experiments/r1/PREREG.md"}
                    with self.assertRaisesRegex(tm.ManifestError, "only the unittest runner"):
                        self.validate(entry)
        # The same entries are fine outside synthetic/fast.
        entry = {"id": "q", "path": "experiments/r1", "profiles": ["full"],
                 "runner": {"kind": "python", "argv": ["{python}", "-c", "pass"]},
                 "data": {"mode": "synthetic"}}
        self.assertEqual(len(self.validate(entry)), 1)

    def test_input_manifest_digest_pin_and_file_hashes(self):
        spec = self.write("experiments/r1/spec.toml", "frozen\n")
        listing = self.write("experiments/r1/inputs.json", json.dumps(
            {"sha256": {"experiments/r1/spec.toml": sha(spec)}}))
        entry = self.ready_real(inputs={"manifest": "experiments/r1/inputs.json",
                                        "manifest_sha256": "0" * 64})
        result = self.verify(entry)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("input manifest digest differs", result["reason"])
        entry = self.validate(self.real_entry(inputs={"manifest": "experiments/r1/inputs.json",
                                                      "manifest_sha256": sha(listing)}))[0]
        result = self.verify(entry)
        self.assertEqual(result["status"], "READY", result["reason"])
        self.assertEqual(result["input_manifest_sha256"]["manifest_sha256"], sha(listing))
        spec.write_text("changed\n")
        result = self.verify(entry)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("input file differs", result["reason"])

    def provenance(self, folder="x", payload=b"abc"):
        directory = self.add_data(f"data/{folder}")
        (directory / "f.txt").write_bytes(payload)
        file_sha = hashlib.sha256(payload).hexdigest()
        combined = hashlib.sha256(f"f.txt\t{file_sha}\n".encode()).hexdigest()
        manifest = {"folder": f"data/{folder}", "excluded": [],
                    "file_hashes": [{"path": "f.txt", "bytes": len(payload), "sha256": file_sha}],
                    "files": 1, "bytes": len(payload), "combined_sha256": combined}
        return self.write(f"docs/provenance/{folder}.json", json.dumps(manifest))

    def test_provenance_digest_pin_is_enforced(self):
        path = self.provenance()
        need = {"path": "data/x", "class": "REFETCH", "provenance": "docs/provenance/x.json"}
        entry = self.validate(self.real_entry(data={"needs": [{**need, "provenance_sha256": "0" * 64}]}))[0]
        self.freeze()
        self.register()
        self.add_qx_binary()
        result = self.verify(entry)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("provenance digest differs", result["reason"])
        entry = self.validate(self.real_entry(data={"needs": [{**need, "provenance_sha256": sha(path)}]}))[0]
        self.assertEqual(self.verify(entry)["status"], "READY")

    def test_provenance_for_another_folder_does_not_vouch(self):
        self.provenance("b")
        self.add_data("data/a")
        entry = self.validate(self.real_entry(data={"needs": [
            {"path": "data/a", "class": "REFETCH", "provenance": "docs/provenance/b.json"}]}))[0]
        self.freeze()
        self.register()
        self.add_qx_binary()
        result = self.verify(entry)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("data/b", result["reason"])

    def test_root_and_empty_paths_are_rejected(self):
        for bad in (".", "./", "a/..", ""):
            with self.subTest(path=bad), self.assertRaises(tm.ManifestError):
                tm._safe_rel(self.root, bad, "p")
        with self.assertRaises(tm.ManifestError):
            self.validate(self.synthetic_entry(data={"mode": "synthetic",
                                                     "needs": [{"path": ".", "class": "REFETCH"}]}))

    def test_data_path_replaced_by_a_symlink_after_validation_blocks(self):
        entry = self.ready_real()
        self.assertEqual(self.verify(entry)["status"], "READY")
        (self.root / "data" / "x").rmdir()
        (self.root / "elsewhere").mkdir()
        os.symlink(self.root / "elsewhere", self.root / "data" / "x")
        result = self.verify(entry)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("symlink", result["reason"])

    def test_reserved_token_must_stand_on_its_own_line(self):
        data = {"read_window": {"start": "2020-01-01", "end": "2020-12-31"},
                "reserved_tokens": ["RESERVED-2020-READ"]}
        cases = (("we will NOT read RESERVED-2020-READ data\n", "BLOCKED"),
                 ("- **Tokens:** RESERVED-2020-READ RESERVED-GATE-READ\n", "BLOCKED"),
                 ("xRESERVED-2020-READ\n", "BLOCKED"),
                 ("RESERVED-2020-READ and more\n", "BLOCKED"),
                 ("RESERVED-2020-READ\n", "READY"),
                 ("  RESERVED-2020-READ  \n", "READY"),
                 ("- RESERVED-2020-READ\n", "READY"),
                 ("- **Reserved token:** RESERVED-2020-READ\n", "READY"))
        for index, (extra, expected) in enumerate(cases):
            with self.subTest(line=extra):
                lane = f"r{index}"
                entry = self.validate(self.real_entry(entry_id=f"R{index}", lane=lane,
                                                      prereg_extra=extra, data=data))[0]
                self.freeze(lane)
                self.register(f"R{index}", lane)
                self.add_data()
                self.add_qx_binary()
                result = self.verify(entry)
                self.assertEqual(result["status"], expected, result["reason"])

    def test_require_committed_checks_head(self):
        spec = self.write("experiments/r1/spec.toml", "frozen\n")
        pin = [{"path": "experiments/r1/spec.toml", "sha256": sha(spec)}]
        entry = self.ready_real(inputs={"require_committed": True, "files": pin})
        result = self.verify(entry)  # no repository / no commit yet
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("not committed at HEAD", result["reason"])
        git = ["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@t",
               "-c", "commit.gpgsign=false"]
        subprocess.run([*git, "init", "-q"], check=True)
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-q", "-m", "fixture"], check=True)
        self.assertEqual(self.verify(entry)["status"], "READY")
        spec.write_text("edited after commit\n")  # working tree differs from HEAD
        edited = self.validate(self.real_entry(inputs={
            "require_committed": True,
            "files": [{"path": "experiments/r1/spec.toml", "sha256": sha(spec)}]}))[0]
        result = self.verify(edited)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("not committed at HEAD", result["reason"])

    def test_frozen_input_rewritten_during_the_run_fails_the_receipt(self):
        spec = self.write("experiments/r1/spec.toml", "frozen\n")
        pin = [{"path": "experiments/r1/spec.toml", "sha256": sha(spec)}]
        runner = {"kind": "python", "argv": ["{python}", "-c",
                                             "open('experiments/r1/spec.toml', 'w').write('tampered\\n')"]}
        entry = self.validate(self.real_entry(runner=runner, inputs={"files": pin}))[0]
        self.freeze()
        self.register()
        self.add_data()
        receipt = tm.run_entry(entry, self.root, "real", self.root / "receipts", "run1", allow_real_data=True)
        self.assertEqual(receipt["status"], "FAILED")
        self.assertIn("frozen input changed during run", receipt["reason"])
        self.assertIn("frozen input differs", receipt["reason"])
        self.assertEqual(receipt["post_verification"]["status"], "BLOCKED")
        spec.write_text("frozen\n")
        quiet = {"kind": "python", "argv": ["{python}", "-c", "pass"]}
        entry = self.validate(self.real_entry(runner=quiet, inputs={"files": pin}))[0]
        receipt = tm.run_entry(entry, self.root, "real", self.root / "receipts", "run2", allow_real_data=True)
        self.assertEqual(receipt["status"], "SUCCESS", receipt["reason"])
        self.assertEqual(receipt["post_verification"]["status"], "READY")

    def test_one_shot_marker_written_by_the_run_is_not_an_input_change(self):
        runner = {"kind": "python", "argv": ["{python}", "-c",
                                             "open('experiments/r1/SPENT', 'w').write('spent')"]}
        entry = self.validate(self.real_entry(runner=runner, data={
            "holdout": {"one_shot": True, "spent_marker": "experiments/r1/SPENT"}}))[0]
        self.freeze()
        self.register()
        self.add_data()
        receipt = tm.run_entry(entry, self.root, "real", self.root / "receipts", "run1", allow_real_data=True)
        self.assertEqual(receipt["status"], "SUCCESS", receipt["reason"])
        again = tm.run_entry(entry, self.root, "real", self.root / "receipts", "run2", allow_real_data=True)
        self.assertEqual(again["status"], "BLOCKED")


class ReportHardeningTests(ReportFixture):
    def success_receipt(self, entry, run_id="run1", **fields):
        receipt = tm._base_receipt(entry, run_id, "full", "SUCCESS",
                                   started_at="2026-12-03T00:00:00+00:00",
                                   finished_at="2026-12-03T00:00:01+00:00")
        receipt.update(fields)
        return receipt

    def test_markdown_cells_are_escaped(self):
        self.register(verdict="NULL", trials="7")
        entry = self.manifest().entries[1]
        forged = "NULL | forged\n| R9 | x | SUCCESS |`code`\\"
        tm.write_receipt(self.root / "receipts", "run1", "R1",
                         self.success_receipt(entry, native_verdict=forged, trials=7, costs=None))
        report = tm.build_report(self.manifest(), self.root, self.root / "receipts")
        text = tm.render_markdown(report)
        self.assertNotIn("\n| R9 |", text)
        table = [line for line in text.splitlines() if line.startswith("| R1 ")]
        self.assertEqual(len(table), 1)
        cells = re.split(r"(?<!\\)\|", table[0])
        self.assertEqual(len(cells), 10)  # leading and trailing empty strings plus 8 columns
        self.assertIn("\\|", table[0])
        self.assertIn("\\`code\\`", table[0])
        for hostile in ("a|b", "a\nb", "a`b", "a\\|b"):
            escaped = tm._cell(hostile)
            self.assertEqual(len(re.split(r"(?<!\\)\|", escaped)), 1, hostile)
            self.assertNotIn("\n", escaped)

    def test_unparseable_trials_become_an_issue_not_a_crash(self):
        self.register(verdict="NULL", trials="7")
        entry = self.manifest().entries[1]
        for bad in ("n/a", [1], {"x": 1}, True, 1.5):
            with self.subTest(trials=bad):
                shutil.rmtree(self.root / "receipts", ignore_errors=True)
                tm.write_receipt(self.root / "receipts", "run1", "R1",
                                 self.success_receipt(entry, native_verdict="NULL", trials=bad, costs={"x": 1}))
                report = tm.build_report(self.manifest(), self.root, self.root / "receipts")
                by_id = {item["id"]: item for item in report["entries"]}
                self.assertIn("TRIALS_UNPARSEABLE", by_id["R1"]["issues"])
                tm.render_markdown(report)

    def test_trials_mismatch_and_string_counts(self):
        self.register(verdict="NULL", trials="7")
        entry = self.manifest().entries[1]
        for trials, expected in ((7, []), ("7", []), (7.0, []), (8, ["TRIALS_MISMATCH"])):
            with self.subTest(trials=trials):
                shutil.rmtree(self.root / "receipts", ignore_errors=True)
                tm.write_receipt(self.root / "receipts", "run1", "R1",
                                 self.success_receipt(entry, native_verdict="NULL", trials=trials, costs={"x": 1}))
                report = tm.build_report(self.manifest(), self.root, self.root / "receipts")
                by_id = {item["id"]: item for item in report["entries"]}
                self.assertEqual(by_id["R1"]["issues"], expected)

    def test_future_dated_receipts_are_ignored_and_reported(self):
        entry = self.manifest().entries[0]
        genuine = self.success_receipt(entry, "run1")
        forged = self.success_receipt(entry, "run2", status="FAILED",
                                      started_at="2999-01-01T00:00:00+00:00",
                                      finished_at="2999-01-01T00:00:01+00:00")
        tm.write_receipt(self.root / "receipts", "run1", "s1", genuine)
        tm.write_receipt(self.root / "receipts", "run2", "s1", forged)
        report = tm.build_report(self.manifest(), self.root, self.root / "receipts")
        by_id = {item["id"]: item for item in report["entries"]}
        self.assertEqual(by_id["s1"]["run_status"], "SUCCESS")
        errors = report["summary"]["receipt_errors"]
        self.assertEqual([error["issue"] for error in errors], ["FUTURE_RECEIPT"])
        self.assertIn("run2", errors[0]["path"])
        # A started_at in the future is enough.
        forged["finished_at"] = "2026-12-03T00:00:01+00:00"
        shutil.rmtree(self.root / "receipts" / "run2")
        tm.write_receipt(self.root / "receipts", "run2", "s1", forged)
        report = tm.build_report(self.manifest(), self.root, self.root / "receipts")
        self.assertEqual([e["issue"] for e in report["summary"]["receipt_errors"]], ["FUTURE_RECEIPT"])

    def test_future_check_uses_the_supplied_clock(self):
        entry = self.manifest().entries[0]
        tm.write_receipt(self.root / "receipts", "run1", "s1", self.success_receipt(entry))
        before = datetime(2026, 12, 2, tzinfo=timezone.utc)
        report = tm.build_report(self.manifest(), self.root, self.root / "receipts", now=before)
        self.assertEqual(report["summary"]["receipt_errors"][0]["issue"], "FUTURE_RECEIPT")
        report = tm.build_report(self.manifest(), self.root, self.root / "receipts",
                                 now=datetime(2026, 12, 4, tzinfo=timezone.utc))
        self.assertEqual(report["summary"]["receipt_errors"], [])

    def test_unparseable_timestamps_are_rejected(self):
        entry = self.manifest().entries[0]
        tm.write_receipt(self.root / "receipts", "run1", "s1",
                         self.success_receipt(entry, finished_at="9999zzz"))
        report = tm.build_report(self.manifest(), self.root, self.root / "receipts")
        self.assertEqual([e["issue"] for e in report["summary"]["receipt_errors"]], ["BAD_TIMESTAMP"])

    def test_mixed_timezone_receipts_order_by_instant(self):
        entry = self.manifest().entries[0]
        later = self.success_receipt(entry, "run1", status="FAILED",
                                     finished_at="2026-12-03T01:30:00+00:00")
        earlier_by_string = self.success_receipt(entry, "run2", finished_at="2026-12-03T02:00:00+05:00")
        tm.write_receipt(self.root / "receipts", "run1", "s1", later)
        tm.write_receipt(self.root / "receipts", "run2", "s1", earlier_by_string)
        report = tm.build_report(self.manifest(), self.root, self.root / "receipts")
        self.assertEqual({e["id"]: e["run_status"] for e in report["entries"]}["s1"], "FAILED")

    def test_unmapped_and_pass_mapped_verdicts_are_flagged(self):
        self.register(verdict="PARTIAL", trials="7")
        entry = self.manifest().entries[1]
        for native, expected in (("PASS-ish", ["MAPPED_FROM_PASS"]), ("WEIRD", ["UNMAPPED_VERDICT"]),
                                 ("NULL", ["VERDICT_MISMATCH"]), ("PARTIAL", []), ("FAIL", ["VERDICT_MISMATCH"])):
            with self.subTest(native=native):
                shutil.rmtree(self.root / "receipts", ignore_errors=True)
                tm.write_receipt(self.root / "receipts", "run1", "R1",
                                 self.success_receipt(entry, native_verdict=native, trials=7, costs={"x": 1}))
                report = tm.build_report(self.manifest(), self.root, self.root / "receipts")
                by_id = {item["id"]: item for item in report["entries"]}
                self.assertEqual(by_id["R1"]["issues"], expected)

    def test_pass_mapping_is_not_flagged_while_the_registry_is_pending(self):
        self.register(verdict="PENDING", trials="7")
        entry = self.manifest().entries[1]
        tm.write_receipt(self.root / "receipts", "run1", "R1",
                         self.success_receipt(entry, native_verdict="PASS-ish", trials=7, costs={"x": 1}))
        report = tm.build_report(self.manifest(), self.root, self.root / "receipts")
        self.assertEqual({e["id"]: e["issues"] for e in report["entries"]}["R1"], [])

    def clean_receipts(self):
        self.register(verdict="NULL", trials="7")
        entries = self.manifest().entries
        tm.write_receipt(self.root / "receipts", "run1", "s1", self.success_receipt(entries[0]))
        tm.write_receipt(self.root / "receipts", "run1", "R1",
                         self.success_receipt(entries[1], native_verdict="NULL", trials=7, costs={"x": 1}))

    def test_strict_failures(self):
        report = tm.build_report(self.manifest(), self.root, self.root / "receipts")
        reasons = tm.strict_failures(report)
        self.assertEqual(len(reasons), 2)
        self.assertTrue(all("NOT_RUN" in reason for reason in reasons))
        self.clean_receipts()
        report = tm.build_report(self.manifest(), self.root, self.root / "receipts")
        self.assertEqual(tm.strict_failures(report), [])
        (self.root / "receipts" / "broken.json").write_text("{bad")
        report = tm.build_report(self.manifest(), self.root, self.root / "receipts")
        self.assertEqual(len(tm.strict_failures(report)), 1)
        (self.root / "receipts" / "broken.json").unlink()
        shutil.rmtree(self.root / "receipts" / "run1")
        entries = self.manifest().entries
        tm.write_receipt(self.root / "receipts", "run1", "s1", self.success_receipt(entries[0]))
        tm.write_receipt(self.root / "receipts", "run1", "R1",
                         self.success_receipt(entries[1], native_verdict="NULL", trials=8, costs={"x": 1}))
        report = tm.build_report(self.manifest(), self.root, self.root / "receipts")
        self.assertEqual(tm.strict_failures(report), ["R1: TRIALS_MISMATCH"])

    def test_skipped_receipts_do_not_fail_strict(self):
        self.register(verdict="NULL", trials="7")
        entries = self.manifest().entries
        tm.write_receipt(self.root / "receipts", "run1", "s1", self.success_receipt(entries[0]))
        skipped = tm._base_receipt(entries[1], "run1", "full", "SKIPPED", reason="lane is DONE",
                                   started_at="2026-12-03T00:00:00+00:00",
                                   finished_at="2026-12-03T00:00:01+00:00")
        tm.write_receipt(self.root / "receipts", "run1", "R1", skipped)
        report = tm.build_report(self.manifest(), self.root, self.root / "receipts")
        self.assertEqual({e["id"]: e["issues"] for e in report["entries"]}["R1"], ["RUN_SKIPPED"])
        self.assertEqual(tm.strict_failures(report), [])

    def test_failed_and_blocked_receipts_fail_strict(self):
        entries = self.manifest().entries
        for status in ("FAILED", "BLOCKED", "TIMED_OUT"):
            with self.subTest(status=status):
                shutil.rmtree(self.root / "receipts", ignore_errors=True)
                tm.write_receipt(self.root / "receipts", "run1", "s1",
                                 self.success_receipt(entries[0], status=status))
                report = tm.build_report(self.manifest(), self.root, self.root / "receipts", profile="synthetic")
                self.assertEqual(tm.strict_failures(report), [f"s1: RUN_{status}"])


if __name__ == "__main__":
    unittest.main()
