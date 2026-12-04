"""
TAD PILA (LIFO) con memoria dinámica: nodos enlazados, la cima es el primer nodo.

Usos en el proyecto:
    - HISTORIAL DE CORTES DE CALLE. Cada vez que el operador corta o habilita una
      calle se apila la acción; "Deshacer" desapila la última y la invierte
      (igual que Ctrl+Z en un editor).
    - Recorrido en PROFUNDIDAD (DFS) del grafo: la pila guarda los barrios que
      quedan por explorar (algoritmos.dfs).

Complejidad: apilar O(1), desapilar O(1), cima O(1).
"""

from __future__ import annotations

from typing import Generic, Iterator, Optional

from .abstractas import PilaABS, T


class _Nodo(Generic[T]):
    __slots__ = ("dato", "siguiente")

    def __init__(self, dato: T, siguiente: Optional[_Nodo[T]] = None) -> None:
        self.dato: T = dato
        self.siguiente: Optional[_Nodo[T]] = siguiente


class Pila(PilaABS[T]):
    def __init__(self) -> None:
        self._cima: Optional[_Nodo[T]] = None
        self._tamanio: int = 0

    def apilar(self, dato: T) -> None:
        """Pre: ninguna. Post: dato queda en la cima."""
        self._cima = _Nodo(dato, self._cima)
        self._tamanio += 1

    def desapilar(self) -> T:
        """Quita y devuelve la cima. Pre: la pila no está vacía."""
        if self._cima is None:
            raise IndexError("desapilar de una pila vacía")
        nodo = self._cima
        self._cima = nodo.siguiente
        self._tamanio -= 1
        return nodo.dato

    def cima(self) -> T:
        """Devuelve la cima sin quitarla. Pre: no vacía."""
        if self._cima is None:
            raise IndexError("la pila está vacía")
        return self._cima.dato

    def esta_vacia(self) -> bool:
        return self._cima is None

    def __len__(self) -> int:
        return self._tamanio

    def __iter__(self) -> Iterator[T]:
        """Recorre desde la cima hacia el fondo."""
        actual = self._cima
        while actual is not None:
            yield actual.dato
            actual = actual.siguiente

    def __str__(self) -> str:
        return "Pila(cima -> " + " -> ".join(map(str, self)) + ")"

    __repr__ = __str__
