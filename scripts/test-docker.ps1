param()
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location -LiteralPath $projectRoot
$composeArgs = @('--env-file', '.env', '-p', 'multimodal-rag-test', '-f', 'docker/docker-compose.yml', '-f', 'docker/compose.test.yml')
function Invoke-RagCompose {
    & docker compose @composeArgs @args
    if ($LASTEXITCODE -ne 0) { throw "RAG test command failed with exit code $LASTEXITCODE" }
}
$fingerprintCode = @'
import hashlib, json
from pathlib import Path
root = Path('/app/assets/files')
digest = hashlib.sha256()
files = sorted(p for p in root.rglob('*') if p.is_file())
for p in files:
    digest.update(str(p.relative_to(root)).encode())
    digest.update(hashlib.sha256(p.read_bytes()).digest())
print(json.dumps({'file_count': len(files), 'sha256': digest.hexdigest()}))
'@
$smokeCode = @'
import httpx, json
with httpx.Client(base_url='http://fastapi:8000', timeout=60) as api:
    assert api.get('/api/v1/health').json()['status'] == 'ok'
    info = api.get('/api/v1/nlp/index/info/31001').json()['collection_information']
    assert info['record_count'] > 0
    search = api.post('/api/v1/nlp/index/search/31001', json={'text': 'ORCHID', 'limit': 2}).json()
    assert len(search['results']) == 2
    answer = api.post('/api/v1/nlp/index/answer/31001', json={'text': 'ORCHID reference?', 'limit': 2}).json()
    assert '42' in answer['result']
    print(json.dumps({'restart_health': 'ok', 'persisted_vectors': info['record_count'], 'search_results': len(search['results']), 'answer_verified': True}))
'@
try {
    if (-not (Test-Path -LiteralPath '.env')) { Copy-Item -LiteralPath '.env.example' -Destination '.env' }
    Invoke-RagCompose up --build --wait --wait-timeout 120 -d pgvector mock-llm fastapi
    Invoke-RagCompose run --build --rm tests
    $before = (& docker compose @composeArgs exec -T fastapi python -c $fingerprintCode) | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0 -or $before.file_count -lt 1) { throw 'Could not fingerprint uploaded test files' }
    Invoke-RagCompose down
    Invoke-RagCompose up --no-build --wait --wait-timeout 120 -d pgvector mock-llm fastapi
    Invoke-RagCompose run --rm --no-deps --entrypoint python tests -c $smokeCode
    $after = (& docker compose @composeArgs exec -T fastapi python -c $fingerprintCode) | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0 -or $before.sha256 -ne $after.sha256 -or $before.file_count -ne $after.file_count) { throw 'Uploaded files changed across container recreation' }
    Write-Host ('Persistence verified: {0} uploaded files, SHA-256 {1}' -f $after.file_count, $after.sha256)
} finally {
    & docker compose @composeArgs down
    Pop-Location
}
