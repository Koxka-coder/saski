@echo off
REM SASKI Analytics - Quick Start Script (Windows)

echo ========================================
echo 🏀 SASKI Analytics - Starting Streamlit App
echo ========================================
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo ⚠️  Virtual environment not found. Creating...
    python -m venv venv
    echo ✅ Virtual environment created
)

REM Activate virtual environment
echo 🔄 Activating virtual environment...
call venv\Scripts\activate.bat

REM Check if dependencies are installed
python -c "import streamlit" 2>nul
if errorlevel 1 (
    echo 📦 Installing dependencies...
    pip install -r streamlit_app\requirements.txt
    echo ✅ Dependencies installed
)

REM Check for .env file
if not exist ".env" (
    echo ⚠️  .env file not found!
    echo 📝 Creating .env from example...
    copy .env.example .env
    echo.
    echo ⚠️  IMPORTANT: Edit .env and add your ROBOFLOW_API_KEY
    echo    Get it from: https://app.roboflow.com/settings/api
    echo.
    pause
)

REM Create required directories
echo 📁 Creating directories...
mkdir videos\source 2>nul
mkdir videos\output 2>nul
mkdir videos\uploads 2>nul
mkdir videos\downloads 2>nul
mkdir detections 2>nul
mkdir results 2>nul
mkdir calibration 2>nul
mkdir exports 2>nul
mkdir data\analyses 2>nul
echo ✅ Directories created

REM Check GPU availability
echo.
echo 🔍 Checking GPU availability...
python -c "import torch; print('✅ GPU Available:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else '⚠️  CPU mode (no GPU)')"

REM Start Streamlit
echo.
echo 🚀 Starting Streamlit...
echo    URL: http://localhost:8501
echo.
echo    Press Ctrl+C to stop
echo.

streamlit run streamlit_app\app.py

pause
