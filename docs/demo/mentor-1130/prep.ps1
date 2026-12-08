# 멘토 시연용 로컬 스택 준비 (dev 63022bb4 기준 · 11/30 오전 다시 만듦, 커밋 안 함)
# - 스택: worktree .claude/worktrees/demo1130 · compose 이름 mitjip-demo1130 · 웹 3500 · API 8500
# - 하는 일: 스택 올리기 → 시연 데이터(단계별 고객 11 · 업체 6 · 관리자) → 목업 업체 48곳 → 지식 자료(RAG) 적재 · 활성화
# - -Reset: 이 스택의 DB · 파일 볼륨만 지우고 처음부터(시연 날짜가 '넣은 날 기준'이라 시연 당일 아침에 다시 돌림)
# - 지식 임베딩에 OpenAI 키 사용(약 0.01달러). 다른 스택(3000 · 3100 등)은 건드리지 않음
param([switch]$Reset)

$wt = "C:\Users\playdata2\SKN34-FINAL-1TEAM\.claude\worktrees\demo1130"
Set-Location $wt
$dc = @("compose", "-p", "mitjip-demo1130", "-f", "compose.yaml", "-f", "compose.override.yaml", "-f", "demo1130.override.yaml")

if ($Reset) { docker @dc down -v }
docker @dc up -d --build
# PowerShell 5.1은 docker 진행 출력(stderr)도 오류로 봐서 $? 대신 종료 코드로 확인
if ($LASTEXITCODE -ne 0) { throw "스택 올리기 실패" }

Write-Output "API 기다리는 중..."
$ok = $false
for ($i = 0; $i -lt 90; $i++) {
  try { Invoke-WebRequest -UseBasicParsing http://localhost:8500/docs -TimeoutSec 3 | Out-Null; $ok = $true; break } catch { Start-Sleep -Seconds 2 }
}
if (-not $ok) { throw "API가 안 뜸: docker logs mitjip-demo1130-api-1 확인" }

# 시연 데이터 · 목업 업체 (이미 있으면 건너뜀)
docker @dc exec -T api python -m app.demo
docker @dc exec -T api python -m app.demo_vendors

# 지식 자료: 시방서 · 안내서 등 11개 + 상담 자료(임베딩) + v3 요지 202개(키워드만)
$api = "mitjip-demo1130-api-1"
docker cp data/processed "${api}:/tmp/processed"
docker cp data/consult "${api}:/tmp/consult"
docker cp data/v3 "${api}:/tmp/v3"
$rag = "04_lhcs_gypsum_rag", "05_lhcs_wallpaper_rag", "07_housing_management_rules_rag", "08_kcs_carpentry_rag",
  "09_kcs_insulation_rag", "10_kcs_condensation_rag", "11_kcs_wallpaper_rag", "12_housing_bylaws_commentary_rag",
  "13_interior_guide_book_rag", "14_interior_guide_floor_rag", "15_kcs_flooring_rag"
foreach ($d in $rag) {
  docker exec $api python -m app.data_ingest load --directory /tmp/processed --dataset $d --execute | Out-Null
  docker exec $api python -m app.data_ingest embed --directory /tmp/processed --dataset $d --execute | Out-Null
  docker exec $api python -m app.data_ingest verify --directory /tmp/processed --dataset $d --require-embeddings --activate | Select-Object -Last 1
}
docker exec $api python -m app.data_ingest load --directory /tmp/consult --dataset consult_knowledge_rag --execute | Out-Null
docker exec $api python -m app.data_ingest embed --directory /tmp/consult --dataset consult_knowledge_rag --execute | Out-Null
docker exec $api python -m app.data_ingest verify --directory /tmp/consult --dataset consult_knowledge_rag --require-embeddings --activate | Select-Object -Last 1
docker exec $api sh -c "mkdir -p /tmp/v3c && python -m app.knowledge.v3_csv /tmp/v3/knowledge/chunks.jsonl /tmp/v3c/v3_knowledge_rag.csv && python -m app.data_ingest load --directory /tmp/v3c --dataset v3_knowledge_rag --execute >/dev/null && python -m app.data_ingest verify --directory /tmp/v3c --dataset v3_knowledge_rag --keyword-only --activate | tail -1"

# 검색 색인을 새로 읽게 API 다시 시작
docker restart $api | Out-Null
Write-Output "끝: http://localhost:3500 (새 공사 주소는 위 'python -m app.demo' 출력 참고)"
