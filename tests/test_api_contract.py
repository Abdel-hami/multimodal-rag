from fastapi.testclient import TestClient
from main import app


def test_routes_and_future_frontend_contract():
    client = TestClient(app)
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    for path in ["/api/v1/data/upload/{project_id}", "/api/v1/data/process/{project_id}",
                 "/api/v1/nlp/index/push/{project_id}", "/api/v1/nlp/index/search/{project_id}",
                 "/api/v1/nlp/index/answer/{project_id}", "/api/v1/ragas/eval/evaluate_retrieval/{project_id}"]:
        assert path in paths
    assert "post" in paths["/api/v1/nlp/index/search/{project_id}"]
    assert "get" in paths["/api/v1/nlp/index/search/{project_id}"]
    assert not any("product" in p or "agent" in p for p in paths)
    assert client.get("/docs").status_code == 200
    assert client.get("/api/v1/").json()["app_name"] == "Multimodal RAG"
    for payload in [{"text": "", "limit": 1}, {"text": "hello", "limit": 0}]:
        assert client.post("/api/v1/nlp/index/search/1", json=payload).status_code == 422
    assert client.post("/api/v1/nlp/index/search/-1", json={"text": "hello"}).status_code == 422
    assert client.post("/api/v1/data/process/1", json={"chunk_size": 10, "overlap_size": 20}).status_code == 422
    response = client.options("/api/v1/nlp/index/answer/1", headers={
        "Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert client.get("/metrics").status_code == 200
    assert client.get("/api/v1/ragas/").status_code == 200
    assert client.get("/api/v1/ragas/eval/evaluate").status_code == 503
