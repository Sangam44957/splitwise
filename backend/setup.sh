#!/bin/bash
# Setup script for the Splitwise backend
# Run: bash setup.sh

set -e

echo "=== Splitwise Backend Setup ==="

echo "1. Installing Python dependencies..."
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
  pytest-django \
  2>&1

echo ""
echo "2. Creating migrations..."
python3 manage.py makemigrations users groups expenses settlements imports 2>&1

echo ""
echo "3. Running migrations..."
python3 manage.py migrate 2>&1

echo ""
echo "4. Seeding data..."
python3 manage.py seed_data 2>&1

echo ""
echo "=== Setup complete! ==="
echo "Run: python3 manage.py runserver"
echo "API docs: http://localhost:8000/api/docs/"
