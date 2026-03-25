@echo off
REM Customer Pulse AI - Docker Build & Run Script

echo Building Docker image...
docker build -t customer-pulse-ai .

echo.
echo Starting container...
docker run -p 8501:8501 ^
  -v "%CD%\customer_pulse.db:/app/customer_pulse.db" ^
  -v "%CD%\exports:/app/exports" ^
  -e PYTHONUNBUFFERED=1 ^
  -e USE_REAL_LLM=true ^
  -e MINIMAX_API_KEY=sk-cp-alRWu1NzWqJzyiYp0UTcDCxy_WNFIoSwv5cZBrGFXIviAbzbCAbjm3X82rTD07jjEVr73BIULx49TiVb7Kk9Sd68jDxfvRaqolv32icUvO59LKpjKB3EQks ^
  customer-pulse-ai
