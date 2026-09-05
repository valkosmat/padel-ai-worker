#!/bin/bash
set -euo pipefail

L=http://localhost:8000/api/v1
CONT='Content-Type: application/json'

# Регистрируем пользователя
EMAIL="testvideos_$(date +%s)@test.com"
printf '{"email":"%s","password":"123456!","first_name":"Video","last_name":"Test"}' "$EMAIL" > /tmp/reg_v.json
REG=$(curl -s -X POST "$L/register" -H "$CONT" --data @/tmp/reg_v.json)
TOKEN=$(echo "$REG" | python3 -c 'import sys,json; print(json.load(sys.stdin)["token"])')
echo "TOKEN: $TOKEN"

# Список видео (должен быть пустым)
echo "=== List videos ==="
curl -s -X GET "$L/videos" -H "$CONT" -H "Authorization: Bearer $TOKEN" | python3 -m json.tool