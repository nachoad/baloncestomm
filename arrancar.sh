#!/bin/sh
# Arranca la web en local: http://127.0.0.1:5055
# Datos en datos/ (o en la carpeta de DATOS_DIR, p. ej. DATOS_DIR=local/prueba ./arrancar.sh)
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  .venv/bin/pip install -q --upgrade pip
fi
# Instala las dependencias solo la primera vez o si cambian los requirements.
if [ ! -f .venv/.instalado ] || [ requirements.txt -nt .venv/.instalado ] || [ requirements-dev.txt -nt .venv/.instalado ]; then
  .venv/bin/pip install -q -r requirements-dev.txt && touch .venv/.instalado
fi
exec .venv/bin/python app.py
