"""
TAD LISTA DOBLEMENTE ENLAZADA, con puntero al primero y al último.

Cada nodo conoce a su anterior y a su siguiente, así que se puede agregar o
quitar en los DOS extremos en O(1) y recorrer en los dos sentidos.

Uso en el proyecto: el REGISTRO DE EVENTOS de la simulación (simulacion.py).
Se agrega cada evento al final y, cuando hay más de los que se guardan, se
quita el más viejo del frente. La pantalla pide los últimos k eventos
recorriendo desde el final: O(k), sin tocar el resto.
(Con una lista de Python, borrar del principio cuesta O(n) porque corre todo.)

Complejidad:
    insertar_al_frente / insertar_al_final     O(1)
    eliminar_al_frente / eliminar_al_final     O(1)
    obtener / insertar / eliminar en posición  O(n)  (hay que caminar hasta ahí;
                                                      se arranca por el extremo más cercano)
    ultimos(k)                                 O(k)
"""

from __future__ import annotations

from typing import Generic, Iterator, List, Optional

from .abstractas import ListaABS, T


class _NodoDoble(Generic[T]):
    __slots__ = ("dato", "anterior", "siguiente")

    def __init__(self, dato: T) -> None:
        self.dato: T = dato
        self.anterior: Optional[_NodoDoble[T]] = None
        self.siguiente: Optional[_NodoDoble[T]] = None


class Lista(ListaABS[T]):
    def __init__(self) -> None:
        self._primero: Optional[_NodoDoble[T]] = None
        self._ultimo: Optional[_NodoDoble[T]] = None
        self._tamanio: int = 0

    # ----------------------------- modificadoras -----------------------------
    def insertar_al_frente(self, dato: T) -> None:
        nodo = _NodoDoble(dato)
        if self._primero is None:
            self._primero = self._ultimo = nodo
        else:
            nodo.siguiente = self._primero
            self._primero.anterior = nodo
            self._primero = nodo
        self._tamanio += 1

    def insertar_al_final(self, dato: T) -> None:
        nodo = _NodoDoble(dato)
        if self._ultimo is None:
            self._primero = self._ultimo = nodo
        else:
            nodo.anterior = self._ultimo
            self._ultimo.siguiente = nodo
            self._ultimo = nodo
        self._tamanio += 1

    def insertar_en_posicion(self, dato: T, posicion: int) -> None:
        if not 0 <= posicion <= self._tamanio:
            raise IndexError("posición fuera de rango")
        if posicion == 0:
            self.insertar_al_frente(dato)
        elif posicion == self._tamanio:
            self.insertar_al_final(dato)
        else:
            siguiente = self._nodo_en(posicion)
            anterior = siguiente.anterior
            assert anterior is not None      # posicion > 0: siempre hay un nodo antes
            nodo = _NodoDoble(dato)
            nodo.anterior, nodo.siguiente = anterior, siguiente
            anterior.siguiente = nodo
            siguiente.anterior = nodo
            self._tamanio += 1

    def eliminar_al_frente(self) -> T:
        if self._primero is None:
            raise IndexError("eliminar de una lista vacía")
        return self._desenganchar(self._primero)

    def eliminar_al_final(self) -> T:
        if self._ultimo is None:
            raise IndexError("eliminar de una lista vacía")
        return self._desenganchar(self._ultimo)

    def eliminar_en_posicion(self, posicion: int) -> T:
        return self._desenganchar(self._nodo_en(posicion))

    def vaciar(self) -> None:
        self._primero = self._ultimo = None
        self._tamanio = 0

    # ------------------------------ analizadoras -----------------------------
    def obtener(self, posicion: int) -> T:
        return self._nodo_en(posicion).dato

    def esta_vacia(self) -> bool:
        return self._tamanio == 0

    def __len__(self) -> int:
        return self._tamanio

    def __iter__(self) -> Iterator[T]:
        """Recorre del primero al último."""
        actual = self._primero
        while actual is not None:
            yield actual.dato
            actual = actual.siguiente

    def ultimos(self, k: int) -> List[T]:
        """Los últimos k elementos en orden (del más viejo al más nuevo). O(k)."""
        resultado: List[T] = []
        actual = self._ultimo
        while actual is not None and len(resultado) < k:
            resultado.append(actual.dato)
            actual = actual.anterior
        resultado.reverse()
        return resultado

    def __str__(self) -> str:
        return "Lista[" + " <-> ".join(map(str, self)) + "]"

    __repr__ = __str__

    # -------------------------------- internos -------------------------------
    def _nodo_en(self, posicion: int) -> _NodoDoble[T]:
        """Camina hasta la posición desde el extremo más cercano."""
        if not 0 <= posicion < self._tamanio:
            raise IndexError("posición fuera de rango")
        if posicion < self._tamanio // 2:
            nodo, pasos, hacia_adelante = self._primero, posicion, True
        else:
            nodo, pasos, hacia_adelante = self._ultimo, self._tamanio - 1 - posicion, False
        for _ in range(pasos):
            assert nodo is not None
            nodo = nodo.siguiente if hacia_adelante else nodo.anterior
        assert nodo is not None              # la posición es válida: el nodo existe
        return nodo

    def _desenganchar(self, nodo: _NodoDoble[T]) -> T:
        """Saca el nodo uniendo a su anterior con su siguiente. O(1)."""
        if nodo.anterior is None:
            self._primero = nodo.siguiente
        else:
            nodo.anterior.siguiente = nodo.siguiente
        if nodo.siguiente is None:
            self._ultimo = nodo.anterior
        else:
            nodo.siguiente.anterior = nodo.anterior
        self._tamanio -= 1
        return nodo.dato
