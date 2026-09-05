#!/bin/bash
set -euo pipefail

L=http://localhost:8000/api/v1
CONT='Content-Type: application/json'

# 1. Регистрация
EMAIL="e2e_videos_$(date +%s)@test.com"
printf '{"email":"%s","password":"123456!","first_name":"E2E","last_name":"Test"}' "$EMAIL" > /tmp/reg2.json
REG=$(curl -s -X POST "$L/register" -H "$CONT" --data @/tmp/reg2.json)
TOKEN=$(echo "$REG" | python3 -c 'import sys,json; print(json.load(sys.stdin)["token"])')
echo "registered: $EMAIL"

# 2. Presigned URL
PRE=$(curl -s -X POST "$L/videos/presigned-url" -H "$CONT" -H "Authorization: Bearer $TOKEN" \
  -d '{"file_name":"test.mp4","content_type":"video/mp4"}')
VIDEO_ID=$(echo "$PRE" | python3 -c 'import sys,json; print(json.load(sys.stdin)["video_id"])')
PUT_URL=$(echo "$PRE" | python3 -c 'import sys,json; print(json.load(sys.stdin)["presigned_url"])')
echo "video_id=$VIDEO_ID, put_url=$PUT_URL"

# 3. Загрузка синтетического видео
docker exec -i padel-infra-ai-worker-1 bash /app/scripts/make_test_video.sh > /dev/null 2>&1
docker cp padel-infra-ai-worker-1:/tmp/padel-test.mp4 /tmp/padel-test.mp4
docker exec padel-infra-ai-worker-1 rm -f /tmp/padel-test.mp4

# 4. PUT в MinIO через presigned URL
curl -s -X PUT "$PUT_URL" -H 'Content-Type: video/mp4' --data-binary @/tmp/padel-test.mp4 -w 'PUT_HTTP=%{http_code}\n'

# 5. Complete → ANALYZING
COMLETE=$(curl -s -X POST "$L/videos/$VIDEO_ID/complete" -H "$CONT" -H "Authorization: Bearer $TOKEN")
echo "complete: $COMLETE"

# Ждём воркера
sleep 12

# 6. Список видео
echo "=== Videos ==="
curl -s -X GET "$L/videos" -H "$CONT" -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

# 7. Клипы
echo "=== Clips ==="
curl -s -X GET "$L/videos/$VIDEO_ID/clips" -H "$CONT" -H "Authorization: Bearer $TOKEN" | python3 -m json.tool