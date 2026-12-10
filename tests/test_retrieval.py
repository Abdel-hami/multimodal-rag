from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
import pytest
from controllers.NLPControllers import NLPController
from models.db_schemes import RetrievedDocument
from stores.vectoredb.providers.QdrantDB import QdrantDB
from stores.vectoredb.VectorDBProviderFactory import VectorDBProviderFactory
from helpers.config import Config


def document(identifier):
    return RetrievedDocument(text=f"document {identifier}", chunk_id=identifier, score=0.8)


def test_rank_fusion_deduplicates_and_honors_limit():
    controller = NLPController(None, None, None, None)
    result = controller.reciprocal_rank_fusion([document(1), document(2)], [document(2), document(3)], limit=2)
    assert len(result) == 2
    assert result[0].chunk_id == 2
    assert len({d.chunk_id for d in result}) == 2


async def test_empty_retrieval_and_limit_are_safe():
    db = SimpleNamespace(default_vector_size=3, search_by_keyword=AsyncMock())
    generation = Mock()
    controller = NLPController(db, None, generation, None)
    controller.search_vectordb_collection = AsyncMock(return_value=False)
    controller.search_by_keyword = AsyncMock(return_value=[])
    assert await controller.hybrid_search(SimpleNamespace(project_id=1), "question", limit=2) == []
    assert await controller.answer_rag_question(SimpleNamespace(project_id=1), "question") == (None, "", [], [])
    generation.generate_text.assert_not_called()
    controller.search_vectordb_collection.return_value = [document(i) for i in range(8)]
    assert len(await controller.hybrid_search(SimpleNamespace(project_id=1), "question", limit=2)) == 2


async def test_qdrant_real_storage_reset_and_reopen(tmp_path):
    config = Config(_env_file=None, DATA_DIR=tmp_path, EMBEDDING_MODEL_SIZE=3, VECTOR_DB_BACKEND="qdrant")
    db = VectorDBProviderFactory(config).create("qdrant")
    await db.connect()
    try:
        assert await db.create_collection("documents", 3)
        assert await db.insert_one("documents", "ORCHID", [1, 0, 0], record_id=1)
        assert await db.insert_many("documents", ["ROSE"], [[0, 1, 0]], record_ids=[2])
        result = await db.search_by_vector("documents", [1, 0, 0], 1)
        assert result[0].chunk_id == 1
        assert (await db.get_collection_info("documents")).points_count == 2
    finally:
        await db.disconnect()
    await db.connect()
    try:
        assert (await db.search_by_vector("documents", [1, 0, 0], 1))[0].text == "ORCHID"
        assert await db.create_collection("documents", 3, do_reset=True)
        assert await db.search_by_vector("documents", [1, 0, 0], 2) == []
        assert await db.search_by_vector("missing", [1, 0, 0], 2) == []
    finally:
        await db.disconnect()


async def test_qdrant_uses_existing_semantic_search_without_invented_keyword_search():
    db = SimpleNamespace(default_vector_size=3)
    controller = NLPController(db, None, None, None)
    controller.search_vectordb_collection = AsyncMock(return_value=[document(1)])
    assert (await controller.hybrid_search(SimpleNamespace(project_id=1), "question"))[0].chunk_id == 1
