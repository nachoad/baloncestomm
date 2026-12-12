"""Lectura y escritura de los datos en dos archivos de texto legibles.

jugadores.txt: un jugador por línea; «(baja)» al final si ya no juega.
partidos.txt: cada partido empieza con «== AAAA-MM-DD · contra Rival ==»
y debajo lleva las líneas «Plazas», «Apuntados», «Convocados» y «Estado».
"""

import os
import re
from dataclasses import dataclass, field
from datetime import date

ARCHIVO_JUGADORES = "jugadores.txt"
ARCHIVO_PARTIDOS = "partidos.txt"

CABECERA_JUGADORES = """\
# Jugadores del equipo: uno por línea.
# Si alguien deja el equipo, se añade «(baja)» al final de su nombre.
# Las líneas que empiezan por # son comentarios.
"""

CABECERA_PARTIDOS = """\
# Partidos del equipo. Cada partido empieza con su fecha entre «==».
# Debajo: plazas, jugadores apuntados (podían ir), convocados y estado
# (abierto = pendiente de decidir; cerrado = convocatoria confirmada).
# Las líneas que empiezan por # son comentarios.
"""

MARCA_BAJA = "(baja)"
RE_CABECERA = re.compile(r"^==\s*(\d{4}-\d{2}-\d{2})\s*(?:·\s*(?:contra\s+)?(.*?))?\s*==$")
RE_DATO = re.compile(r"^([A-Za-zÁÉÍÓÚáéíóúñÑ ]+):\s*(.*)$")


class ErrorDatos(Exception):
    """Los archivos de datos tienen algo que no se entiende."""


@dataclass
class Jugador:
    nombre: str
    activo: bool = True


@dataclass
class Partido:
    fecha: str  # AAAA-MM-DD
    rival: str = ""
    plazas: int = 0
    apuntados: list[str] = field(default_factory=list)
    convocados: list[str] = field(default_factory=list)
    cerrado: bool = False

    @property
    def fuera(self) -> list[str]:
        return [n for n in self.apuntados if n not in self.convocados]

    @property
    def fecha_legible(self) -> str:
        a, m, d = self.fecha.split("-")
        return f"{d}/{m}/{a}"


def validar_nombre(nombre: str) -> str:
    nombre = " ".join(nombre.split())
    if not nombre:
        raise ValueError("El nombre no puede estar vacío.")
    if "," in nombre or nombre.startswith(("#", "=")):
        raise ValueError(f"«{nombre}»: el nombre no puede llevar comas ni empezar por # o =.")
    if nombre.lower().endswith(MARCA_BAJA):
        raise ValueError(f"«{nombre}»: el nombre no puede terminar en «{MARCA_BAJA}».")
    return nombre


def validar_fecha(fecha: str) -> str:
    try:
        return date.fromisoformat(fecha.strip()).isoformat()
    except ValueError:
        raise ValueError(f"Fecha no válida: «{fecha}».") from None


# --- jugadores.txt ---------------------------------------------------------

def leer_jugadores(texto: str) -> list[Jugador]:
    jugadores: list[Jugador] = []
    vistos: set[str] = set()
    for num, linea in enumerate(texto.splitlines(), 1):
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        activo = True
        if linea.lower().endswith(MARCA_BAJA):
            activo = False
            linea = linea[: -len(MARCA_BAJA)].strip()
        nombre = " ".join(linea.split())
        if nombre.lower() in vistos:
            raise ErrorDatos(f"{ARCHIVO_JUGADORES}, línea {num}: «{nombre}» está repetido.")
        vistos.add(nombre.lower())
        jugadores.append(Jugador(nombre, activo))
    return jugadores


def escribir_jugadores(jugadores: list[Jugador]) -> str:
    lineas = [CABECERA_JUGADORES.rstrip("\n"), ""]
    for j in jugadores:
        lineas.append(j.nombre if j.activo else f"{j.nombre} {MARCA_BAJA}")
    return "\n".join(lineas) + "\n"


# --- partidos.txt ----------------------------------------------------------

def _lista(valor: str) -> list[str]:
    return [" ".join(n.split()) for n in valor.split(",") if n.strip()]


def leer_partidos(texto: str, jugadores: list[Jugador] | None = None) -> list[Partido]:
    partidos: list[Partido] = []
    actual: Partido | None = None
    tiene_convocados = False
    tiene_estado = False

    def cerrar_actual():
        if actual is not None and not tiene_estado:
            # Sin línea «Estado»: cerrado si ya tiene convocados.
            actual.cerrado = tiene_convocados

    for num, linea in enumerate(texto.splitlines(), 1):
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        cab = RE_CABECERA.match(linea)
        if cab:
            cerrar_actual()
            actual = Partido(fecha=validar_fecha(cab.group(1)), rival=(cab.group(2) or "").strip())
            if any(p.fecha == actual.fecha for p in partidos):
                raise ErrorDatos(f"{ARCHIVO_PARTIDOS}, línea {num}: el partido del {actual.fecha} está repetido.")
            partidos.append(actual)
            tiene_convocados = tiene_estado = False
            continue
        dato = RE_DATO.match(linea)
        if actual is None or not dato:
            raise ErrorDatos(f"{ARCHIVO_PARTIDOS}, línea {num}: no se entiende «{linea}».")
        clave, valor = dato.group(1).strip().lower(), dato.group(2).strip()
        if clave == "plazas":
            if not valor.isdigit():
                raise ErrorDatos(f"{ARCHIVO_PARTIDOS}, línea {num}: las plazas deben ser un número.")
            actual.plazas = int(valor)
        elif clave == "apuntados":
            actual.apuntados = _lista(valor)
        elif clave == "convocados":
            actual.convocados = _lista(valor)
            tiene_convocados = True
        elif clave == "estado":
            if valor.lower() not in ("abierto", "cerrado"):
                raise ErrorDatos(f"{ARCHIVO_PARTIDOS}, línea {num}: el estado debe ser «abierto» o «cerrado».")
            actual.cerrado = valor.lower() == "cerrado"
            tiene_estado = True
        else:
            raise ErrorDatos(f"{ARCHIVO_PARTIDOS}, línea {num}: dato desconocido «{dato.group(1)}».")
    cerrar_actual()

    if jugadores is not None:
        conocidos = {j.nombre.lower(): j.nombre for j in jugadores}
        for p in partidos:
            for lista in (p.apuntados, p.convocados):
                for i, nombre in enumerate(lista):
                    if nombre.lower() not in conocidos:
                        raise ErrorDatos(
                            f"{ARCHIVO_PARTIDOS}, partido del {p.fecha}: «{nombre}» no está en {ARCHIVO_JUGADORES}."
                        )
                    lista[i] = conocidos[nombre.lower()]
            for nombre in p.convocados:
                if nombre not in p.apuntados:
                    raise ErrorDatos(
                        f"{ARCHIVO_PARTIDOS}, partido del {p.fecha}: «{nombre}» está convocado pero no apuntado."
                    )

    partidos.sort(key=lambda p: p.fecha)
    return partidos


def escribir_partidos(partidos: list[Partido]) -> str:
    bloques = [CABECERA_PARTIDOS.rstrip("\n")]
    for p in sorted(partidos, key=lambda p: p.fecha):
        cab = f"== {p.fecha} · contra {p.rival} ==" if p.rival else f"== {p.fecha} =="
        lineas = [cab, f"Plazas: {p.plazas}", f"Apuntados: {', '.join(p.apuntados)}"]
        if p.cerrado:
            lineas.append(f"Convocados: {', '.join(p.convocados)}")
        lineas.append(f"Estado: {'cerrado' if p.cerrado else 'abierto'}")
        bloques.append("\n".join(lineas))
    return "\n\n".join(bloques) + "\n"


# --- dónde se guardan ------------------------------------------------------

class AlmacenDisco:
    """Archivos en una carpeta del disco (uso local)."""

    def __init__(self, carpeta: str):
        self.carpeta = carpeta

    def leer(self, archivo: str) -> str:
        ruta = os.path.join(self.carpeta, archivo)
        if not os.path.exists(ruta):
            return ""
        with open(ruta, encoding="utf-8") as f:
            return f.read()

    def escribir(self, archivo: str, texto: str, mensaje: str) -> None:
        os.makedirs(self.carpeta, exist_ok=True)
        ruta = os.path.join(self.carpeta, archivo)
        temporal = ruta + ".tmp"
        with open(temporal, "w", encoding="utf-8") as f:
            f.write(texto)
        os.replace(temporal, ruta)


class Datos:
    """Jugadores y partidos leídos de un almacén (disco o GitHub)."""

    def __init__(self, almacen):
        self.almacen = almacen

    def cargar(self) -> tuple[list[Jugador], list[Partido]]:
        jugadores = leer_jugadores(self.almacen.leer(ARCHIVO_JUGADORES))
        partidos = leer_partidos(self.almacen.leer(ARCHIVO_PARTIDOS), jugadores)
        return jugadores, partidos

    def guardar_jugadores(self, jugadores: list[Jugador], mensaje: str) -> None:
        self.almacen.escribir(ARCHIVO_JUGADORES, escribir_jugadores(jugadores), mensaje)

    def guardar_partidos(self, partidos: list[Partido], mensaje: str) -> None:
        self.almacen.escribir(ARCHIVO_PARTIDOS, escribir_partidos(partidos), mensaje)
