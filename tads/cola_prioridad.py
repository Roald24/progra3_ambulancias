"""
TAD COLA CON PRIORIDAD implementada como MONTÍCULO BINARIO MÍNIMO (heap) en un arreglo.

Representación (árbol binario completo guardado por niveles en una lista):
    hijo izquierdo de i -> 2*i + 1
    hijo derecho  de i -> 2*i + 2
    padre de i         -> (i - 1) // 2
Invariante: la prioridad de cada nodo es <= que la de sus hijos, así que el
elemento más urgente siempre está en la posición 0.

Desempate: cada elemento guarda un número de orden de llegada. Con prioridades
iguales sale primero el que llegó antes (FIFO): la cola es ESTABLE. En la central
eso significa que dos llamadas de igual gravedad se atienden por orden de llegada.

Uso en el proyecto:
    - Llamadas de emergencia (prioridad = -gravedad: la gravedad 5 sale primero).
    - Dijkstra y Prim (prioridad = distancia acumulada / peso de la arista).

Complejidad:
    encolar        O(log n)  (el nuevo elemento "flota" hacia arriba)
                   mejor caso O(1): si llega con prioridad mayor o igual que su padre, no sube
    desencolar     O(log n)  (el último sube a la raíz y se "hunde")
    ver_primero    O(1)

Las dos clases cumplen el MISMO contrato (ColaPrioridadABS), así que el resto del
programa puede usar cualquiera de las dos. ColaPrioridadLista es la versión ingenua
con lista ordenada (encolar O(n)); existe para compararlas en la pestaña Eficiencia.
"""

from __future__ import annotations

from typing import Any, Callable, List, Tuple

from .abstractas import ColaPrioridadABS, T


class ColaPrioridad(ColaPrioridadABS[T]):
    def __init__(self) -> None:
        self._datos: List[Tuple[Any, int, T]] = []     # (prioridad, orden_llegada, dato)
        self._contador: int = 0

    # ----------------------------- modificadoras -----------------------------
    def encolar(self, dato: T, prioridad: Any) -> None:
        self._datos.append((prioridad, self._contador, dato))
        self._contador += 1
        self._flotar(len(self._datos) - 1)

    def desencolar(self) -> T:
        """Quita y devuelve el dato de menor prioridad. Pre: no vacía."""
        return self.desencolar_con_prioridad()[1]

    def desencolar_con_prioridad(self) -> Tuple[Any, T]:
        """Quita el primero y devuelve (prioridad, dato). Pre: no vacía."""
        if not self._datos:
            raise IndexError("desencolar de una cola de prioridad vacía")
        raiz = self._datos[0]
        ultimo = self._datos.pop()
        if self._datos:                  # el último ocupa la raíz y se hunde
            self._datos[0] = ultimo
            self._hundir(0)
        return raiz[0], raiz[2]

    def eliminar_si(self, condicion: Callable[[T], bool]) -> List[T]:
        """Quita los datos que cumplen la condición y reconstruye el heap. O(n)."""
        quitados = [d for _, _, d in self._datos if condicion(d)]
        self._datos = [t for t in self._datos if not condicion(t[2])]
        for i in range(len(self._datos) // 2 - 1, -1, -1):   # heapify de abajo hacia arriba
            self._hundir(i)
        return quitados

    # ------------------------------ analizadoras -----------------------------
    def ver_primero(self) -> T:
        if not self._datos:
            raise IndexError("la cola de prioridad está vacía")
        return self._datos[0][2]

    def esta_vacia(self) -> bool:
        return not self._datos

    def __len__(self) -> int:
        return len(self._datos)

    def __str__(self) -> str:
        return "Heap[" + ", ".join(f"{p}:{d}" for p, _, d in self._datos) + "]"

    __repr__ = __str__

    def elementos_ordenados(self) -> List[T]:
        """Copia ordenada por prioridad (solo para mostrar en pantalla). O(n log n)."""
        return [d for _, _, d in sorted(self._datos, key=lambda t: (t[0], t[1]))]

    def arreglo_interno(self) -> List[T]:
        """El arreglo tal cual está guardado (orden de heap, no ordenado)."""
        return [d for _, _, d in self._datos]

    def es_heap_valido(self) -> bool:
        n = len(self._datos)
        return all(not self._menor(i, (i - 1) // 2) for i in range(1, n))

    # -------------------------------- internos -------------------------------
    def _menor(self, i: int, j: int) -> bool:
        a, b = self._datos[i], self._datos[j]
        return (a[0], a[1]) < (b[0], b[1])

    def _intercambiar(self, i: int, j: int) -> None:
        self._datos[i], self._datos[j] = self._datos[j], self._datos[i]

    def _flotar(self, i: int) -> None:
        while i > 0:
            padre = (i - 1) // 2
            if self._menor(i, padre):
                self._intercambiar(i, padre)
                i = padre
            else:
                break

    def _hundir(self, i: int) -> None:
        n = len(self._datos)
        while True:
            izq, der, menor = 2 * i + 1, 2 * i + 2, i
            if izq < n and self._menor(izq, menor):
                menor = izq
            if der < n and self._menor(der, menor):
                menor = der
            if menor == i:
                break
            self._intercambiar(i, menor)
            i = menor


class ColaPrioridadLista(ColaPrioridadABS[T]):
    """Versión ingenua: lista mantenida ordenada. encolar O(n), desencolar O(1) (desde el final)."""

    def __init__(self) -> None:
        self._datos: List[Tuple[Tuple[Any, int], T]] = []   # de MAYOR a menor: el primero queda al final
        self._contador: int = 0

    def encolar(self, dato: T, prioridad: Any) -> None:
        clave = (prioridad, self._contador)
        self._contador += 1
        i = 0
        while i < len(self._datos) and self._datos[i][0] > clave:   # búsqueda lineal O(n)
            i += 1
        self._datos.insert(i, (clave, dato))                        # inserción O(n)

    def desencolar(self) -> T:
        if not self._datos:
            raise IndexError("desencolar de una cola de prioridad vacía")
        return self._datos.pop()[1]

    def ver_primero(self) -> T:
        if not self._datos:
            raise IndexError("la cola de prioridad está vacía")
        return self._datos[-1][1]

    def esta_vacia(self) -> bool:
        return not self._datos

    def __len__(self) -> int:
        return len(self._datos)

    def __str__(self) -> str:
        return "ListaOrdenada[" + ", ".join(f"{c[0]}:{d}" for c, d in reversed(self._datos)) + "]"

    __repr__ = __str__
