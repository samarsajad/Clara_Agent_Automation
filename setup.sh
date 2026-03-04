#!/bin/bash
# Clara AI Automation Pipeline - Setup Script (Linux/Mac)
# Run: chmod +x setup.sh && ./setup.sh

echo "=========================================="
echo "Clara AI Automation Pipeline Setup"
echo "=========================================="
echo ""

# Check Python version
echo "Checking Python installation..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version)
    echo "  Found: $PYTHON_VERSION"
else
    echo "  ERROR: Python3 not found. Please install Python 3.8+"
    exit 1
fi

# Create virtual environment
echo ""
echo "Creating virtual environment..."
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
    echo "  Virtual environment created at .venv"
else
    echo "  Virtual environment already exists"
fi

# Activate and install dependencies
echo ""
echo "Installing dependencies..."
source .venv/bin/activate
pip install -r requirements.txt --quiet
echo "  Dependencies installed"

# Create output directories
echo ""
echo "Creating output directories..."
mkdir -p outputs/accounts
mkdir -p changelog
mkdir -p n8n_data
echo "  Directories created"

# Check Docker
echo ""
echo "Checking Docker installation..."
if command -v docker &> /dev/null; then
    DOCKER_VERSION=$(docker --version)
    echo "  Found: $DOCKER_VERSION"
    echo ""
    echo "  To start n8n, run: docker-compose up -d"
else
    echo "  Docker not found (optional - for n8n workflows)"
    echo "  You can still run the Python pipelines directly"
fi

# Summary
echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "  1. Activate environment: source .venv/bin/activate"
echo "  2. Run full pipeline:   python scripts/batch_processor.py"
echo "  3. Or run individually:"
echo "     - Pipeline A: python scripts/pipeline_a.py data/demo_calls --batch"
echo "     - Pipeline B: python scripts/pipeline_b.py data/onboarding_calls --batch"
echo ""
echo "For n8n workflows (optional):"
echo "  1. Start n8n: docker-compose up -d"
echo "  2. Open: http://localhost:5678"
echo "  3. Import workflows from /workflows folder"
echo ""
