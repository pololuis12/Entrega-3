#!/bin/sh
set -e

echo "Inicializando base de datos..."
python -c "from app import create_app, init_db; app = create_app(); init_db(app)"

echo "Arrancando Gunicorn..."
exec gunicorn wsgi:app \
  --bind "0.0.0.0:${PORT:-5000}" \
  --workers 2 \
  --timeout 120 \
  --log-level info
