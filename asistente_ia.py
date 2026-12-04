"""
ASISTENTE DE TRIAGE: convierte el texto libre de una llamada en (barrio, gravedad).

Dos motores:
  1) IA LOCAL con Ollama (gemma4) — se le pide una respuesta en JSON con un ESQUEMA
     fijo (salida estructurada), con temperatura baja y semilla fija para que sea
     reproducible. Nada sale de la computadora: el modelo corre en localhost:11434.
  2) PLAN B con EXPRESIONES REGULARES — si Ollama no está o tarda demasiado,
     se detecta el barrio y palabras clave de gravedad con regex (como en
     analisis_emoc.py de la cátedra). Siempre muestra QUÉ palabras disparó cada
     regla, así la decisión es explicable.
       - Barrio: se buscan TODAS las menciones y gana la que tiene mejor "pista de
         lugar" antes ("estamos en", "frente a" > "en" > nada). Las palabras que
         también son comunes ("boca", "once", "retiro") solo cuentan con pista:
         "se golpeó la boca" no manda la ambulancia a La Boca.
       - Gravedad: una palabra clave negada ("no hay heridos", "sin sangrado")
         no suma, y "paro de colectivos" no es un paro cardíaco.

El índice nombre -> barrio es una TablaHash propia (búsqueda O(1)).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import time
import unicodedata
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from ciudad import Ciudad
from tads import TablaHash

OLLAMA_URL = "http://localhost:11434"
MODELO_PREFERIDO = "gemma4:12b"

# Lugares conocidos -> barrio (para que la regex entienda "la Bombonera", "el Obelisco"...)
ALIAS = {
    "urquiza": "Villa Urquiza", "devoto": "Villa Devoto", "lugano": "Villa Lugano",
    "soldati": "Villa Soldati", "crespo": "Villa Crespo", "luro": "Villa Luro",
    "boca": "La Boca", "bombonera": "La Boca", "caminito": "La Boca",
    "madero": "Puerto Madero", "pompeya": "Nueva Pompeya", "patricios": "Parque Patricios",
    "paternal": "La Paternal", "microcentro": "San Nicolás", "obelisco": "San Nicolás",
    "plaza de mayo": "Monserrat", "montserrat": "Monserrat", "casa rosada": "Monserrat",
    "once": "Balvanera", "abasto": "Balvanera", "congreso": "Balvanera",
    "cabildo": "Belgrano", "barrancas de belgrano": "Belgrano", "monumental": "Núñez",
    "rosedal": "Palermo", "planetario": "Palermo", "parque centenario": "Caballito",
    "primera junta": "Caballito", "plaza flores": "Flores", "estacion liniers": "Liniers",
    "parque roca": "Villa Soldati", "cementerio de la chacarita": "Chacarita",
    "terminal de omnibus": "Retiro", "torre monumental": "Retiro",
}

# Nombres o alias que también son palabras comunes ("la boca" del cuerpo, "a las once",
# "me retiro"): solo cuentan como barrio si vienen después de una pista de lugar.
AMBIGUAS = {"boca", "la boca", "once", "retiro"}

# Pistas de lugar, buscadas en el texto que está JUSTO ANTES de la mención del barrio.
# Entre la pista y el barrio pueden ir hasta 3 palabras de relleno ("en la plaza de Flores").
_RELLENO = r"(?:(?:el|la|los|las|de|del|av|avenida|plaza|calle|estacion|parque)\.?\s+){0,3}"
PISTA_FUERTE = re.compile(r"\b(?:(?:estamos|estoy|esta|estan|queda|vivo|vive|viven)\s+(?:en|por)"
                          r"|frente a|cerca de|a metros de|al lado de|esquina(?: de)?|barrio(?: de)?)\s+"
                          + _RELLENO + r"$")
PISTA_DEBIL = re.compile(r"\b(?:en|desde|hacia|hasta)\s+" + _RELLENO + r"$")

# Negación: "no", "sin", "ni"... hasta 2 palabras antes de la palabra clave ("no hay heridos").
NEGACION = re.compile(r"\b(?:no|sin|ni|nunca|tampoco|niega|descarta)\b(?:\s+\w+){0,2}\s+$")

# (nivel de gravedad, patrón) — se queda con el nivel MÁS ALTO que aparezca
REGLAS_GRAVEDAD = [
    (5, r"\b(paros?(?! (?:de |del )?(?:colectivo|transporte|tren|subte|docente|general|nacional|camioner|bancari)\w*)"
        r"(?: cardi\w*| respirat\w*)?|no respira\w*|inconscient\w*|infart\w*|balead\w*|disparo\w*|"
        r"apunalad\w*|arma blanca|incendio\w*|atrapad\w*|convulsion\w*|ahog\w*|sin pulso)\b"),
    (4, r"\b(grave\w*|herid\w*|sangr\w*|fractur\w*|choque\w*|chocaron|accidente\w*|"
        r"atropell\w*|quemad\w*|derrumbe\w*|electrocut\w*)\b"),
    (3, r"\b(desmay\w*|dolor (de |en el )?pecho|se cayo|caid[oa]s?|golpe\w*|desorientad\w*|"
        r"asma\w*|embarazad\w*|no puede respirar)\b"),
    (2, r"\b(dolor\w*|mare\w*|vomit\w*|fiebre|corte\w*|esguince\w*|torcedura\w*|descompuest\w*)\b"),
    (1, r"\b(leve\w*|raspon\w*|rasguno\w*|control)\b"),
]
PATRON_VICTIMAS = re.compile(r"\b(\d+|dos|tres|cuatro|cinco|varios|varias|muchos|muchas)\s+"
                             r"(herid\w*|personas|victimas|lesionad\w*|pacientes)\b")


def normalizar(texto: str) -> str:
    """minúsculas y sin tildes: 'Núñez' -> 'nunez'."""
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


class Asistente:
    def __init__(self, ciudad: Ciudad) -> None:
        self.ciudad = ciudad
        self.modelo = MODELO_PREFERIDO
        self.indice = TablaHash()
        for i, nombre in enumerate(ciudad.nombres):
            self.indice.insertar(normalizar(nombre), i)
        for alias, nombre in ALIAS.items():
            self.indice.insertar(normalizar(alias), ciudad.indice[nombre])
        claves = sorted(self.indice.claves(), key=len, reverse=True)   # las más largas primero
        self._patron_barrio = re.compile(r"\b(" + "|".join(re.escape(c) for c in claves) + r")\b")
        self._reglas = [(nivel, re.compile(p)) for nivel, p in REGLAS_GRAVEDAD]

    # =========================================================================
    # API PÚBLICA
    # =========================================================================
    def interpretar(self, texto: str, usar_ia: bool = True) -> Dict[str, Any]:
        """Devuelve un dict con barrio (int o None), gravedad, resumen, motor, motivo, segundos."""
        inicio = time.perf_counter()
        if usar_ia:
            try:
                resultado = self._con_ia(texto)
                resultado["segundos"] = time.perf_counter() - inicio
                return resultado
            except Exception as error:          # sin Ollama, timeout, JSON inválido...
                resultado = self._con_regex(texto)
                resultado["aviso"] = f"La IA no respondió ({_resumir_error(error)}). Se usó el plan B con regex."
                resultado["segundos"] = time.perf_counter() - inicio
                return resultado
        resultado = self._con_regex(texto)
        resultado["segundos"] = time.perf_counter() - inicio
        return resultado

    def estado_ollama(self) -> Tuple[bool, List[str]]:
        """(conectado, lista_de_modelos)."""
        try:
            with urllib.request.urlopen(OLLAMA_URL + "/api/tags", timeout=2) as resp:
                modelos = [m["name"] for m in json.load(resp).get("models", [])]
            if modelos and self.modelo not in modelos:
                gemmas = [m for m in modelos if m.startswith("gemma")]
                self.modelo = sorted(gemmas)[0] if gemmas else modelos[0]
            return True, modelos
        except Exception:
            return False, []

    @staticmethod
    def iniciar_ollama() -> bool:
        """Lanza 'ollama serve' en segundo plano (si el programa está instalado)."""
        ejecutable = shutil.which("ollama")
        if not ejecutable:
            return False
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.Popen([ejecutable, "serve"], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=flags)
        return True

    def precalentar(self) -> float:
        """Carga el modelo en memoria (evita el 'cold start' en la demo) y lo deja 30 min.
        Además hace una consulta de prueba con el mismo esquema JSON para que la primera
        llamada real ya salga rápida."""
        inicio = time.perf_counter()
        self._post("/api/generate", {"model": self.modelo, "prompt": "", "keep_alive": "30m"}, timeout=300)
        self._con_ia("Persona con un mareo leve en Palermo")
        return time.perf_counter() - inicio

    # =========================================================================
    # MOTOR 1: IA LOCAL (Ollama)
    # =========================================================================
    def _con_ia(self, texto: str) -> Dict[str, Any]:
        nombres = self.ciudad.nombres
        esquema = {
            "type": "object",
            "properties": {
                "barrio": {"type": "string", "enum": nombres + ["DESCONOCIDO"]},
                "gravedad": {"type": "integer", "minimum": 1, "maximum": 5},
                "resumen": {"type": "string"},
                "motivo": {"type": "string"},
            },
            "required": ["barrio", "gravedad", "resumen", "motivo"],
        }
        sistema = (
            "Sos el operador de triage de una central de emergencias médicas de la Ciudad de "
            "Buenos Aires. Leés el mensaje de una llamada y respondés SOLO con JSON.\n"
            "- barrio: uno de esta lista exacta (o DESCONOCIDO): " + ", ".join(nombres) + ".\n"
            "  Si mencionan un lugar conocido (la Bombonera, el Obelisco, Plaza de Mayo...) usá su barrio.\n"
            "- gravedad: 1 leve, 2 moderada, 3 seria, 4 grave, 5 crítica con riesgo de vida inmediato.\n"
            "- resumen: la emergencia en 10 palabras como máximo.\n"
            "- motivo: por qué elegiste esa gravedad, en 15 palabras como máximo."
        )
        payload = {
            "model": self.modelo,
            "stream": False,
            "think": False,
            "format": esquema,
            "keep_alive": "30m",
            "options": {"temperature": 0.1, "seed": 42, "num_ctx": 2048, "num_predict": 200},
            "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": texto}],
        }
        try:
            datos = self._post("/api/chat", payload, timeout=120)
        except urllib.error.HTTPError as error:
            if error.code != 400:
                raise
            payload.pop("think")                # modelos que no aceptan el parámetro 'think'
            datos = self._post("/api/chat", payload, timeout=120)
        contenido = datos["message"]["content"]
        coincidencia = re.search(r"\{.*\}", contenido, re.S)
        respuesta = json.loads(coincidencia.group(0) if coincidencia else contenido)

        barrio = self.indice.buscar(normalizar(str(respuesta.get("barrio", ""))))
        motivo = str(respuesta.get("motivo", "")).strip()
        if barrio is None:                      # la IA no lo identificó: ayuda la regex
            barrio, palabra, _ = self._buscar_barrio(texto)
            if barrio is not None:
                motivo += f" (barrio detectado por regex: '{palabra}')"
        gravedad = max(1, min(5, int(respuesta.get("gravedad", 2))))
        tokens = datos.get("eval_count", 0)
        segundos_gen = datos.get("eval_duration", 0) / 1e9
        return {
            "barrio": barrio,
            "gravedad": gravedad,
            "resumen": str(respuesta.get("resumen", "")).strip() or texto[:60],
            "motivo": motivo,
            "motor": f"IA local ({self.modelo})",
            "telemetria": f"{tokens} tokens · {tokens / segundos_gen:.1f} tokens/s" if segundos_gen else "",
        }

    def _post(self, ruta: str, payload: Dict[str, Any], timeout: float) -> Dict[str, Any]:
        pedido = urllib.request.Request(OLLAMA_URL + ruta, data=json.dumps(payload).encode("utf-8"),
                                        headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(pedido, timeout=timeout) as resp:
            return json.load(resp)

    # =========================================================================
    # MOTOR 2: EXPRESIONES REGULARES
    # =========================================================================
    def _buscar_barrio(self, texto: str) -> Tuple[Optional[int], Optional[str], List[str]]:
        """Busca TODAS las menciones de barrios y se queda con la más confiable.
        Nivel 3: pista fuerte antes ("estamos en", "frente a"...)
        Nivel 2: pista débil ("en", "desde"...)
        Nivel 1: sin pista (solo para nombres que no son palabras comunes)
        A igual nivel gana la que aparece primero.
        Devuelve (barrio, palabra_que_lo_disparó, otros_barrios_mencionados)."""
        t = normalizar(texto)
        candidatos: List[Tuple[int, int, int, str]] = []     # (nivel, posición, barrio, palabra)
        for m in self._patron_barrio.finditer(t):
            palabra = m.group(1)
            antes = t[:m.start()]
            if PISTA_FUERTE.search(antes):
                nivel = 3
            elif PISTA_DEBIL.search(antes):
                nivel = 2
            elif palabra in AMBIGUAS:
                continue                                       # "se golpeó la boca", "a las once"
            else:
                nivel = 1
            candidatos.append((nivel, m.start(), self.indice.buscar(palabra), palabra))
        if not candidatos:
            return None, None, []
        _, _, barrio, palabra = max(candidatos, key=lambda c: (c[0], -c[1]))
        otros = sorted({self.ciudad.nombre(c[2]) for c in candidatos if c[2] != barrio})
        return barrio, palabra, otros

    def _con_regex(self, texto: str) -> Dict[str, Any]:
        t = normalizar(texto)
        barrio, palabra_barrio, otros = self._buscar_barrio(texto)
        gravedad, disparadores, negadas = 0, [], []
        for nivel, patron in self._reglas:
            encontradas = []
            for m in patron.finditer(t):
                if NEGACION.search(t[:m.start()]):
                    negadas.append(m.group(0))                 # "no hay heridos": no suma
                else:
                    encontradas.append(m.group(0))
            if encontradas:
                disparadores.append(f"{nivel}: {', '.join(encontradas)}")
                gravedad = max(gravedad, nivel)
        if gravedad == 0:
            gravedad = 2
            disparadores.append("sin palabras clave -> 2 por defecto")
        if negadas:
            disparadores.append(f"ignoradas por negación: {', '.join(negadas)}")
        victimas = PATRON_VICTIMAS.search(t)
        if victimas:
            gravedad = min(5, gravedad + 1)
            disparadores.append(f"+1 por varias víctimas ('{victimas.group(0)}')")
        motivo = "reglas -> " + " | ".join(disparadores)
        if palabra_barrio:
            motivo += f" · barrio por '{palabra_barrio}'"
        if otros:
            motivo += f" (también se nombró: {', '.join(otros)}; revisar)"
        return {
            "barrio": barrio,
            "gravedad": gravedad,
            "resumen": texto.strip()[:70],
            "motivo": motivo,
            "motor": "Regex (plan B)",
            "telemetria": "",
        }


def _resumir_error(error: Exception) -> str:
    texto = str(error) or error.__class__.__name__
    if "timed out" in texto.lower():
        return "tardó demasiado"
    if "refused" in texto.lower() or "10061" in texto:
        return "Ollama no está abierto"
    return texto[:80]
