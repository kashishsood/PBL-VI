#!/bin/bash
set -e

echo "============================================"
echo " AI Research Paper Assistant - Setup"
echo "============================================"
echo

# ── Backend setup ────────────────────────────────
echo "[1/4] Setting up Python backend..."
cd apps/api

if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✓ Created apps/api/.env — EDIT IT and add your GROQ_API_KEY"
fi

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cd ../..

# ── Frontend setup ───────────────────────────────
echo
echo "[2/4] Setting up Next.js frontend..."
cd apps/web

if [ ! -f ".env.local" ]; then
    cp .env.local.example .env.local
    echo "✓ Created apps/web/.env.local"
fi

npm install
cd ../..

echo
echo "============================================"
echo " Setup complete!"
echo "============================================"
echo
echo "NEXT STEPS:"
echo "  1. Edit apps/api/.env and set GROQ_API_KEY"
echo "     Get a free key at: https://console.groq.com"
echo
echo "  2. Start the backend:"
echo "     cd apps/api && source venv/bin/activate"
echo "     uvicorn app.main:app --reload --port 8000"
echo
echo "  3. Start the frontend (new terminal):"
echo "     cd apps/web && npm run dev"
echo
echo "  4. Open http://localhost:3000"
echo "============================================"
