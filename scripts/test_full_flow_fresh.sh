#!/bin/bash
set -euo pipefail

L=http://localhost:8000/api/v1
CONT='Content-Type: application/json'

EMAIL="e2e_videos_$(date +%s)@test.com"
printf '{"email":"%s","password":"123456!","first_name":"E2E","last_name":"Test"}' "$EMAIL" > /tmp/reg3.json
REG=$(curl -s -X POST "$L/register" -H "$CONT" --data @/tmp/reg3.json)
echo "REG: $REG"
TOKEN=$(echo "$REG" | python3 -c 'import sys,json; print(json.load(sys.stdin)["token"])')
echo "TOKEN: $TOKEN"

PRE=$(curl -s -X POST "$L/videos/presigned-url" -H "$CONT" -H "Authorization: Bearer $TOKEN" \
  -d '{"file_name":"test.mp4","content_type":"video/mp4"}')
VIDEO_ID=$(echo "$PRE" | python3 -c 'import sys,json; print(json.load(sys.stdin)["video_id"])')
PUT_URL=$(echo "$PRE" | python3 -c 'import sys,json; print(json.load(sys.stdin)["presigned_url"])')
echo "video_id=$VIDEO_ID"

docker exec -i padel-infra-ai-worker-1 bash /app/scripts/make_test_video.sh > /dev/null 2>&1
docker cp padel-infra-ai-worker-1:/tmp/padel-test.mp4 /tmp/padel-test.mp4
docker exec padel-infra-ai-worker-1 rm -f /tmp/padel-test.mp4

curl -s -X PUT "$PUT_URL" -H 'Content-Type: video/mp4' --data-binary @/tmp/padel-test.mp4 -w 'PUT_HTTP=%{http_code}\n'

curl -s -X POST "$L/videos/$VIDEO_ID/complete" -H "$CONT" -H "Authorization: Bearer $TOKEN"
echo ""
echo "VIDEO_ID=$VIDEO_ID TOKEN=$TOKEN"