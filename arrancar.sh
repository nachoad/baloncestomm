#!/bin/sh
# Arranca la web en local: http://127.0.0.1:5055
# Datos en datos/ (o en la carpeta de DATOS_DIR, p. ej. DATOS_DIR=local/prueba ./arrancar.sh)
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  .venv/bin/pip install -q --upgrade pip
fi
.venv/bin/pip install -q -r requirements.txt
exec .venv/bin/python app.py
