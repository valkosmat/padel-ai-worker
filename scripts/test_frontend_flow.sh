#!/bin/bash
set -euo pipefail

L=http://localhost:8000/api/v1
CONT='Content-Type: application/json'

echo "=== 1. Регистрация ==="
EMAIL="fe_$(date +%s)@test.com"
printf '{"email":"%s","password":"123456!","first_name":"FE","last_name":"Test"}' "$EMAIL" > /tmp/fe_reg.json
REG=$(curl -s -X POST "$L/register" -H "$CONT" --data @/tmp/fe_reg.json)
echo "REG: $REG"
TOKEN=$(echo "$REG" | python3 -c 'import sys,json; print(json.load(sys.stdin)["token"])')
echo "TOKEN: ${TOKEN:0:30}..."

echo -e "\n=== 2. Presigned URL ==="
PRE=$(curl -s -X POST "$L/videos/presigned-url" -H "$CONT" -H "Authorization: Bearer $TOKEN" \
  -d '{"file_name":"test.mp4","content_type":"video/mp4"}')
echo "PRE: $PRE"
VIDEO_ID=$(echo "$PRE" | python3 -c 'import sys,json; print(json.load(sys.stdin)["video_id"])')
PUT_URL=$(echo "$PRE" | python3 -c 'import sys,json; print(json.load(sys.stdin)["presigned_url"])')
echo "video_id=$VIDEO_ID"

echo -e "\n=== 3. Генерация синтетического видео ==="
docker exec -i padel-infra-ai-worker-1 bash /app/scripts/make_test_video.sh > /dev/null 2>&1
docker cp padel-infra-ai-worker-1:/tmp/padel-test.mp4 /tmp/padel-test.mp4
docker exec padel-infra-ai-worker-1 rm -f /tmp/padel-test.mp4

echo -e "\n=== 4. PUT в MinIO через presigned URL ==="
curl -s -X PUT "$PUT_URL" -H 'Content-Type: video/mp4' --data-binary @/tmp/padel-test.mp4 -w 'PUT_HTTP=%{http_code}\n'

echo -e "\n=== 5. Complete (запуск анализа) ==="
COMLETE=$(curl -s -X POST "$L/videos/$VIDEO_ID/complete" -H "$CONT" -H "Authorization: Bearer $TOKEN")
echo "COMPLETE: $COMLETE"

echo -e "\n=== 6. Ждём воркера (15с) ==="
sleep 15

echo -e "\n=== 7. Список видео ==="
curl -s -X GET "$L/videos" -H "$CONT" -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

echo -e "\n=== 8. Клипы ==="
curl -s -X GET "$L/videos/$VIDEO_ID/clips" -H "$CONT" -H "Authorization: Bearer $TOKEN" | python3 -m json.tool