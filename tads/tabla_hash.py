"""
TAD TABLA HASH con DISPERSIÓN ABIERTA (encadenamiento separado).

    - Arreglo de "cubetas"; cada cubeta es una lista de pares [clave, valor].
    - Función de dispersión propia (polinómica, base 31, como la de Java para String):
          h(c0 c1 ... ck) = c0*31^k + c1*31^(k-1) + ... + ck   (mod 2^32)
      y el índice es h mod capacidad. La capacidad siempre es un número primo
      para repartir mejor las claves.
    - Factor de carga (densidad de empaquetamiento) = elementos / cubetas.
      Si supera 0.75 la tabla se EXPANDE al primo siguiente al doble y se
      re-dispersan todas las claves (rehash).

Uso en el proyecto:
    - Registro de incidentes: "INC-0042" -> Incidente   (búsqueda O(1) promedio)
    - Índice de barrios para la IA/regex: "villa urquiza" -> número de vértice

Complejidad promedio: insertar / buscar / eliminar O(1 + factor de carga) = O(1).
Peor caso (todas las claves en la misma cubeta): O(n).
"""

from __future__ import annotations

from typing import Any, List, Tuple

from .abstractas import DiccionarioABS


def _es_primo(n: int) -> bool:
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def _siguiente_primo(n: int) -> int:
    while not _es_primo(n):
        n += 1
    return n


class TablaHash(DiccionarioABS):
    FACTOR_MAXIMO = 0.75

    def __init__(self, capacidad: int = 11) -> None:
        self._capacidad: int = _siguiente_primo(max(3, capacidad))
        self._cubetas: List[List[List[Any]]] = [[] for _ in range(self._capacidad)]
        self._tamanio: int = 0
        self.rehashes: int = 0

    # ---------------------------- función de hash ----------------------------
    @staticmethod
    def dispersar(clave: Any) -> int:
        h = 0
        for caracter in str(clave):
            h = (h * 31 + ord(caracter)) & 0xFFFFFFFF
        return h

    def indice(self, clave: Any) -> int:
        """Número de cubeta donde va (o iría) la clave."""
        return self.dispersar(clave) % self._capacidad

    # ----------------------------- modificadoras -----------------------------
    def insertar(self, clave: Any, valor: Any) -> None:
        cubeta = self._cubetas[self.indice(clave)]
        for par in cubeta:
            if par[0] == clave:          # clave existente: se reemplaza el valor
                par[1] = valor
                return
        cubeta.append([clave, valor])
        self._tamanio += 1
        if self.factor_carga() > self.FACTOR_MAXIMO:
            self._expandir()

    def eliminar(self, clave: Any) -> bool:
        """Quita la clave. Devuelve True si estaba."""
        cubeta = self._cubetas[self.indice(clave)]
        for i, par in enumerate(cubeta):
            if par[0] == clave:
                cubeta.pop(i)
                self._tamanio -= 1
                return True
        return False

    def _expandir(self) -> None:
        viejas = self._cubetas
        self._capacidad = _siguiente_primo(2 * self._capacidad)
        self._cubetas = [[] for _ in range(self._capacidad)]
        for cubeta in viejas:
            for clave, valor in cubeta:
                self._cubetas[self.indice(clave)].append([clave, valor])
        self.rehashes += 1

    # ------------------------------ analizadoras -----------------------------
    def buscar(self, clave: Any, defecto: Any = None) -> Any:
        for par in self._cubetas[self.indice(clave)]:
            if par[0] == clave:
                return par[1]
        return defecto

    def contiene(self, clave: Any) -> bool:
        return any(par[0] == clave for par in self._cubetas[self.indice(clave)])

    __contains__ = contiene

    def __len__(self) -> int:
        return self._tamanio

    def __str__(self) -> str:
        return (f"TablaHash({self._tamanio} elementos en {self._capacidad} cubetas, "
                f"carga {self.factor_carga():.2f})")

    __repr__ = __str__

    def capacidad(self) -> int:
        return self._capacidad

    def factor_carga(self) -> float:
        return self._tamanio / self._capacidad

    def colisiones(self) -> int:
        """Cantidad de elementos que comparten cubeta con otro anterior."""
        return sum(len(c) - 1 for c in self._cubetas if len(c) > 1)

    def cubeta_mas_larga(self) -> int:
        return max((len(c) for c in self._cubetas), default=0)

    def claves(self) -> List[Any]:
        return [clave for cubeta in self._cubetas for clave, _ in cubeta]

    def valores(self) -> List[Any]:
        return [valor for cubeta in self._cubetas for _, valor in cubeta]

    def items(self) -> List[Tuple[Any, Any]]:
        return [(clave, valor) for cubeta in self._cubetas for clave, valor in cubeta]
