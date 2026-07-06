import unittest

from incident_copilot.graph.state import append_unique, merge_documents, merge_evidence
from incident_copilot.models.domain import EvidenceItem, RetrievedDocument


class ReducerTests(unittest.TestCase):
    def test_merge_evidence_deduplicates_by_id(self):
        first = EvidenceItem(
            evidence_id="EV-1",
            source_type="logs",
            source_reference="a",
            observed_at=None,
            summary="first",
            raw_excerpt=None,
            reliability="high",
        )
        second = first.model_copy(update={"summary": "second"})
        self.assertEqual(merge_evidence([first], [second])[0].summary, "second")

    def test_merge_documents_deduplicates_by_document_and_chunk(self):
        first = RetrievedDocument(document_id="D", chunk_id="1", title="A", content="A", source_uri="a", relevance_score=0.5)
        second = first.model_copy(update={"title": "B"})
        self.assertEqual(merge_documents([first], [second])[0].title, "B")

    def test_append_unique_preserves_order(self):
        self.assertEqual(append_unique(["a", "b"], ["b", "c"]), ["a", "b", "c"])


if __name__ == "__main__":
    unittest.main()

