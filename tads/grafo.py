"""
TAD GRAFO no dirigido y ponderado, representado con LISTA DE ADYACENCIA.

    _ady = { vertice: { vecino: peso, ... }, ... }

Los vértices son enteros 0..n-1 (así Floyd-Warshall puede usar una matriz n x n).
Los pesos son minutos de viaje en ambulancia.

Las calles CORTADAS no se borran: se guardan en un conjunto aparte y los
recorridos simplemente las ignoran. Así "habilitar" la calle es O(1) y se
recupera el peso original.

¿Por qué lista y no matriz de adyacencia? El mapa es un grafo ESCASO
(cada barrio limita con ~4 barrios, E ≈ 2V), así que la lista ocupa O(V + E)
en vez de O(V²) y recorrer los vecinos de un vértice cuesta O(grado), no O(V).
"""

from __future__ import annotations

from typing import Dict, FrozenSet, Iterator, List, Set, Tuple

from .abstractas import GrafoABS


class Grafo(GrafoABS):
    def __init__(self) -> None:
        self._ady: Dict[int, Dict[int, float]] = {}
        self._cortadas: Set[FrozenSet[int]] = set()      # cada calle cortada es {u, v}
        self._cantidad_aristas: int = 0                   # contador: así contar es O(1)

    # ----------------------------- constructoras -----------------------------
    def agregar_vertice(self, v: int) -> None:
        if v not in self._ady:
            self._ady[v] = {}

    def agregar_arista(self, u: int, v: int, peso: float) -> None:
        """Agrega la calle u-v, o actualiza su peso si ya existía. O(1)."""
        self.agregar_vertice(u)
        self.agregar_vertice(v)
        if v not in self._ady[u]:
            self._cantidad_aristas += 1
        self._ady[u][v] = peso
        self._ady[v][u] = peso

    # ----------------------------- modificadoras -----------------------------
    def cortar(self, u: int, v: int) -> None:
        self._verificar_arista(u, v)
        self._cortadas.add(frozenset((u, v)))

    def habilitar(self, u: int, v: int) -> None:
        self._cortadas.discard(frozenset((u, v)))

    # ------------------------------ analizadoras -----------------------------
    def vertices(self) -> List[int]:
        return list(self._ady.keys())

    def cantidad_vertices(self) -> int:
        return len(self._ady)

    def cantidad_aristas(self, incluir_cortadas: bool = False) -> int:
        """O(1): se lleva la cuenta al agregar."""
        if incluir_cortadas:
            return self._cantidad_aristas
        return self._cantidad_aristas - len(self._cortadas)

    def vecinos(self, v: int) -> Iterator[Tuple[int, float]]:
        """Pares (vecino, peso) de las calles HABILITADAS que salen de v."""
        for w, peso in self._ady[v].items():
            if frozenset((v, w)) not in self._cortadas:
                yield w, peso

    def existe_arista(self, u: int, v: int) -> bool:
        return u in self._ady and v in self._ady[u]

    def peso(self, u: int, v: int) -> float:
        return self._ady[u][v]

    def esta_cortada(self, u: int, v: int) -> bool:
        return frozenset((u, v)) in self._cortadas

    def cortadas(self) -> List[Tuple[int, int]]:
        return [(min(par), max(par)) for par in self._cortadas]

    def aristas(self, incluir_cortadas: bool = False) -> List[Tuple[int, int, float]]:
        """Lista de (u, v, peso) con u < v, cada calle una sola vez."""
        resultado = []
        for u, vecinos in self._ady.items():
            for v, peso in vecinos.items():
                if u < v and (incluir_cortadas or not self.esta_cortada(u, v)):
                    resultado.append((u, v, peso))
        return resultado

    def grado(self, v: int) -> int:
        return sum(1 for _ in self.vecinos(v))

    def __str__(self) -> str:
        return (f"Grafo({self.cantidad_vertices()} vértices, {self.cantidad_aristas(True)} aristas, "
                f"{len(self._cortadas)} cortadas)")

    __repr__ = __str__

    def _verificar_arista(self, u: int, v: int) -> None:
        if not self.existe_arista(u, v):
            raise KeyError(f"no existe la arista {u}-{v}")
