"""
INTERFAZ GRÁFICA (Tkinter, viene con Python: no hay que instalar nada).

Izquierda: el mapa (Canvas). Clic en un BARRIO = nueva llamada; clic en una CALLE = cortarla.
Derecha: pestañas Central · Asistente IA · Análisis · Estructuras · Eficiencia.

Las tareas lentas (consultar a la IA, medir eficiencia) corren en un hilo aparte y
le avisan a la ventana por una cola de mensajes, para que la interfaz no se congele.
"""

from __future__ import annotations

import functools
import math
import queue
import sys
import threading
import time
import tkinter as tk
import traceback
from tkinter import font as tkfont
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional, Tuple

import eficiencia
from algoritmos import INF, Arista, Camino
from asistente_ia import Asistente
from ciudad import Ciudad
from simulacion import (ATENDIENDO, EN_CAMINO, GRAVEDADES, LIBRE, PESOS_GRAVEDAD, TRASLADO, VOLVIENDO,
                        Ambulancia, Incidente, Simulacion, formato_hora)

TICK_MS = 40
FONDO_MAPA = "#eef2f5"
COLOR_GRAVEDAD = {1: "#43a047", 2: "#9ccc65", 3: "#fbc02d", 4: "#fb8c00", 5: "#e53935"}
FONDO_GRAVEDAD = {1: "#e8f5e9", 2: "#f1f8e9", 3: "#fff8e1", 4: "#fff3e0", 5: "#ffebee"}
COLOR_ESTADO = {LIBRE: "#2e7d32", EN_CAMINO: "#e53935", ATENDIENDO: "#fb8c00",
                TRASLADO: "#8e24aa", VOLVIENDO: "#546e7a"}
FONDO_ESTADO = {LIBRE: "#e8f5e9", EN_CAMINO: "#ffebee", ATENDIENDO: "#fff3e0",
                TRASLADO: "#f3e5f5", VOLVIENDO: "#eceff1"}
COLORES_SERIES = ["#1e88e5", "#e53935", "#43a047", "#8e24aa"]

EJEMPLOS = [
    ("Choque en Cabildo", "Hubo un choque en Av. Cabildo y Juramento, hay dos heridos y uno sangra mucho"),
    ("Desmayo en Flores", "Una señora se desmayó en la plaza de Flores, está respirando pero no reacciona bien"),
    ("Incendio en La Boca", "Incendio en un edificio frente a la Bombonera, hay gente atrapada en el tercer piso"),
    ("Fiebre en Urquiza", "Mi abuelo tiene un poco de fiebre y está decaído, estamos en Villa Urquiza"),
]


def _activar_dpi() -> None:
    """En Windows con pantallas de alta resolución evita que la ventana se vea borrosa."""
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def color_cobertura(minutos: float) -> str:
    if minutos == INF:
        return "#9e9e9e"
    if minutos < 6:
        return "#66bb6a"
    if minutos < 9:
        return "#d4e157"
    if minutos < 12:
        return "#ffca28"
    if minutos < 15:
        return "#ffa726"
    return "#ef5350"


def distancia_a_segmento(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    if dx == dy == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def fmt_min(valor: float) -> str:
    return "∞ (sin acceso)" if valor == INF else f"{valor:.1f} min"


class App(tk.Tk):
    def __init__(self, autotest: float = 0.0, geometria: Optional[str] = None) -> None:
        _activar_dpi()
        super().__init__()
        self.title("Central de Emergencias · Programación 3")
        self.geometria = geometria
        self.ciudad = Ciudad()
        self.sim = Simulacion(self.ciudad)
        self.asistente = Asistente(self.ciudad)
        self.u = max(1.0, self.winfo_fpixels("1i") / 96)

        self.pausado = False
        self.velocidad = tk.DoubleVar(value=1.0)
        self.tasa = tk.DoubleVar(value=10)
        self.gravedad_clic = tk.StringVar(value="Aleatoria")
        self.usar_ia = tk.BooleanVar(value=True)
        self.mostrar_pesos = tk.BooleanVar(value=False)
        self.umbral = tk.IntVar(value=10)

        self.capa_cobertura: Optional[Dict[int, float]] = None
        self.capa_mst: Optional[List[Arista]] = None
        self.capa_rutas: Optional[Tuple[Camino, Camino]] = None
        self.capa_nueva_base: Optional[int] = None
        self.capa_criticas: Optional[Tuple[List[Arista], List[int]]] = None
        self.base_sugerida: Optional[int] = None
        self.ultimos_resultados: Optional[Tuple[str, List[eficiencia.Fila]]] = None
        self._midiendo = False
        self._estaba_pausado = False

        self.escala, self.ox, self.oy = 1.0, 0.0, 0.0
        self.errores: List[str] = []
        self._mensajes: queue.Queue[Tuple[Any, ...]] = queue.Queue()   # hilos -> ventana
        self._eventos_mostrados = 0
        self._ultimo_tick = time.perf_counter()
        self._ticks = 0

        self._fuentes()
        self._estilos()
        self._construir()
        self.minsize(1000, 600)
        if geometria:
            self.geometry(geometria + "+0+0")
        else:
            try:
                self.state("zoomed")
            except tk.TclError:
                self.geometry(f"{self.winfo_screenwidth() - 80}x{self.winfo_screenheight() - 120}+20+20")

        self.after(TICK_MS, self._tick)
        self.after(100, self._procesar_mensajes)
        self.after(400, self._verificar_ollama)
        if autotest:
            self._programar_autotest(autotest)

    # =========================================================================
    # CONSTRUCCIÓN DE LA VENTANA
    # =========================================================================
    def _fuentes(self) -> None:
        self.f_normal = tkfont.Font(family="Segoe UI", size=10)
        self.f_negrita = tkfont.Font(family="Segoe UI", size=10, weight="bold")
        self.f_titulo = tkfont.Font(family="Segoe UI", size=15, weight="bold")
        self.f_chico = tkfont.Font(family="Segoe UI", size=9)
        self.f_mapa = tkfont.Font(family="Segoe UI", size=8)
        self.f_mapa_b = tkfont.Font(family="Segoe UI", size=7, weight="bold")
        self.f_mono = tkfont.Font(family="Consolas", size=9)

    def _estilos(self) -> None:
        estilo = ttk.Style(self)
        if "vista" in estilo.theme_names():
            estilo.theme_use("vista")
        alto_fila = int(self.f_normal.metrics("linespace") * 1.4)
        estilo.configure("Treeview", font=self.f_normal, rowheight=alto_fila)
        estilo.configure("Treeview.Heading", font=self.f_negrita)
        estilo.configure("TNotebook.Tab", font=self.f_negrita, padding=(6, 3))
        estilo.configure("TLabelframe.Label", font=self.f_negrita)
        estilo.configure("Accion.TButton", font=self.f_negrita)

    def _construir(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        cabecera = tk.Frame(self, bg="#263238")
        cabecera.grid(row=0, column=0, columnspan=2, sticky="ew")
        tk.Label(cabecera, text="🚑  Central de Emergencias — CABA", fg="white", bg="#263238",
                 font=self.f_titulo).pack(side="left", padx=14, pady=8)
        self.lbl_cabecera = tk.Label(cabecera, text="", fg="#eceff1", bg="#263238", font=self.f_negrita)
        self.lbl_cabecera.pack(side="right", padx=14)

        marco_mapa = tk.Frame(self, bg=FONDO_MAPA)
        marco_mapa.grid(row=1, column=0, sticky="nsew")
        self.canvas = tk.Canvas(marco_mapa, bg=FONDO_MAPA, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.lbl_hover = tk.Label(marco_mapa, text="Clic en un barrio: nueva llamada · Clic en una calle: cortarla / habilitarla",
                                  anchor="w", bg="#cfd8dc", fg="#263238", font=self.f_chico, padx=8, pady=3)
        self.lbl_hover.pack(fill="x", side="bottom")
        self.canvas.bind("<Configure>", lambda e: self._recalcular_escala())
        self.canvas.bind("<Button-1>", self._clic_mapa)
        self.canvas.bind("<Motion>", self._mover_mouse)

        referencia = int(self.geometria.split("x")[0]) if self.geometria else self.winfo_screenwidth()
        ancho_panel = int(min(max(520 * self.u, referencia * 0.42), 780 * self.u))
        self.ancho_panel = ancho_panel
        contenedor = ttk.Frame(self, width=ancho_panel)
        contenedor.grid(row=1, column=1, sticky="nsew")
        contenedor.grid_propagate(False)
        contenedor.pack_propagate(False)
        self.notebook = ttk.Notebook(contenedor)
        self.notebook.pack(fill="both", expand=True, padx=4, pady=4)
        self._pestania_central()
        self._pestania_ia()
        self._pestania_analisis()
        self._pestania_estructuras()
        self._pestania_eficiencia()

    # ----------------------------------------------------------------- Central
    def _pestania_central(self) -> None:
        tab = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(tab, text="🚨 Central")

        controles = ttk.Frame(tab)
        controles.pack(fill="x")
        controles.columnconfigure(1, weight=1)
        botones = ttk.Frame(controles)
        botones.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))
        self.btn_pausa = ttk.Button(botones, text="⏸ Pausar", command=self._alternar_pausa, style="Accion.TButton")
        self.btn_pausa.pack(side="left", padx=(0, 6))
        ttk.Button(botones, text="📞 Llamada al azar", command=self._llamada_azar).pack(side="left", padx=(0, 6))
        ttk.Label(botones, text="Gravedad al hacer clic en un barrio:").pack(side="left", padx=(10, 4))
        ttk.Combobox(botones, textvariable=self.gravedad_clic, state="readonly", width=13,
                     values=["Aleatoria"] + [f"{g} · {n}" for g, n in GRAVEDADES.items()]).pack(side="left")

        ttk.Label(controles, text="Velocidad (minutos simulados por segundo):").grid(row=1, column=0, sticky="w")
        ttk.Scale(controles, from_=0.5, to=10, variable=self.velocidad).grid(row=1, column=1, sticky="ew", padx=6)
        self.lbl_velocidad = ttk.Label(controles, width=8)
        self.lbl_velocidad.grid(row=1, column=2)
        ttk.Label(controles, text="Llamadas automáticas por hora:").grid(row=2, column=0, sticky="w")
        ttk.Scale(controles, from_=0, to=40, variable=self.tasa).grid(row=2, column=1, sticky="ew", padx=6)
        self.lbl_tasa = ttk.Label(controles, width=8)
        self.lbl_tasa.grid(row=2, column=2)

        marco = ttk.LabelFrame(tab, text="Llamadas en espera · Cola de prioridad (heap): sale primero la más grave", padding=4)
        marco.pack(fill="x", pady=(8, 4))
        self.tree_cola = self._tabla(marco, [("id", "Incidente", 90), ("barrio", "Barrio", 140),
                                             ("gravedad", "Gravedad", 110), ("espera", "Espera", 80),
                                             ("origen", "Origen", 120)], alto=5)
        for g in GRAVEDADES:
            self.tree_cola.tag_configure(f"g{g}", background=FONDO_GRAVEDAD[g])

        marco = ttk.LabelFrame(tab, text="Ambulancias", padding=4)
        marco.pack(fill="x", pady=4)
        self.tree_amb = self._tabla(marco, [("id", "Móvil", 55), ("estado", "Estado", 100),
                                            ("ubicacion", "Ubicación", 190), ("mision", "Misión", 220)], alto=8)
        for estado, fondo in FONDO_ESTADO.items():
            self.tree_amb.tag_configure(estado, background=fondo)

        marco = ttk.LabelFrame(tab, text="Registro de eventos", padding=4)
        marco.pack(fill="both", expand=True, pady=(4, 0))
        self.txt_eventos = self._texto(marco, alto=8, fuente=self.f_mono)

    # --------------------------------------------------------------------- IA
    def _pestania_ia(self) -> None:
        tab = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(tab, text="🤖 IA")

        self.lbl_ollama = tk.Label(tab, text="● Verificando Ollama…", fg="#757575", font=self.f_negrita, anchor="w")
        self.lbl_ollama.pack(fill="x")
        fila = ttk.Frame(tab)
        fila.pack(fill="x", pady=(4, 0))
        ttk.Button(fila, text="Verificar", command=self._verificar_ollama).pack(side="left")
        ttk.Button(fila, text="Iniciar Ollama", command=self._iniciar_ollama).pack(side="left", padx=4)
        ttk.Button(fila, text="Precalentar modelo", command=self._precalentar).pack(side="left")

        ttk.Checkbutton(tab, variable=self.usar_ia,
                        text="Usar IA local (gemma4 en Ollama) · si falla o se apaga → plan B con regex"
                        ).pack(anchor="w", pady=(8, 4))
        ttk.Label(tab, text="Mensaje de la llamada (texto libre, como lo cuenta quien llama):").pack(anchor="w")
        self.txt_llamada = tk.Text(tab, height=3, wrap="word", font=self.f_normal, relief="solid", bd=1)
        self.txt_llamada.pack(fill="x", pady=4)
        self.txt_llamada.bind("<Control-Return>", self._atajo_enviar)

        fila = ttk.Frame(tab)
        fila.pack(fill="x")
        self.btn_enviar = ttk.Button(fila, text="Interpretar y despachar  (Ctrl+Enter)", style="Accion.TButton",
                                     command=self._enviar_llamada_texto)
        self.btn_enviar.pack(side="left")
        ejemplos = ttk.LabelFrame(tab, text="Ejemplos para la demo", padding=4)
        ejemplos.pack(fill="x", pady=6)
        for i, (etiqueta, texto) in enumerate(EJEMPLOS):
            ttk.Button(ejemplos, text=etiqueta, command=functools.partial(self._poner_ejemplo, texto)).grid(
                row=0, column=i, padx=3, sticky="ew")
            ejemplos.columnconfigure(i, weight=1)

        marco = ttk.LabelFrame(tab, text="Conversación", padding=4)
        marco.pack(fill="both", expand=True)
        self.txt_chat = self._texto(marco, alto=12, fuente=self.f_normal)
        self.txt_chat.tag_configure("titulo", font=self.f_negrita)
        self.txt_chat.tag_configure("ok", foreground="#2e7d32", font=self.f_negrita)
        self.txt_chat.tag_configure("aviso", foreground="#e65100")
        self.txt_chat.tag_configure("gris", foreground="#757575")
        ttk.Label(tab, foreground="#455a64", wraplength=self.ancho_panel - int(40 * self.u),
                  text="🔒 El modelo corre en esta computadora: los datos de las llamadas no salen a internet "
                       "(privacidad de datos de salud). La IA sugiere; la decisión la puede auditar el operador "
                       "porque siempre se muestra el motivo.").pack(anchor="w", pady=(6, 0))

    # --------------------------------------------------------------- Análisis
    def _pestania_analisis(self) -> None:
        tab = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(tab, text="🗺 Análisis")

        marco = ttk.LabelFrame(tab, text="Cobertura y planificación · Floyd–Warshall O(V³)", padding=6)
        marco.pack(fill="x")
        ttk.Button(marco, text="Ver cobertura", command=self._ver_cobertura).pack(side="left", padx=2)
        ttk.Button(marco, text="¿Dónde abrir una base?", command=self._sugerir_base).pack(side="left", padx=2)
        self.btn_abrir_base = ttk.Button(marco, text="Abrir base sugerida", command=self._abrir_base, state="disabled")
        self.btn_abrir_base.pack(side="left", padx=2)

        marco = ttk.LabelFrame(tab, text="Ruta entre dos barrios · Dijkstra (más rápida) vs BFS (menos calles)", padding=6)
        marco.pack(fill="x", pady=6)
        nombres = sorted(self.ciudad.nombres)
        self.cmb_origen = ttk.Combobox(marco, values=nombres, state="readonly", width=17)
        self.cmb_origen.set("Núñez")
        self.cmb_origen.pack(side="left", padx=2)
        ttk.Label(marco, text="→").pack(side="left")
        self.cmb_destino = ttk.Combobox(marco, values=nombres, state="readonly", width=17)
        self.cmb_destino.set("La Boca")
        self.cmb_destino.pack(side="left", padx=2)
        ttk.Button(marco, text="Comparar", command=self._comparar_rutas).pack(side="left", padx=4)

        marco = ttk.LabelFrame(tab, text="Red de radio mínima · árbol abarcador: Kruskal vs Prim", padding=6)
        marco.pack(fill="x")
        ttk.Button(marco, text="Calcular el tendido mínimo de fibra", command=self._calcular_mst).pack(side="left", padx=2)

        marco = ttk.LabelFrame(tab, text="Cortes de calle · TAD Pila (deshacer y DFS)", padding=6)
        marco.pack(fill="x", pady=6)
        ttk.Label(marco, text="Hacé clic sobre una calle del mapa para cortarla o habilitarla.").pack(anchor="w")
        fila = ttk.Frame(marco)
        fila.pack(fill="x", pady=(4, 0))
        ttk.Button(fila, text="↩ Deshacer último cambio", command=self._deshacer).pack(side="left")
        ttk.Button(fila, text="Conectividad (DFS)", command=self._ver_conectividad).pack(side="left", padx=4)
        self.lbl_pila = ttk.Label(marco, text="")
        self.lbl_pila.pack(anchor="w", pady=(4, 0))

        fila = ttk.Frame(tab)
        fila.pack(fill="x")
        ttk.Checkbutton(fila, text="Mostrar los minutos de cada calle", variable=self.mostrar_pesos,
                        command=self._dibujar_estatico).pack(side="left")
        ttk.Button(fila, text="Limpiar capas del mapa", command=self._limpiar_capas).pack(side="right")

        marco = ttk.LabelFrame(tab, text="Resultados", padding=4)
        marco.pack(fill="both", expand=True, pady=(6, 0))
        self.txt_analisis = self._texto(marco, alto=12, fuente=self.f_normal)
        self.txt_analisis.tag_configure("titulo", font=self.f_negrita)

    # ------------------------------------------------------------ Estructuras
    def _pestania_estructuras(self) -> None:
        tab = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(tab, text="📊 Estructuras")
        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=1)

        def bloque(titulo: str, fila: int, columna: int, colspan: int = 1) -> Tuple[ttk.LabelFrame, tk.Label]:
            marco = ttk.LabelFrame(tab, text=titulo, padding=6)
            marco.grid(row=fila, column=columna, columnspan=colspan, sticky="nsew", padx=3, pady=3)
            etiqueta = tk.Label(marco, justify="left", anchor="nw", font=self.f_mono)
            etiqueta.pack(fill="both", expand=True, anchor="w")
            return marco, etiqueta

        _, self.lbl_heap = bloque("Cola de prioridad (heap binario)", 0, 0, 2)
        marco, self.lbl_hash = bloque("Tabla hash (registro)", 1, 0)
        fila = ttk.Frame(marco)
        fila.pack(fill="x", pady=(4, 0))
        self.ent_buscar = ttk.Entry(fila, width=12)
        self.ent_buscar.insert(0, "INC-0001")
        self.ent_buscar.pack(side="left")
        self.ent_buscar.bind("<Return>", lambda e: self._buscar_incidente())
        ttk.Button(fila, text="Buscar por ID", command=self._buscar_incidente).pack(side="left", padx=4)
        media = self.ancho_panel // 2 - int(40 * self.u)
        self.lbl_busqueda = tk.Label(marco, justify="left", anchor="w", font=self.f_chico, fg="#1565c0",
                                     wraplength=media)
        self.lbl_busqueda.pack(fill="x")

        marco, self.lbl_avl = bloque("AVL (tiempos de respuesta)", 1, 1)
        fila = ttk.Frame(marco)
        fila.pack(fill="x", pady=(4, 0))
        ttk.Label(fila, text="Tardaron más de").pack(side="left")
        ttk.Spinbox(fila, from_=1, to=60, width=4, textvariable=self.umbral).pack(side="left", padx=3)
        ttk.Label(fila, text="min (rango)").pack(side="left")
        self.lbl_rango = tk.Label(marco, justify="left", anchor="w", font=self.f_chico, fg="#c62828",
                                  wraplength=media)
        self.lbl_rango.pack(fill="x")

        _, self.lbl_grafo = bloque("Grafo (mapa)", 2, 0)
        _, self.lbl_pila_info = bloque("Pila (cortes) y Cola (rutas)", 2, 1)

        marco = ttk.LabelFrame(tab, text="Árbol AVL dibujado en vivo (minutos de respuesta; primeros 6 niveles)", padding=4)
        marco.grid(row=3, column=0, columnspan=2, sticky="nsew", padx=3, pady=3)
        tab.rowconfigure(3, weight=1)
        self.canvas_avl = tk.Canvas(marco, bg="white", highlightthickness=0, height=int(220 * self.u))
        self.canvas_avl.pack(fill="both", expand=True)
        self.canvas_avl.bind("<Configure>", lambda e: self._dibujar_avl(forzar=True))
        self._avl_dibujado = -1

    # ------------------------------------------------------------- Eficiencia
    def _pestania_eficiencia(self) -> None:
        tab = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(tab, text="⏱ Eficiencia")
        fila = ttk.Frame(tab)
        fila.pack(fill="x")
        ttk.Label(fila, text="Experimento:").pack(side="left")
        self.cmb_experimento = ttk.Combobox(fila, values=list(eficiencia.EXPERIMENTOS), state="readonly", width=24)
        self.cmb_experimento.set("Caminos mínimos")
        self.cmb_experimento.pack(side="left", padx=4)
        self.cmb_experimento.bind("<<ComboboxSelected>>", lambda e: self._describir_experimento())
        self.btn_medir = ttk.Button(fila, text="▶ Medir", style="Accion.TButton", command=self._medir)
        self.btn_medir.pack(side="left", padx=4)
        self.lbl_bench = ttk.Label(tab, foreground="#455a64", wraplength=self.ancho_panel - int(40 * self.u))
        self.lbl_bench.pack(anchor="w", pady=(4, 2))
        self.lbl_teoria = tk.Label(tab, justify="left", anchor="w", font=self.f_chico, fg="#37474f",
                                   wraplength=self.ancho_panel - int(40 * self.u))
        self.lbl_teoria.pack(fill="x", pady=(0, 4))
        self._describir_experimento()

        self.canvas_bench = tk.Canvas(tab, height=int(250 * self.u), bg="white", highlightthickness=1,
                                      highlightbackground="#cfd8dc")
        self.canvas_bench.pack(fill="x")
        self.canvas_bench.bind("<Configure>", lambda e: self._dibujar_grafico())

        marco = ttk.Frame(tab)
        marco.pack(fill="both", expand=True, pady=(6, 0))
        self.tree_bench = self._tabla(marco, [("alg", "Algoritmo", 210), ("cota", "Cota teórica", 130),
                                              ("n", "n", 60), ("ms", "Tiempo (ms)", 95), ("k", "t / f(n)", 85)], alto=8)
        ttk.Label(tab, foreground="#455a64", wraplength=self.ancho_panel - int(40 * self.u),
                  text="Si t / f(n) se mantiene estable mientras n crece, la cota O(f(n)) se confirma "
                       "(es la 'constante oculta'). Se toma el mejor de varias repeticiones."
                  ).pack(anchor="w", pady=(4, 0))

    # ------------------------------------------------------------- utilitarios
    def _tabla(self, padre: tk.Misc, columnas: List[Tuple[str, str, int]], alto: int) -> ttk.Treeview:
        marco = ttk.Frame(padre)
        marco.pack(fill="both", expand=True)
        tree = ttk.Treeview(marco, columns=[c[0] for c in columnas], show="headings", height=alto)
        total = sum(c[2] for c in columnas) * self.u
        factor = min(1.0, (self.ancho_panel - 60 * self.u) / total)   # que entren todas las columnas
        for clave, titulo, ancho in columnas:
            tree.heading(clave, text=titulo)
            tree.column(clave, width=int(ancho * self.u * factor), minwidth=30, anchor="w", stretch=True)
        barra = ttk.Scrollbar(marco, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=barra.set)
        tree.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        return tree

    def _texto(self, padre: tk.Misc, alto: int, fuente: tkfont.Font) -> tk.Text:
        marco = ttk.Frame(padre)
        marco.pack(fill="both", expand=True)
        texto = tk.Text(marco, height=alto, wrap="word", font=fuente, state="disabled", relief="flat",
                        bg="#fafafa", padx=6, pady=4)
        barra = ttk.Scrollbar(marco, orient="vertical", command=texto.yview)
        texto.configure(yscrollcommand=barra.set)
        texto.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        return texto

    @staticmethod
    def _escribir(widget: tk.Text, texto: str, tag: Optional[str] = None, limpiar: bool = False) -> None:
        widget.configure(state="normal")
        if limpiar:
            widget.delete("1.0", "end")
        if tag:
            widget.insert("end", texto, tag)
        else:
            widget.insert("end", texto)
        widget.see("end")
        widget.configure(state="disabled")

    # =========================================================================
    # MAPA
    # =========================================================================
    def _recalcular_escala(self) -> None:
        ancho, alto = self.canvas.winfo_width(), self.canvas.winfo_height()
        if ancho < 50 or alto < 50:
            return
        xs = [x for x, _ in self.ciudad.coordenadas]
        ys = [y for _, y in self.ciudad.coordenadas]
        margen = 50 * self.u
        self.escala = min((ancho - 2 * margen) / max(xs), (alto - 2 * margen) / max(ys))
        self.ox = (ancho - max(xs) * self.escala) / 2
        self.oy = (alto - max(ys) * self.escala) / 2
        self._dibujar_estatico()

    def _px(self, v: int) -> Tuple[float, float]:
        x, y = self.ciudad.coordenadas[v]
        return self.ox + x * self.escala, self.oy + y * self.escala

    def _dibujar_estatico(self) -> None:
        c, u, g = self.canvas, self.u, self.sim.grafo
        c.delete("estatico")
        tags = ("estatico",)
        ancho, alto = c.winfo_width(), c.winfo_height()
        c.create_text(ancho - 14 * u, alto / 2, text="Río de la Plata", angle=90, fill="#90a4ae",
                      font=(self.f_negrita.actual("family"), 11, "italic"), tags=tags)

        if self.capa_mst:                                   # capa: árbol abarcador mínimo
            for a, b, _ in self.capa_mst:
                c.create_line(*self._px(a), *self._px(b), fill="#a5d6a7", width=9 * u, capstyle="round", tags=tags)

        for a, b, peso in g.aristas(incluir_cortadas=True):  # calles
            x1, y1 = self._px(a)
            x2, y2 = self._px(b)
            if g.esta_cortada(a, b):
                c.create_line(x1, y1, x2, y2, fill="#e53935", width=3 * u, dash=(6, 4), tags=tags)
                mx, my, r = (x1 + x2) / 2, (y1 + y2) / 2, 6 * u
                c.create_oval(mx - r - 2, my - r - 2, mx + r + 2, my + r + 2, fill="white", outline="#e53935", width=2, tags=tags)
                c.create_line(mx - r * .6, my - r * .6, mx + r * .6, my + r * .6, fill="#e53935", width=2.5 * u, tags=tags)
                c.create_line(mx - r * .6, my + r * .6, mx + r * .6, my - r * .6, fill="#e53935", width=2.5 * u, tags=tags)
            else:
                c.create_line(x1, y1, x2, y2, fill="#b0bec5", width=3 * u, capstyle="round", tags=tags)
            if self.mostrar_pesos.get():
                c.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=f"{peso:g}", fill="#546e7a",
                              font=self.f_mapa_b, tags=tags)

        if self.capa_criticas:                              # capa: calles críticas y barrios aislados (DFS)
            criticas, aislados = self.capa_criticas
            for a, b, _ in criticas:
                c.create_line(*self._px(a), *self._px(b), fill="#8e24aa", width=6 * u, capstyle="round", tags=tags)
            for v in aislados:
                x, y = self._px(v)
                r = 16 * u
                c.create_oval(x - r, y - r, x + r, y + r, outline="#8e24aa", width=3 * u, dash=(4, 3), tags=tags)

        if self.capa_rutas:                                 # capa: Dijkstra vs BFS
            camino_d, camino_b = self.capa_rutas
            if len(camino_b) > 1:
                c.create_line(*[p for v in camino_b for p in self._px(v)], fill="#fb8c00", width=4 * u,
                              dash=(10, 6), tags=tags)
            if len(camino_d) > 1:
                c.create_line(*[p for v in camino_d for p in self._px(v)], fill="#1e88e5", width=5 * u,
                              capstyle="round", joinstyle="round", tags=tags)

        hospitales, bases = set(self.ciudad.hospitales), set(self.sim.bases)
        for v in g.vertices():                              # barrios
            x, y = self._px(v)
            if self.capa_cobertura:
                minutos = self.capa_cobertura[v]
                r = 13 * u
                c.create_oval(x - r, y - r, x + r, y + r, fill=color_cobertura(minutos), outline="white",
                              width=2, tags=tags)
                if v not in hospitales and v not in bases:
                    c.create_text(x, y, text="∞" if minutos == INF else f"{minutos:.0f}", font=self.f_mapa_b, tags=tags)
            else:
                r = 5 * u
                c.create_oval(x - r, y - r, x + r, y + r, fill="white", outline="#78909c", width=1.5 * u, tags=tags)
            ambos = v in hospitales and v in bases
            if v in hospitales:
                self._icono_hospital(x - (9 * u if ambos else 0), y, tags)
            if v in bases:
                self._icono_base(x + (9 * u if ambos else 0), y, tags)
            c.create_text(x, y + 15 * u, text=self.ciudad.nombre(v), font=self.f_mapa, fill="#263238", tags=tags)

        if self.capa_nueva_base is not None:
            x, y = self._px(self.capa_nueva_base)
            puntos = []
            for i in range(10):
                radio = (18 if i % 2 == 0 else 8) * u
                angulo = -math.pi / 2 + i * math.pi / 5
                puntos += [x + radio * math.cos(angulo), y + radio * math.sin(angulo)]
            c.create_polygon(puntos, fill="#ffd600", outline="#f57f17", width=2, tags=tags)

        self._leyenda(tags)
        c.tag_raise("dinamico")

    def _icono_hospital(self, x: float, y: float, tags: Tuple[str, ...]) -> None:
        r, u = 8 * self.u, self.u
        self.canvas.create_rectangle(x - r, y - r, x + r, y + r, fill="#e53935", outline="white", width=1.5 * u, tags=tags)
        self.canvas.create_line(x - r * .55, y, x + r * .55, y, fill="white", width=2.5 * u, tags=tags)
        self.canvas.create_line(x, y - r * .55, x, y + r * .55, fill="white", width=2.5 * u, tags=tags)

    def _icono_base(self, x: float, y: float, tags: Tuple[str, ...]) -> None:
        r = 8 * self.u
        self.canvas.create_rectangle(x - r, y - r, x + r, y + r, fill="#1565c0", outline="white", width=1.5 * self.u, tags=tags)
        self.canvas.create_text(x, y, text="B", fill="white", font=self.f_mapa_b, tags=tags)

    def _leyenda(self, tags: Tuple[str, ...]) -> None:
        """Leyenda en dos columnas, arriba a la derecha (zona del río, donde no hay barrios)."""
        c, u = self.canvas, self.u
        izquierda: List[Tuple[str, Any]] = [("hospital", "Hospital"), ("base", "Base")]
        izquierda += [("amb", estado) for estado in COLOR_ESTADO] + [("corte", "Calle cortada")]
        derecha: List[Tuple[str, Any]] = [("grav", g) for g in (5, 4, 3, 2, 1)]
        if self.capa_cobertura:
            derecha += [("cob", t) for t in ("< 6 min", "6–9 min", "9–12 min", "12–15 min", "≥ 15 min")]
        alto_linea = 15 * u
        ancho_col = 128 * u
        filas = max(len(izquierda), len(derecha))
        x0 = c.winfo_width() - 2 * ancho_col - 34 * u
        y0 = 14 * u
        c.create_rectangle(x0 - 6 * u, y0 - 6 * u, x0 + 2 * ancho_col, y0 + filas * alto_linea + 2 * u,
                           fill="white", outline="#cfd8dc", tags=tags)
        items = [(0, i, t, v) for i, (t, v) in enumerate(izquierda)] + [(1, i, t, v) for i, (t, v) in enumerate(derecha)]
        cobertura_colores = ["#66bb6a", "#d4e157", "#ffca28", "#ffa726", "#ef5350"]
        k = 0
        for columna, i, tipo, valor in items:
            x, y = x0 + 8 * u + columna * ancho_col, y0 + i * alto_linea + 4 * u
            if tipo == "hospital":
                self._icono_hospital(x, y, tags)
                texto = valor
            elif tipo == "base":
                self._icono_base(x, y, tags)
                texto = valor
            elif tipo == "amb":
                r = 6 * u
                c.create_oval(x - r, y - r, x + r, y + r, fill=COLOR_ESTADO[valor], outline="white", tags=tags)
                texto = f"Amb. {valor.lower()}"
            elif tipo == "grav":
                r = 6 * u
                c.create_oval(x - r, y - r, x + r, y + r, outline=COLOR_GRAVEDAD[valor], width=3 * u, tags=tags)
                texto = f"Llamada {GRAVEDADES[valor].lower()}"
            elif tipo == "corte":
                c.create_line(x - 8 * u, y, x + 8 * u, y, fill="#e53935", width=3 * u, dash=(4, 3), tags=tags)
                texto = valor
            else:
                r = 6 * u
                c.create_oval(x - r, y - r, x + r, y + r, fill=cobertura_colores[k], outline="white", tags=tags)
                texto = f"Cobertura {valor}"
                k += 1
            c.create_text(x + 16 * u, y, text=texto, anchor="w", font=self.f_mapa, fill="#37474f", tags=tags)

    def _dibujar_dinamico(self) -> None:
        c, u, sim = self.canvas, self.u, self.sim
        c.delete("dinamico")
        tags = ("dinamico",)
        pulso = (math.sin(time.perf_counter() * 5) + 1) / 2

        activos = sim.cola_llamadas.arreglo_interno()
        activos += [a.incidente for a in sim.ambulancias if a.incidente and a.estado in (EN_CAMINO, ATENDIENDO)]
        por_barrio: Dict[int, List[Incidente]] = {}
        for inc in activos:
            por_barrio.setdefault(inc.barrio, []).append(inc)
        for barrio, lista in por_barrio.items():
            x, y = self._px(barrio)
            for k, inc in enumerate(lista):
                dx = (k - (len(lista) - 1) / 2) * 14 * u
                color = COLOR_GRAVEDAD[inc.gravedad]
                if inc.estado == "ATENDIENDO":
                    r = 12 * u
                    c.create_oval(x + dx - r, y - r, x + dx + r, y + r, outline=color, width=3 * u, tags=tags)
                else:
                    r = (11 + 9 * pulso) * u
                    c.create_oval(x + dx - r, y - r, x + dx + r, y + r, outline=color, width=(2 + 2 * pulso) * u, tags=tags)
                    r = 6 * u
                    c.create_oval(x + dx - r, y - r, x + dx + r, y + r, fill=color, outline="white", tags=tags)

        quietas: Dict[int, List[Ambulancia]] = {}
        for amb in sim.ambulancias:
            if amb.siguiente is None:
                quietas.setdefault(amb.nodo, []).append(amb)
        for amb in sim.ambulancias:
            color = COLOR_ESTADO[amb.estado]
            if amb.siguiente is not None:
                (x1, y1), (x2, y2) = self._px(amb.nodo), self._px(amb.siguiente)
                x, y = x1 + (x2 - x1) * amb.progreso, y1 + (y2 - y1) * amb.progreso
            else:                                  # detenidas: en fila ARRIBA del barrio (no tapan el nombre)
                x, y = self._px(amb.nodo)
                grupo = quietas[amb.nodo]
                x += (grupo.index(amb) - (len(grupo) - 1) / 2) * 20 * u
                y -= 20 * u
            if amb.camino and amb.estado != LIBRE:
                puntos = [x, y] + [p for v in amb.camino[1:] for p in self._px(v)]
                if len(puntos) >= 4:
                    c.create_line(*puntos, fill=color, width=2.5 * u, dash=(6, 3), tags=tags)
            r = 9 * u
            c.create_oval(x - r, y - r, x + r, y + r, fill=color, outline="white", width=2 * u, tags=tags)
            c.create_text(x, y, text=amb.id, fill="white", font=self.f_mapa_b, tags=tags)

    def _elemento_en(self, x: float, y: float) -> Tuple[Optional[str], Any]:
        """Qué hay bajo el mouse: ("barrio", v), ("calle", (a, b)) o (None, None)."""
        barrio: Optional[int] = None
        distancia = 14 * self.u
        for v in self.sim.grafo.vertices():
            px, py = self._px(v)
            d = math.hypot(px - x, py - y)
            if d < distancia:
                barrio, distancia = v, d
        if barrio is not None:
            return "barrio", barrio
        calle: Optional[Tuple[int, int]] = None
        distancia = 9 * self.u
        for a, b, _ in self.sim.grafo.aristas(incluir_cortadas=True):
            d = distancia_a_segmento(x, y, *self._px(a), *self._px(b))
            if d < distancia:
                calle, distancia = (a, b), d
        return ("calle", calle) if calle else (None, None)

    def _clic_mapa(self, evento: tk.Event) -> None:
        tipo, elemento = self._elemento_en(evento.x, evento.y)
        if tipo == "barrio":
            eleccion = self.gravedad_clic.get()
            if eleccion == "Aleatoria":
                gravedad = self.sim.azar.choices([1, 2, 3, 4, 5], weights=PESOS_GRAVEDAD)[0]
            else:
                gravedad = int(eleccion[0])
            self.sim.nueva_llamada(elemento, gravedad, origen="Clic en el mapa")
        elif tipo == "calle":
            self._alternar_calle(*elemento)

    def _mover_mouse(self, evento: tk.Event) -> None:
        tipo, elemento = self._elemento_en(evento.x, evento.y)
        if tipo == "barrio":
            v = elemento
            extras = []
            if v in self.ciudad.hospitales:
                extras.append("hospital")
            if v in self.sim.bases:
                extras.append(f"base con {self.sim.bases[v]} ambulancia(s)")
            texto = f"📍 {self.ciudad.nombre(v)}" + (f" ({', '.join(extras)})" if extras else "")
            texto += f" · {self.sim.grafo.grado(v)} calles habilitadas · clic: nueva llamada"
            self.canvas.configure(cursor="hand2")
        elif tipo == "calle":
            a, b = elemento
            estado = "CORTADA · clic: habilitar" if self.sim.grafo.esta_cortada(a, b) else "clic: cortar"
            texto = (f"🛣 Calle {self.ciudad.nombre(a)} – {self.ciudad.nombre(b)} · "
                     f"{self.sim.grafo.peso(a, b):.1f} min · {estado}")
            self.canvas.configure(cursor="hand2")
        else:
            texto = "Clic en un barrio: nueva llamada · Clic en una calle: cortarla / habilitarla"
            self.canvas.configure(cursor="")
        self.lbl_hover.configure(text=texto)

    # =========================================================================
    # CICLO PRINCIPAL
    # =========================================================================
    def _tick(self) -> None:
        try:
            ahora = time.perf_counter()
            real = min(0.2, ahora - self._ultimo_tick)
            self._ultimo_tick = ahora
            if not self.pausado:
                self.sim.llamadas_por_hora = self.tasa.get()
                total = real * self.velocidad.get()
                pasos = max(1, math.ceil(total / 0.25))
                for _ in range(pasos):
                    self.sim.avanzar(total / pasos)
            if not self._midiendo:                 # mientras se mide, no competir por la CPU
                self._dibujar_dinamico()
                self._ticks += 1
                if self._ticks % 6 == 0:
                    self._actualizar_paneles()
        except Exception:
            self.report_callback_exception(*sys.exc_info())
        finally:
            self.after(TICK_MS, self._tick)

    def _actualizar_paneles(self) -> None:
        sim = self.sim
        r = sim.resumen()
        mediana = f"{r['mediana']:.1f} min" if r["mediana"] is not None else "—"
        peor = f"{r['maximo']:.1f} min" if r["maximo"] is not None else "—"
        pausa = "   ⏸ PAUSADO" if self.pausado else ""
        self.lbl_cabecera.configure(
            text=f"🕒 {formato_hora(sim.tiempo)}   ·   Llamadas {r['llamadas']}   ·   En cola {r['en_cola']}   ·   "
                 f"Atendidas {r['atendidas']}   ·   Mediana de respuesta {mediana}   ·   Peor {peor}{pausa}")
        self.lbl_velocidad.configure(text=f"{self.velocidad.get():.1f}×")
        self.lbl_tasa.configure(text=f"{self.tasa.get():.0f} / h")

        self.tree_cola.delete(*self.tree_cola.get_children())
        for inc in sim.cola_llamadas.elementos_ordenados():
            estado = " ⛔" if inc.estado == "SIN ACCESO" else ""
            self.tree_cola.insert("", "end", tags=(f"g{inc.gravedad}",), values=(
                inc.id, self.ciudad.nombre(inc.barrio), f"{inc.gravedad} · {GRAVEDADES[inc.gravedad]}{estado}",
                f"{sim.tiempo - inc.t_llamada:.1f} min", inc.origen))

        self.tree_amb.delete(*self.tree_amb.get_children())
        for amb in sim.ambulancias:
            nombre = self.ciudad.nombre
            ubicacion = nombre(amb.nodo) + (f" → {nombre(amb.siguiente)}" if amb.siguiente is not None else "")
            caso = amb.incidente
            if caso is not None and amb.estado == EN_CAMINO:
                mision = f"{caso.id} · {GRAVEDADES[caso.gravedad]} en {nombre(caso.barrio)}"
            elif caso is not None and amb.estado == ATENDIENDO:
                mision = f"{caso.id} · atendiendo ({max(0, amb.t_restante):.0f} min)"
            elif caso is not None and caso.hospital is not None and amb.estado == TRASLADO:
                mision = f"{caso.id} → Hospital {nombre(caso.hospital)}"
            elif amb.estado == VOLVIENDO:
                mision = f"Vuelve a base {nombre(amb.base)}"
            else:
                mision = "—"
            if amb.bloqueada:
                mision += "  ⚠ sin camino"
            self.tree_amb.insert("", "end", tags=(amb.estado,), values=(amb.id, amb.estado.capitalize(), ubicacion, mision))

        cantidad_nuevos = sim.total_eventos - self._eventos_mostrados
        if cantidad_nuevos > 0:
            nuevos = sim.eventos.ultimos(cantidad_nuevos)      # TAD Lista: O(k) desde el final
            self._escribir(self.txt_eventos, "".join(e + "\n" for e in nuevos))
            self._eventos_mostrados = sim.total_eventos
            lineas = int(self.txt_eventos.index("end-1c").split(".")[0])
            if lineas > 400:
                self.txt_eventos.configure(state="normal")
                self.txt_eventos.delete("1.0", f"{lineas - 300}.0")
                self.txt_eventos.configure(state="disabled")

        self._actualizar_estructuras()

    def _actualizar_estructuras(self) -> None:
        sim = self.sim
        heap = sim.cola_llamadas
        interno = heap.arreglo_interno()
        celdas = [f"[{i}]{inc.id[4:]}·g{inc.gravedad}" for i, inc in enumerate(interno[:10])]
        muestra = " ".join(celdas[:5]) + ("\n   " + " ".join(celdas[5:]) if len(celdas) > 5 else "")
        primero = interno[0].id if interno else "—"
        self.lbl_heap.configure(text=(
            f"Elementos: {len(heap)} · sale primero [0]: {primero} · heap válido: "
            f"{'sí' if heap.es_heap_valido() else 'NO'}\n"
            f"Arreglo interno (orden de heap, NO ordenado):\n   {muestra or '(vacío)'}{' …' if len(interno) > 10 else ''}\n"
            f"Hijos de i: 2i+1, 2i+2 · encolar/desencolar O(log n)"))

        t = sim.registro
        self.lbl_hash.configure(text=(
            f"Elementos:   {len(t)}\nCubetas:     {t.capacidad()} (primo)\n"
            f"Carga:       {t.factor_carga():.2f} (máx {t.FACTOR_MAXIMO})\n"
            f"Colisiones:  {t.colisiones()}\nMás larga:   {t.cubeta_mas_larga()}\n"
            f"Expansiones: {t.rehashes}\nh = Σ c·31^k mod cap"))

        arbol = sim.tiempos_respuesta
        n = len(arbol)
        if n:
            minima = math.ceil(math.log2(n + 1))
            umbral = self._umbral_valido()
            lentas = arbol.rango((umbral, INF), (INF, INF))   # (umbral, INF) deja afuera a los que tardaron justo 'umbral'
            mediana = sim.mediana_respuesta()
            self.lbl_avl.configure(text=(
                f"Nodos:       {n}\nAltura:      {arbol.altura()} (mínima {minima})\n"
                f"Rotaciones:  {arbol.rotaciones}\nMás rápida:  {arbol.minimo()[0]:.1f} min\n"
                f"Mediana:     {mediana:.1f} min\nMás lenta:   {arbol.maximo()[0]:.1f} min"))
            ids = ", ".join(inc.id for _, inc in lentas[-8:])
            self.lbl_rango.configure(text=f"{len(lentas)} de {n}" + (f": {ids}" + (" …" if len(lentas) > 8 else "") if lentas else ""))
        else:
            self.lbl_avl.configure(text="Todavía no llegó ninguna ambulancia.\n\n\n\n\n")
            self.lbl_rango.configure(text="")

        g = sim.grafo
        grado_medio = 2 * g.cantidad_aristas() / g.cantidad_vertices()
        self.lbl_grafo.configure(text=(
            f"Vértices:    {g.cantidad_vertices()} barrios\nAristas:     {g.cantidad_aristas(True)} calles\n"
            f"Cortadas:    {len(g.cortadas())}\nGrado medio: {grado_medio:.1f}\n"
            f"Lista de adyacencia\n(escaso: E ≈ {g.cantidad_aristas(True) / g.cantidad_vertices():.1f}·V)"))

        pila = sim.acciones
        cima = "—"
        if not pila.esta_vacia():
            tipo, a, b = pila.cima()
            cima = f"{tipo} {self.ciudad.nombre(a)}–{self.ciudad.nombre(b)}"
        en_ruta = [a for a in sim.ambulancias if len(a.ruta)]
        rutas = "\n".join(f"{a.id}: " + "→".join(self.ciudad.nombre(v) for v in a.ruta) for a in en_ruta[:3])
        self.lbl_pila_info.configure(text=(
            f"Pila: {len(pila)} acciones\nCima: {cima}\n\nRutas (Cola, frente→final):\n"
            f"{rutas or '(nadie en movimiento)'}"))
        self.lbl_pila.configure(text=f"Acciones en la pila: {len(pila)} · cima: {cima}")
        self._dibujar_avl()

    def _dibujar_avl(self, forzar: bool = False) -> None:
        arbol = self.sim.tiempos_respuesta
        if not forzar and (len(arbol) == self._avl_dibujado or self.notebook.index("current") != 3):
            return
        self._avl_dibujado = len(arbol)
        c, u = self.canvas_avl, self.u
        c.delete("all")
        ancho, alto = c.winfo_width(), c.winfo_height()
        if ancho < 50:
            return
        if arbol.esta_vacio():
            c.create_text(ancho / 2, alto / 2, fill="#90a4ae", font=self.f_negrita,
                          text="Se llena a medida que las ambulancias llegan a cada emergencia")
            return
        niveles = 6
        nodos = arbol.nodos_para_dibujar(niveles)
        paso_y = (alto - 30 * u) / niveles
        posiciones = {(nivel, p): ((p + 0.5) / 2 ** nivel * ancho, 16 * u + nivel * paso_y)
                      for nivel, p, *_ in nodos}
        for nivel, p, *_ in nodos:                          # aristas padre-hijo
            if nivel:
                c.create_line(*posiciones[(nivel - 1, p // 2)], *posiciones[(nivel, p)], fill="#b0bec5", width=1.5 * u)
        for nivel, p, clave, altura, oculto in nodos:
            x, y = posiciones[(nivel, p)]
            r = max(7 * u, min(15 * u, ancho / 2 ** nivel / 2.4))
            c.create_oval(x - r, y - r, x + r, y + r, fill=color_cobertura(clave[0]), outline="white", width=1.5 * u)
            texto = f"{clave[0]:.1f}" if r >= 13 * u else f"{clave[0]:.0f}"
            c.create_text(x, y, text=texto, font=self.f_mapa_b)
            if oculto:
                c.create_text(x, y + r + 5 * u, text="⋯", fill="#78909c", font=self.f_mapa_b)
        c.create_text(ancho - 6 * u, alto - 6 * u, anchor="se", fill="#546e7a", font=self.f_chico,
                      text=f"n = {len(arbol)} · altura {arbol.altura()} · un ABB sin balancear podría tener altura {len(arbol)}")

    def _umbral_valido(self) -> int:
        try:
            return max(1, int(self.umbral.get()))
        except (tk.TclError, ValueError):
            return 10

    # =========================================================================
    # ACCIONES: CENTRAL
    # =========================================================================
    def _alternar_pausa(self) -> None:
        self.pausado = not self.pausado
        self.btn_pausa.configure(text="▶ Reanudar" if self.pausado else "⏸ Pausar")

    def _llamada_azar(self) -> None:
        self.sim.llamada_aleatoria(origen="Botón")

    def _alternar_calle(self, a: int, b: int) -> None:
        self.sim.alternar_calle(a, b)
        self._refrescar_capas_tras_cambio()

    def _deshacer(self) -> None:
        if self.sim.deshacer() is None:
            self._escribir(self.txt_analisis, "La pila de acciones está vacía: no hay nada para deshacer.\n")
        self._refrescar_capas_tras_cambio()

    def _refrescar_capas_tras_cambio(self) -> None:
        if self.capa_cobertura:
            self.capa_cobertura, _ = self.sim.cobertura()
        if self.capa_criticas is not None:      # la conectividad cambia con cada corte
            self._ver_conectividad()
        self.capa_mst = None
        self.capa_rutas = None
        self._dibujar_estatico()

    # =========================================================================
    # ACCIONES: ANÁLISIS
    # =========================================================================
    def _ver_cobertura(self) -> None:
        inicio = time.perf_counter()
        cobertura, _ = self.sim.cobertura()
        ms = (time.perf_counter() - inicio) * 1000
        self.capa_cobertura = cobertura
        self._dibujar_estatico()
        n = self.sim.grafo.cantidad_vertices()
        orden = sorted(cobertura.items(), key=lambda kv: kv[1], reverse=True)
        finitos = [m for m in cobertura.values() if m != INF]
        peores = ", ".join(f"{self.ciudad.nombre(v)} ({fmt_min(m)})" for v, m in orden[:4])
        self._escribir(self.txt_analisis, f"Cobertura desde {len(self.sim.bases)} bases\n", "titulo", limpiar=True)
        self._escribir(self.txt_analisis,
                       f"Floyd–Warshall calculó las {n}×{n} = {n * n} distancias en {ms:.1f} ms.\n"
                       f"Para cada barrio: tiempo desde la base más cercana (en el mapa, el número de cada círculo).\n"
                       f"• Promedio: {sum(finitos) / len(finitos):.1f} min\n• Peores barrios: {peores}\n"
                       f"¿Por qué Floyd y no Dijkstra? Necesitamos TODOS los pares (cada base contra cada barrio, "
                       f"y después cada candidato a base nueva): con V = {n} es instantáneo y el código es más simple.\n")

    def _sugerir_base(self) -> None:
        inicio = time.perf_counter()
        candidato, peor_antes, peor_despues, prom_antes, prom_despues = self.sim.mejor_nueva_base()
        ms = (time.perf_counter() - inicio) * 1000
        if candidato is None:
            self._escribir(self.txt_analisis, "Todos los barrios ya tienen una base.\n", limpiar=True)
            return
        self.base_sugerida = candidato
        self.capa_nueva_base = candidato
        self.capa_cobertura, _ = self.sim.cobertura()
        self._dibujar_estatico()
        self.btn_abrir_base.configure(state="normal")
        probados = self.sim.grafo.cantidad_vertices() - len(self.sim.bases)
        self._escribir(self.txt_analisis, f"Nueva base sugerida: {self.ciudad.nombre(candidato)} ⭐\n", "titulo", limpiar=True)
        self._escribir(self.txt_analisis,
                       f"Probé los {probados} barrios sin base usando la matriz de Floyd ({ms:.1f} ms).\n"
                       f"Criterio MINIMAX: elegir el que más reduce el PEOR tiempo de llegada (nadie queda muy lejos); "
                       f"a igualdad, el que más baja el promedio.\n"
                       f"• Peor tiempo:   {fmt_min(peor_antes)}  →  {fmt_min(peor_despues)}\n"
                       f"• Promedio:      {fmt_min(prom_antes)}  →  {fmt_min(prom_despues)}\n"
                       f"Con «Abrir la base sugerida» se agrega una ambulancia ahí y la simulación la usa de inmediato.\n")

    def _abrir_base(self) -> None:
        if self.base_sugerida is None:
            return
        self.sim.agregar_base(self.base_sugerida)
        self._escribir(self.txt_analisis, f"\n✔ Base abierta en {self.ciudad.nombre(self.base_sugerida)}.\n", "titulo")
        self.base_sugerida = None
        self.capa_nueva_base = None
        self.btn_abrir_base.configure(state="disabled")
        self.capa_cobertura, _ = self.sim.cobertura()
        self._dibujar_estatico()

    def _comparar_rutas(self) -> None:
        origen = self.ciudad.indice[self.cmb_origen.get()]
        destino = self.ciudad.indice[self.cmb_destino.get()]
        (camino_d, t_d), (camino_b, t_b) = self.sim.rutas_entre(origen, destino)
        self.capa_rutas = (camino_d, camino_b)
        self._dibujar_estatico()
        nombre = self.ciudad.nombre
        self._escribir(self.txt_analisis, f"{nombre(origen)} → {nombre(destino)}\n", "titulo", limpiar=True)
        if not camino_d:
            self._escribir(self.txt_analisis, "No hay camino: los cortes dejaron los barrios incomunicados.\n")
            return
        self._escribir(self.txt_analisis,
                       f"🔵 Dijkstra (más rápida): {fmt_min(t_d)}, {len(camino_d) - 1} calles\n   "
                       + " → ".join(nombre(v) for v in camino_d) + "\n"
                       f"🟠 BFS (menos calles):   {fmt_min(t_b)}, {len(camino_b) - 1} calles\n   "
                       + " → ".join(nombre(v) for v in camino_b) + "\n\n"
                       "BFS recorre por niveles con una COLA e ignora los pesos: minimiza la cantidad de calles. "
                       "Dijkstra usa una COLA DE PRIORIDAD por minutos acumulados: minimiza el tiempo. "
                       + ("En este caso coinciden." if camino_d == camino_b else
                          f"Acá difieren: menos calles no siempre es más rápido ({t_b - t_d:+.1f} min).") + "\n")

    def _calcular_mst(self) -> None:
        (arbol_k, costo_k), (arbol_p, costo_p), total = self.sim.red_minima()
        self.capa_mst = arbol_k
        self._dibujar_estatico()
        n = self.sim.grafo.cantidad_vertices()
        completo = len(arbol_k) == n - 1
        self._escribir(self.txt_analisis, "Tendido mínimo de fibra para la red de radio\n", "titulo", limpiar=True)
        self._escribir(self.txt_analisis,
                       f"Problema: conectar las antenas de los {n} barrios siguiendo calles, con la menor cantidad de km.\n"
                       f"• Kruskal (ordena las calles y agrega si no forma ciclo, Union-Find): {len(arbol_k)} tramos, {costo_k:.2f} km\n"
                       f"• Prim (crece desde Núñez eligiendo la más barata con un heap; si el mapa está partido, "
                       f"vuelve a arrancar en cada parte): {len(arbol_p)} tramos, {costo_p:.2f} km\n"
                       f"• Tender por todas las calles: {total:.2f} km  →  ahorro {100 * (1 - costo_k / total):.0f} %\n"
                       f"{'✔' if abs(costo_k - costo_p) < 1e-6 else '✘'} Mismo costo total. Un árbol abarcador con V vértices tiene V−1 = {n - 1} aristas"
                       + ("." if completo else f" — acá hay {len(arbol_k)} porque los cortes partieron el mapa: "
                                               f"es un BOSQUE, un árbol por cada parte.") + "\n"
                       "En verde, en el mapa.\n")

    def _limpiar_capas(self) -> None:
        self.capa_cobertura = self.capa_mst = self.capa_rutas = self.capa_nueva_base = None
        self.capa_criticas = None
        self._dibujar_estatico()

    def _ver_conectividad(self) -> None:
        """DFS con el TAD Pila: componentes conexas y calles críticas (puentes)."""
        inicio = time.perf_counter()
        componentes, criticas = self.sim.conectividad()
        ms = (time.perf_counter() - inicio) * 1000
        aislados = [v for comp in componentes[1:] for v in comp]
        self.capa_criticas = (criticas, aislados)
        self._dibujar_estatico()
        nombre = self.ciudad.nombre
        self._escribir(self.txt_analisis, "Conectividad del mapa · DFS con el TAD Pila\n", "titulo", limpiar=True)
        if len(componentes) == 1:
            texto = "• Componentes conexas: 1 → todos los barrios se comunican.\n"
        else:
            partes = " | ".join(", ".join(nombre(v) for v in comp[:6]) + (" …" if len(comp) > 6 else "")
                                for comp in componentes[1:])
            texto = (f"• Componentes conexas: {len(componentes)} → hay barrios INCOMUNICADOS: {partes}\n"
                     f"  Las llamadas de ahí quedan «sin acceso» hasta que se habilite una calle.\n")
        if criticas:
            texto += (f"• Calles críticas (si se corta una, el mapa se parte): {len(criticas)}\n   "
                      + "\n   ".join(f"{nombre(u)} – {nombre(v)}" for u, v, _ in criticas[:8])
                      + ("\n   …" if len(criticas) > 8 else "") + "\n  En violeta en el mapa.\n")
        else:
            texto += ("• Calles críticas: ninguna. Cualquier calle se puede cortar sin aislar a nadie.\n"
                      "  Probá cortar una de las 2 calles de Puerto Madero y volvé a apretar el botón.\n")
        texto += (f"\nDFS avanza en PROFUNDIDAD con una PILA (BFS va por niveles con una COLA). "
                  f"Un DFS desde cada barrio no visitado descubre una componente entera: O(V + E). "
                  f"Para las calles críticas se repite el DFS sin cada calle: O(E·(V + E)), {ms:.1f} ms.\n")
        self._escribir(self.txt_analisis, texto)

    def _buscar_incidente(self) -> None:
        clave = self.ent_buscar.get().strip().upper()
        if clave.isdigit():
            clave = f"INC-{int(clave):04d}"
        inc = self.sim.registro.buscar(clave)
        cubeta = self.sim.registro.indice(clave)
        if inc is None:
            texto = f"{clave}: no existe en la tabla (cubeta {cubeta})."
        else:
            respuesta = inc.tiempo_respuesta()
            texto = (f"{inc.id} (cubeta {cubeta}): {GRAVEDADES[inc.gravedad]} en {self.ciudad.nombre(inc.barrio)} · "
                     f"{inc.descripcion} · estado {inc.estado}"
                     + (f" · ambulancia {inc.ambulancia}" if inc.ambulancia else "")
                     + (f" · llegó en {respuesta:.1f} min" if respuesta is not None else ""))
        self.lbl_busqueda.configure(text=texto)

    # =========================================================================
    # ACCIONES: ASISTENTE IA (en un hilo aparte)
    # =========================================================================
    def _poner_ejemplo(self, texto: str) -> None:
        self.txt_llamada.delete("1.0", "end")
        self.txt_llamada.insert("1.0", texto)

    def _atajo_enviar(self, evento: tk.Event) -> str:
        """Ctrl+Enter: envía la llamada. Devolver "break" evita que Tk agregue un salto de línea."""
        self._enviar_llamada_texto()
        return "break"

    def _enviar_llamada_texto(self) -> None:
        texto = self.txt_llamada.get("1.0", "end").strip()
        if not texto:
            return
        usar_ia = self.usar_ia.get()
        self._escribir(self.txt_chat, "📞 Llamada: ", "titulo")
        self._escribir(self.txt_chat, texto + "\n")
        self._escribir(self.txt_chat, ("   Consultando a la IA local…\n" if usar_ia else "   Analizando con regex…\n"), "gris")
        self.btn_enviar.configure(state="disabled")
        threading.Thread(target=lambda: self._mensajes.put(("ia", texto, self.asistente.interpretar(texto, usar_ia))),
                         daemon=True).start()

    def _mostrar_interpretacion(self, texto: str, r: Dict[str, Any]) -> None:
        self.btn_enviar.configure(state="normal")
        if r.get("aviso"):
            self._escribir(self.txt_chat, f"   ⚠ {r['aviso']}\n", "aviso")
        if r["barrio"] is None:
            self._escribir(self.txt_chat, "   No pude identificar el barrio. Probá nombrarlo (ej.: «en Palermo»).\n\n", "aviso")
            return
        inc = self.sim.nueva_llamada(r["barrio"], r["gravedad"], r["resumen"], origen=r["motor"].split(" (")[0])
        self.txt_llamada.delete("1.0", "end")
        self._escribir(self.txt_chat, f"   ✔ {inc.id} → {self.ciudad.nombre(r['barrio'])} · gravedad {r['gravedad']} "
                                      f"({GRAVEDADES[r['gravedad']]})\n", "ok")
        self._escribir(self.txt_chat, f"   Resumen: {r['resumen']}\n   Motivo: {r['motivo']}\n")
        detalle = f"   Motor: {r['motor']} · {r['segundos']:.2f} s"
        if r.get("telemetria"):
            detalle += f" · {r['telemetria']}"
        self._escribir(self.txt_chat, detalle + "\n\n", "gris")

    def _verificar_ollama(self) -> None:
        threading.Thread(target=lambda: self._mensajes.put(("ollama",) + self.asistente.estado_ollama()), daemon=True).start()

    def _iniciar_ollama(self) -> None:
        if self.asistente.iniciar_ollama():
            self.lbl_ollama.configure(text="● Iniciando Ollama…", fg="#f9a825")
            self.after(3000, self._verificar_ollama)
        else:
            self.lbl_ollama.configure(text="● No se encontró el programa Ollama", fg="#c62828")

    def _precalentar(self) -> None:
        self.lbl_ollama.configure(text=f"● Cargando {self.asistente.modelo} en la GPU…", fg="#f9a825")

        def trabajo() -> None:
            try:
                self._mensajes.put(("precalentado", self.asistente.precalentar()))
            except Exception as error:
                self._mensajes.put(("precalentado_error", str(error)))
        threading.Thread(target=trabajo, daemon=True).start()

    # =========================================================================
    # ACCIONES: EFICIENCIA (en un hilo aparte)
    # =========================================================================
    def _describir_experimento(self) -> None:
        nombre = self.cmb_experimento.get()
        self.lbl_bench.configure(text=eficiencia.EXPERIMENTOS[nombre]["descripcion"])
        self.lbl_teoria.configure(text=eficiencia.analisis_teorico(nombre))

    def _medir(self) -> None:
        nombre = self.cmb_experimento.get()
        self.btn_medir.configure(state="disabled")
        self._estaba_pausado = self.pausado
        if not self.pausado:
            self._alternar_pausa()                  # la simulación pausada no ensucia las mediciones
        self._midiendo = True                       # y el mapa deja de redibujarse mientras tanto

        def trabajo() -> None:
            try:
                filas = eficiencia.correr_experimento(nombre, lambda t: self._mensajes.put(("bench_progreso", t)))
                self._mensajes.put(("bench_fin", nombre, filas))
            except Exception as error:
                self._mensajes.put(("bench_error", str(error)))
        threading.Thread(target=trabajo, daemon=True).start()

    def _fin_medicion(self) -> None:
        """Vuelve todo como estaba antes de medir (también si la medición falló)."""
        self._midiendo = False
        self.btn_medir.configure(state="normal")
        if self.pausado and not self._estaba_pausado:
            self._alternar_pausa()

    def _mostrar_benchmark(self, nombre: str, filas: List[eficiencia.Fila]) -> None:
        self._fin_medicion()
        self.ultimos_resultados = (nombre, filas)
        self.tree_bench.delete(*self.tree_bench.get_children())
        for algoritmo, cota, n, ms, k in filas:
            self.tree_bench.insert("", "end", values=(algoritmo, cota, n, f"{ms:,.2f}", f"{k:.3g}"))
        self._describir_experimento()
        self._dibujar_grafico()

    def _dibujar_grafico(self) -> None:
        c, u = self.canvas_bench, self.u
        c.delete("all")
        ancho, alto = c.winfo_width(), c.winfo_height()
        if not self.ultimos_resultados or ancho < 100:
            c.create_text(ancho / 2, alto / 2, text="Elegí un experimento y apretá ▶ Medir", fill="#90a4ae",
                          font=self.f_negrita)
            return
        nombre, filas = self.ultimos_resultados
        series: Dict[str, List[Tuple[int, float]]] = {}
        for algoritmo, cota, n, ms, _ in filas:
            series.setdefault(f"{algoritmo}  {cota}", []).append((n, ms))
        izq, der, arriba, abajo = 70 * u, 20 * u, 20 * u, 40 * u
        x_max = max(n for _, _, n, _, _ in filas)
        y_max = max(ms for _, _, _, ms, _ in filas) * 1.08

        def px(n: float) -> float:
            return izq + (ancho - izq - der) * n / x_max

        def py(ms: float) -> float:
            return alto - abajo - (alto - abajo - arriba) * ms / y_max

        c.create_line([izq, arriba, izq, alto - abajo, ancho - der, alto - abajo], fill="#90a4ae")   # ejes
        for i in range(5):
            valor = y_max * i / 4
            y = py(valor)
            c.create_line(izq, y, ancho - der, y, fill="#eceff1")
            c.create_text(izq - 6 * u, y, text=f"{valor:,.1f}" if y_max < 50 else f"{valor:,.0f}", anchor="e",
                          font=self.f_chico, fill="#546e7a")
        for n in sorted({n for _, _, n, _, _ in filas}):
            c.create_text(px(n), alto - abajo + 12 * u, text=str(n), font=self.f_chico, fill="#546e7a")
        c.create_text(ancho - der, alto - 8 * u, text="n", anchor="e", font=self.f_negrita, fill="#546e7a")
        c.create_text(izq - 6 * u, arriba - 10 * u, text="ms", anchor="e", font=self.f_negrita, fill="#546e7a")
        for i, (etiqueta, puntos) in enumerate(series.items()):
            color = COLORES_SERIES[i % len(COLORES_SERIES)]
            coords = [p for n, ms in puntos for p in (px(n), py(ms))]
            if len(coords) >= 4:
                c.create_line(coords, fill=color, width=2.5 * u, smooth=False)
            for n, ms in puntos:
                c.create_oval(px(n) - 3 * u, py(ms) - 3 * u, px(n) + 3 * u, py(ms) + 3 * u, fill=color, outline="")
            c.create_rectangle(izq + 12 * u, arriba + 6 * u + i * 18 * u, izq + 24 * u, arriba + 16 * u + i * 18 * u,
                               fill=color, outline="")
            c.create_text(izq + 30 * u, arriba + 11 * u + i * 18 * u, text=etiqueta, anchor="w", font=self.f_chico)

    # =========================================================================
    # MENSAJES DE LOS HILOS -> VENTANA
    # =========================================================================
    def _procesar_mensajes(self) -> None:
        try:
            while True:
                mensaje = self._mensajes.get_nowait()
                tipo = mensaje[0]
                if tipo == "ia":
                    self._mostrar_interpretacion(mensaje[1], mensaje[2])
                elif tipo == "ollama":
                    conectado, modelos = mensaje[1], mensaje[2]
                    if conectado and modelos:
                        self.lbl_ollama.configure(text=f"● Ollama conectado · modelo {self.asistente.modelo}", fg="#2e7d32")
                    elif conectado:
                        self.lbl_ollama.configure(text="● Ollama conectado pero sin modelos descargados", fg="#e65100")
                    else:
                        self.lbl_ollama.configure(text="● Ollama no disponible — se usará el plan B (regex)", fg="#c62828")
                elif tipo == "precalentado":
                    self.lbl_ollama.configure(text=f"● {self.asistente.modelo} listo en memoria (cargó en {mensaje[1]:.0f} s)",
                                              fg="#2e7d32")
                elif tipo == "precalentado_error":
                    self.lbl_ollama.configure(text="● No se pudo cargar el modelo — se usará regex", fg="#c62828")
                elif tipo == "bench_progreso":
                    self.lbl_bench.configure(text=mensaje[1])
                elif tipo == "bench_fin":
                    self._mostrar_benchmark(mensaje[1], mensaje[2])
                elif tipo == "bench_error":
                    self._fin_medicion()
                    self.lbl_bench.configure(text=f"Error al medir: {mensaje[1]}")
        except queue.Empty:
            pass
        except Exception:
            self.report_callback_exception(*sys.exc_info())
        self.after(100, self._procesar_mensajes)

    def report_callback_exception(self, tipo: Any, valor: Any, rastro: Any) -> None:
        texto = "".join(traceback.format_exception(tipo, valor, rastro))
        self.errores.append(texto)
        print(texto, file=sys.stderr)

    # =========================================================================
    # AUTOPRUEBA (py main.py --autotest 25): recorre todas las funciones sola
    # =========================================================================
    def _programar_autotest(self, segundos: float) -> None:
        g = self.sim.grafo

        def cortar_tres() -> None:
            for a, b, _ in g.aristas()[:3]:
                self._alternar_calle(a, b)

        def acelerar() -> None:
            self.velocidad.set(4)
            self.tasa.set(30)

        def cobertura() -> None:
            self.notebook.select(2)
            self._ver_cobertura()

        def mst() -> None:
            self._limpiar_capas()
            self._calcular_mst()

        def ruta() -> None:
            self._limpiar_capas()
            self.cmb_origen.set("Núñez")
            self.cmb_destino.set("Villa Lugano")
            self._comparar_rutas()

        def llamada_por_texto() -> None:
            self._limpiar_capas()
            self.notebook.select(1)
            self._poner_ejemplo(EJEMPLOS[1][1])
            self._enviar_llamada_texto()

        def medir() -> None:
            self.notebook.select(4)
            self.cmb_experimento.set("Cola de prioridad")
            self._medir()

        pasos: List[Tuple[int, Callable[[], None]]] = [
            (300, acelerar),
            (800, functools.partial(self.asistente_regex_directo, "Incendio frente a la Bombonera, hay gente atrapada")),
            (1500, cobertura),
            (2500, self._sugerir_base),
            (3500, self._abrir_base),
            (4200, mst),
            (5200, ruta),
            (6200, cortar_tres),
            (6600, self._ver_conectividad),
            (7000, self._deshacer),
            (7600, llamada_por_texto),
            (11500, functools.partial(self.notebook.select, 0)),
            (14000, functools.partial(self.notebook.select, 3)),
            (16500, medir),
            (int(segundos * 1000), self._terminar_autotest),
        ]
        for ms, accion in pasos:
            self.after(ms, accion)

    def asistente_regex_directo(self, texto: str) -> None:
        self._mostrar_interpretacion(texto, self.asistente.interpretar(texto, usar_ia=False))

    def _terminar_autotest(self) -> None:
        r = self.sim.resumen()
        print(f"AUTOTEST · hora {formato_hora(self.sim.tiempo)} · {r} · errores: {len(self.errores)}")
        self.destroy()
