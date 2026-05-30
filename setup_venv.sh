#!/bin/bash
# =============================================================
# Setup virtual environment and install dependencies on Linux
# =============================================================
cd "$(dirname "$0")"

echo "Creating Python virtual environment..."
python3 -m venv myenv

echo "Activating venv..."
source myenv/bin/activate

echo "Upgrading pip..."
pip install --upgrade pip

echo "Installing requirements..."
pip install -r requirements.txt

echo ""
echo "Done! Virtual environment is ready."
echo "To activate manually: source myenv/bin/activate"
