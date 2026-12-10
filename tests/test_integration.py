import io
import pytest
from tests.factories import multimodal_pdf, ocr_image, spreadsheet

pytestmark = pytest.mark.integration


def upload_process_index(api, project, filename, content, mime):
    response = api.post(f"/api/v1/data/upload/{project}", files={"file": (filename, content, mime)})
    assert response.status_code == 200, response.text
    file_id = response.json()["file_id"]
    response = api.post(f"/api/v1/data/process/{project}", json={"file_id": file_id, "do_reset": True, "chunk_size": 160, "overlap_size": 20})
    assert response.status_code == 200, response.text
    assert response.json()["inserted_chunks"] > 0
    response = api.post(f"/api/v1/nlp/index/push/{project}", json={"do_reset": True})
    assert response.status_code == 200, response.text
    assert response.json()["inserted_items_count"] > 0
    return file_id


def test_real_postgres_pgvector_and_rag_roundtrip(api):
    assert api.get("/api/v1/health").json() == {"status": "ok"}
    project = 31001
    text = ("ORCHID reference number 42. Delivery is on Monday. " * 16).encode()
    upload_process_index(api, project, "contract.txt", text, "text/plain")
    info = api.get(f"/api/v1/nlp/index/info/{project}")
    assert info.status_code == 200 and info.json()["collection_information"]["record_count"] > 2
    for method in ["GET", "POST"]:
        response = api.request(method, f"/api/v1/nlp/index/search/{project}", json={"text": "ORCHID reference", "limit": 2})
        assert response.status_code == 200, response.text
        assert len(response.json()["results"]) == 2
        assert all("ORCHID" in d["text"] for d in response.json()["results"])
    answer = api.post(f"/api/v1/nlp/index/answer/{project}", json={"text": "What is the ORCHID reference?", "limit": 2})
    assert answer.status_code == 200, answer.text
    assert "42" in answer.json()["result"] and "ORCHID" in answer.json()["full_prompt"]
    docs = api.post(f"/api/v1/nlp/index/search/{project}", json={"text": "ORCHID", "limit": 2}).json()["results"]
    evaluation = api.post(f"/api/v1/ragas/eval/evaluate_retrieval/{project}", json={"k": 2, "samples": [{"question": "ORCHID", "relevant_chunk_ids": [d["chunk_id"] for d in docs]}]})
    assert evaluation.status_code == 200, evaluation.text
    assert evaluation.json()["query_count"] == 1
    assert evaluation.json()["metrics"]["recall_at_k"] > 0


@pytest.mark.parametrize("project,filename,mime,factory", [
    (31002, "mixed.pdf", "application/pdf", multimodal_pdf),
    (31003, "scan.png", "image/png", ocr_image),
    (31004, "orders.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", spreadsheet),
    (31005, "orders.csv", "text/csv", lambda: b"Item,Quantity\nORCHID,42\n"),
])
def test_multimodal_uploads_reach_retrieval(api, project, filename, mime, factory):
    upload_process_index(api, project, filename, factory(), mime)
    response = api.post(f"/api/v1/nlp/index/search/{project}", json={"text": "ORCHID", "limit": 2})
    assert response.status_code == 200, response.text
    assert any("ORCHID" in d["text"].upper() for d in response.json()["results"])


def test_empty_projects_bad_files_and_reset(api):
    project = 31999
    assert api.get(f"/api/v1/nlp/index/info/{project}").json()["collection_information"]["record_count"] == 0
    for action in ["search", "answer"]:
        response = api.post(f"/api/v1/nlp/index/{action}/{project}", json={"text": "unknown", "limit": 1})
        assert response.status_code == 200, response.text
        assert "failed" in response.json()["message"].lower()
    assert api.post(f"/api/v1/data/upload/{project}", files={"file": ("program.exe", b"x", "application/octet-stream")}).status_code == 400
    assert api.post(f"/api/v1/data/process/{project}", json={"file_id": "missing.txt"}).status_code == 400
    file_id = upload_process_index(api, 31006, "reset.txt", b"ORCHID 42", "text/plain")
    response = api.post("/api/v1/data/process/31006", json={"file_id": file_id, "do_reset": True})
    assert response.status_code == 200, response.text
    assert api.post("/api/v1/nlp/index/push/31006", json={"do_reset": True}).json()["inserted_items_count"] == 1
    response = api.post("/api/v1/data/upload/31007", files={"file": ("corrupt.pdf", b"invalid PDF", "application/pdf")})
    file_id = response.json()["file_id"]
    response = api.post("/api/v1/data/process/31007", json={"file_id": file_id})
    assert response.status_code == 400 and response.json()["failed_files"] == [file_id]


async def test_pgvector_dot_product_index_reset_and_collection_listing(api):
    from helpers.config import get_config
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
    from sqlalchemy.orm import sessionmaker
    from stores.vectoredb.providers.PGVectorDB import PGVectorDB

    upload_process_index(api, 31008, "distance.txt", b"ORCHID 42", "text/plain")
    documents = api.post("/api/v1/nlp/index/search/31008", json={"text": "ORCHID"}).json()["results"]
    chunk_id = documents[0]["chunk_id"]
    engine = create_async_engine(get_config().postgres_url())
    provider = PGVectorDB(sessionmaker(engine, class_=AsyncSession), "dot", 3, 1)
    name = "collection_3_31008"
    try:
        await provider.connect()
        await provider.create_collection(name, 3, do_reset=True)
        assert await provider.insert_many(name, ["dot match", "other"], [[1, 0, 0], [0, 1, 0]], record_ids=[chunk_id, chunk_id])
        result = await provider.search_by_vector(name, [2, 0, 0], 1)
        assert result[0].text == "dot match" and result[0].score == pytest.approx(2)
        assert await provider.is_index_existed(name)
        await provider.reset_index(name)
        assert await provider.is_index_existed(name)
        assert any(record.tablename == name for record in await provider.list_all_collections())
    finally:
        await provider.delete_collection(name)
        await engine.dispose()
