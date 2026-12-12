import pytest

from almacen import (
    AlmacenDisco, Datos, ErrorDatos, Jugador, Partido,
    escribir_jugadores, escribir_partidos, leer_jugadores, leer_partidos,
)

TEXTO = """
# comentario
== 2026-12-14 · contra CB Ejemplo ==
Plazas: 2
Apuntados: Ana, Bea,  Carla
Convocados: Ana, Bea
Estado: cerrado

== 2026-12-21 ==
plazas: 3
Apuntados: Ana
"""


def test_ida_y_vuelta_jugadores():
    jugadores = [Jugador("Ana"), Jugador("Bea", activo=False)]
    texto = escribir_jugadores(jugadores)
    assert "Bea (baja)" in texto
    assert leer_jugadores(texto) == jugadores


def test_leer_partidos_legibles():
    jugadores = [Jugador("Ana"), Jugador("Bea"), Jugador("Carla")]
    p1, p2 = leer_partidos(TEXTO, jugadores)
    assert (p1.fecha, p1.rival, p1.plazas, p1.cerrado) == ("2026-12-14", "CB Ejemplo", 2, True)
    assert p1.apuntados == ["Ana", "Bea", "Carla"] and p1.fuera == ["Carla"]
    assert (p2.plazas, p2.cerrado, p2.convocados) == (3, False, [])


def test_ida_y_vuelta_partidos():
    partidos = [
        Partido("2026-12-21", "", 3, ["Ana"]),
        Partido("2026-12-14", "CB Ejemplo", 2, ["Ana", "Bea"], ["Ana"], cerrado=True),
    ]
    assert leer_partidos(escribir_partidos(partidos)) == sorted(partidos, key=lambda p: p.fecha)


def test_nombre_desconocido_da_error_claro():
    with pytest.raises(ErrorDatos, match="«Carla» no está en jugadores.txt"):
        leer_partidos(TEXTO, [Jugador("Ana"), Jugador("Bea")])


def test_linea_rara_da_error_con_numero():
    with pytest.raises(ErrorDatos, match="línea 2"):
        leer_partidos("== 2026-12-14 ==\nesto no vale\n")


def test_nombres_sin_distinguir_mayusculas():
    (p,) = leer_partidos("== 2026-12-14 ==\nPlazas: 1\nApuntados: ana\nConvocados: ANA\n", [Jugador("Ana")])
    assert p.apuntados == ["Ana"] and p.convocados == ["Ana"] and p.cerrado


def test_datos_en_disco(tmp_path):
    datos = Datos(AlmacenDisco(str(tmp_path)))
    assert datos.cargar() == ([], [])
    datos.guardar_jugadores([Jugador("Ana")], "x")
    datos.guardar_partidos([Partido("2026-12-14", plazas=1, apuntados=["Ana"])], "x")
    jugadores, partidos = datos.cargar()
    assert jugadores == [Jugador("Ana")] and partidos[0].apuntados == ["Ana"]
