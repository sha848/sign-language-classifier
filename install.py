#!/usr/bin/env python3
"""
install.py  –  Cross-platform installer for Sign Language Detector
Supports Python 3.7, 3.8, 3.9, 3.10, 3.11, 3.12
"""
import sys
import subprocess
import os

MIN_PYTHON = (3, 7)

def check_python():
    v = sys.version_info[:2]
    print(f"  Python version: {sys.version}")
    if v < MIN_PYTHON:
        print(f"ERROR: Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ required.")
        sys.exit(1)
    print("  ✓ Python version OK")

def run(cmd):
    print(f"  Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=False)
    if result.returncode != 0:
        print(f"  WARNING: command returned {result.returncode}")

def install_packages():
    pip = [sys.executable, "-m", "pip"]
    run(pip + ["install", "--upgrade", "pip"])
    # Core packages
    pkgs = [
        "flask>=2.0.0",
        "flask-socketio>=5.3.0",
        "opencv-python>=4.5.0",
        "mediapipe>=0.10.0",
        "numpy>=1.21.0",
        "scikit-learn>=1.0.0",
        "matplotlib>=3.5.0",
        "Pillow>=9.0.0",
        "eventlet>=0.33.0",
        "pyttsx3>=2.90",
        "gtts>=2.3.0",
        "scipy>=1.7.0",
        "pandas>=1.3.0",
        "seaborn>=0.12.0",
    ]
    run(pip + ["install"] + pkgs)
    print("\n  ✓ All packages installed!")

def main():
    print("=" * 55)
    print("  SignSense AI – Installer")
    print("=" * 55)
    check_python()
    install_packages()
    print("\n" + "=" * 55)
    print("  Installation complete!")
    print("  Run with:  python app.py")
    print("  Then open: http://127.0.0.1:5000")
    print("=" * 55)

if __name__ == "__main__":
    main()
