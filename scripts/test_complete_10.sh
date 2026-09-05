#!/bin/bash
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoyNCwicm9sZSI6IlNUVURFTlQiLCJleHAiOjE3ODg2ODIyMzQsImlhdCI6MTc4ODU5NTgzNH0.y9UacDZypwH2MzwzH1lj1IRFCO8R_d_O6IGGl40b6rY"
curl -s -X POST http://localhost:8000/api/v1/videos/10/complete -H 'Content-Type: application/json' -H "Authorization: Bearer $TOKEN"