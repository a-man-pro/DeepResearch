#!/bin/bash

echo "Starting DeepResearch..."

if [ ! -f .env ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
    echo "Please edit .env file with your configuration and run again."
    exit 1
fi

echo "Checking Python environment..."
if ! command -v python3 &> /dev/null; then
    echo "Python is not installed. Please install Python 3.10+ first."
    exit 1
fi

echo "Installing dependencies..."
pip install -r requirements.txt

echo "Creating uploads directory..."
mkdir -p uploads

echo "Starting server..."
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
