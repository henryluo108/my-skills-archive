#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$PROJECT_DIR/venv"

echo "=== Setting up 美股市场分析工具 ==="

PYTHON_BIN=""
for py in python3.13 python3.12 python3.11 python3.10 python3; do
    if command -v "$py" &>/dev/null; then
        PY_VER=$("$py" -c "import sys; v=sys.version_info; print(f'{v.major}.{v.minor}')" 2>/dev/null || echo "0.0")
        if [ "$(echo "$PY_VER" | cut -d. -f1)" -ge 3 ] && [ "$(echo "$PY_VER" | cut -d. -f2)" -ge 10 ]; then
            PYTHON_BIN="$py"
            break
        fi
    fi
done

if [ -z "$PYTHON_BIN" ]; then
    echo "Error: Python 3.10+ required. None found."
    exit 1
fi
echo "Using $PYTHON_BIN ($("$PYTHON_BIN" --version))"

if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment..."
    "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

echo "Installing dependencies..."
"$VENV_DIR/bin/pip" install -q -r "$PROJECT_DIR/requirements.txt"

if [ ! -f "$PROJECT_DIR/.env" ]; then
    cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
    echo ""
    echo "Created .env file. Please edit it to add your Finnhub API key:"
    echo "  Get a free key: https://finnhub.io/register"
    echo "  Then: vim .env  (or your editor of choice)"
    echo ""
else
    echo ".env already exists, skipping."
fi

echo ""
echo "=== Setup complete ==="
echo "To use from project root:"
echo "  source venv/bin/activate"
echo "  python -m scripts.cli market-news"
echo "  python -m scripts.cli stock AAPL"
