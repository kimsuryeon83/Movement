@echo off
setlocal
cd /d "%~dp0"
if not exist node_modules\vite\bin\vite.js (
  echo Installing dependencies...
  call npm install
  if errorlevel 1 exit /b 1
)
echo BrandNewHome: http://127.0.0.1:5174
echo Press Ctrl+C to stop the local server.
call npm run dev
