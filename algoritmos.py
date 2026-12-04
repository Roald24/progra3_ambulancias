"""
ALGORITMOS SOBRE EL TAD GRAFO (todos implementados a mano con los TADs del proyecto).

    bfs                 -> camino con MENOS CALLES (ignora los pesos), usa una Cola  O(V + E)
    dfs                 -> recorrido en PROFUNDIDAD, usa una Pila                    O(V + E)
    componentes_conexas -> grupos de barrios comunicados entre sí (con DFS)          O(V + E)
    calles_criticas     -> calles que, si se cortan, dejan barrios aislados          O(E·(V + E))
    dijkstra            -> camino MÁS RÁPIDO desde un origen, con heap propio        O((V + E) log V)
    dijkstra_arreglo    -> mismo resultado, eligiendo el mínimo recorriendo          O(V²)
    floyd_warshall      -> distancias entre TODOS los pares                          O(V³)
    kruskal             -> árbol abarcador mínimo con Union-Find                     O(E log E)
    prim                -> árbol abarcador mínimo creciendo desde un vértice         O(E log V)

Notación: V = cantidad de vértices (barrios), E = cantidad de aristas (calles).
"""

from __future__ import annotations

from typing import Dict, FrozenSet, Iterable, List, Optional, Set, Tuple

from tads import Cola, ColaPrioridad, Pila
from tads.abstractas import GrafoABS

INF = float("inf")

Camino = List[int]
Arista = Tuple[int, int, float]
Previos = Dict[int, Optional[int]]


# =============================================================================
# RECORRIDOS
# =============================================================================
def reconstruir_camino(previo: Previos, origen: int, destino: int) -> Camino:
    """Arma la lista [origen, ..., destino] siguiendo los punteros 'previo' hacia atrás.
    Devuelve [] si el destino no es alcanzable."""
    if destino != origen and previo.get(destino) is None:
        return []
    camino: Camino = []
    actual: Optional[int] = destino
    while actual is not None:
        camino.append(actual)
        if actual == origen:
            break
        actual = previo.get(actual)
    camino.reverse()
    return camino if camino and camino[0] == origen else []


def bfs(grafo: GrafoABS, origen: int) -> Tuple[List[int], Previos, Dict[int, int]]:
    """Recorrido en ANCHURA con el TAD Cola.
    Devuelve (orden_de_visita, previo, niveles). niveles[v] = cantidad de calles desde el origen."""
    previo: Previos = {origen: None}
    niveles = {origen: 0}
    orden: List[int] = []
    cola: Cola[int] = Cola()
    cola.encolar(origen)
    while not cola.esta_vacia():
        u = cola.desencolar()
        orden.append(u)
        for v, _ in grafo.vecinos(u):
            if v not in niveles:             # primera vez que lo vemos = camino con menos aristas
                niveles[v] = niveles[u] + 1
                previo[v] = u
                cola.encolar(v)
    return orden, previo, niveles


def _dfs_desde(grafo: GrafoABS, origen: int, visitados: Set[int],
               ignorar: Optional[FrozenSet[int]] = None) -> Tuple[List[int], Previos]:
    """DFS iterativo con el TAD Pila (sin recursión, así no hay límite de profundidad).
    Saca un barrio de la pila; si no estaba visitado, lo marca y apila sus vecinos.
    'ignorar' es una calle {u, v} que se trata como cortada (para calles_criticas)."""
    orden: List[int] = []
    previo: Previos = {}
    pila: Pila[Tuple[int, Optional[int]]] = Pila()
    pila.apilar((origen, None))
    while not pila.esta_vacia():
        u, padre = pila.desapilar()
        if u in visitados:
            continue
        visitados.add(u)
        previo[u] = padre
        orden.append(u)
        # se apilan al revés para visitar los vecinos en el mismo orden que la versión recursiva
        for v, _ in reversed(list(grafo.vecinos(u))):
            if v not in visitados and frozenset((u, v)) != ignorar:
                pila.apilar((v, u))
    return orden, previo


def dfs(grafo: GrafoABS, origen: int) -> Tuple[List[int], Previos]:
    """Recorrido en PROFUNDIDAD desde 'origen'. Devuelve (orden_de_visita, previo).
    A diferencia de BFS (Cola, por niveles), DFS (Pila) avanza lo más lejos posible
    por una rama antes de volver atrás."""
    return _dfs_desde(grafo, origen, set())


def componentes_conexas(grafo: GrafoABS) -> List[List[int]]:
    """Grupos de vértices comunicados entre sí. Lanza un DFS desde cada vértice que
    todavía no fue visitado: cada DFS descubre una componente entera. O(V + E).
    Con el mapa intacto hay 1 sola; si los cortes aíslan barrios, hay más."""
    visitados: Set[int] = set()
    componentes: List[List[int]] = []
    for v in grafo.vertices():
        if v not in visitados:
            orden, _ = _dfs_desde(grafo, v, visitados)
            componentes.append(orden)
    componentes.sort(key=len, reverse=True)          # la principal primero
    return componentes


def calles_criticas(grafo: GrafoABS) -> List[Arista]:
    """Calles PUENTE: si se cortan, el mapa se parte en dos.
    Para cada calle habilitada u-v se hace un DFS desde u haciendo de cuenta que esa
    calle no existe: si no se llega a v, era la única conexión. O(E·(V + E)).
    (Existe un algoritmo O(V + E), el de Tarjan, pero este es más fácil de verificar
    y con V = 37 tarda menos de un milisegundo.)"""
    criticas: List[Arista] = []
    for u, v, peso in grafo.aristas():
        alcanzados, _ = _dfs_desde(grafo, u, set(), ignorar=frozenset((u, v)))
        if v not in alcanzados:
            criticas.append((u, v, peso))
    return criticas


# =============================================================================
# CAMINOS MÍNIMOS
# =============================================================================
def dijkstra(grafo: GrafoABS, origen: int) -> Tuple[Dict[int, float], Previos]:
    """Dijkstra con COLA DE PRIORIDAD (heap binario propio).
    Devuelve (dist, previo): dist[v] = minutos mínimos desde origen hasta v.

    Se usa "eliminación perezosa": si un vértice ya fue fijado con una distancia
    menor, la entrada vieja que sale del heap simplemente se descarta."""
    dist = {v: INF for v in grafo.vertices()}
    previo: Previos = {v: None for v in grafo.vertices()}
    dist[origen] = 0.0
    heap: ColaPrioridad[int] = ColaPrioridad()
    heap.encolar(origen, 0.0)
    fijados: Set[int] = set()
    while not heap.esta_vacia():
        d, u = heap.desencolar_con_prioridad()
        if u in fijados:
            continue                          # entrada vieja: ya tenemos una mejor
        fijados.add(u)
        for v, peso in grafo.vecinos(u):
            nueva = d + peso
            if nueva < dist[v]:               # relajación de la arista u-v
                dist[v] = nueva
                previo[v] = u
                heap.encolar(v, nueva)
    return dist, previo


def dijkstra_arreglo(grafo: GrafoABS, origen: int) -> Tuple[Dict[int, float], Previos]:
    """Dijkstra "clásico" sin heap: en cada paso busca el mínimo recorriendo todos. O(V²).
    Gana en grafos DENSOS (E ≈ V²); en grafos escasos como un mapa pierde contra el heap."""
    vertices = grafo.vertices()
    dist = {v: INF for v in vertices}
    previo: Previos = {v: None for v in vertices}
    dist[origen] = 0.0
    fijados: Set[int] = set()
    for _ in range(len(vertices)):
        u, mejor = None, INF
        for v in vertices:                    # búsqueda lineal del mínimo: O(V)
            if v not in fijados and dist[v] < mejor:
                u, mejor = v, dist[v]
        if u is None:                         # lo que queda es inalcanzable
            break
        fijados.add(u)
        for v, peso in grafo.vecinos(u):
            if mejor + peso < dist[v]:
                dist[v] = mejor + peso
                previo[v] = u
    return dist, previo


def floyd_warshall(grafo: GrafoABS) -> Tuple[List[List[float]], List[List[Optional[int]]]]:
    """Distancias mínimas entre TODOS los pares. Programación dinámica:
        dist_k[i][j] = min(dist_{k-1}[i][j], dist_{k-1}[i][k] + dist_{k-1}[k][j])
    "¿pasar por k mejora el camino de i a j?"  Tres bucles anidados -> O(V³).
    Devuelve (dist, siguiente): siguiente[i][j] = primer salto del camino de i a j."""
    n = grafo.cantidad_vertices()
    dist = [[INF] * n for _ in range(n)]
    siguiente: List[List[Optional[int]]] = [[None] * n for _ in range(n)]
    for i in range(n):
        dist[i][i] = 0.0
        siguiente[i][i] = i
    for u, v, peso in grafo.aristas():
        dist[u][v] = dist[v][u] = peso
        siguiente[u][v] = v
        siguiente[v][u] = u
    for k in range(n):
        fila_k = dist[k]
        for i in range(n):
            d_ik = dist[i][k]
            if d_ik == INF:
                continue
            fila_i = dist[i]
            sig_i = siguiente[i]
            for j in range(n):
                if d_ik + fila_k[j] < fila_i[j]:
                    fila_i[j] = d_ik + fila_k[j]
                    sig_i[j] = sig_i[k]
    return dist, siguiente


def camino_floyd(siguiente: List[List[Optional[int]]], origen: int, destino: int) -> Camino:
    """Reconstruye el camino de origen a destino con la matriz 'siguiente' de Floyd."""
    if siguiente[origen][destino] is None:
        return []
    camino = [origen]
    actual = origen
    while actual != destino:
        paso = siguiente[actual][destino]
        assert paso is not None               # si hay camino, cada salto intermedio existe
        actual = paso
        camino.append(actual)
    return camino


def costo_camino(grafo: GrafoABS, camino: Camino) -> float:
    return sum(grafo.peso(camino[i], camino[i + 1]) for i in range(len(camino) - 1))


# =============================================================================
# ÁRBOL ABARCADOR DE COSTO MÍNIMO
# =============================================================================
class UnionFind:
    """Conjuntos disjuntos con compresión de caminos y unión por rango.
    encontrar / unir en O(α(n)) amortizado (prácticamente constante)."""

    def __init__(self, elementos: Iterable[int]) -> None:
        self._padre = {e: e for e in elementos}
        self._rango = {e: 0 for e in self._padre}

    def encontrar(self, x: int) -> int:
        raiz = x
        while self._padre[raiz] != raiz:
            raiz = self._padre[raiz]
        while self._padre[x] != raiz:         # compresión de caminos
            self._padre[x], x = raiz, self._padre[x]
        return raiz

    def unir(self, a: int, b: int) -> bool:
        ra, rb = self.encontrar(a), self.encontrar(b)
        if ra == rb:
            return False                      # ya estaban conectados: formaría un ciclo
        if self._rango[ra] < self._rango[rb]:
            ra, rb = rb, ra
        self._padre[rb] = ra
        if self._rango[ra] == self._rango[rb]:
            self._rango[ra] += 1
        return True


def kruskal(grafo: GrafoABS) -> Tuple[List[Arista], float]:
    """Ordena las aristas de menor a mayor peso y agrega cada una si no forma ciclo.
    Si el grafo no es conexo devuelve un BOSQUE (un árbol por componente).
    Devuelve (aristas_del_arbol, costo_total)."""
    aristas = sorted(grafo.aristas(), key=lambda a: a[2])
    conjuntos = UnionFind(grafo.vertices())
    arbol: List[Arista] = []
    costo = 0.0
    for u, v, peso in aristas:
        if conjuntos.unir(u, v):
            arbol.append((u, v, peso))
            costo += peso
            if len(arbol) == grafo.cantidad_vertices() - 1:
                break
    return arbol, costo


def prim(grafo: GrafoABS, inicio: int = 0) -> Tuple[List[Arista], float]:
    """Hace crecer el árbol desde 'inicio' agregando siempre la arista más barata
    que sale del árbol (la elige la cola de prioridad).

    Si el grafo no es conexo (por ejemplo, porque los cortes aislaron un barrio),
    el heap se vacía antes de alcanzar a todos: entonces vuelve a arrancar desde un
    vértice que todavía no está en el árbol. Así arma un BOSQUE abarcador mínimo,
    igual que Kruskal, y los dos dan siempre el mismo costo.
    Devuelve (aristas, costo)."""
    vertices = grafo.vertices()
    if inicio in vertices:                    # 'inicio' va primero; después, el resto
        vertices.remove(inicio)
        vertices.insert(0, inicio)
    en_arbol: Set[int] = set()
    heap: ColaPrioridad[Tuple[int, int]] = ColaPrioridad()
    arbol: List[Arista] = []
    costo = 0.0
    for raiz in vertices:
        if raiz in en_arbol:
            continue
        en_arbol.add(raiz)                    # empieza un árbol nuevo en esta componente
        for v, peso in grafo.vecinos(raiz):
            heap.encolar((raiz, v), peso)
        while not heap.esta_vacia():
            peso, (u, v) = heap.desencolar_con_prioridad()
            if v in en_arbol:
                continue
            en_arbol.add(v)
            arbol.append((u, v, peso))
            costo += peso
            for w, p in grafo.vecinos(v):
                if w not in en_arbol:
                    heap.encolar((v, w), p)
    return arbol, costo
