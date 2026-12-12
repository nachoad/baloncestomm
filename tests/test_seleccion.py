from almacen import Partido
from seleccion import historiales, proponer


def cerrado(fecha, apuntados, convocados, plazas=None):
    return Partido(fecha, plazas=plazas or len(convocados), apuntados=apuntados, convocados=convocados, cerrado=True)


def elegidos(candidatos):
    return [c.nombre for c in candidatos if c.elegido]


def test_primero_los_que_menos_han_jugado():
    previos = [cerrado("2026-01-10", ["Ana", "Bea", "Carla"], ["Ana", "Bea"])]
    nuevo = Partido("2026-01-17", plazas=1, apuntados=["Ana", "Bea", "Carla"])
    assert elegidos(proponer(nuevo, previos + [nuevo])) == ["Carla"]


def test_empate_gana_quien_mas_veces_se_quedo_fuera():
    previos = [
        cerrado("2026-01-10", ["Ana", "Bea"], ["Ana"]),
        cerrado("2026-01-17", ["Ana", "Bea", "Carla"], ["Bea"]),
        cerrado("2026-01-24", ["Bea", "Carla"], ["Carla"]),
    ]
    # Ana 1 conv, 1 fuera; Bea 1 conv, 2 fuera; Carla 1 conv, 1 fuera
    nuevo = Partido("2026-02-01", plazas=1, apuntados=["Ana", "Bea", "Carla"])
    assert elegidos(proponer(nuevo, previos + [nuevo])) == ["Bea"]


def test_empate_gana_quien_lleva_mas_tiempo_sin_ir():
    previos = [
        cerrado("2026-01-10", ["Ana"], ["Ana"]),
        cerrado("2026-01-17", ["Bea"], ["Bea"]),
    ]
    nuevo = Partido("2026-02-01", plazas=1, apuntados=["Bea", "Ana"])
    assert elegidos(proponer(nuevo, previos + [nuevo])) == ["Ana"]


def test_sorteo_repetible():
    nuevo = Partido("2026-02-01", plazas=2, apuntados=["Ana", "Bea", "Carla", "Dani"])
    a = elegidos(proponer(nuevo, [nuevo]))
    b = elegidos(proponer(nuevo, [nuevo]))
    assert a == b and len(a) == 2


def test_menos_apuntados_que_plazas_van_todos():
    nuevo = Partido("2026-02-01", plazas=8, apuntados=["Ana", "Bea"])
    assert set(elegidos(proponer(nuevo, [nuevo]))) == {"Ana", "Bea"}


def test_no_cuentan_partidos_abiertos_ni_posteriores():
    partidos = [
        Partido("2026-01-10", plazas=1, apuntados=["Ana"], convocados=[], cerrado=False),
        cerrado("2026-03-01", ["Ana", "Bea"], ["Ana"]),
    ]
    assert historiales(partidos, antes_de="2026-02-01") == {}


def test_reparto_equilibrado_tras_muchos_partidos():
    equipo = [f"J{i}" for i in range(12)]
    partidos = []
    for semana in range(1, 25):
        # Siempre falta alguien distinto; las plazas cambian.
        apuntados = [n for i, n in enumerate(equipo) if i != semana % 12]
        p = Partido(f"2026-{1 + semana // 5:02d}-{1 + semana % 5 * 5:02d}", plazas=8 + semana % 3, apuntados=apuntados)
        partidos.append(p)
        p.convocados = elegidos(proponer(p, partidos))
        p.cerrado = True
    conv = [h.convocatorias for h in historiales(partidos).values()]
    assert max(conv) - min(conv) <= 2
