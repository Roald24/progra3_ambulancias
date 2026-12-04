"""
TAD ÁRBOL AVL: árbol binario de búsqueda auto-balanceado.

Invariante AVL: en cada nodo, |altura(izq) - altura(der)| <= 1.
Cuando una inserción o una eliminación lo rompe se corrige con rotaciones:
    caso Izq-Izq -> rotación simple a derecha
    caso Der-Der -> rotación simple a izquierda
    caso Izq-Der -> rotación doble (izquierda sobre el hijo, derecha sobre el nodo)
    caso Der-Izq -> rotación doble (derecha sobre el hijo, izquierda sobre el nodo)
Así la altura queda en O(log n) y todas las operaciones también.

Cada nodo guarda además el TAMAÑO de su subárbol, lo que permite obtener el
k-ésimo menor (y por lo tanto la MEDIANA) en O(log n) sin recorrer todo.

Uso en el proyecto: TIEMPOS DE RESPUESTA de las ambulancias.
Clave = (minutos, id_incidente) para que dos tiempos iguales no choquen.
    - insertar / eliminar / buscar   O(log n)
    - mínimo / máximo                O(log n)
    - mediana (k-ésimo)              O(log n)
    - "llegadas que tardaron > X"    O(log n + k)  (búsqueda por rango con poda)
    - recorridos in/pre/postorden    O(n)
"""

from __future__ import annotations

from typing import Any, List, Optional, Tuple

from .abstractas import ArbolBusquedaABS


class _NodoAVL:
    __slots__ = ("clave", "valor", "izq", "der", "altura", "tamanio")

    def __init__(self, clave: Any, valor: Any) -> None:
        self.clave: Any = clave
        self.valor: Any = valor
        self.izq: Optional[_NodoAVL] = None
        self.der: Optional[_NodoAVL] = None
        self.altura: int = 1
        self.tamanio: int = 1


def _altura(nodo: Optional[_NodoAVL]) -> int:
    return nodo.altura if nodo else 0


def _tamanio(nodo: Optional[_NodoAVL]) -> int:
    return nodo.tamanio if nodo else 0


class AVL(ArbolBusquedaABS):
    def __init__(self) -> None:
        self._raiz: Optional[_NodoAVL] = None
        self.rotaciones: int = 0

    # ----------------------------- modificadoras -----------------------------
    def insertar(self, clave: Any, valor: Any = None) -> None:
        self._raiz = self._insertar(self._raiz, clave, valor)

    def _insertar(self, nodo: Optional[_NodoAVL], clave: Any, valor: Any) -> _NodoAVL:
        if nodo is None:
            return _NodoAVL(clave, valor)
        if clave < nodo.clave:
            nodo.izq = self._insertar(nodo.izq, clave, valor)
        elif clave > nodo.clave:
            nodo.der = self._insertar(nodo.der, clave, valor)
        else:                            # clave repetida: se actualiza el valor
            nodo.valor = valor
            return nodo
        self._actualizar(nodo)
        return self._balancear(nodo)

    def eliminar(self, clave: Any) -> bool:
        """Quita la clave y rebalancea el camino de vuelta a la raíz. Devuelve True si estaba."""
        antes = len(self)
        self._raiz = self._eliminar(self._raiz, clave)
        return len(self) < antes

    def _eliminar(self, nodo: Optional[_NodoAVL], clave: Any) -> Optional[_NodoAVL]:
        if nodo is None:                 # no estaba
            return None
        if clave < nodo.clave:
            nodo.izq = self._eliminar(nodo.izq, clave)
        elif clave > nodo.clave:
            nodo.der = self._eliminar(nodo.der, clave)
        else:
            if nodo.izq is None:         # 0 o 1 hijo: lo reemplaza su único hijo (o nada)
                return nodo.der
            if nodo.der is None:
                return nodo.izq
            sucesor = nodo.der           # 2 hijos: se copia el SUCESOR (el menor de la derecha)
            while sucesor.izq is not None:
                sucesor = sucesor.izq
            nodo.clave, nodo.valor = sucesor.clave, sucesor.valor
            nodo.der = self._eliminar(nodo.der, sucesor.clave)   # y se borra el sucesor de abajo
        self._actualizar(nodo)
        return self._balancear(nodo)

    # -------------------------------- balanceo -------------------------------
    @staticmethod
    def _actualizar(nodo: _NodoAVL) -> None:
        nodo.altura = 1 + max(_altura(nodo.izq), _altura(nodo.der))
        nodo.tamanio = 1 + _tamanio(nodo.izq) + _tamanio(nodo.der)

    @staticmethod
    def _factor(nodo: _NodoAVL) -> int:
        return _altura(nodo.izq) - _altura(nodo.der)

    def _rotar_derecha(self, y: _NodoAVL) -> _NodoAVL:
        x = y.izq
        assert x is not None             # solo se rota a derecha si hay hijo izquierdo
        y.izq = x.der
        x.der = y
        self._actualizar(y)
        self._actualizar(x)
        self.rotaciones += 1
        return x

    def _rotar_izquierda(self, x: _NodoAVL) -> _NodoAVL:
        y = x.der
        assert y is not None             # solo se rota a izquierda si hay hijo derecho
        x.der = y.izq
        y.izq = x
        self._actualizar(x)
        self._actualizar(y)
        self.rotaciones += 1
        return y

    def _balancear(self, nodo: _NodoAVL) -> _NodoAVL:
        factor = self._factor(nodo)
        if factor > 1:                               # cargado a la izquierda
            assert nodo.izq is not None
            if self._factor(nodo.izq) < 0:           # caso Izq-Der
                nodo.izq = self._rotar_izquierda(nodo.izq)
            return self._rotar_derecha(nodo)
        if factor < -1:                              # cargado a la derecha
            assert nodo.der is not None
            if self._factor(nodo.der) > 0:           # caso Der-Izq
                nodo.der = self._rotar_derecha(nodo.der)
            return self._rotar_izquierda(nodo)
        return nodo

    # ------------------------------ analizadoras -----------------------------
    def __len__(self) -> int:
        return _tamanio(self._raiz)

    def __str__(self) -> str:
        return f"AVL({len(self)} nodos, altura {self.altura()}, inorden {self.inorden()[:10]}...)"

    __repr__ = __str__

    def esta_vacio(self) -> bool:
        return self._raiz is None

    def altura(self) -> int:
        return _altura(self._raiz)

    def buscar(self, clave: Any, defecto: Any = None) -> Any:
        nodo = self._raiz
        while nodo:
            if clave == nodo.clave:
                return nodo.valor
            nodo = nodo.izq if clave < nodo.clave else nodo.der
        return defecto

    def contiene(self, clave: Any) -> bool:
        nodo = self._raiz
        while nodo:
            if clave == nodo.clave:
                return True
            nodo = nodo.izq if clave < nodo.clave else nodo.der
        return False

    __contains__ = contiene

    def minimo(self) -> Any:
        nodo = self._raiz
        if nodo is None:
            return None
        while nodo.izq:
            nodo = nodo.izq
        return nodo.clave

    def maximo(self) -> Any:
        nodo = self._raiz
        if nodo is None:
            return None
        while nodo.der:
            nodo = nodo.der
        return nodo.clave

    def k_esimo(self, k: int) -> Any:
        """Clave en la posición k (0 = la menor) usando los tamaños. O(log n)."""
        if not 0 <= k < len(self):
            raise IndexError("k fuera de rango")
        nodo = self._raiz
        while nodo:
            izquierda = _tamanio(nodo.izq)
            if k < izquierda:
                nodo = nodo.izq
            elif k == izquierda:
                return nodo.clave
            else:
                k -= izquierda + 1
                nodo = nodo.der
        raise IndexError("k fuera de rango")

    def mediana(self) -> Any:
        """Clave central. Con n PAR hay dos centrales y devuelve la MENOR (mediana inferior):
        las claves pueden ser tuplas, que no se pueden promediar. Para el valor numérico
        se promedian las dos con k_esimo (ver Simulacion.resumen)."""
        if self.esta_vacio():
            return None
        return self.k_esimo((len(self) - 1) // 2)

    def rango(self, desde: Any, hasta: Any) -> List[Tuple[Any, Any]]:
        """Lista de (clave, valor) con desde <= clave <= hasta, en orden. Poda ramas."""
        resultado: List[Tuple[Any, Any]] = []
        self._rango(self._raiz, desde, hasta, resultado)
        return resultado

    def _rango(self, nodo: Optional[_NodoAVL], desde: Any, hasta: Any,
               resultado: List[Tuple[Any, Any]]) -> None:
        if nodo is None:
            return
        if desde < nodo.clave:                       # puede haber claves válidas a la izquierda
            self._rango(nodo.izq, desde, hasta, resultado)
        if desde <= nodo.clave <= hasta:
            resultado.append((nodo.clave, nodo.valor))
        if nodo.clave < hasta:                       # puede haber claves válidas a la derecha
            self._rango(nodo.der, desde, hasta, resultado)

    # ------------------------------- recorridos ------------------------------
    def inorden(self) -> List[Any]:
        """Claves en orden ascendente (izquierda - raíz - derecha)."""
        return self._recorrer("in")

    def preorden(self) -> List[Any]:
        """Raíz - izquierda - derecha: sirve para copiar el árbol con la misma forma."""
        return self._recorrer("pre")

    def postorden(self) -> List[Any]:
        """Izquierda - derecha - raíz: los hijos antes que el padre (ej.: para liberar nodos)."""
        return self._recorrer("post")

    def _recorrer(self, orden: str) -> List[Any]:
        resultado: List[Any] = []

        def visitar(nodo: Optional[_NodoAVL]) -> None:
            if nodo is None:
                return
            if orden == "pre":
                resultado.append(nodo.clave)
            visitar(nodo.izq)
            if orden == "in":
                resultado.append(nodo.clave)
            visitar(nodo.der)
            if orden == "post":
                resultado.append(nodo.clave)

        visitar(self._raiz)
        return resultado

    def nodos_para_dibujar(self, max_niveles: int) -> List[Tuple[int, int, Any, int, bool]]:
        """Recorre los primeros niveles asignando a cada nodo una posición de árbol completo
        (la raíz es (0, 0); los hijos de (nivel, p) son (nivel+1, 2p) y (nivel+1, 2p+1)).
        Devuelve tuplas (nivel, posicion, clave, altura_del_nodo, tiene_descendientes_ocultos)."""
        resultado: List[Tuple[int, int, Any, int, bool]] = []

        def visitar(nodo: Optional[_NodoAVL], nivel: int, posicion: int) -> None:
            if nodo is None:
                return
            ultimo = nivel == max_niveles - 1
            oculto = ultimo and (nodo.izq is not None or nodo.der is not None)
            resultado.append((nivel, posicion, nodo.clave, nodo.altura, oculto))
            if not ultimo:
                visitar(nodo.izq, nivel + 1, 2 * posicion)
                visitar(nodo.der, nivel + 1, 2 * posicion + 1)

        visitar(self._raiz, 0, 0)
        return resultado

    def es_avl_valido(self) -> bool:
        """Verifica orden de búsqueda + balance + alturas + tamaños (para las pruebas)."""
        def verificar(nodo: Optional[_NodoAVL], minimo: Any, maximo: Any) -> Tuple[bool, int, int]:
            if nodo is None:
                return True, 0, 0
            if (minimo is not None and nodo.clave <= minimo) or (maximo is not None and nodo.clave >= maximo):
                return False, 0, 0
            ok_i, h_i, n_i = verificar(nodo.izq, minimo, nodo.clave)
            ok_d, h_d, n_d = verificar(nodo.der, nodo.clave, maximo)
            h, n = 1 + max(h_i, h_d), 1 + n_i + n_d
            ok = ok_i and ok_d and abs(h_i - h_d) <= 1 and h == nodo.altura and n == nodo.tamanio
            return ok, h, n
        return verificar(self._raiz, None, None)[0]
