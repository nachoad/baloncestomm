# CLAUDE.md

Guía para Claude Code en este repositorio.

## Idioma

Todo en español: UI, nombres de código, comentarios, docs, commits y respuestas al usuario.

## Qué es

Web simple para un entrenador de baloncesto infantil: propone la convocatoria de cada partido de forma justa (primero quien menos ha jugado) y guarda el histórico de apuntados y convocados. Solo la usa el entrenador (clave en `ENTRENADOR_CLAVE`; sin clave, sin login).

Flask + Jinja2 + CSS propio. Sin base de datos, sin JS de build. Mantenerla simple y sin dependencias innecesarias.

## Comandos

```bash
./arrancar.sh                          # http://127.0.0.1:5055 (crea .venv la primera vez)
DATOS_DIR=local/prueba ./arrancar.sh   # datos de prueba (local/ está ignorado)
.venv/bin/pytest tests/
```

Puerto **5055** (5000, 8080, 8090, 8091, 8787 y 8788 son de otros proyectos).

## Estructura

- `app.py`: rutas (`/`, `/partido/<fecha>`, `/historico`, `/jugadores`, `/entrar`, `/salud`). `crear_app(almacen, clave)` para tests y gunicorn.
- `seleccion.py`: algoritmo justo (función pura). Orden: menos convocatorias → más veces fuera → última convocatoria más antigua → sorteo con semilla por fecha. Solo cuentan partidos cerrados anteriores.
- `almacen.py`: formato de los .txt (leer/escribir/validar) y almacén en disco.
- `github.py`: almacén en GitHub (API de contenidos, `urllib`, caché con `sha`, conflicto → error claro).

## Datos

Dos archivos de texto en `datos/`, pensados para que los lea y corrija una persona poco técnica:

- `jugadores.txt`: un nombre por línea; `(baja)` al final si ya no juega.
- `partidos.txt`: bloques que empiezan con `== AAAA-MM-DD · contra Rival ==` y líneas `Plazas:`, `Apuntados:`, `Convocados:`, `Estado: abierto|cerrado`.

Cualquier cambio de formato debe seguir siendo legible y compatible con los archivos existentes. Los nombres no pueden llevar comas.

**El repo es público**: los datos son visibles. Usar nombres de pila o apodos; no subir datos de prueba inventados a `datos/` (usar `local/`).

## Despliegue

Render plan gratis (`render.yaml`). El disco de Render se borra, así que con `GITHUB_TOKEN` la web lee y guarda `datos/` en este repo con un commit por cambio. `buildFilter` ignora `datos/**` para no redesplegar. Pasos en `docs/despliegue.md`. Aún no está desplegada.

## Git

- Commits y push a `main` solo como el usuario (nachoad), **sin** `Co-Authored-By` ni `Claude-Session`.
- PR sin «Generated with Claude Code» ni enlace de sesión.
- Mensajes en español, breves.
