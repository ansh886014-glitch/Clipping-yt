#!/usr/bin/env bash
set -euo pipefail

echo "Installing ClipForge dependencies..."

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if [ ! -f config.json ]; then
  cp config.example.json config.json
fi

if [ -f frontend/package.json ]; then
  echo "Installing Next.js frontend dependencies..."
  cd frontend
  npm install
  if [ ! -f .env.local ]; then
    cp .env.example .env.local
  fi
  cd ..
fi

echo "Install complete. Ensure FFmpeg is installed and available on PATH."
echo "Run backend: .venv/bin/python run_api.py"
echo "Run frontend: cd frontend && npm run dev"
