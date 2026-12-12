# Despliegue en Render (gratis)

La web corre en el plan gratis de Render. Ese disco se borra al dormirse o redesplegar, así que los datos **no** se guardan allí: la web lee `datos/jugadores.txt` y `datos/partidos.txt` de este repo de GitHub y guarda cada cambio con un commit (p. ej. «Convocatoria 2026-12-14»).

## 1. Token de GitHub

En GitHub → Settings → Developer settings → Fine-grained tokens → Generate new token:

- Repository access: **solo** `nachoad/baloncestomm`.
- Permissions → Repository → **Contents: Read and write**. Nada más.
- Caducidad: la que prefieras (al caducar, crear otro y cambiarlo en Render).

## 2. Render

1. New → Blueprint → elegir el repo `nachoad/baloncestomm` (usa `render.yaml`).
2. Rellenar en el panel:
   - `ENTRENADOR_CLAVE`: la clave para entrar a la web.
   - `GITHUB_TOKEN`: el token del paso 1.
   (`SECRET_KEY` la genera Render.)
3. Desplegar. Comprobar `https://<servicio>.onrender.com/salud` → `ok`.

## A tener en cuenta

- Plan gratis: la web se duerme tras 15 minutos sin visitas y tarda ~1 minuto en despertar.
- Los commits de datos no redespliegan la web (`buildFilter` ignora `datos/**`).
- Si editas los .txt a mano en GitHub mientras la web está despierta, la web no lo ve hasta que se reinicia o se duerme. Si intentas guardar entonces, avisa del conflicto y recarga los datos.
- En local, haz `git pull` antes de tocar `datos/` para no pisar lo guardado desde Render.
