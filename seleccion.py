"""Reparto justo de plazas: primero quien menos ha jugado.

Orden entre los apuntados a un partido:
1. Menos convocatorias en partidos cerrados anteriores.
2. Empate: más veces apuntado y quedándose fuera.
3. Empate: su última convocatoria es más antigua (o nunca ha ido).
4. Empate: sorteo con semilla fija por partido (siempre sale igual).
"""

import random
from dataclasses import dataclass

from almacen import Partido


@dataclass
class Historial:
    apuntado: int = 0
    convocatorias: int = 0
    fuera: int = 0
    ultima: str = ""  # fecha de la última convocatoria ("" = nunca)


@dataclass
class Candidato:
    nombre: str
    historial: Historial
    elegido: bool = False

    @property
    def motivo(self) -> str:
        h = self.historial
        partes = [
            "nunca convocado" if h.convocatorias == 0
            else f"{h.convocatorias} convocatoria{'s' if h.convocatorias != 1 else ''}"
        ]
        if h.fuera:
            partes.append(f"{h.fuera} {'vez' if h.fuera == 1 else 'veces'} fuera")
        if h.ultima:
            a, m, d = h.ultima.split("-")
            partes.append(f"última {d}/{m}/{a}")
        return ", ".join(partes)


def historiales(partidos: list[Partido], antes_de: str | None = None) -> dict[str, Historial]:
    """Cuenta, por jugador, lo ocurrido en los partidos cerrados (anteriores a una fecha)."""
    resultado: dict[str, Historial] = {}
    for p in sorted(partidos, key=lambda p: p.fecha):
        if not p.cerrado or (antes_de is not None and p.fecha >= antes_de):
            continue
        for nombre in p.apuntados:
            h = resultado.setdefault(nombre, Historial())
            h.apuntado += 1
            if nombre in p.convocados:
                h.convocatorias += 1
                h.ultima = p.fecha
            else:
                h.fuera += 1
    return resultado


def proponer(partido: Partido, partidos: list[Partido]) -> list[Candidato]:
    """Devuelve los apuntados ordenados por prioridad; los primeros `plazas`, elegidos."""
    hist = historiales(partidos, antes_de=partido.fecha)
    sorteo = random.Random(f"baloncestomm-{partido.fecha}")
    azar = {n: sorteo.random() for n in sorted(partido.apuntados)}

    candidatos = [Candidato(n, hist.get(n, Historial())) for n in partido.apuntados]
    candidatos.sort(
        key=lambda c: (c.historial.convocatorias, -c.historial.fuera, c.historial.ultima, azar[c.nombre])
    )
    for c in candidatos[: max(partido.plazas, 0)]:
        c.elegido = True
    return candidatos
