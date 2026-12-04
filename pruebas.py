"""
PRUEBAS AUTOMÁTICAS de los TADs, los algoritmos y la simulación.
Ejecutar:  py pruebas.py      (no necesita Ollama ni ventana)

Estrategia: cada algoritmo se contrasta con otro independiente que debe dar lo mismo
(Dijkstra con heap vs Dijkstra con arreglo vs Floyd; Kruskal vs Prim; heap vs sorted();
DFS vs BFS). Los errores encontrados en la auditoría tienen su prueba, para que no vuelvan.
"""

from __future__ import annotations

import itertools
import random
import sys
from typing import Callable, List, Optional, Tuple, Type

from algoritmos import (bfs, calles_criticas, camino_floyd, componentes_conexas, costo_camino, dfs, dijkstra,
                        dijkstra_arreglo, floyd_warshall, kruskal, prim, reconstruir_camino)
from asistente_ia import Asistente
from ciudad import Ciudad
from simulacion import MAX_EVENTOS, Simulacion
from tads import (AVL, Cola, ColaABS, ColaPrioridad, ColaPrioridadABS, ColaPrioridadLista, Grafo, Lista, ListaABS,
                  Pila, PilaABS, TablaHash)
from tads.abstractas import ArbolBusquedaABS, DiccionarioABS, GrafoABS

resultados: List[Tuple[str, Optional[str]]] = []


def prueba(funcion: Callable[[], None]) -> Callable[[], None]:
    try:
        funcion()
        resultados.append((funcion.__name__, None))
    except Exception as error:                 # queremos ver cualquier falla, no cortar
        resultados.append((funcion.__name__, f"{type(error).__name__}: {error}"))
    return funcion


def debe_fallar(funcion: Callable[[], object], excepcion: Type[BaseException] = IndexError) -> None:
    try:
        funcion()
    except excepcion:
        return
    raise AssertionError(f"debía lanzar {excepcion.__name__}")


def grafo_aleatorio(n: int, extra: int, azar: random.Random, conexo: bool = True) -> Grafo:
    g = Grafo()
    for v in range(n):
        g.agregar_vertice(v)
    if conexo:
        for v in range(1, n):                   # árbol aleatorio: garantiza conexo
            g.agregar_arista(v, azar.randrange(v), azar.randint(1, 20))
    for _ in range(extra):
        u, v = azar.sample(range(n), 2)
        g.agregar_arista(u, v, azar.randint(1, 20))
    return g


# =============================================================================
# TADs
# =============================================================================
@prueba
def clases_abstractas_obligan_el_contrato():
    debe_fallar(ColaABS, TypeError)            # una clase abstracta no se puede instanciar

    class ColaIncompleta(ColaABS):             # le falta casi todo
        def encolar(self, dato):
            pass
    debe_fallar(ColaIncompleta, TypeError)

    assert isinstance(Cola(), ColaABS) and isinstance(Pila(), PilaABS) and isinstance(Lista(), ListaABS)
    assert isinstance(ColaPrioridad(), ColaPrioridadABS) and isinstance(ColaPrioridadLista(), ColaPrioridadABS)
    assert isinstance(TablaHash(), DiccionarioABS) and isinstance(AVL(), ArbolBusquedaABS)
    assert isinstance(Grafo(), GrafoABS)


@prueba
def cola_fifo():
    c = Cola()
    for i in range(5):
        c.encolar(i)
    assert list(c) == [0, 1, 2, 3, 4] and c.ver_primero() == 0 and c.ver_ultimo() == 4
    assert [c.desencolar() for _ in range(5)] == [0, 1, 2, 3, 4]
    assert c.esta_vacia()
    c.encolar("x")
    assert c.desencolar() == "x" and len(c) == 0
    debe_fallar(c.desencolar)
    debe_fallar(c.ver_primero)


@prueba
def pila_lifo():
    p = Pila()
    for i in range(5):
        p.apilar(i)
    assert p.cima() == 4 and len(p) == 5 and str(p) == "Pila(cima -> 4 -> 3 -> 2 -> 1 -> 0)"
    assert [p.desapilar() for _ in range(5)] == [4, 3, 2, 1, 0]
    assert p.esta_vacia()
    debe_fallar(p.desapilar)


@prueba
def lista_doblemente_enlazada():
    lista = Lista()
    for i in range(5):
        lista.insertar_al_final(i)              # 0 1 2 3 4
    lista.insertar_al_frente(-1)                # -1 0 1 2 3 4
    lista.insertar_en_posicion(99, 3)           # -1 0 1 99 2 3 4
    assert list(lista) == [-1, 0, 1, 99, 2, 3, 4] and len(lista) == 7
    assert lista.obtener(0) == -1 and lista.obtener(3) == 99 and lista.obtener(6) == 4
    assert lista.ultimos(3) == [2, 3, 4] and lista.ultimos(100) == list(lista)
    assert lista.eliminar_en_posicion(3) == 99
    assert lista.eliminar_al_frente() == -1 and lista.eliminar_al_final() == 4
    assert list(lista) == [0, 1, 2, 3]
    debe_fallar(lambda: lista.obtener(4))
    debe_fallar(lambda: lista.insertar_en_posicion(0, 9))
    while not lista.esta_vacia():
        lista.eliminar_al_final()
    debe_fallar(lista.eliminar_al_frente)
    lista.insertar_al_final("solo")             # se puede volver a usar después de vaciarla
    assert lista.obtener(0) == "solo" and lista.ultimos(1) == ["solo"]


@prueba
def heap_ordena_y_es_estable():
    azar = random.Random(1)
    h = ColaPrioridad()
    datos = [(azar.randint(0, 20), i) for i in range(500)]
    for prioridad, i in datos:
        h.encolar(i, prioridad)
        assert h.es_heap_valido()
    salida = [h.desencolar() for _ in range(len(datos))]
    esperado = [i for _, i in sorted(datos)]    # sorted es estable: a igual prioridad, por orden
    assert salida == esperado


@prueba
def heap_y_lista_coinciden():
    azar = random.Random(2)
    a, b = ColaPrioridad(), ColaPrioridadLista()
    for i in range(300):
        p = azar.randint(0, 9)
        a.encolar(i, p)
        b.encolar(i, p)
    assert a.ver_primero() == b.ver_primero()
    assert [a.desencolar() for _ in range(300)] == [b.desencolar() for _ in range(300)]


@prueba
def heap_eliminar_si():
    h = ColaPrioridad()
    for i in range(50):
        h.encolar(i, i % 7)
    h.eliminar_si(lambda d: d % 2 == 0)
    assert h.es_heap_valido() and len(h) == 25
    assert all(d % 2 == 1 for d in h.arreglo_interno())


@prueba
def tabla_hash_con_rehash():
    t = TablaHash(5)
    for i in range(1000):
        t.insertar(f"INC-{i:04d}", i)
    assert len(t) == 1000 and t.rehashes > 0 and t.factor_carga() <= TablaHash.FACTOR_MAXIMO
    assert all(t.buscar(f"INC-{i:04d}") == i for i in range(1000))
    t.insertar("INC-0001", "nuevo")
    assert t.buscar("INC-0001") == "nuevo" and len(t) == 1000
    assert t.eliminar("INC-0002") and not t.contiene("INC-0002") and len(t) == 999
    assert t.buscar("no existe") is None and not t.eliminar("no existe")


@prueba
def avl_balanceado_y_estadisticas():
    azar = random.Random(3)
    arbol = AVL()
    claves = list(range(2000))
    azar.shuffle(claves)
    for k in claves:
        arbol.insertar(k, str(k))
    assert arbol.es_avl_valido()
    assert arbol.inorden() == sorted(claves)
    assert arbol.altura() <= 1.45 * (len(claves).bit_length()) + 2
    assert arbol.minimo() == 0 and arbol.maximo() == 1999
    assert arbol.mediana() == 999               # n par: la menor de las dos centrales (999 y 1000)
    assert [k for k, _ in arbol.rango(100, 110)] == list(range(100, 111))
    ordenado = AVL()                               # el peor caso de un ABB común
    for k in range(1024):
        ordenado.insertar(k)
    assert ordenado.altura() == 11, ordenado.altura()


@prueba
def avl_eliminar_rebalancea():
    azar = random.Random(4)
    arbol = AVL()
    claves = list(range(1500))
    azar.shuffle(claves)
    for k in claves:
        arbol.insertar(k)
    quitar = claves[:1000]
    for i, k in enumerate(quitar):
        assert arbol.eliminar(k)
        if i % 50 == 0:
            assert arbol.es_avl_valido()        # balance, alturas y tamaños siguen bien
    assert arbol.es_avl_valido() and len(arbol) == 500
    assert arbol.inorden() == sorted(claves[1000:])
    assert not arbol.eliminar(quitar[0]) and quitar[0] not in arbol
    assert arbol.altura() <= 1.45 * (500).bit_length() + 2
    for k in claves[1000:]:                        # vaciarlo del todo
        arbol.eliminar(k)
    assert arbol.esta_vacio() and arbol.minimo() is None


@prueba
def avl_recorridos():
    arbol = AVL()
    for k in [4, 2, 6, 1, 3, 5, 7]:             # sin rotaciones: queda perfecto con raíz 4
        arbol.insertar(k)
    assert arbol.preorden() == [4, 2, 1, 3, 6, 5, 7]
    assert arbol.inorden() == [1, 2, 3, 4, 5, 6, 7]
    assert arbol.postorden() == [1, 3, 2, 5, 7, 6, 4]
    assert arbol.rotaciones == 0


@prueba
def grafo_cuenta_aristas_sin_duplicar():
    g = Grafo()
    g.agregar_arista(0, 1, 5)
    g.agregar_arista(1, 0, 7)                   # la misma calle: actualiza el peso
    g.agregar_arista(1, 2, 3)
    assert g.cantidad_aristas() == 2 and g.peso(0, 1) == 7
    g.cortar(0, 1)
    assert g.cantidad_aristas() == 1 and g.cantidad_aristas(incluir_cortadas=True) == 2
    debe_fallar(lambda: g.cortar(0, 2), KeyError)


# =============================================================================
# ALGORITMOS
# =============================================================================
@prueba
def caminos_minimos_coinciden():
    azar = random.Random(4)
    for _ in range(30):
        g = grafo_aleatorio(40, 60, azar)
        floyd, siguiente = floyd_warshall(g)
        for origen in (0, 7, 39):
            d1, p1 = dijkstra(g, origen)
            d2, _ = dijkstra_arreglo(g, origen)
            for v in g.vertices():
                assert abs(d1[v] - d2[v]) < 1e-9 and abs(d1[v] - floyd[origen][v]) < 1e-9
                camino = reconstruir_camino(p1, origen, v)
                assert camino[0] == origen and camino[-1] == v
                assert abs(costo_camino(g, camino) - d1[v]) < 1e-9
                camino_f = camino_floyd(siguiente, origen, v)
                assert camino_f[0] == origen and camino_f[-1] == v
                assert abs(costo_camino(g, camino_f) - d1[v]) < 1e-9


@prueba
def bfs_menos_aristas():
    g = Grafo()
    g.agregar_arista(0, 1, 1)
    g.agregar_arista(1, 2, 1)
    g.agregar_arista(2, 3, 1)
    g.agregar_arista(0, 3, 10)
    _, previo, niveles = bfs(g, 0)
    assert niveles[3] == 1 and reconstruir_camino(previo, 0, 3) == [0, 3]
    dist, previo = dijkstra(g, 0)
    assert dist[3] == 3 and reconstruir_camino(previo, 0, 3) == [0, 1, 2, 3]


@prueba
def dfs_profundidad_y_componentes():
    g = Grafo()                                 # triángulo 0-1-2, puente 2-3, cola 3-4, y 5 suelto
    for u, v in [(0, 1), (1, 2), (0, 2), (2, 3), (3, 4)]:
        g.agregar_arista(u, v, 1)
    g.agregar_vertice(5)
    orden, previo = dfs(g, 0)
    assert orden == [0, 1, 2, 3, 4]             # baja por 0-1-2-3-4 antes de volver
    assert reconstruir_camino(previo, 0, 4) == [0, 1, 2, 3, 4]
    assert sorted(map(sorted, componentes_conexas(g))) == [[0, 1, 2, 3, 4], [5]]
    assert sorted((u, v) for u, v, _ in calles_criticas(g)) == [(2, 3), (3, 4)]
    azar = random.Random(6)
    for _ in range(20):                         # DFS y BFS alcanzan los mismos vértices
        h = grafo_aleatorio(60, 10, azar, conexo=False)
        assert set(dfs(h, 0)[0]) == set(bfs(h, 0)[2])


@prueba
def calles_criticas_del_mapa():
    sim = Simulacion(Ciudad(), semilla=1)
    componentes, criticas = sim.conectividad()
    assert len(componentes) == 1 and criticas == []     # intacto: conectado y sin puentes
    g = sim.grafo
    v = next(v for v in g.vertices() if g.grado(v) == 2)  # un barrio con solo 2 calles
    (a, _), (b, _) = list(g.vecinos(v))
    sim.alternar_calle(v, a)                              # le cortamos una...
    _, criticas = sim.conectividad()
    assert (min(v, b), max(v, b)) in [(x, y) for x, y, _ in criticas]   # ...y la otra se vuelve crítica
    for x, y, _ in criticas:                              # cortar cualquier crítica parte el mapa
        sim.alternar_calle(x, y)
        assert len(componentes_conexas(g)) == 2
        sim.deshacer()
    sim.deshacer()
    pm = sim.ciudad.indice["Puerto Madero"]
    for w, _ in list(sim.grafo.vecinos(pm)):
        sim.alternar_calle(pm, w)
    componentes, _ = sim.conectividad()
    assert len(componentes) == 2 and componentes[1] == [pm]


@prueba
def kruskal_y_prim_mismo_costo():
    azar = random.Random(5)
    for _ in range(30):
        g = grafo_aleatorio(50, 80, azar)
        (ak, ck), (ap, cp) = kruskal(g), prim(g, 0)
        assert len(ak) == len(ap) == 49 and abs(ck - cp) < 1e-9
    for _ in range(30):                         # grafos NO conexos: los dos arman el mismo bosque
        g = grafo_aleatorio(50, 40, azar, conexo=False)
        (ak, ck), (ap, cp) = kruskal(g), prim(g, 0)
        bosque = 50 - len(componentes_conexas(g))
        assert len(ak) == len(ap) == bosque and abs(ck - cp) < 1e-9


@prueba
def prim_con_nunez_aislado():
    """Error de la auditoría: Prim arrancaba siempre en el vértice 0 (Núñez) y si
    estaba aislado devolvía 0 tramos."""
    sim = Simulacion(Ciudad(), semilla=1)
    for w, _ in list(sim.grafo.vecinos(0)):
        sim.alternar_calle(0, w)
    (ak, ck), (ap, cp), _ = sim.red_minima()
    assert len(ak) == len(ap) == 35 and abs(ck - cp) < 1e-9, (len(ak), len(ap), ck, cp)


# =============================================================================
# MAPA Y SIMULACIÓN
# =============================================================================
@prueba
def mapa_conexo_y_plano():
    ciudad = Ciudad()
    _, _, niveles = bfs(ciudad.grafo, 0)
    assert len(niveles) == ciudad.grafo.cantidad_vertices()          # conexo

    def orientacion(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def se_cruzan(p1, p2, p3, p4):
        return (orientacion(p1, p2, p3) * orientacion(p1, p2, p4) < 0
                and orientacion(p3, p4, p1) * orientacion(p3, p4, p2) < 0)

    pts = ciudad.coordenadas
    for (a, b, _), (c, d, _) in itertools.combinations(ciudad.grafo.aristas(True), 2):
        if len({a, b, c, d}) == 4:                                    # calles sin barrio en común
            assert not se_cruzan(pts[a], pts[b], pts[c], pts[d]), (ciudad.nombre(a), ciudad.nombre(b))


@prueba
def cortes_de_calle_y_deshacer():
    sim = Simulacion(Ciudad(), semilla=1)
    g = sim.grafo
    u, v, _ = g.aristas()[0]
    antes = g.cantidad_aristas()
    sim.alternar_calle(u, v)
    assert g.esta_cortada(u, v) and g.cantidad_aristas() == antes - 1
    assert all(w != v for w, _ in g.vecinos(u))
    assert sim.acciones.cima() == ("cortar", u, v)
    sim.deshacer()
    assert not g.esta_cortada(u, v) and g.cantidad_aristas() == antes
    assert sim.deshacer() is None


@prueba
def simulacion_completa_sin_errores():
    sim = Simulacion(Ciudad(), semilla=7)
    sim.llamadas_por_hora = 12
    for paso in range(int(8 * 60 / 0.2)):       # 8 horas simuladas en pasos de 0.2 min
        sim.avanzar(0.2)
        if paso == 600:                           # cortamos varias calles en el medio
            for u, v, _ in sim.grafo.aristas()[:6]:
                sim.alternar_calle(u, v)
        if paso == 1200:
            while sim.deshacer():
                pass
    sim.llamadas_por_hora = 0
    for _ in range(3000):                         # dejamos que terminen lo pendiente
        sim.avanzar(0.2)
    r = sim.resumen()
    assert r["llamadas"] > 50, r
    assert r["en_cola"] == 0 and r["cerradas"] == r["llamadas"], r
    assert sim.tiempos_respuesta.es_avl_valido()
    assert all(a.estado == "LIBRE" for a in sim.ambulancias)


@prueba
def barrio_aislado_espera_y_se_recupera():
    sim = Simulacion(Ciudad(), semilla=2)
    v = sim.ciudad.indice["La Boca"]
    for w in [w for w, _ in sim.grafo.vecinos(v)]:
        sim.alternar_calle(v, w)
    inc = sim.nueva_llamada(v, 5)
    for _ in range(50):
        sim.avanzar(0.2)
    assert inc.estado == "SIN ACCESO"
    sim.deshacer()                              # se habilita una calle
    for _ in range(400):
        sim.avanzar(0.2)
    assert inc.estado == "CERRADO", inc.estado


@prueba
def registro_de_eventos_acotado():
    sim = Simulacion(Ciudad(), semilla=1)
    for i in range(MAX_EVENTOS + 120):
        sim._log(f"evento {i}")
    assert len(sim.eventos) == MAX_EVENTOS and sim.total_eventos >= MAX_EVENTOS + 120
    assert sim.eventos.ultimos(1)[0].endswith(f"evento {MAX_EVENTOS + 119}")


@prueba
def mediana_real_con_n_par():
    sim = Simulacion(Ciudad(), semilla=1)
    for numero, minutos in enumerate([4.0, 1.0, 3.0, 2.0], start=1):
        sim.tiempos_respuesta.insertar((minutos, numero), None)
    assert sim.mediana_respuesta() == 2.5                  # promedio de 2 y 3
    sim.tiempos_respuesta.insertar((10.0, 5), None)
    assert sim.mediana_respuesta() == 3.0                  # n impar: la del medio


@prueba
def prioridad_en_la_cola_de_llamadas():
    sim = Simulacion(Ciudad(), semilla=3)
    for amb in sim.ambulancias:                   # todas ocupadas: nada sale de la cola
        amb.estado = "ATENDIENDO"
        amb.t_restante = 999
    sim.nueva_llamada(0, 2)
    sim.nueva_llamada(1, 5)
    sim.nueva_llamada(2, 2)
    sim.nueva_llamada(3, 5)
    orden = [inc.id for inc in sim.cola_llamadas.elementos_ordenados()]
    assert orden == ["INC-0002", "INC-0004", "INC-0001", "INC-0003"], orden


@prueba
def nueva_base_mejora_cobertura():
    sim = Simulacion(Ciudad(), semilla=1)
    candidato, peor_antes, peor_despues, _, _ = sim.mejor_nueva_base()
    assert candidato is not None and candidato not in sim.bases and peor_despues <= peor_antes


# =============================================================================
# ASISTENTE (plan B con regex; no necesita Ollama)
# =============================================================================
def _verificar_triage(casos: List[Tuple[str, Optional[str], int]]) -> None:
    a = Asistente(Ciudad())
    for texto, barrio, gravedad in casos:
        r = a.interpretar(texto, usar_ia=False)
        obtenido = a.ciudad.nombre(r["barrio"]) if r["barrio"] is not None else None
        assert obtenido == barrio and r["gravedad"] == gravedad, (texto, obtenido, r["gravedad"], r["motivo"])


@prueba
def regex_de_triage():
    _verificar_triage([
        ("Incendio frente a la Bombonera, hay gente atrapada", "La Boca", 5),
        ("Se desmayó una señora en Plaza Flores", "Flores", 3),
        ("Choque en Cabildo, dos heridos", "Belgrano", 5),
        ("Mi abuelo tiene fiebre, estamos en Villa Urquiza", "Villa Urquiza", 2),
        ("Un nene con un raspón leve en Núñez", "Núñez", 1),
        ("Herido en La Boca", "La Boca", 4),
        ("Choque cerca de la estación Retiro", "Retiro", 4),
    ])


@prueba
def regex_no_confunde_palabras_comunes_con_barrios():
    """Errores de la auditoría: 'boca', 'once' y 'retiro' mandaban la ambulancia a otro barrio."""
    _verificar_triage([
        ("Se golpeó la boca, estamos en Flores", "Flores", 3),
        ("A las once hubo un choque en Palermo", "Palermo", 4),
        ("Le sangra mucho la boca a mi hijo, estamos en Caballito", "Caballito", 4),
        ("Me retiro del trabajo y encontré a un hombre desmayado en Boedo", "Boedo", 3),
        ("Me duele la boca", None, 2),
    ])


@prueba
def regex_entiende_negaciones_y_paro_de_transporte():
    _verificar_triage([
        ("No hay heridos, solo un susto en Palermo", "Palermo", 2),
        ("No está inconsciente, solo se torció el tobillo en Recoleta", "Recoleta", 2),
        ("No hay heridos graves en Liniers", "Liniers", 2),
        ("Hay paro de colectivos y una señora se mareó en Almagro", "Almagro", 2),
        ("A mi papá le dio un paro cardíaco en Núñez", "Núñez", 5),
        ("Le dio un paro, no respira, estamos en Once", "Balvanera", 5),
    ])


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")    # tildes en cualquier consola
    fallas = 0
    for nombre, error in resultados:
        estado = "OK   " if error is None else "FALLA"
        print(f"  [{estado}] {nombre}" + (f"  -> {error}" if error else ""))
        fallas += error is not None
    print(f"\n{len(resultados) - fallas}/{len(resultados)} pruebas correctas")
    sys.exit(1 if fallas else 0)
