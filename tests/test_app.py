import pytest

from almacen import AlmacenDisco, Datos
from app import crear_app


@pytest.fixture
def entorno(tmp_path):
    app = crear_app(AlmacenDisco(str(tmp_path)), clave="")
    app.config["TESTING"] = True
    return app.test_client(), Datos(AlmacenDisco(str(tmp_path)))


def test_flujo_completo(entorno):
    cliente, datos = entorno
    cliente.post("/jugadores/alta", data={"nombres": "Ana\nBea\nCarla"})
    cliente.post("/partidos", data={"fecha": "2026-12-14", "rival": "CB Ejemplo", "plazas": "2"})
    cliente.post("/partido/2026-12-14/apuntados", data={"apuntado": ["Ana", "Bea", "Carla"], "plazas": "2"})
    pagina = cliente.get("/partido/2026-12-14").get_data(as_text=True)
    assert "Propuesta de convocatoria" in pagina
    cliente.post("/partido/2026-12-14/confirmar", data={"convocado": ["Ana", "Carla"]})
    _, partidos = datos.cargar()
    assert partidos[0].cerrado and partidos[0].convocados == ["Ana", "Carla"]

    # En el siguiente partido, Bea (que se quedó fuera) va la primera.
    cliente.post("/partidos", data={"fecha": "2026-12-21", "plazas": "1"})
    cliente.post("/partido/2026-12-21/apuntados", data={"apuntado": ["Ana", "Bea", "Carla"], "plazas": "1"})
    pagina = cliente.get("/partido/2026-12-21").get_data(as_text=True)
    propuesta = pagina[pagina.index('id="propuesta"'):]
    assert 'name="convocado" value="Bea" checked' in propuesta
    assert 'name="convocado" value="Ana" checked' not in propuesta

    historico = cliente.get("/historico").get_data(as_text=True)
    assert "Se quedaron fuera" in historico and "Bea" in historico


def test_renombrar_actualiza_partidos(entorno):
    cliente, datos = entorno
    cliente.post("/jugadores/alta", data={"nombres": "Ana\nBea"})
    cliente.post("/partidos", data={"fecha": "2026-12-14", "plazas": "1"})
    cliente.post("/partido/2026-12-14/apuntados", data={"apuntado": ["Ana", "Bea"]})
    cliente.post("/jugadores/cambiar", data={"nombre": "Ana", "accion": "renombrar", "nuevo": "Anita"})
    jugadores, partidos = datos.cargar()
    assert [j.nombre for j in jugadores] == ["Anita", "Bea"]
    assert partidos[0].apuntados == ["Anita", "Bea"]


def test_clave_obligatoria(tmp_path):
    app = crear_app(AlmacenDisco(str(tmp_path)), clave="secreta")
    cliente = app.test_client()
    assert cliente.get("/").status_code == 302
    assert cliente.post("/entrar", data={"clave": "mala"}).status_code == 200
    assert cliente.post("/entrar", data={"clave": "secreta"}).status_code == 302
    assert cliente.get("/").status_code == 200


def test_solo_localhost(entorno):
    cliente, _ = entorno
    assert cliente.get("/", headers={"Host": "127.0.0.1:5055"}).status_code == 200
    assert cliente.get("/", headers={"Host": "otra-web.example"}).status_code == 403


def test_post_desde_otra_web(entorno):
    cliente, datos = entorno
    respuesta = cliente.post(
        "/jugadores/alta", data={"nombres": "Ana"}, headers={"Origin": "https://otra-web.example"}
    )
    assert respuesta.status_code == 403
    assert datos.cargar() == ([], [])
    respuesta = cliente.post(
        "/jugadores/alta", data={"nombres": "Ana"}, headers={"Origin": "http://localhost"}
    )
    assert respuesta.status_code == 302
    assert [j.nombre for j in datos.cargar()[0]] == ["Ana"]
