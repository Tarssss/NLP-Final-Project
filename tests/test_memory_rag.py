from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from evoagentx.memory import ContextManager, LongTermMemory, MemoryManager
from evoagentx.rag import Document, RAGPipeline
from evoagentx.storages.vectore_stores import LocalVectorStore


class RetrievalAndReflectionTest(unittest.TestCase):
    def test_ranked_memory_reload_and_external_append(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "agent.jsonl"
            memory = LongTermMemory(storage_path=path)
            memory.add({"task": "sort numbers", "output": "use sorted", "success": None})
            memory.add({"task": "数据库事务回滚", "output": "rollback transaction", "success": False})
            self.assertEqual(memory.search("数据库事务回滚", 1)[0]["success"], False)
            reloaded = LongTermMemory(storage_path=path)
            self.assertEqual(reloaded.search("sort numbers", 1)[0]["output"], "use sorted")
            reloaded.add({"task": "A unique zebrafish protocol", "output": "zebrafish"})
            self.assertEqual(memory.search("unique zebrafish protocol", 1)[0]["output"], "zebrafish")
            self.assertEqual(memory.search("", 2), [])

    def test_reflection_versions_require_real_outcomes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            manager = MemoryManager(long_term=LongTermMemory(storage_path=Path(tmp) / "m.jsonl"))
            for evaluation in ({}, {"success": "yes"}, {"success": True, "verified": False}):
                with self.subTest(evaluation=evaluation), self.assertRaises(ValueError):
                    manager.reflect("task", "I succeeded", evaluation)
            first = manager.reflect("create report", "done", {
                "success": False, "checks": [{"type": "file_exists", "passed": False,
                                               "reason": "report.md is missing"}],
            }, "writer")
            second = manager.reflect("create report", "done", {"success": True,
                "checks": [{"type": "file_exists", "passed": True}]}, "writer")
            self.assertEqual((first["version"], second["version"]), (1, 2))
            self.assertIn("report.md is missing", first["lessons"][0])
            self.assertEqual([p["success"] for p in manager.playbook()], [False, True])

    def test_rag_chunks_sources_roundtrip_and_empty_corpus(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "animals.md").write_text("A zebrafish is a freshwater fish. " * 6, encoding="utf-8")
            (root / "database.txt").write_text("Database transactions can rollback on failure.", encoding="utf-8")
            (root / "ignored.csv").write_text("zebrafish", encoding="utf-8")
            rag = RAGPipeline.from_directory(root, chunk_size=70, chunk_overlap=10)
            hit = rag.retrieve("database transactions rollback", 1)[0]
            self.assertEqual(hit["metadata"]["source"], "database.txt")
            self.assertGreater(hit["score"], 0)
            original = (root / "animals.md").read_text(encoding="utf-8")
            chunks = [doc for doc in rag.documents if doc.metadata["source"] == "animals.md"]
            for chunk in chunks:
                start, end = chunk.metadata["start_char"], chunk.metadata["end_char"]
                self.assertEqual(chunk.text, original[start:end])
                self.assertLessEqual(len(chunk.text), 70)
            self.assertEqual(chunks[0].text[-10:], chunks[1].text[:10])
            saved = root / "index.json"
            rag.save(saved)
            self.assertEqual(RAGPipeline.load(saved).retrieve("database transactions rollback", 1), [hit])
            self.assertEqual(RAGPipeline.from_documents([]).retrieve("anything"), [])
            with self.assertRaises(ValueError):
                RAGPipeline.from_documents([Document(text="hello")], 10, 10)

    def test_vector_ranking_validation_and_no_similarity(self) -> None:
        store = LocalVectorStore()
        store.add([[1, 0], [0, 1], [1, 1]], ["a", "b", "c"])
        hits = store.search([1, 0], 3)
        self.assertEqual([hit["id"] for hit in hits], ["a", "c"])
        self.assertAlmostEqual(hits[0]["score"], 1.0)
        self.assertEqual(store.search([0, 0]), [])
        with self.assertRaises(ValueError):
            store.add([[1, 0]], ["a"])
        with self.assertRaises(ValueError):
            store.search([1, 0, 0])

    def test_context_budget_retains_outcome_and_rag_no_evidence(self) -> None:
        records = [{"task": "test", "success": False, "verified": True,
                    "output": "x" * 1000}] * 4
        context = ContextManager(max_chars=180, per_record_chars=100).format_memories(records)
        self.assertLessEqual(len(context), 180)
        self.assertIn('"success": false', context)
        result = RAGPipeline.from_documents([]).answer("question", llm=None)
        self.assertEqual(result["sources"], [])


if __name__ == "__main__":
    unittest.main()
