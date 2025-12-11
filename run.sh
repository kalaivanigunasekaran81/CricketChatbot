#!/bin/bash

# 1. Install Dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# 2. Ingest Data (only if PDFs exist)
if ls data/*.pdf 1> /dev/null 2>&1; then
    echo "Found PDF files. Running ingestion..."
    python ingest.py
else
    echo "WARNING: No PDF files found in data/ directory."
    echo "Please download the rule books as per data/README.md and place them in data/"
    echo "Skipping ingestion for now..."
fi

# 3. Run the App
echo "Starting Cricket Chatbot (FastAPI)..."
uv run uvicorn main:app --reload
