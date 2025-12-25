#!/bin/bash
# SASKI Analytics - Quick Start Script

echo "🏀 SASKI Analytics - Starting Streamlit App"
echo "==========================================="
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "⚠️  Virtual environment not found. Creating..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Check if dependencies are installed
if ! python -c "import streamlit" 2>/dev/null; then
    echo "📦 Installing dependencies..."
    pip install -r streamlit_app/requirements.txt
    echo "✅ Dependencies installed"
fi

# Check for .env file
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found!"
    echo "📝 Creating .env from example..."
    cp .env.example .env
    echo ""
    echo "⚠️  IMPORTANT: Edit .env and add your ROBOFLOW_API_KEY"
    echo "   Get it from: https://app.roboflow.com/settings/api"
    echo ""
    read -p "Press Enter to continue (after editing .env)..."
fi

# Load environment variables
export $(cat .env | grep -v '^#' | xargs)

# Create required directories
echo "📁 Creating directories..."
mkdir -p videos/source videos/output videos/uploads videos/downloads
mkdir -p detections results calibration exports data/analyses
echo "✅ Directories created"

# Check GPU availability
echo ""
echo "🔍 Checking GPU availability..."
python -c "import torch; print('✅ GPU Available:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else '⚠️  CPU mode (no GPU)')"

# Start Streamlit
echo ""
echo "🚀 Starting Streamlit..."
echo "   URL: http://localhost:8501"
echo ""
echo "   Press Ctrl+C to stop"
echo ""

streamlit run streamlit_app/app.py
