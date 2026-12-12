import base64
import io
import json
import urllib.error

import pytest

import github
from github import AlmacenGitHub, ErrorGitHub


class GitHubFalso:
    """Simula la API de contenidos de GitHub."""

    def __init__(self):
        self.archivos = {"datos/jugadores.txt": ("Ana\n", "sha1")}
        self.puts = []

    def __call__(self, req, timeout=None):
        ruta = req.full_url.split("/contents/")[1].split("?")[0]
        if req.get_method() == "GET":
            if ruta not in self.archivos:
                raise urllib.error.HTTPError(req.full_url, 404, "no", {}, None)
            texto, sha = self.archivos[ruta]
            cuerpo = {"content": base64.b64encode(texto.encode()).decode(), "sha": sha}
        else:
            datos = json.loads(req.data)
            actual = self.archivos.get(ruta)
            if actual and datos.get("sha") != actual[1]:
                raise urllib.error.HTTPError(req.full_url, 409, "conflicto", {}, None)
            nuevo_sha = f"sha{len(self.puts) + 2}"
            self.archivos[ruta] = (base64.b64decode(datos["content"]).decode(), nuevo_sha)
            self.puts.append(datos)
            cuerpo = {"content": {"sha": nuevo_sha}}
        return io.BytesIO(json.dumps(cuerpo).encode())


@pytest.fixture
def falso(monkeypatch):
    f = GitHubFalso()
    monkeypatch.setattr(github.urllib.request, "urlopen", f)
    return f


def test_lee_y_guarda_con_commit(falso):
    a = AlmacenGitHub("yo/repo", "main", "datos", "token")
    assert a.leer("jugadores.txt") == "Ana\n"
    assert a.leer("partidos.txt") == ""
    a.escribir("jugadores.txt", "Ana\nBea\n", "Alta de jugadores")
    a.escribir("jugadores.txt", "Ana\nBea\nCarla\n", "Otra alta")
    assert falso.archivos["datos/jugadores.txt"][0] == "Ana\nBea\nCarla\n"
    assert falso.puts[0]["message"] == "Alta de jugadores" and falso.puts[0]["sha"] == "sha1"
    a.escribir("partidos.txt", "x\n", "Nuevo")
    assert "sha" not in falso.puts[-1]


def test_conflicto_avisa_y_recarga(falso):
    a = AlmacenGitHub("yo/repo", "main", "datos", "token")
    a.leer("jugadores.txt")
    falso.archivos["datos/jugadores.txt"] = ("Ana\nZoe\n", "otro")
    with pytest.raises(ErrorGitHub, match="ha cambiado"):
        a.escribir("jugadores.txt", "Ana\nBea\n", "Alta")
    assert a.leer("jugadores.txt") == "Ana\nZoe\n"
