#!/bin/bash
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoyNCwicm9sZSI6IlNUVURFTlQiLCJleHAiOjE3ODg2ODM0MzgsImlhdCI6MTc4ODU5NzAzOH0.crUoHOTk23SMn6ab4RSxiHe-hZEBlClGEaZkTtS_BfY"
echo "=== Videos ==="
curl -s -X GET http://localhost:8000/api/v1/videos -H 'Content-Type: application/json' -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
echo "=== Clips for video 11 ==="
curl -s -X GET http://localhost:8000/api/v1/videos/11/clips -H 'Content-Type: application/json' -H "Authorization: Bearer $TOKEN" | python3 -m json.tool