import unittest

from incident_copilot.graph.routing import route_after_evidence
from incident_copilot.models.domain import RootCauseHypothesis


class RoutingTests(unittest.TestCase):
    def test_routes_confident_hypothesis_to_diagnosis(self):
        state = {
            "hypotheses": [
                RootCauseHypothesis(
                    hypothesis_id="H",
                    statement="cause",
                    supporting_evidence_ids=[],
                    contradicting_evidence_ids=[],
                    missing_evidence=[],
                    confidence=0.8,
                    rank=1,
                )
            ],
            "llm_call_count": 1,
        }
        self.assertEqual(route_after_evidence(state), "produce_diagnosis")

    def test_routes_no_hypotheses_to_additional_evidence(self):
        self.assertEqual(route_after_evidence({"hypotheses": [], "llm_call_count": 1}), "gather_additional_evidence")


if __name__ == "__main__":
    unittest.main()

