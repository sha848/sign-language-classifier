#!/bin/bash
echo "=========================================="
echo "  SignSense AI - Sign Language Detector"
echo "=========================================="
echo ""
echo "Installing dependencies..."
python3 install.py
echo ""
echo "Starting server..."
python3 app.py
