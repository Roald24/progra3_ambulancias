"""
ANÁLISIS DE EFICIENCIA: TEÓRICO (T(n) y O) contra EMPÍRICO (tiempo medido). Unidad 1.

Teórico: para cada algoritmo se cuenta T(n), la cantidad de operaciones dominantes
en función del tamaño n (como en la guía: T(n) = 1 + n  ->  O(n)), y se dice qué
pasa en el MEJOR, PEOR y caso PROMEDIO.

Empírico: se mide el tiempo real con distintos tamaños n y se divide por la función
de la cota teórica f(n) (la que está dentro de la O, con E ≈ 2V en los grafos). Si la cota O(f(n)) es correcta, el cociente t / f(n) se
mantiene aproximadamente CONSTANTE cuando n crece (es la constante oculta de la
notación O). Si crece, la cota se quedó corta.

Se toma el MEJOR de varias repeticiones para reducir el ruido del sistema operativo.

Ejecutar solo este archivo:  py eficiencia.py
"""

from __future__ import annotations

import math
import random
import sys
import time
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Tuple

from algoritmos import dijkstra, dijkstra_arreglo, floyd_warshall, kruskal, prim
from tads import AVL, ColaPrioridad, ColaPrioridadLista, Grafo, TablaHash
from tads.abstractas import ColaPrioridadABS

Medible = Callable[[], Any]
Fila = Tuple[str, str, int, float, float]          # (algoritmo, cota, n, milisegundos, ms / f(n))


class Algoritmo(NamedTuple):
    nombre: str
    cota: str                                      # O(f(n))
    t_n: str                                       # T(n): operaciones dominantes
    casos: str                                     # mejor / peor / promedio
    f: Callable[[int], float]                      # f(n) para el cociente t / f(n)
    preparar: Callable[[int], Medible]             # arma los datos de tamaño n (no se cronometra)
    n_maximo: Optional[int] = None                 # para no esperar minutos con O(n³)


def grafo_aleatorio(n: int, grado_medio: int = 4, semilla: int = 1) -> Grafo:
    """Grafo conexo y escaso como un mapa: E ≈ n * grado_medio / 2.
    Primero un árbol al azar (garantiza que sea conexo), después aristas extra."""
    azar = random.Random(semilla)
    g = Grafo()
    for v in range(n):
        g.agregar_vertice(v)
    for v in range(1, n):
        g.agregar_arista(v, azar.randrange(v), azar.uniform(1, 10))
    while g.cantidad_aristas() < n * grado_medio // 2:        # cantidad_aristas es O(1)
        u, v = azar.sample(range(n), 2)
        g.agregar_arista(u, v, azar.uniform(1, 10))
    return g


def cronometrar(funcion: Medible, repeticiones: int) -> float:
    mejor = math.inf
    for _ in range(repeticiones):
        inicio = time.perf_counter()
        funcion()
        mejor = min(mejor, time.perf_counter() - inicio)
    return mejor * 1000      # milisegundos


# ----------------------------------------------------------------------------- experimentos
def _sobre_grafo(algoritmo: Callable[[Grafo], Any]) -> Callable[[int], Medible]:
    def preparar(n: int) -> Medible:
        g = grafo_aleatorio(n)
        return lambda: algoritmo(g)
    return preparar


def _llenar_y_vaciar(clase: Callable[[], ColaPrioridadABS]) -> Callable[[int], Medible]:
    def preparar(n: int) -> Medible:
        def correr() -> None:
            azar = random.Random(n)
            cola = clase()
            for i in range(n):
                cola.encolar(i, azar.random())
            while not cola.esta_vacia():
                cola.desencolar()
        return correr
    return preparar


def _busquedas(estructura: str) -> Callable[[int], Medible]:
    def preparar(n: int) -> Medible:
        azar = random.Random(n)
        claves = [f"INC-{i:06d}" for i in range(n)]
        consultas = [azar.choice(claves) for _ in range(500)]
        if estructura == "hash":
            tabla = TablaHash()
            for c in claves:
                tabla.insertar(c, c)
            return lambda: [tabla.buscar(c) for c in consultas]
        if estructura == "avl":
            arbol = AVL()
            for c in claves:
                arbol.insertar(c, c)
            return lambda: [arbol.buscar(c) for c in consultas]

        def en_lista() -> None:
            for c in consultas:
                for elemento in claves:          # búsqueda secuencial
                    if elemento == c:
                        break
        return en_lista
    return preparar


def _busqueda_secuencial(caso: str) -> Callable[[int], Medible]:
    """500 búsquedas secuenciales en una lista de n elementos, eligiendo QUÉ se busca:
    mejor = el primero, peor = uno que no está, promedio = uno al azar (equiprobable)."""
    def preparar(n: int) -> Medible:
        lista = list(range(n))
        azar = random.Random(n)
        if caso == "mejor":
            objetivos = [0] * 500
        elif caso == "peor":
            objetivos = [-1] * 500
        else:
            objetivos = [azar.randrange(n) for _ in range(500)]

        def correr() -> None:
            for objetivo in objetivos:
                for elemento in lista:
                    if elemento == objetivo:
                        break
        return correr
    return preparar


EXPERIMENTOS: Dict[str, Dict[str, Any]] = {
    "Caminos mínimos": {
        "descripcion": "Grafos escasos aleatorios (grado medio 4, como un mapa): V = n vértices y E ≈ 2n aristas.",
        "tamanios": [50, 100, 200, 400, 800],
        "algoritmos": [
            Algoritmo("Dijkstra + heap", "O((V+E)·log V)",
                      "T(n) = (V + 2E)·log₂V ≈ 5n·log₂n",
                      "mejor: origen aislado, O(1) · peor y promedio: O((V+E)·log V)",
                      lambda n: (n + 2 * n) * math.log2(n), _sobre_grafo(lambda g: dijkstra(g, 0))),
            Algoritmo("Dijkstra con arreglo", "O(V²)",
                      "T(n) = V·V (buscar el mínimo) + 2E ≈ n² + 4n",
                      "siempre O(V²): en cada vuelta recorre todos los vértices",
                      lambda n: n * n, _sobre_grafo(lambda g: dijkstra_arreglo(g, 0))),
            Algoritmo("Floyd–Warshall (todos los pares)", "O(V³)",
                      "T(n) = n³ (tres bucles) + n² (inicializar) ≈ n³",
                      "siempre O(V³): los bucles no dependen de los datos",
                      lambda n: n ** 3, _sobre_grafo(floyd_warshall), 200),
        ],
    },
    "Cola de prioridad": {
        "descripcion": "Encolar n llamadas con prioridad al azar y después desencolarlas todas.",
        "tamanios": [500, 1000, 2000, 4000, 8000],
        "algoritmos": [
            Algoritmo("Heap binario (propio)", "O(n·log n)",
                      "T(n) = n·log₂n (encolar) + n·log₂n (desencolar) = 2n·log₂n",
                      "mejor: prioridades crecientes, encolar O(1) (no flota) · "
                      "peor: decrecientes, cada uno flota hasta la raíz · desencolar siempre O(log n)",
                      lambda n: n * math.log2(n), _llenar_y_vaciar(ColaPrioridad)),
            Algoritmo("Lista ordenada", "O(n²)",
                      "T(n) = Σ (i pasos para buscar el lugar + n−i para correr el resto) = n²/2 + n",
                      "igual en todos los casos: lo que no se recorre buscando, se corre al insertar",
                      lambda n: n * n, _llenar_y_vaciar(ColaPrioridadLista)),
        ],
    },
    "Búsqueda por ID": {
        "descripcion": "500 búsquedas de incidentes por ID entre n registrados.",
        "tamanios": [1000, 2000, 4000, 8000, 16000],
        "algoritmos": [
            Algoritmo("Tabla hash", "O(1) por búsqueda",
                      "T(n) = 500·(1 + α), con α ≤ 0.75: no depende de n",
                      "mejor y promedio: O(1) · peor: todas en la misma cubeta, O(n)",
                      lambda n: 1, _busquedas("hash")),
            Algoritmo("Árbol AVL", "O(log n) por búsqueda",
                      "T(n) = 500·(altura) ≤ 500·1.44·log₂n",
                      "mejor: está en la raíz, O(1) · peor y promedio: O(log n), la altura está garantizada",
                      lambda n: math.log2(n), _busquedas("avl")),
            Algoritmo("Lista (secuencial)", "O(n) por búsqueda",
                      "T(n) = 500·(n + 1)/2 en promedio",
                      "mejor: es el primero, O(1) · peor: no está, n · promedio: (n + 1)/2",
                      lambda n: n, _busquedas("lista")),
        ],
    },
    "Mejor, peor y promedio": {
        "descripcion": "Búsqueda secuencial (500 veces) en una lista de n números, cambiando QUÉ se busca. "
                       "El promedio tarda la mitad que el peor, pero los dos son O(n).",
        "tamanios": [1000, 2000, 4000, 8000, 16000],
        "algoritmos": [
            Algoritmo("Mejor caso (es el primero)", "O(1) por búsqueda",
                      "T(n) = 500·1",
                      "1 comparación por búsqueda, sin importar n",
                      lambda n: 1, _busqueda_secuencial("mejor")),
            Algoritmo("Caso promedio (al azar)", "O(n) por búsqueda",
                      "T(n) = 500·(n + 1)/2",
                      "equiprobable: en promedio recorre la mitad",
                      lambda n: n, _busqueda_secuencial("promedio")),
            Algoritmo("Peor caso (no está)", "O(n) por búsqueda",
                      "T(n) = 500·n",
                      "recorre la lista entera",
                      lambda n: n, _busqueda_secuencial("peor")),
        ],
    },
    "Árbol abarcador mínimo": {
        "descripcion": "Red mínima que conecta todos los vértices de un grafo escaso (E ≈ 2n).",
        "tamanios": [200, 400, 800, 1600, 3200],
        "algoritmos": [
            Algoritmo("Kruskal + Union-Find", "O(E·log E)",
                      "T(n) = E·log₂E (ordenar) + E·α(n) (Union-Find) ≈ 2n·log₂(2n)",
                      "siempre O(E·log E): el ordenamiento domina",
                      lambda n: 2 * n * math.log2(2 * n), _sobre_grafo(kruskal)),
            Algoritmo("Prim + heap", "O(E·log V)",
                      "T(n) = 2E·log₂V ≈ 4n·log₂n",
                      "O(E·log V) en todos los casos",
                      lambda n: 2 * n * math.log2(n), _sobre_grafo(lambda g: prim(g, 0))),
        ],
    },
}


def analisis_teorico(nombre: str) -> str:
    """Texto con T(n), O(n) y los casos de cada algoritmo del experimento."""
    lineas = []
    for alg in EXPERIMENTOS[nombre]["algoritmos"]:
        lineas.append(f"• {alg.nombre}: {alg.t_n}  →  {alg.cota}\n    {alg.casos}")
    return "\n".join(lineas)


def correr_experimento(nombre: str, avisar: Callable[[str], Any] = lambda texto: None) -> List[Fila]:
    """Devuelve lista de filas: (algoritmo, cota, n, milisegundos, ms / f(n))."""
    exp = EXPERIMENTOS[nombre]
    filas: List[Fila] = []
    for alg in exp["algoritmos"]:
        for n in exp["tamanios"]:
            if alg.n_maximo and n > alg.n_maximo:
                continue
            avisar(f"Midiendo {alg.nombre} con n = {n}...")
            funcion = alg.preparar(n)
            repeticiones = 3 if n <= exp["tamanios"][2] else 2
            ms = cronometrar(funcion, repeticiones)
            filas.append((alg.nombre, alg.cota, n, ms, ms / alg.f(n)))
    return filas


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")    # tildes y ² en cualquier consola
    for nombre in EXPERIMENTOS:
        print(f"\n=== {nombre} ===")
        print(EXPERIMENTOS[nombre]["descripcion"])
        print(analisis_teorico(nombre))
        print()
        for algoritmo, cota, n, ms, k in correr_experimento(nombre):
            print(f"{algoritmo:34s} {cota:22s} n={n:6d}  {ms:10.2f} ms   t/f(n)={k:.3g}")
