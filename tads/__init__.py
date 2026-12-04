"""
Paquete de Tipos Abstractos de Datos implementados a mano para el proyecto.

Cada TAD hereda de su clase abstracta (abstractas.py), que fija el contrato.

    Cola           -> cola FIFO con nodos enlazados          (ruta de cada ambulancia)
    Pila           -> pila LIFO con nodos enlazados          (deshacer cortes de calle, DFS)
    Lista          -> lista doblemente enlazada              (registro de eventos)
    ColaPrioridad  -> montículo binario (heap) en arreglo    (llamadas por gravedad, Dijkstra, Prim)
    TablaHash      -> dispersión abierta (encadenamiento)    (registro de incidentes, índice de barrios)
    AVL            -> árbol binario de búsqueda balanceado   (tiempos de respuesta, estadísticas)
    Grafo          -> lista de adyacencia ponderada          (mapa de la ciudad)
"""

from .abstractas import (ArbolBusquedaABS, ColaABS, ColaPrioridadABS, DiccionarioABS, GrafoABS,
                         ListaABS, PilaABS)
from .avl import AVL
from .cola import Cola
from .cola_prioridad import ColaPrioridad, ColaPrioridadLista
from .grafo import Grafo
from .lista import Lista
from .pila import Pila
from .tabla_hash import TablaHash

__all__ = [
    "Cola", "Pila", "Lista", "ColaPrioridad", "ColaPrioridadLista", "TablaHash", "AVL", "Grafo",
    "ColaABS", "PilaABS", "ListaABS", "ColaPrioridadABS", "DiccionarioABS", "ArbolBusquedaABS", "GrafoABS",
]
