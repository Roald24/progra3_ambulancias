"""
TAD COLA (FIFO) con memoria dinámica: nodos enlazados con puntero al frente y al final.

Uso en el proyecto: la RUTA de cada ambulancia. Dijkstra devuelve el camino
[barrio1, barrio2, ...] y se encola entero; la ambulancia va desencolando el
próximo barrio a medida que avanza (primero en entrar, primero en salir).

Complejidad:
    encolar      O(1)  (gracias al puntero al final, no hay que recorrer)
    desencolar   O(1)
    ver_primero  O(1)
    ver_ultimo   O(1)
    vaciar       O(1)
"""

from __future__ import annotations

from typing import Generic, Iterator, Optional

from .abstractas import ColaABS, T


class _Nodo(Generic[T]):
    __slots__ = ("dato", "siguiente")

    def __init__(self, dato: T) -> None:
        self.dato: T = dato
        self.siguiente: Optional[_Nodo[T]] = None


class Cola(ColaABS[T]):
    def __init__(self) -> None:
        self._frente: Optional[_Nodo[T]] = None
        self._final: Optional[_Nodo[T]] = None
        self._tamanio: int = 0

    # ----------------------------- modificadoras -----------------------------
    def encolar(self, dato: T) -> None:
        """Agrega un elemento al final. Pre: ninguna. Post: tamaño + 1."""
        nodo = _Nodo(dato)
        if self._final is None:          # cola vacía: el nuevo es frente y final
            self._frente = nodo
        else:
            self._final.siguiente = nodo
        self._final = nodo
        self._tamanio += 1

    def desencolar(self) -> T:
        """Quita y devuelve el elemento del frente. Pre: la cola no está vacía."""
        if self._frente is None:
            raise IndexError("desencolar de una cola vacía")
        nodo = self._frente
        self._frente = nodo.siguiente
        if self._frente is None:         # quedó vacía: el final también se anula
            self._final = None
        self._tamanio -= 1
        return nodo.dato

    def vaciar(self) -> None:
        self._frente = None
        self._final = None
        self._tamanio = 0

    # ------------------------------ analizadoras -----------------------------
    def ver_primero(self) -> T:
        """Devuelve (sin quitar) el elemento del frente. Pre: no vacía."""
        if self._frente is None:
            raise IndexError("la cola está vacía")
        return self._frente.dato

    def ver_ultimo(self) -> T:
        """Devuelve (sin quitar) el elemento del final. Pre: no vacía."""
        if self._final is None:
            raise IndexError("la cola está vacía")
        return self._final.dato

    def esta_vacia(self) -> bool:
        return self._tamanio == 0

    def __len__(self) -> int:
        return self._tamanio

    def __iter__(self) -> Iterator[T]:
        """Recorre del frente al final sin modificar la cola."""
        actual = self._frente
        while actual is not None:
            yield actual.dato
            actual = actual.siguiente

    def __str__(self) -> str:
        return "Cola(frente -> " + " -> ".join(map(str, self)) + ")"

    __repr__ = __str__
