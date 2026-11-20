#!/bin/bash
# Mental Health Support System - Linux/Mac Startup Script

echo ""
echo "================================================"
echo "  Mental Health Support System (Web App)"
echo "  Startup Script"
echo "================================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python 3.8+ first"
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "backend/venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv backend/venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source backend/venv/bin/activate

# Install requirements
echo "Installing dependencies..."
pip install -q -r requirements.txt

# Initialize database
echo "Initializing database..."
cd backend
python3 -c "from app.models.database import init_db; init_db()" 2>/dev/null
cd ..

echo ""
echo "================================================"
echo "  Starting Mental Health Support System"
echo "================================================"
echo ""

echo "Starting Backend + Frontend Server..."
echo "Application will be available at: http://localhost:8000"
echo ""

cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
