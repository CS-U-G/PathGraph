"""Isolated technical checks using toy IDs and synthetic software-test values only."""
import csv
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import validate_intake as intake
import validate_submissions as review

def csv_file(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix="pathgraph-review-check-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.case = {"case_id": "toy_case", "occupation": "toy occupation", "target_track": "toy track",
                     "goal": "Complete a toy activity", "evidence": "Toy example only", "constraints": "Toy inputs only",
                     "options": [{"option_id": "o1", "title": "first", "activity": "mock option one"},
                                 {"option_id": "o2", "title": "second", "activity": "mock option two"}]}

    def packets(self, version="toy-fixture"):
        a, b = self.root / "a.json", self.root / "b.json"
        review.write_json(a, {"packet_version": version, "review_form": "A", "cases": [self.case]})
        other = deepcopy(self.case)
        other["options"].reverse()
        review.write_json(b, {"packet_version": version, "review_form": "B", "cases": [other]})
        return a, b

    def attestation(self, path, code, prior=False):
        path.mkdir()
        review.write_json(path / "attestation.json", {
            "approval_to_proceed_from_custodian": True, "date": "2026-11-26",
            "domain_qualification": "Synthetic fixture used to exercise parsing only.",
            "independent_of_algorithm_development": True, "prior_result_access": prior,
            "reviewer_code": code, "role_scope": ["toy occupation"], "worked_without_other_ratings": True,
        })

    def study_receipt(self, code, first_grade, *, duplicate=False, prior=False):
        folder = self.root / code
        self.attestation(folder, code, prior)
        data = [{"case_id": "toy_case", "option_id": oid, "career_fit": "direct", "readiness": ready,
                 "difficulty_fit": "suitable", "constraint_fit": "fits", "uncertainty": "low",
                 "relevance_now": grade, "rationale": "Synthetic software test value."}
                for oid, ready, grade in (("o1", "ready", first_grade), ("o2", "blocked", "0"))]
        if duplicate:
            data.append(data[0])
        csv_file(folder / "judgments.csv", ("case_id", "option_id", *review.OPTION_FIELDS, "rationale"), data)
        csv_file(folder / "case-notes.csv", ("case_id", *review.CASE_FIELDS),
                 [{"case_id": "toy_case", "goal_feasibility": "feasible"}])
        return folder

    def edge_receipt(self, code, decision):
        folder = self.root / code
        self.attestation(folder, code)
        answer = {"id": "toy_edge", "source_check": "verified", "scope_fit": "within_claimed_scope",
                  "prerequisite_mapping": "exact", "dependent_mapping": "exact", "direction": "as_proposed",
                  "classification": "advisory", "decision": decision, "uncertainty": "low",
                  "confirmed_scope": "Toy course", "rationale": "Synthetic software test value."}
        csv_file(folder / "decisions.csv", ("id", *review.EDGE_FIELDS, *review.SCOPE_FIELDS), [answer])
        return folder

    def test_packets_and_blank_form_regeneration(self):
        a, b = self.packets()
        _, verified = review.paired_packets(a, b)
        self.assertEqual(verified["options_per_view"], 2)
        self.assertEqual(verified["reordered_cases"], 1)
        dest = self.root / "forms"
        review.prepare_forms(SimpleNamespace(packet_a=a, packet_b=b, destination=dest))
        self.assertEqual((dest / "reviewer-A/packet.json").read_bytes(), a.read_bytes())
        with self.assertRaisesRegex(ValueError, "invalid or blank"):
            review.study_submission(dest / "reviewer-A", {"toy_case": {**self.case, "options": {"o1": {}, "o2": {}}}})

    def test_relevance_disagreement_keeps_raw_decisions(self):
        a, b = self.packets()
        first, second = self.study_receipt("toyA", "3"), self.study_receipt("toyB", "2")
        before = review.sha(first / "judgments.csv")
        report = review.study(SimpleNamespace(packet_a=a, packet_b=b, partition="calibration",
                                              submission_a=first, submission_b=second))
        self.assertEqual(report["required_adjudication_count"], 1)
        self.assertEqual(report["pre_adjudication_agreement"]["relevance_now"]["exact_agreement"], .5)
        self.assertFalse(report["independence_verified_by_software"])
        self.assertEqual(review.sha(first / "judgments.csv"), before)

    def test_duplicate_judgment_ids_are_rejected(self):
        a, _ = self.packets()
        _, cases = review.packet(a)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            review.study_submission(self.study_receipt("toyA", "3", duplicate=True), cases)

    def test_prior_exposure_is_rejected(self):
        a, _ = self.packets()
        _, cases = review.packet(a)
        with self.assertRaisesRegex(ValueError, "ineligible"):
            review.study_submission(self.study_receipt("toyA", "3", prior=True), cases)

    def test_calibration_cannot_be_uploaded_as_reserved_test(self):
        a, b = self.packets("study-now-dry-run-software-test-fixture")
        with self.assertRaisesRegex(ValueError, "only be used for calibration"):
            review.study(SimpleNamespace(packet_a=a, packet_b=b, partition="locked_test"))

    def test_nominal_chance_and_degenerate_agreement(self):
        self.assertEqual(review.agree(["a", "b"], ["b", "a"])["kappa"], -1)
        self.assertIsNone(review.agree(["a"], ["a"])["kappa"])

    def test_prerequisite_disagreement_cannot_approve_graph(self):
        packet = self.root / "edges.json"
        review.write_json(packet, {"proposals": [{"id": "toy_edge", "occupation": "toy occupation"}]})
        first = self.edge_receipt("toyA", "accept_scoped")
        second = self.edge_receipt("toyB", "reject")
        result = review.prerequisites(SimpleNamespace(packet=packet, submission_a=first, submission_b=second))
        self.assertEqual(result["required_adjudication_count"], 1)
        self.assertFalse(result["graph_admission_authorized"])

    def test_intake_flags_overlap_across_real_partitions(self):
        record = {"case_id": "toyA", "origin": "real", "occupation_uri": "toy-role",
                  "target_track": "toy track", "level": "beginner", "near_term_goal": "Complete some toy activity",
                  "evidence": [{"source_type": "unknown", "statement": "Toy input"}],
                  "constraints": {"session_minutes": 30, "budget": "free", "access_and_tools": "toy", "language": "en"},
                  "sampling_tags": ["ambiguous_evidence"], "partition": "development",
                  "provenance": {"collection_date": "2026-11-26", "source_group": "toyG", "learner_group": "toyL",
                                 "scenario_family": "toyF", "consent_status": "consented",
                                 "prior_exposure": "verified_no_prior_case_exposure", "exposure_check_reference": "toyE"}}
        other = deepcopy(record)
        other.update(case_id="toyB", partition="locked_test")
        path = self.root / "intake.json"
        catalogue = self.root / "catalogue.json"
        review.write_json(path, {"version": "fresh-study-now-intake-v1", "cases": [record, other]})
        review.write_json(catalogue, [{"conceptUri": "toy-role", "preferredLabel": "Toy role"}])
        result = intake.check(path, catalogue, .8)
        self.assertEqual(result["status"], "manual_duplicate_review_required")
        types = {row["kind"] for row in result["checks_require_custodian_action"]}
        self.assertEqual(types, {"cross_partition_group", "normalized_duplicate"})
        with self.assertRaisesRegex(ValueError, "only be used for calibration"):
            intake.validate_case({**other, "origin": "synthetic"}, {"toy-role"})

if __name__ == "__main__":
    unittest.main(verbosity=2)

