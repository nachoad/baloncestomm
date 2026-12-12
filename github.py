"""Guardar los archivos de datos directamente en el repositorio de GitHub.

En Render gratis el disco se borra, así que la web lee los .txt del repo
y guarda cada cambio con un commit (API de contenidos de GitHub).
"""

import base64
import json
import threading
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.github.com"


class ErrorGitHub(Exception):
    pass


class AlmacenGitHub:
    def __init__(self, repo: str, rama: str, carpeta: str, token: str):
        self.repo = repo
        self.rama = rama
        self.carpeta = carpeta.strip("/")
        self.token = token
        self._cache: dict[str, tuple[str, str | None]] = {}  # archivo -> (texto, sha)
        self._candado = threading.Lock()

    def _ruta(self, archivo: str) -> str:
        ruta = f"{self.carpeta}/{archivo}" if self.carpeta else archivo
        return urllib.parse.quote(ruta)

    def _peticion(self, metodo: str, url: str, cuerpo: dict | None = None) -> dict:
        datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
        req = urllib.request.Request(url, data=datos, method=metodo)
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("Authorization", f"Bearer {self.token}")
        req.add_header("User-Agent", "baloncestomm")
        req.add_header("X-GitHub-Api-Version", "2022-11-28")
        if datos is not None:
            req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)

    def _descargar(self, archivo: str) -> tuple[str, str | None]:
        url = f"{API}/repos/{self.repo}/contents/{self._ruta(archivo)}?ref={urllib.parse.quote(self.rama)}"
        try:
            r = self._peticion("GET", url)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return "", None
            raise ErrorGitHub(f"No se pudo leer {archivo} de GitHub (error {e.code}).") from e
        except urllib.error.URLError as e:
            raise ErrorGitHub(f"No se pudo conectar con GitHub para leer {archivo}.") from e
        return base64.b64decode(r["content"]).decode("utf-8"), r["sha"]

    def leer(self, archivo: str) -> str:
        with self._candado:
            if archivo not in self._cache:
                self._cache[archivo] = self._descargar(archivo)
            return self._cache[archivo][0]

    def escribir(self, archivo: str, texto: str, mensaje: str) -> None:
        with self._candado:
            if archivo not in self._cache:
                self._cache[archivo] = self._descargar(archivo)
            _, sha = self._cache[archivo]
            cuerpo = {
                "message": mensaje,
                "content": base64.b64encode(texto.encode("utf-8")).decode(),
                "branch": self.rama,
            }
            if sha:
                cuerpo["sha"] = sha
            url = f"{API}/repos/{self.repo}/contents/{self._ruta(archivo)}"
            try:
                r = self._peticion("PUT", url, cuerpo)
            except urllib.error.HTTPError as e:
                if e.code in (409, 422):
                    # Alguien cambió el archivo en GitHub: se recarga y se avisa.
                    self._cache.pop(archivo, None)
                    raise ErrorGitHub(
                        f"{archivo} ha cambiado en GitHub mientras tanto. Recarga la página y repite el cambio."
                    ) from e
                raise ErrorGitHub(f"No se pudo guardar {archivo} en GitHub (error {e.code}).") from e
            except urllib.error.URLError as e:
                raise ErrorGitHub(f"No se pudo conectar con GitHub para guardar {archivo}.") from e
            self._cache[archivo] = (texto, r["content"]["sha"])

    def olvidar(self) -> None:
        """Vacía la caché para volver a leer de GitHub."""
        with self._candado:
            self._cache.clear()
