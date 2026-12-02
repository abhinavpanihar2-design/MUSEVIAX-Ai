@echo off
setlocal
cd /d "%~dp0"
title Museviax launcher
echo.
echo  ==============  MUSEVIAX  ==============
echo.

rem ---- 1. Check required software ------------------------------------------------
set "PY=python"
where python >nul 2>nul || set "PY=py -3"
%PY% --version >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python was not found. Install Python 3.11 or 3.12 from https://www.python.org/downloads/
  echo         and tick "Add python.exe to PATH" during installation. Then run start.bat again.
  pause & exit /b 1
)
where node >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Node.js was not found. Install the LTS version from https://nodejs.org/ then run start.bat again.
  pause & exit /b 1
)

rem ---- 2. Create .env on first run ----------------------------------------------
if not exist ".env" (
  %PY% scripts\make_env.py
  echo.
  echo  A new .env file was created. Notepad will open now.
  echo  Replace YOUR_PASSWORD in DATABASE_URL with your PostgreSQL password, SAVE, and close Notepad.
  echo.
  pause
  start /wait notepad .env
)

rem ---- 3. Python virtual environment + packages (first run only) ---------------
if not exist "backend\.venv\Scripts\python.exe" (
  echo Creating Python virtual environment...
  %PY% -m venv backend\.venv
  if errorlevel 1 ( echo [ERROR] Could not create the virtual environment. & pause & exit /b 1 )
)
if not exist "backend\.venv\.deps_installed" (
  echo Installing Python packages. This can take a few minutes the first time...
  backend\.venv\Scripts\python.exe -m pip install --upgrade pip
  backend\.venv\Scripts\python.exe -m pip install -r requirements.txt
  if errorlevel 1 ( echo [ERROR] Package installation failed. See README troubleshooting. & pause & exit /b 1 )
  echo done> backend\.venv\.deps_installed
)

rem ---- 4. Frontend packages (first run only) -------------------------------------
if not exist "frontend\node_modules" (
  echo Installing frontend packages...
  pushd frontend
  call npm install
  if errorlevel 1 ( popd & echo [ERROR] npm install failed. & pause & exit /b 1 )
  popd
)

rem ---- 5. Database ----------------------------------------------------------------
echo Setting up the database...
backend\.venv\Scripts\python.exe database\setup_db.py
if errorlevel 1 ( echo. & echo [ERROR] Database setup failed. Read the message above. & pause & exit /b 1 )

rem ---- 6. Start both servers in their own windows --------------------------------
echo Starting Museviax...
start "Museviax Backend (port 8000)" /d "%~dp0" cmd /k "backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload --port 8000"
start "Museviax Frontend (port 5173)" /d "%~dp0frontend" cmd /k "npm run dev"
timeout /t 8 /nobreak >nul
start http://localhost:5173
echo.
echo  Museviax is running:
echo    Customer app:  http://localhost:5173
echo    Store owners:  http://localhost:5173/owner/login
echo    API docs:      http://localhost:8000/docs
echo  Close the two black server windows to stop it.
echo.
pause
