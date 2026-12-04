"""
MOTOR DE LA SIMULACIÓN: llamadas, despacho de ambulancias y análisis del mapa.

Ciclo de vida de una llamada (incidente):
    EN ESPERA  -> está en la COLA DE PRIORIDAD (sale primero la más grave; a igual
                  gravedad, la que llegó antes)
    ASIGNADO   -> Dijkstra desde el incidente elige la ambulancia libre más cercana
    ATENDIENDO -> la ambulancia llegó; se registra el tiempo de respuesta en el AVL
    TRASLADO   -> (gravedad >= 3) Dijkstra elige el hospital más cercano
    CERRADO    -> paciente entregado o atendido en el lugar

Ciclo de una ambulancia: LIBRE -> EN CAMINO -> ATENDIENDO -> TRASLADO -> VOLVIENDO -> LIBRE
(una ambulancia que VUELVE a la base también puede ser despachada).
"""

from __future__ import annotations

import random
from typing import Any, Dict, Iterable, List, Optional, Tuple

from algoritmos import (INF, Arista, Camino, bfs, calles_criticas, componentes_conexas, costo_camino,
                        dijkstra, floyd_warshall, kruskal, prim, reconstruir_camino)
from ciudad import Ciudad
from tads import AVL, Cola, ColaPrioridad, Grafo, Lista, Pila, TablaHash

GRAVEDADES = {1: "Leve", 2: "Moderada", 3: "Seria", 4: "Grave", 5: "Crítica"}

DESCRIPCIONES = {
    1: ["Corte menor en una mano", "Mareo leve", "Esguince de tobillo", "Raspones por una caída en bici"],
    2: ["Dolor abdominal", "Caída sin pérdida de conocimiento", "Fiebre alta en un adulto mayor", "Vómitos persistentes"],
    3: ["Desmayo en la vía pública", "Dolor de pecho", "Crisis asmática", "Golpe en la cabeza"],
    4: ["Choque entre dos autos con heridos", "Peatón atropellado", "Quemaduras en una cocina", "Fractura expuesta"],
    5: ["Paro cardiorrespiratorio", "Herido de arma blanca", "Incendio con personas atrapadas", "Persona inconsciente que no respira"],
}

PESOS_GRAVEDAD = [30, 30, 20, 12, 8]        # probabilidad relativa de cada gravedad (1..5)

LIBRE, EN_CAMINO, ATENDIENDO, TRASLADO, VOLVIENDO = "LIBRE", "EN CAMINO", "ATENDIENDO", "TRASLADO", "VOLVIENDO"
HORA_INICIO = 8 * 60                         # la simulación arranca a las 08:00
MAX_EVENTOS = 500                            # el registro guarda los últimos 500 eventos

Accion = Tuple[str, int, int]                # ("cortar" | "habilitar", u, v)


def formato_hora(minutos: float) -> str:
    total = int(HORA_INICIO + minutos) % (24 * 60)
    return f"{total // 60:02d}:{total % 60:02d}"


class Incidente:
    def __init__(self, numero: int, barrio: int, gravedad: int, descripcion: str, t_llamada: float,
                 origen: str = "Manual") -> None:
        self.numero = numero
        self.id = f"INC-{numero:04d}"
        self.barrio = barrio
        self.gravedad = gravedad
        self.descripcion = descripcion
        self.t_llamada = t_llamada
        self.origen = origen                 # "Aleatoria", "Clic en el mapa", "IA", "Regex"...
        self.t_llegada: Optional[float] = None
        self.t_cierre: Optional[float] = None
        self.ambulancia: Optional[str] = None
        self.hospital: Optional[int] = None
        self.estado = "EN ESPERA"

    def prioridad(self) -> Tuple[int, int]:
        """Menor = más urgente: primero la gravedad (negada), después el orden de llegada."""
        return (-self.gravedad, self.numero)

    def tiempo_respuesta(self) -> Optional[float]:
        return None if self.t_llegada is None else self.t_llegada - self.t_llamada

    def __str__(self) -> str:
        return f"{self.id}(g{self.gravedad})"


class Ambulancia:
    def __init__(self, ident: str, base: int) -> None:
        self.id = ident
        self.base = base
        self.nodo = base                     # último barrio por el que pasó
        self.siguiente: Optional[int] = None # barrio hacia el que va (None = detenida en 'nodo')
        self.progreso = 0.0                  # fracción recorrida de la calle nodo -> siguiente
        self.ruta: Cola[int] = Cola()        # barrios que le faltan recorrer (TAD Cola)
        self.camino: Camino = []             # camino completo, solo para dibujarlo
        self.destino: Optional[int] = None
        self.estado = LIBRE
        self.incidente: Optional[Incidente] = None
        self.t_restante = 0.0
        self.bloqueada = False

    def disponible(self) -> bool:
        return self.estado in (LIBRE, VOLVIENDO)

    def origen_logico(self) -> int:
        """Desde dónde se planifica: si está en medio de una calle, termina esa calle primero."""
        return self.siguiente if self.siguiente is not None else self.nodo

    def extra_en_calle(self, grafo: Grafo) -> float:
        if self.siguiente is None:
            return 0.0
        return (1 - self.progreso) * grafo.peso(self.nodo, self.siguiente)


class Simulacion:
    def __init__(self, ciudad: Ciudad, semilla: Optional[int] = None) -> None:
        self.ciudad = ciudad
        self.grafo = ciudad.grafo
        self.azar = random.Random(semilla)
        self.tiempo = 0.0
        self.llamadas_por_hora = 0.0
        self.cola_llamadas: ColaPrioridad[Incidente] = ColaPrioridad()   # TAD Cola con prioridad (heap)
        self.registro = TablaHash()                                      # TAD Tabla hash: id -> Incidente
        self.tiempos_respuesta = AVL()                                   # TAD AVL: (minutos, n°) -> Incidente
        self.acciones: Pila[Accion] = Pila()                             # TAD Pila: historial de cortes
        self.eventos: Lista[str] = Lista()                               # TAD Lista: registro de eventos
        self.total_eventos = 0
        self.numero = 0
        self.ambulancias: List[Ambulancia] = []
        self.bases: Dict[int, int] = dict(ciudad.bases)
        for base, cantidad in ciudad.bases.items():
            for _ in range(cantidad):
                self._crear_ambulancia(base)

    # =========================================================================
    # LLAMADAS
    # =========================================================================
    def nueva_llamada(self, barrio: int, gravedad: int, descripcion: Optional[str] = None,
                      origen: str = "Manual") -> Incidente:
        gravedad = max(1, min(5, int(gravedad)))
        if not descripcion:
            descripcion = self.azar.choice(DESCRIPCIONES[gravedad])
        self.numero += 1
        inc = Incidente(self.numero, barrio, gravedad, descripcion, self.tiempo, origen)
        self.registro.insertar(inc.id, inc)
        self.cola_llamadas.encolar(inc, inc.prioridad())
        self._log(f"📞 {inc.id} {GRAVEDADES[gravedad].upper()} en {self.ciudad.nombre(barrio)}: {descripcion}")
        return inc

    def llamada_aleatoria(self, origen: str = "Aleatoria") -> Incidente:
        barrio = self.azar.randrange(self.grafo.cantidad_vertices())
        gravedad = self.azar.choices([1, 2, 3, 4, 5], weights=PESOS_GRAVEDAD)[0]
        return self.nueva_llamada(barrio, gravedad, origen=origen)

    # =========================================================================
    # AVANCE DEL TIEMPO
    # =========================================================================
    def avanzar(self, dt: float) -> None:
        """Avanza la simulación dt minutos."""
        self.tiempo += dt
        if self.llamadas_por_hora > 0 and self.azar.random() < self.llamadas_por_hora / 60 * dt:
            self.llamada_aleatoria()
        self._despachar()
        for amb in self.ambulancias:
            if amb.estado == ATENDIENDO:
                amb.t_restante -= dt
                if amb.t_restante <= 0:
                    self._terminar_atencion(amb)
            elif amb.estado in (EN_CAMINO, TRASLADO, VOLVIENDO):
                self._mover(amb, dt)

    def _despachar(self) -> None:
        if self.cola_llamadas.esta_vacia() or not any(a.disponible() for a in self.ambulancias):
            return
        sin_acceso: List[Incidente] = []
        while not self.cola_llamadas.esta_vacia():
            libres = [a for a in self.ambulancias if a.disponible()]
            if not libres:
                break
            inc = self.cola_llamadas.desencolar()
            # Un solo Dijkstra DESDE el incidente da la distancia a todas las ambulancias
            # (el grafo es no dirigido, así que ida y vuelta cuestan lo mismo).
            dist, previo = dijkstra(self.grafo, inc.barrio)
            mejor: Optional[Ambulancia] = None
            mejor_t = INF
            for amb in libres:
                t = dist[amb.origen_logico()] + amb.extra_en_calle(self.grafo)
                if t < mejor_t:
                    mejor, mejor_t = amb, t
            if mejor is None:                       # ninguna ambulancia libre puede llegar
                if inc.estado != "SIN ACCESO":
                    self._log(f"⛔ {inc.id}: {self.ciudad.nombre(inc.barrio)} quedó aislado por cortes. Queda en espera.")
                inc.estado = "SIN ACCESO"
                sin_acceso.append(inc)
                continue
            camino = reconstruir_camino(previo, inc.barrio, mejor.origen_logico())
            camino.reverse()                        # de la ambulancia hacia el incidente
            mejor.estado = EN_CAMINO
            mejor.incidente = inc
            inc.ambulancia = mejor.id
            inc.estado = "ASIGNADO"
            self._asignar_ruta(mejor, camino, inc.barrio)
            espera = self.tiempo - inc.t_llamada
            self._log(f"🚑 {mejor.id} sale hacia {inc.id} ({self.ciudad.nombre(inc.barrio)}), "
                      f"ETA {mejor_t:.1f} min · esperó {espera:.1f} min en cola")
        for inc in sin_acceso:
            self.cola_llamadas.encolar(inc, inc.prioridad())

    # =========================================================================
    # MOVIMIENTO
    # =========================================================================
    def _asignar_ruta(self, amb: Ambulancia, camino: Camino, destino: int) -> None:
        amb.ruta.vaciar()
        for v in camino[1:]:
            amb.ruta.encolar(v)
        amb.destino = destino
        amb.bloqueada = False
        amb.camino = ([amb.nodo] if amb.siguiente is not None else []) + camino

    def _mover(self, amb: Ambulancia, dt: float) -> None:
        restante = dt
        while restante > 1e-9:
            if amb.siguiente is None:
                if amb.ruta.esta_vacia():
                    if amb.nodo == amb.destino:
                        self._llego(amb)
                    else:                           # se quedó sin camino (calle cortada)
                        self._replanificar_ambulancia(amb)
                    return
                amb.siguiente = amb.ruta.desencolar()
                amb.progreso = 0.0
                if amb.camino and amb.camino[0] != amb.nodo:
                    amb.camino = amb.camino[1:]
            peso = max(self.grafo.peso(amb.nodo, amb.siguiente), 1e-6)
            falta = (1 - amb.progreso) * peso
            if restante >= falta:
                restante -= falta
                amb.nodo, amb.siguiente, amb.progreso = amb.siguiente, None, 0.0
                if amb.camino and amb.camino[0] != amb.nodo:
                    amb.camino = amb.camino[1:]
            else:
                amb.progreso += restante / peso
                restante = 0
        if amb.siguiente is None and amb.ruta.esta_vacia() and amb.nodo == amb.destino:
            self._llego(amb)

    def _llego(self, amb: Ambulancia) -> None:
        inc = amb.incidente
        amb.camino = []
        if amb.estado == EN_CAMINO and inc is not None:
            inc.t_llegada = self.tiempo
            respuesta = self.tiempo - inc.t_llamada
            self.tiempos_respuesta.insertar((round(respuesta, 2), inc.numero), inc)
            inc.estado = "ATENDIENDO"
            amb.estado = ATENDIENDO
            amb.t_restante = 2 + inc.gravedad
            amb.destino = None
            self._log(f"✅ {amb.id} llegó a {inc.id} en {respuesta:.1f} min")
        elif amb.estado == TRASLADO and inc is not None:
            inc.estado = "CERRADO"
            inc.t_cierre = self.tiempo
            amb.incidente = None
            self._log(f"🏥 {amb.id} entregó al paciente de {inc.id} en el Hospital {self.ciudad.nombre(amb.nodo)}")
            self._volver_a_base(amb)
        elif amb.estado == VOLVIENDO:
            amb.estado = LIBRE
            amb.destino = None
            self._log(f"🅱 {amb.id} disponible en su base ({self.ciudad.nombre(amb.base)})")

    def _terminar_atencion(self, amb: Ambulancia) -> None:
        inc = amb.incidente
        assert inc is not None                      # solo se atiende si hay un incidente asignado
        if inc.gravedad <= 2:                       # se resuelve en el lugar
            inc.estado = "CERRADO"
            inc.t_cierre = self.tiempo
            amb.incidente = None
            self._log(f"🩹 {inc.id} resuelto en el lugar, sin traslado")
            self._volver_a_base(amb)
            return
        dist, previo = dijkstra(self.grafo, amb.nodo)
        hospital = min(self.ciudad.hospitales, key=lambda h: dist[h])
        if dist[hospital] == INF:
            amb.t_restante = 1.0                    # sin acceso a ningún hospital: reintenta en 1 min
            return
        inc.estado = "TRASLADO"
        inc.hospital = hospital
        amb.estado = TRASLADO
        self._asignar_ruta(amb, reconstruir_camino(previo, amb.nodo, hospital), hospital)
        self._log(f"➡ {amb.id} traslada {inc.id} al Hospital {self.ciudad.nombre(hospital)} ({dist[hospital]:.1f} min)")

    def _volver_a_base(self, amb: Ambulancia) -> None:
        if amb.nodo == amb.base:
            amb.estado, amb.destino = LIBRE, None
            return
        dist, previo = dijkstra(self.grafo, amb.nodo)
        if dist[amb.base] == INF:
            amb.estado, amb.destino = LIBRE, None   # queda libre donde está
            return
        amb.estado = VOLVIENDO
        self._asignar_ruta(amb, reconstruir_camino(previo, amb.nodo, amb.base), amb.base)

    # =========================================================================
    # CORTES DE CALLE (con TAD Pila para deshacer)
    # =========================================================================
    def alternar_calle(self, u: int, v: int) -> Accion:
        if self.grafo.esta_cortada(u, v):
            self.grafo.habilitar(u, v)
            accion = ("habilitar", u, v)
            self._log(f"🟢 Calle {self.ciudad.nombre(u)} – {self.ciudad.nombre(v)} habilitada")
        else:
            self.grafo.cortar(u, v)
            accion = ("cortar", u, v)
            self._log(f"🚧 Calle {self.ciudad.nombre(u)} – {self.ciudad.nombre(v)} CORTADA")
        self.acciones.apilar(accion)
        self._replanificar_todas()
        return accion

    def deshacer(self) -> Optional[Accion]:
        if self.acciones.esta_vacia():
            return None
        tipo, u, v = self.acciones.desapilar()
        if tipo == "cortar":
            self.grafo.habilitar(u, v)
        else:
            self.grafo.cortar(u, v)
        self._log(f"↩ Deshecho: {tipo} {self.ciudad.nombre(u)} – {self.ciudad.nombre(v)}")
        self._replanificar_todas()
        return tipo, u, v

    def _replanificar_todas(self) -> None:
        for amb in self.ambulancias:
            if amb.estado in (EN_CAMINO, TRASLADO, VOLVIENDO) and amb.destino is not None:
                self._replanificar_ambulancia(amb)

    def _replanificar_ambulancia(self, amb: Ambulancia) -> None:
        origen = amb.origen_logico()
        dist, previo = dijkstra(self.grafo, origen)
        destino = amb.destino
        assert destino is not None                  # solo se replanifica a quien tiene destino
        if amb.estado == TRASLADO:                  # puede convenir otro hospital
            destino = min(self.ciudad.hospitales, key=lambda h: dist[h])
            if amb.incidente:
                amb.incidente.hospital = destino
        if dist[destino] == INF:
            amb.ruta.vaciar()
            amb.camino = []
            if not amb.bloqueada:
                self._log(f"⚠ {amb.id} no tiene camino hacia {self.ciudad.nombre(destino)}: espera que habiliten una calle")
            amb.bloqueada = True
            return
        self._asignar_ruta(amb, reconstruir_camino(previo, origen, destino), destino)

    # =========================================================================
    # ANÁLISIS DEL MAPA
    # =========================================================================
    def cobertura(self) -> Tuple[Dict[int, float], List[List[float]]]:
        """Floyd-Warshall: tiempo desde la base más cercana a cada barrio."""
        dist, _ = floyd_warshall(self.grafo)
        cobertura = {v: min(dist[b][v] for b in self.bases) for v in self.grafo.vertices()}
        return cobertura, dist

    def mejor_nueva_base(self) -> Tuple[Optional[int], float, float, float, float]:
        """Prueba cada barrio como base nueva y elige el que MINIMIZA EL PEOR tiempo (minimax).
        Devuelve (candidato, peor_antes, peor_despues, promedio_antes, promedio_despues)."""
        cobertura, dist = self.cobertura()
        peor_antes = max(cobertura.values())
        prom_antes = _promedio(cobertura.values())
        mejor: Optional[Tuple[Tuple[float, float], int]] = None
        for c in self.grafo.vertices():
            if c in self.bases:
                continue
            nuevos = [min(cobertura[v], dist[c][v]) for v in self.grafo.vertices()]
            clave = (max(nuevos), _promedio(nuevos))
            if mejor is None or clave < mejor[0]:
                mejor = (clave, c)
        if mejor is None:                           # todos los barrios ya tienen base
            return None, peor_antes, peor_antes, prom_antes, prom_antes
        (peor_despues, prom_despues), candidato = mejor
        return candidato, peor_antes, peor_despues, prom_antes, prom_despues

    def agregar_base(self, v: int, ambulancias: int = 1) -> None:
        self.bases[v] = self.bases.get(v, 0) + ambulancias
        for _ in range(ambulancias):
            amb = self._crear_ambulancia(v)
            self._log(f"🆕 Nueva base en {self.ciudad.nombre(v)} con la ambulancia {amb.id}")

    def red_minima(self) -> Tuple[Tuple[List[Arista], float], Tuple[List[Arista], float], float]:
        """Árbol abarcador mínimo en KILÓMETROS: el tendido de fibra más corto que
        conecta las antenas de radio de todos los barrios (siguiendo las calles habilitadas).
        Devuelve ((aristas_kruskal, km), (aristas_prim, km), km_de_todas_las_calles)."""
        en_km = Grafo()
        for v in self.grafo.vertices():
            en_km.agregar_vertice(v)
        for u, v, _ in self.grafo.aristas():
            en_km.agregar_arista(u, v, round(self.ciudad.distancia_km(u, v), 2))
        total_calles = sum(p for _, _, p in en_km.aristas())
        return kruskal(en_km), prim(en_km, 0), total_calles

    def conectividad(self) -> Tuple[List[List[int]], List[Arista]]:
        """DFS (con el TAD Pila): componentes conexas del mapa y calles críticas (puentes)."""
        return componentes_conexas(self.grafo), calles_criticas(self.grafo)

    def rutas_entre(self, origen: int, destino: int) -> Tuple[Tuple[Camino, float], Tuple[Camino, float]]:
        """Compara el camino más RÁPIDO (Dijkstra) con el de MENOS CALLES (BFS)."""
        dist, previo = dijkstra(self.grafo, origen)
        camino_d = reconstruir_camino(previo, origen, destino)
        _, previo_b, _ = bfs(self.grafo, origen)
        camino_b = reconstruir_camino(previo_b, origen, destino)
        costo_b = costo_camino(self.grafo, camino_b) if camino_b else INF
        return (camino_d, dist[destino]), (camino_b, costo_b)

    # =========================================================================
    # AUXILIARES
    # =========================================================================
    def _crear_ambulancia(self, base: int) -> Ambulancia:
        amb = Ambulancia(f"A{len(self.ambulancias) + 1}", base)
        self.ambulancias.append(amb)
        return amb

    def _log(self, texto: str) -> None:
        """Agrega al final de la Lista y, si se pasa del máximo, quita el más viejo del frente. O(1)."""
        self.total_eventos += 1
        self.eventos.insertar_al_final(f"[{formato_hora(self.tiempo)}] {texto}")
        if len(self.eventos) > MAX_EVENTOS:
            self.eventos.eliminar_al_frente()

    def mediana_respuesta(self) -> Optional[float]:
        """Mediana de los tiempos de respuesta. Con n par promedia las DOS centrales
        (se obtienen con k_esimo del AVL en O(log n) cada una)."""
        n = len(self.tiempos_respuesta)
        if n == 0:
            return None
        if n % 2 == 1:
            return self.tiempos_respuesta.k_esimo(n // 2)[0]
        return (self.tiempos_respuesta.k_esimo(n // 2 - 1)[0] + self.tiempos_respuesta.k_esimo(n // 2)[0]) / 2

    def resumen(self) -> Dict[str, Any]:
        n = len(self.tiempos_respuesta)
        cerrados = sum(1 for inc in self.registro.valores() if inc.estado == "CERRADO")
        return {
            "llamadas": len(self.registro),
            "en_cola": len(self.cola_llamadas),
            "atendidas": n,
            "cerradas": cerrados,
            "mediana": self.mediana_respuesta(),
            "maximo": self.tiempos_respuesta.maximo()[0] if n else None,
        }


def _promedio(valores: Iterable[float]) -> float:
    finitos = [v for v in valores if v != INF]
    return sum(finitos) / len(finitos) if finitos else INF
