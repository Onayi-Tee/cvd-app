#!/bin/bash

# macOS/Linux startup script for CVD Prediction Backend

cd "$(dirname "$0")"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install/upgrade dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Start the server
echo "Starting CVD Prediction Backend..."
echo ""
echo "API will be available at: http://localhost:5000"
echo "Swagger Documentation: http://localhost:5000/docs"
echo ""
python main.py
