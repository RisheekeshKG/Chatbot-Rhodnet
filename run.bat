@echo off
REM Start Backend and Frontend together

echo Starting Backend...
cd backend
python main.py > backend.log 2>&1 &
cd ..

echo.
echo Starting Frontend...
cd frontend
npm run dev
