"""
MAPA DE LA CIUDAD: barrios de CABA como vértices de un grafo ponderado.

- Se usan 37 de los 48 barrios oficiales (los más conocidos, repartidos por toda la
  ciudad). Cada uno tiene su latitud/longitud APROXIMADA y se pasa a km (x, y).
- Las CALLES (aristas) se generan con el criterio del GRAFO DE GABRIEL:
  dos barrios u, v se conectan si dentro del círculo que tiene a u-v como
  diámetro no hay ningún otro barrio. Resultado: un grafo plano (sin cruces),
  conexo y escaso, parecido a una red vial real. Costo de generarlo: O(V³),
  se hace una sola vez al iniciar.
- Peso de cada calle = minutos de viaje = km / velocidad * 60 * factor de tráfico
  (el tráfico se sortea con semilla fija para que el mapa sea siempre el mismo).
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Tuple

from tads import Grafo

# (nombre, latitud, longitud) aproximadas
BARRIOS = [
    ("Núñez", -34.5445, -58.4625), ("Saavedra", -34.5540, -58.4860),
    ("Coghlan", -34.5600, -58.4740), ("Belgrano", -34.5620, -58.4560),
    ("Villa Urquiza", -34.5735, -58.4880), ("Villa Pueyrredón", -34.5800, -58.5060),
    ("Colegiales", -34.5750, -58.4490), ("Palermo", -34.5800, -58.4250),
    ("Recoleta", -34.5880, -58.3970), ("Retiro", -34.5920, -58.3750),
    ("Chacarita", -34.5870, -58.4540), ("Villa Crespo", -34.5990, -58.4400),
    ("La Paternal", -34.5980, -58.4700), ("Villa Devoto", -34.6010, -58.5130),
    ("Villa del Parque", -34.6050, -58.4910), ("Almagro", -34.6060, -58.4210),
    ("Balvanera", -34.6090, -58.4040), ("San Nicolás", -34.6030, -58.3810),
    ("Puerto Madero", -34.6110, -58.3620), ("Monserrat", -34.6120, -58.3800),
    ("San Telmo", -34.6210, -58.3720), ("Constitución", -34.6270, -58.3850),
    ("La Boca", -34.6350, -58.3630), ("Barracas", -34.6450, -58.3800),
    ("Parque Patricios", -34.6370, -58.4000), ("Boedo", -34.6300, -58.4180),
    ("Caballito", -34.6180, -58.4400), ("Flores", -34.6280, -58.4650),
    ("Parque Chacabuco", -34.6360, -58.4400), ("Nueva Pompeya", -34.6500, -58.4150),
    ("Floresta", -34.6280, -58.4850), ("Villa Luro", -34.6380, -58.5020),
    ("Liniers", -34.6420, -58.5250), ("Mataderos", -34.6600, -58.5050),
    ("Parque Avellaneda", -34.6470, -58.4800), ("Villa Lugano", -34.6750, -58.4720),
    ("Villa Soldati", -34.6650, -58.4430),
]

HOSPITALES = ["Palermo", "Balvanera", "La Boca", "Parque Patricios", "Caballito", "Coghlan", "Liniers"]

# base -> cantidad de ambulancias
BASES = {"Retiro": 2, "Villa Urquiza": 2, "Caballito": 2, "Barracas": 1}

VELOCIDAD_KMH = 35
SEMILLA_TRAFICO = 7


class Ciudad:
    def __init__(self) -> None:
        self.nombres: List[str] = [b[0] for b in BARRIOS]
        self.indice: Dict[str, int] = {nombre: i for i, nombre in enumerate(self.nombres)}
        self.coordenadas: List[Tuple[float, float]] = self._a_kilometros()
        self.grafo: Grafo = self._construir_grafo()
        self.hospitales: List[int] = [self.indice[h] for h in HOSPITALES]
        self.bases: Dict[int, int] = {self.indice[b]: cant for b, cant in BASES.items()}

    def nombre(self, v: int) -> str:
        return self.nombres[v]

    # -------------------------------------------------------------------------
    @staticmethod
    def _a_kilometros() -> List[Tuple[float, float]]:
        lat_max = max(b[1] for b in BARRIOS)
        lon_min = min(b[2] for b in BARRIOS)
        km_por_grado_lat = 110.95
        km_por_grado_lon = 111.32 * math.cos(math.radians(34.6))
        return [((lon - lon_min) * km_por_grado_lon, (lat_max - lat) * km_por_grado_lat)
                for _, lat, lon in BARRIOS]

    def distancia_km(self, u: int, v: int) -> float:
        (x1, y1), (x2, y2) = self.coordenadas[u], self.coordenadas[v]
        return math.hypot(x1 - x2, y1 - y2)

    def _construir_grafo(self) -> Grafo:
        grafo = Grafo()
        n = len(BARRIOS)
        for v in range(n):
            grafo.agregar_vertice(v)
        azar = random.Random(SEMILLA_TRAFICO)
        pts = self.coordenadas
        for u in range(n):
            for v in range(u + 1, n):
                mx, my = (pts[u][0] + pts[v][0]) / 2, (pts[u][1] + pts[v][1]) / 2
                radio2 = ((pts[u][0] - pts[v][0]) ** 2 + (pts[u][1] - pts[v][1]) ** 2) / 4
                libre = all((pts[w][0] - mx) ** 2 + (pts[w][1] - my) ** 2 >= radio2
                            for w in range(n) if w != u and w != v)
                if libre:                                   # criterio de Gabriel
                    trafico = azar.uniform(1.0, 1.6)
                    minutos = self.distancia_km(u, v) / VELOCIDAD_KMH * 60 * trafico
                    grafo.agregar_arista(u, v, round(minutos, 1))
        return grafo
