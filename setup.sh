#!/bin/bash
#
# Splitwise — One-shot setup for both backend and frontend
# Run: bash setup.sh
#
set -e
SCRIPT_DIR="$(dirname "$(readlink -f "$0")")"

echo "╔══════════════════════════════════════════════╗"
echo "║   Splitwise Shared Expenses — Full Setup     ║"
echo "╚══════════════════════════════════════════════╝"
echo ""

# ── Backend ──────────────────────────────────────────
echo "━━━ BACKEND ━━━"
echo ""

echo "[1/4] Installing Python dependencies..."
cd "$SCRIPT_DIR/backend"
python3 -m pip install --user --break-system-packages \
  Django \
  djangorestframework \
  djangorestframework-simplejwt \
  drf-spectacular \
  django-cors-headers \
  python-decouple \
  Pillow \
  dj-database-url \
  gunicorn \
  pytest \
  pytest-django
echo "  ✓ Dependencies installed"

echo ""
echo "[2/4] Creating migrations..."
python3 manage.py makemigrations users groups expenses settlements imports --noinput 2>&1
echo "  ✓ Migrations created"

echo ""
echo "[3/4] Running migrations..."
python3 manage.py migrate --noinput 2>&1
echo "  ✓ Database ready"

echo ""
echo "[4/4] Seeding data..."
python3 manage.py seed_data 2>&1
echo "  ✓ Seed complete"

echo ""
echo "[5/5] Running tests..."
cd "$SCRIPT_DIR/backend"
python3 -m pytest apps/expenses/tests.py apps/imports/tests.py -v --tb=short 2>&1 || true
echo ""

# ── Frontend ─────────────────────────────────────────
echo "━━━ FRONTEND ━━━"
echo ""

echo "[1/1] Installing npm dependencies..."
cd "$SCRIPT_DIR/frontend"
npm install 2>&1
echo "  ✓ Dependencies installed"

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║                 SETUP COMPLETE!                  ║"
echo "╠══════════════════════════════════════════════════╣"
echo "║                                                  ║"
echo "║  Start backend:                                  ║"
echo "║    cd backend && python3 manage.py runserver      ║"
echo "║                                                  ║"
echo "║  Start frontend (new terminal):                  ║"
echo "║    cd frontend && npm run dev                     ║"
echo "║                                                  ║"
echo "║  API docs:  http://localhost:8000/api/docs/       ║"
echo "║  Frontend:  http://localhost:5173                  ║"
echo "║                                                  ║"
echo "║  Login: aisha@splitwise.dev / SplitTest@123       ║"
echo "║                                                  ║"
echo "╚══════════════════════════════════════════════════╝"
