"""
CONTRATOS DE LOS TADs (clases abstractas con el módulo abc).

Cada TAD del proyecto hereda de una de estas clases. La clase abstracta dice QUÉ
operaciones tiene el TAD (su especificación); la clase concreta dice CÓMO se
hacen (nodos enlazados, heap en arreglo, hash con encadenamiento, etc.).

Si una implementación se olvida de un método marcado con @abstractmethod,
Python no deja crear objetos de esa clase (TypeError). Así el contrato se cumple
siempre.

Como en el código de la cátedra, el método para mostrar el TAD (__str__) también
es abstracto: cada estructura decide cómo se imprime.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Generic, Iterator, List, Tuple, TypeVar

T = TypeVar("T")


# =============================================================================
# ESTRUCTURAS LINEALES
# =============================================================================
class ColaABS(ABC, Generic[T]):
    """Cola FIFO: el primero que entra es el primero que sale."""

    @abstractmethod
    def encolar(self, dato: T) -> None:
        """Agrega un elemento al final."""

    @abstractmethod
    def desencolar(self) -> T:
        """Quita y devuelve el elemento del frente. Pre: la cola no está vacía."""

    @abstractmethod
    def ver_primero(self) -> T:
        """Devuelve el elemento del frente sin quitarlo. Pre: no vacía."""

    @abstractmethod
    def ver_ultimo(self) -> T:
        """Devuelve el elemento del final sin quitarlo. Pre: no vacía."""

    @abstractmethod
    def esta_vacia(self) -> bool:
        """True si no tiene elementos."""

    @abstractmethod
    def __len__(self) -> int:
        """Cantidad de elementos."""

    @abstractmethod
    def __str__(self) -> str:
        """Representación para mostrar por pantalla."""


class PilaABS(ABC, Generic[T]):
    """Pila LIFO: el último que entra es el primero que sale."""

    @abstractmethod
    def apilar(self, dato: T) -> None:
        """Pone un elemento en la cima."""

    @abstractmethod
    def desapilar(self) -> T:
        """Quita y devuelve la cima. Pre: la pila no está vacía."""

    @abstractmethod
    def cima(self) -> T:
        """Devuelve la cima sin quitarla. Pre: no vacía."""

    @abstractmethod
    def esta_vacia(self) -> bool:
        """True si no tiene elementos."""

    @abstractmethod
    def __len__(self) -> int:
        """Cantidad de elementos."""

    @abstractmethod
    def __str__(self) -> str:
        """Representación para mostrar por pantalla."""


class ListaABS(ABC, Generic[T]):
    """Lista: secuencia con acceso por posición (0 = el primero)."""

    @abstractmethod
    def insertar_al_frente(self, dato: T) -> None:
        """Agrega un elemento al principio."""

    @abstractmethod
    def insertar_al_final(self, dato: T) -> None:
        """Agrega un elemento al final."""

    @abstractmethod
    def insertar_en_posicion(self, dato: T, posicion: int) -> None:
        """Inserta de modo que el dato quede en 'posicion'. Pre: 0 <= posicion <= len."""

    @abstractmethod
    def eliminar_al_frente(self) -> T:
        """Quita y devuelve el primero. Pre: no vacía."""

    @abstractmethod
    def eliminar_al_final(self) -> T:
        """Quita y devuelve el último. Pre: no vacía."""

    @abstractmethod
    def eliminar_en_posicion(self, posicion: int) -> T:
        """Quita y devuelve el de 'posicion'. Pre: 0 <= posicion < len."""

    @abstractmethod
    def obtener(self, posicion: int) -> T:
        """Devuelve (sin quitar) el de 'posicion'. Pre: 0 <= posicion < len."""

    @abstractmethod
    def esta_vacia(self) -> bool:
        """True si no tiene elementos."""

    @abstractmethod
    def __len__(self) -> int:
        """Cantidad de elementos."""

    @abstractmethod
    def __str__(self) -> str:
        """Representación para mostrar por pantalla."""


class ColaPrioridadABS(ABC, Generic[T]):
    """Cola con prioridad: siempre sale el de MENOR valor de prioridad.
    A igual prioridad sale el que llegó antes (estable)."""

    @abstractmethod
    def encolar(self, dato: T, prioridad: Any) -> None:
        """Agrega un dato con su prioridad (cualquier valor comparable)."""

    @abstractmethod
    def desencolar(self) -> T:
        """Quita y devuelve el dato más prioritario. Pre: no vacía."""

    @abstractmethod
    def ver_primero(self) -> T:
        """Devuelve el dato más prioritario sin quitarlo. Pre: no vacía."""

    @abstractmethod
    def esta_vacia(self) -> bool:
        """True si no tiene elementos."""

    @abstractmethod
    def __len__(self) -> int:
        """Cantidad de elementos."""

    @abstractmethod
    def __str__(self) -> str:
        """Representación para mostrar por pantalla."""


# =============================================================================
# DICCIONARIOS (búsqueda por clave)
# =============================================================================
class DiccionarioABS(ABC):
    """Asocia claves con valores. No admite claves repetidas."""

    @abstractmethod
    def insertar(self, clave: Any, valor: Any) -> None:
        """Agrega el par. Si la clave ya estaba, reemplaza el valor."""

    @abstractmethod
    def buscar(self, clave: Any, defecto: Any = None) -> Any:
        """Valor asociado a la clave, o 'defecto' si no está."""

    @abstractmethod
    def eliminar(self, clave: Any) -> bool:
        """Quita la clave. Devuelve True si estaba."""

    @abstractmethod
    def contiene(self, clave: Any) -> bool:
        """True si la clave está."""

    @abstractmethod
    def __len__(self) -> int:
        """Cantidad de pares guardados."""

    @abstractmethod
    def __str__(self) -> str:
        """Representación para mostrar por pantalla."""


class ArbolBusquedaABS(DiccionarioABS):
    """Diccionario que además mantiene las claves ORDENADAS."""

    @abstractmethod
    def minimo(self) -> Any:
        """Menor clave, o None si está vacío."""

    @abstractmethod
    def maximo(self) -> Any:
        """Mayor clave, o None si está vacío."""

    @abstractmethod
    def inorden(self) -> List[Any]:
        """Claves en orden ascendente (izquierda - raíz - derecha)."""

    @abstractmethod
    def preorden(self) -> List[Any]:
        """Claves en preorden (raíz - izquierda - derecha)."""

    @abstractmethod
    def postorden(self) -> List[Any]:
        """Claves en postorden (izquierda - derecha - raíz)."""

    @abstractmethod
    def altura(self) -> int:
        """Altura del árbol (0 si está vacío)."""


# =============================================================================
# GRAFOS
# =============================================================================
class GrafoABS(ABC):
    """Grafo ponderado no dirigido."""

    @abstractmethod
    def agregar_vertice(self, v: int) -> None:
        """Agrega el vértice si no existía."""

    @abstractmethod
    def agregar_arista(self, u: int, v: int, peso: float) -> None:
        """Agrega (o actualiza) la arista u-v con su peso."""

    @abstractmethod
    def vertices(self) -> List[int]:
        """Lista de vértices."""

    @abstractmethod
    def vecinos(self, v: int) -> Iterator[Tuple[int, float]]:
        """Pares (vecino, peso) de las aristas habilitadas que salen de v."""

    @abstractmethod
    def peso(self, u: int, v: int) -> float:
        """Peso de la arista u-v. Pre: la arista existe."""

    @abstractmethod
    def aristas(self, incluir_cortadas: bool = False) -> List[Tuple[int, int, float]]:
        """Lista de (u, v, peso) con u < v."""

    @abstractmethod
    def cantidad_vertices(self) -> int:
        """V."""

    @abstractmethod
    def cantidad_aristas(self, incluir_cortadas: bool = False) -> int:
        """E."""

    @abstractmethod
    def __str__(self) -> str:
        """Representación para mostrar por pantalla."""


__all__ = ["ColaABS", "PilaABS", "ListaABS", "ColaPrioridadABS", "DiccionarioABS",
           "ArbolBusquedaABS", "GrafoABS", "T"]
