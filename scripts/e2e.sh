#!/bin/bash
set -euo pipefail

L=http://localhost:8000/api/v1
CONT='Content-Type: application/json'

docker exec padel-infra-ai-worker-1 bash /app/scripts/make_test_video.sh
docker cp padel-infra-ai-worker-1:/tmp/padel-test.mp4 /tmp/padel-test.mp4
docker exec padel-infra-ai-worker-1 rm -f /tmp/padel-test.mp4

EMAIL="e2e_$(date +%s)@test.com"
printf '{"email":"%s","password":"123456!","first_name":"E2E","last_name":"Test"}' "$EMAIL" > /tmp/reg.json
REG=$(curl -s -X POST "$L/register" -H "$CONT" --data @/tmp/reg.json)
TOKEN=$(echo "$REG" | python3 -c 'import sys,json; print(json.load(sys.stdin)["token"])')
echo "registered $EMAIL"

PRE=$(curl -s -X POST "$L/videos/presigned-url" -H "$CONT" -H "Authorization: Bearer $TOKEN" \
  -d '{"file_name":"padel-test.mp4","content_type":"video/mp4"}')
VIDEO_ID=$(echo "$PRE" | python3 -c 'import sys,json; print(json.load(sys.stdin)["video_id"])')
PUT_URL=$(echo "$PRE" | python3 -c 'import sys,json; print(json.load(sys.stdin)["presigned_url"])')
echo "video_id=$VIDEO_ID"

curl -s -X PUT "$PUT_URL" -H 'Content-Type: video/mp4' --data-binary @/tmp/padel-test.mp4 -w 'PUT_HTTP=%{http_code}\n'

COMLETE=$(curl -s -X POST "$L/videos/$VIDEO_ID/complete" -H "$CONT" -H "Authorization: Bearer $TOKEN")
echo "complete resp: $COMLETE"

sleep 15

docker exec padel-infra-postgres-db-1 psql -U padel_user -d padel_db \
  -c "SELECT id, status FROM videos WHERE id=$VIDEO_ID"
docker exec padel-infra-postgres-db-1 psql -U padel_user -d padel_db \
  -c "SELECT parent_video_id, start_time_seconds, end_time_seconds, s3_key FROM video_clips WHERE parent_video_id=$VIDEO_ID"