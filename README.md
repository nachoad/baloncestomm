# baloncestomm

Elección de jugadores justa para partidos de baloncesto.

El entrenador anuncia un partido (fecha y plazas), los jugadores se apuntan durante el fin de semana y la web propone a quién convocar repartiendo los partidos de forma justa. También guarda el histórico de quién podía ir y quién fue convocado en cada partido.

## Cómo se elige

Entre los apuntados a un partido, van primero:

1. Los que **menos convocatorias** llevan.
2. Si empatan, los que **más veces se han quedado fuera** estando apuntados.
3. Si siguen empatados, los que **llevan más tiempo sin ir** (o nunca han ido).
4. Si aún empatan, **sorteo** (siempre da el mismo resultado para ese partido).

Se eligen tantos como plazas haya. El entrenador puede cambiar la propuesta antes de confirmarla. Solo cuentan los partidos confirmados.

## Uso

1. **Jugadores**: añade a los jugadores del equipo (uno por línea).
2. **Partidos → Nuevo partido**: fecha, rival (opcional) y plazas.
3. Marca quién se ha apuntado y pulsa «Guardar apuntados».
4. Revisa la propuesta, ajusta si hace falta y pulsa «Confirmar convocatoria». La web te da el mensaje listo para copiar al grupo.
5. **Histórico**: reparto por jugador y lista de partidos con convocados y quién se quedó fuera.

## Los datos

No hay base de datos: todo está en dos archivos de texto en `datos/`, que se pueden leer y corregir a mano.

`datos/jugadores.txt`
```
Lucía
Mario
Pablo (baja)
```

`datos/partidos.txt`
```
== 2026-12-14 · contra CB Ejemplo ==
Plazas: 8
Apuntados: Lucía, Mario, Ana, ...
Convocados: Lucía, Ana, ...
Estado: cerrado
```

`Estado: abierto` significa que la convocatoria está pendiente; `cerrado`, que ya está confirmada.

> ⚠️ Este repositorio es **público**: usa solo nombres de pila o apodos.

## Arrancar en local

```bash
./arrancar.sh                          # http://127.0.0.1:5055, datos en datos/
DATOS_DIR=local/prueba ./arrancar.sh   # para probar sin tocar los datos reales
./parar.sh 5055                        # parar
.venv/bin/pytest tests/                # tests
```

Es una web solo local: no se publica en Internet. Los cambios quedan en `datos/` y se suben al repositorio con un commit.
