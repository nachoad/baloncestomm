#!/bin/bash
# Para el servidor de este proyecto que escucha en el puerto dado: ./parar.sh <puerto>
# Solo toca procesos cuyo directorio de trabajo es esta carpeta; si el puerto
# lo ocupa otro programa, no lo toca. Lo usa Argos para «Parar» y «Reiniciar».
cd "$(dirname "$0")" || exit 1
PUERTO="${1:?Uso: ./parar.sh <puerto>}"
CARPETA="$(pwd -P)"

pids=""
for pid in $(lsof -nP -iTCP:"$PUERTO" -sTCP:LISTEN -t 2>/dev/null); do
  cwd="$(lsof -a -p "$pid" -d cwd -Fn 2>/dev/null | sed -n 's/^n//p')"
  if [ "$cwd" = "$CARPETA" ]; then
    pids="$pids $pid"
  else
    echo "El puerto $PUERTO lo usa otro proceso (PID $pid); no se toca." >&2
    exit 2
  fi
done

if [ -z "$pids" ]; then
  echo "No estaba en marcha."
  exit 0
fi

kill $pids 2>/dev/null
for _ in $(seq 50); do
  lsof -nP -iTCP:"$PUERTO" -sTCP:LISTEN -t >/dev/null 2>&1 || { echo "Parado."; exit 0; }
  sleep 0.1
done
kill -9 $pids 2>/dev/null
echo "Parado a la fuerza."
