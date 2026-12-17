# CLAUDE.md

Guía para Claude Code en este repositorio.

## Idioma

Todo en español: UI, nombres de código, comentarios, docs, commits y respuestas al usuario.

## Qué es

Web local de consulta para un entrenador de baloncesto infantil: propone la convocatoria de cada partido de forma justa (primero quien menos ha jugado) y guarda el histórico de apuntados y convocados. Solo la usa el entrenador, en local (127.0.0.1); no se despliega en Internet (decisión del usuario, 2026-12-17). La clave `ENTRENADOR_CLAVE` es opcional (sin clave, sin login).

Flask + Jinja2 + CSS propio. Sin base de datos, sin JS de build. Mantenerla simple y sin dependencias innecesarias.

## Comandos

```bash
./arrancar.sh                          # http://127.0.0.1:5055 (crea .venv la primera vez)
DATOS_DIR=local/prueba ./arrancar.sh   # datos de prueba (local/ está ignorado)
./parar.sh 5055                        # para la instancia que escucha en el 5055 (solo si es de esta carpeta)
.venv/bin/pytest tests/
```

`arrancar.sh` instala `requirements-dev.txt` (Flask + pytest) solo al crear el `.venv` o si cambian los requirements.

Puerto **5055** (5000, 8080, 8090, 8091, 8787 y 8788 son de otros proyectos).

## Estructura

- `app.py`: rutas (`/`, `/partido/<fecha>`, `/historico`, `/jugadores`, `/entrar`). `crear_app(almacen, clave)` para los tests. Solo responde a `localhost`/`127.0.0.1` (DNS rebinding) y rechaza los POST con un `Origin` ajeno (CSRF).
- `seleccion.py`: algoritmo justo (función pura). Orden: menos convocatorias → más veces fuera → última convocatoria más antigua → sorteo con semilla por fecha. Solo cuentan partidos cerrados anteriores.
- `almacen.py`: formato de los .txt (leer/escribir/validar) y almacén en disco (escritura atómica).

## Datos

Dos archivos de texto en `datos/`, pensados para que los lea y corrija una persona poco técnica:

- `jugadores.txt`: un nombre por línea; `(baja)` al final si ya no juega.
- `partidos.txt`: bloques que empiezan con `== AAAA-MM-DD · contra Rival ==` y líneas `Plazas:`, `Apuntados:`, `Convocados:`, `Estado: abierto|cerrado`.

Cualquier cambio de formato debe seguir siendo legible y compatible con los archivos existentes. Los nombres no pueden llevar comas.

**El repo es público**: los datos son visibles. Usar nombres de pila o apodos; no subir datos de prueba inventados a `datos/` (usar `local/`).

## Uso local y Argos

- Solo en local: no hay despliegue, ni Render ni almacén en GitHub (se quitaron el 2026-12-17). Los cambios se guardan en `datos/` y se suben con un commit a mano.
- Argos (`/Users/nacho/projects/argos`) la arranca con «Arrancar» (`./arrancar.sh`, puerto 5055) y la para con «Parar»/«Reiniciar» vía `./parar.sh 5055`. Lo que arranca Argos se para solo en su pasada diaria de las 4:00 si lleva ≥ 2 h sin uso. Si cambia el puerto, actualizar también `argos/proyectos.json`.

## Git

- Commits y push a `main` solo como el usuario (nachoad), **sin** `Co-Authored-By` ni `Claude-Session`.
- PR sin «Generated with Claude Code» ni enlace de sesión.
- Mensajes en español, breves.
