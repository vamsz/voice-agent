@echo off
echo STARTING_DEBUG > server.log
echo Checking Python... >> server.log
python --version >> server.log 2>&1
echo Checking Dependencies... >> server.log
python debug.py >> server.log 2>&1
echo Starting Uvicorn... >> server.log
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 >> server.log 2>&1
