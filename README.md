# 🚑 Central de Emergencias — Programación 3

Simulador de despacho de ambulancias sobre un mapa de 37 de los 48 barrios de CABA (con coordenadas aproximadas).
Integra todas las unidades de la materia en un solo programa: **TADs hechos a mano con clases abstractas,
árboles, hash, grafos, eficiencia e IA local**.

- Solo necesita **Python 3.8 o más nuevo** (con Tkinter, que viene incluido en el instalador de Windows). **No hay que instalar librerías.**
- La IA es opcional: usa **Ollama** con `gemma4:12b`. Si no está, el programa usa un plan B con **expresiones regulares**.

---

## 1. Qué tiene que tener la otra computadora

| Programa | ¿Hace falta? | Dónde se baja |
|---|---|---|
| **Python 3** (3.8 o más nuevo) | Sí | https://www.python.org/downloads/ — al instalar, tildá **"Add python.exe to PATH"** y dejá tildado **"tcl/tk and IDLE"** (es Tkinter, lo que dibuja la ventana) |
| **Git for Windows** (trae **Git Bash**) | Para usar los comandos de abajo | https://git-scm.com/download/win |
| **Ollama** | No, es opcional | https://ollama.com/download |

> Si instalás Python o Git con Git Bash abierto, **cerralo y abrilo de nuevo** para que encuentre los programas nuevos.

---

## 2. Pasar el proyecto a la otra compu

### Opción A: por GitHub (recomendada)

**En tu compu**, en Git Bash. La carpeta ya es un repositorio de git (rama `main`):

```bash
cd ~/OneDrive/Documents/Prog3_CentralEmergencias
git add .
git commit -m "Central de Emergencias: versión para presentar"
```

Después creá un repositorio **vacío** en https://github.com/new (sin README ni .gitignore) y copiá su dirección:

```bash
git remote add origin https://github.com/TU_USUARIO/central-emergencias.git
git push -u origin main
```

La primera vez se abre el navegador para que inicies sesión en GitHub.

**En la compu de tu amiga**, en Git Bash:

```bash
cd ~
git clone https://github.com/TU_USUARIO/central-emergencias.git
cd central-emergencias
```

Si después cambiás algo en tu compu: `git add . && git commit -m "qué cambié" && git push`. En la de tu amiga se actualiza con `git pull`.

### Opción B: pendrive o zip

Copiá la carpeta entera (la carpeta `__pycache__` no hace falta). En la compu de tu amiga, abrí la carpeta en el Explorador, hacé clic derecho en un lugar vacío y elegí **"Open Git Bash here"** (en Windows 11 está en "Mostrar más opciones").
También podés entrar escribiendo la ruta. En Git Bash, la unidad `D:` se escribe `/d`:

```bash
cd /d/Prog3_CentralEmergencias
```

---

## 3. Correrlo (Git Bash)

**Paso 1. Verificar Python y Tkinter:**

```bash
py --version
py -c "import tkinter; print('Tkinter OK', tkinter.TkVersion)"
```

Tiene que mostrar la versión (3.8 o más; está probado con 3.13 y 3.14) y `Tkinter OK`. Si dice `py: command not found`, probá lo mismo con `python` en lugar de `py` y usá `python` en todos los comandos que siguen.

**Paso 2. Correr las pruebas.** Tarda 1 segundo y tiene que terminar en `29/29 pruebas correctas`:

```bash
py pruebas.py
```

**Paso 3. Abrir el programa:**

```bash
py main.py
```

**Otras formas de correrlo:**

```bash
py main.py --ventana 1366x768    # ventana de 1366x768, para ver cómo queda en un proyector
py main.py --autotest 25         # demo automática: recorre todas las funciones y se cierra sola
py eficiencia.py                 # las mediciones de eficiencia por consola (unos segundos)
```

Sin Git Bash también funciona: doble clic en **`ejecutar.bat`** (abre el programa) o en **`correr_pruebas.bat`** (corre las pruebas).

**Con el mouse sobre el mapa:**
- Clic en un **barrio**: entra una llamada. La gravedad se elige en la pestaña Central.
- Clic en una **calle**: la corta o la habilita.

---

## 4. La IA (opcional)

Sin la IA el programa funciona igual: en la pestaña IA destildá **"Usar IA"** y se usa el plan B con regex.

Para usarla, instalá Ollama desde https://ollama.com/download. Queda corriendo en segundo plano, con un ícono al lado del reloj. Después, en Git Bash:

```bash
ollama --version
ollama pull gemma4:12b                     # descarga el modelo, son unos 7.6 GB
ollama list                                # tiene que aparecer gemma4:12b
curl http://localhost:11434/api/tags       # si responde con texto JSON, Ollama está andando
```

Si `curl` no responde, iniciá Ollama a mano con `ollama serve &` o con el botón **Iniciar Ollama** del programa.

En el programa, andá a la pestaña **IA**, tocá **Verificar** y después **Precalentar modelo**. La primera carga tarda cerca de 40 s; después cada respuesta tarda unos segundos.

> **Si la compu no tiene placa de video o tiene poca memoria (menos de 16 GB)**, el modelo de 12b va a ser muy lento. Usá el plan B con regex. El programa también acepta otro modelo: si no encuentra `gemma4:12b`, usa el primer modelo `gemma` instalado y, si no hay ninguno, el primero de la lista.

---

## 5. Si algo no anda

| Problema | Solución |
|---|---|
| `py: command not found` y `python` tampoco anda | Instalá Python desde python.org tildando **"Add python.exe to PATH"**. Cerrá y abrí Git Bash. |
| `python` abre la Microsoft Store | Configuración → Aplicaciones → Configuración avanzada de aplicaciones → **Alias de ejecución de aplicaciones**: apagá `python.exe` y `python3.exe`. Después instalá Python desde python.org. |
| "Falta Tkinter" | Reinstalá Python desde python.org dejando tildado **"tcl/tk and IDLE"**. |
| La ventana no entra en la pantalla | `py main.py --ventana 1366x768` (o el tamaño de esa pantalla). |
| La IA no responde | No se cae nada: se usa la regex sola. Revisá la sección 4. |
| `git push` pide contraseña | GitHub ya no acepta la contraseña de la cuenta. Dejá que se abra el navegador para iniciar sesión. |
| Respaldo para la presentación | Grabá un video de la demo con **Win + Alt + R** (Xbox Game Bar). |

---

## Qué hay en cada archivo (y qué tema de la materia cubre)

| Archivo | Contenido | Unidad |
|---|---|---|
| `tads/abstractas.py` | **Clases abstractas** (módulo `abc`) con el contrato de cada TAD. Sin un método, Python no deja crear el objeto | 2 |
| `tads/cola.py` | Cola FIFO con nodos enlazados: la **ruta** de cada ambulancia | 3 |
| `tads/pila.py` | Pila con nodos enlazados: **deshacer** los cortes de calle y el recorrido **DFS** | 3 |
| `tads/lista.py` | **Lista doblemente enlazada**: el **registro de eventos** (agrega al final y borra el más viejo en O(1)) | 4 |
| `tads/cola_prioridad.py` | **Heap binario** en un arreglo, más la versión con lista ordenada. Las dos cumplen el mismo contrato | 3 |
| `tads/tabla_hash.py` | **Hash con encadenamiento**: función propia (base 31), tamaño primo, redimensión con factor de carga 0.75 | 6 |
| `tads/avl.py` | **AVL**: insertar y **eliminar** con rotaciones, recorridos **in/pre/postorden**, mediana en O(log n) y búsqueda por rango | 5 |
| `tads/grafo.py` | Grafo ponderado con **lista de adyacencia**. Las calles cortadas se guardan aparte | 7 |
| `algoritmos.py` | **BFS, DFS**, componentes conexas, calles críticas, **Dijkstra** (con heap y con arreglo), **Floyd–Warshall, Kruskal** (Union-Find) y **Prim** | 7 |
| `ciudad.py` | 37 barrios. Las calles salen del **grafo de Gabriel** (plano, sin cruces) | 7 |
| `simulacion.py` | Llamadas, despacho, ambulancias, cortes, cobertura, base nueva y conectividad | todas |
| `asistente_ia.py` | IA local (Ollama, salida JSON con esquema) más el plan B con **expresiones regulares** | 6 · 8 |
| `eficiencia.py` | **T(n)**, **O(n)** y casos **mejor/peor/promedio** de cada algoritmo, contra la medición: el cociente **t / f(n)** | 1 |
| `pruebas.py` | 29 pruebas que comparan cada algoritmo con otro independiente | — |
| `interfaz.py` | Ventana Tkinter (mapa más 5 pestañas) | — |

Todo el código tiene **type hints** y pasa `mypy` sin errores.

---

## Guion de la demo (unos 8 minutos)

**Antes de empezar:** abrí el programa y, en la pestaña **IA**, apretá **Precalentar modelo**. Dejá la velocidad en 1–2× y las llamadas en 8–12 por hora.

1. **La idea (30 s).** "Es una central de emergencias. Las llamadas entran a una cola de prioridad, la ambulancia más cercana sale con Dijkstra y todo está hecho con TADs propios, cada uno con su clase abstracta."
2. **Pestaña Central (1 min).**
   - Hacé clic en 3 o 4 barrios con gravedades distintas, mejor con todas las ambulancias ocupadas. En la tabla se ve que **sale primero la más grave** y que, a igual gravedad, sale la que llegó antes.
   - Las ambulancias se mueven con su ruta punteada: esa ruta es la **Cola**. El registro de abajo es la **Lista**.
3. **Cortar calles (1 min 30 s).**
   - Cortá con un clic 2 calles por donde va una ambulancia: recalcula la ruta en el momento.
   - En la pestaña Análisis, cortá **una** de las 2 calles de Puerto Madero y apretá **Conectividad (DFS)**: la otra aparece en violeta como **calle crítica**. Cortala también y vas a ver a Puerto Madero **incomunicado**.
   - Mostrá **↩ Deshacer**, que es la **Pila**.
4. **Pestaña Análisis (2 min).**
   - **Ver cobertura:** Floyd–Warshall arma la matriz 37×37 y el mapa se pinta del verde al rojo.
   - **¿Dónde abrir una base?:** criterio *minimax*. Sugiere Parque Avellaneda y baja el peor tiempo de ~19.5 a ~11 min. Después tocá **Abrir base sugerida**.
   - **Comparar** Núñez → Villa Lugano: Dijkstra (azul) contra BFS (naranja). **Menos calles no significa más rápido.**
   - **Tendido mínimo de fibra:** Kruskal y Prim dan **el mismo costo** y V − 1 tramos.
5. **Pestaña IA (1 min).** Tocá "Incendio en La Boca" y después **Interpretar y despachar**. Se ven el barrio, la gravedad y el **motivo**. Destildá "Usar IA" y repetí: el **plan B con regex** muestra qué palabras disparó cada regla. Probá "Se golpeó la boca, estamos en Flores": va a Flores, no a La Boca. Remarcá que **los datos no salen de la PC**.
6. **Pestaña Estructuras (45 s).**
   - El **arreglo interno del heap**, que no está ordenado.
   - La tabla hash con su factor de carga y sus expansiones.
   - El **AVL dibujado**: con n = 30 la altura es ~5, cuando un ABB sin balancear podría llegar a 30.
7. **Pestaña Eficiencia (1 min).**
   - Medí "Cola de prioridad": la lista ordenada (O(n²)) despega y el heap queda abajo. Arriba están **T(n)** y **O(n)** de cada uno. En la tabla, **t / f(n) se mantiene casi constante**, lo que confirma la cota.
   - Medí "Mejor, peor y promedio": el peor caso tarda el doble que el promedio y el mejor caso no crece con n.
8. **Cierre (15 s).** Corré `py pruebas.py`: 29 de 29 pruebas correctas.

---

## Preguntas que te pueden hacer

**¿Para qué sirven las clases abstractas?**
Definen el contrato del TAD: qué operaciones tiene, sin decir cómo se hacen. Por ejemplo, `ColaPrioridadABS` la cumplen el heap y la lista ordenada, así que el resto del programa puede usar cualquiera de las dos. Si a una implementación le falta un método, Python no deja crear el objeto (hay una prueba de eso).

**¿Por qué un heap y no una lista ordenada?**
Con el heap, insertar y extraer cuestan O(log n). Con la lista ordenada, insertar cuesta O(n): lo que no recorre buscando el lugar lo tiene que correr al insertar, así que T(n) = n²/2 en todos los casos. Se ve en la pestaña Eficiencia: con n = 8000 el heap tarda ~40 ms y la lista ~1200 ms.

**¿Qué es T(n) y qué son el mejor, el peor y el caso promedio?**
T(n) cuenta las operaciones dominantes según el tamaño n. Por ejemplo, una búsqueda secuencial tiene T(n) = 1 en el mejor caso (el elemento está primero), T(n) = n en el peor (no está) y T(n) = (n+1)/2 en promedio (si todas las posiciones son igual de probables). La O se queda con el término que más crece: O(n). El experimento "Mejor, peor y promedio" lo mide.

**¿Cómo se desempatan dos llamadas de igual gravedad?**
La prioridad es la tupla `(-gravedad, número de llegada)`. A igual gravedad gana la que llegó antes, así que la cola es estable (FIFO dentro de cada gravedad).

**¿Por qué un solo Dijkstra desde el incidente y no uno desde cada ambulancia?**
El grafo es no dirigido: la distancia de A a B es la misma que de B a A. Un único Dijkstra da la distancia a todas las ambulancias: O((V+E) log V) en lugar de multiplicar eso por la cantidad de ambulancias.

**¿Dijkstra funciona con pesos negativos?**
No. Cuando fija un vértice asume que ningún camino posterior lo va a mejorar, y eso solo vale con pesos ≥ 0. Acá los pesos son minutos, siempre positivos.

**¿Cuándo conviene Dijkstra con arreglo, O(V²)?**
En grafos densos. En el mapa (escaso, E ≈ 2V) gana el heap: con V = 800 tarda ~4 ms contra ~16–21 ms. Con V = 50 gana el arreglo, porque tiene menos costo fijo.

**¿Qué diferencia hay entre BFS y DFS? ¿Para qué usás DFS?**
BFS recorre por niveles con una **Cola** y encuentra el camino con menos calles. DFS avanza en profundidad con una **Pila** (la del proyecto, sin recursión). Lo uso para la conectividad:
- Un DFS desde cada barrio no visitado descubre una **componente conexa** entera. Si hay más de una, hay barrios incomunicados.
- Para las **calles críticas**, repito el DFS haciendo de cuenta que cada calle no existe. Si no llego al otro extremo, era la única conexión: O(E·(V+E)). El algoritmo de Tarjan lo hace en O(V+E), pero con V = 37 tarda menos de un milisegundo y es más fácil de verificar.

**¿Por qué Floyd–Warshall para la cobertura?**
Hacen falta todas las distancias entre pares: cada base contra cada barrio, y después cada candidato a base nueva. Con V = 37 son ~50 000 operaciones (1 ms) y el código son tres bucles.

**¿Y la clausura transitiva (Warshall)?**
Es saber si **hay** camino de i a j, sin importar cuánto mide. Sale de la matriz de Floyd: hay camino si y solo si `dist[i][j] < ∞`. En el programa se ve en gris en la capa de cobertura cuando los cortes aíslan un barrio, y las componentes conexas del DFS dan la misma información en O(V + E).

**¿Y la complejidad espacial (memoria)?**
- El grafo con lista de adyacencia ocupa O(V + E). Una matriz ocuparía O(V²), casi toda vacía en un mapa escaso.
- Floyd–Warshall necesita dos matrices V×V: O(V²).
- El heap, la tabla hash, el AVL y la lista ocupan O(n). El hash reserva cubetas de más (factor de carga ≤ 0.75) y cada nodo del AVL guarda altura y tamaño: más memoria a cambio de velocidad.

**¿Por qué Kruskal y Prim pueden dar árboles distintos?**
El árbol abarcador mínimo puede no ser único si hay pesos repetidos, pero su costo total sí es único. Por eso las pruebas comparan el costo. Si los cortes parten el mapa, los dos arman un **bosque**, un árbol por cada parte. Prim vuelve a arrancar en cada parte que todavía no visitó.

**¿Cómo se elimina en un AVL?**
Como en un ABB:
- Si el nodo tiene 0 o 1 hijo, lo reemplaza ese hijo.
- Si tiene 2 hijos, se copia el **sucesor** (el menor del subárbol derecho) y se borra el sucesor de abajo.

Después, en el camino de vuelta a la raíz, se recalculan alturas y tamaños y se rota donde el factor de balance pase de ±1. La prueba borra 1000 de 1500 claves y verifica el árbol cada 50 eliminaciones.

**¿Para qué el AVL si ya hay una tabla hash?**
Sirven para cosas distintas:
- El **hash** busca por clave exacta (el ID) en O(1).
- El **AVL** mantiene el **orden**: mínimo, máximo, mediana y "cuántas llegadas tardaron más de X". Eso es imposible de hacer eficientemente en un hash.

**¿Cómo calculás la mediana?**
Cada nodo del AVL guarda el tamaño de su subárbol, así que el k-ésimo menor sale en O(log n). Con n impar es el del medio. Con n par se promedian los dos centrales.

**¿Por qué en la medición la tabla hash parece más lenta que el AVL?**
Por la **constante oculta**. Mi función de hash recorre en Python los 10 caracteres de cada clave. O(1) significa que el tiempo **no crece** con n (la columna t/f(n) queda fija), no que sea más rápido para cualquier n. El AVL sí crece de a poco (log n), y con n bastante más grande el hash termina ganando.

**¿Qué pasa con las colisiones?**
Se resuelven por encadenamiento: cada cubeta es una lista. Si el factor de carga pasa de 0.75, la tabla se expande al primo siguiente al doble y re-dispersa todas las claves (rehash).

**¿Por qué una lista doblemente enlazada para el registro de eventos?**
Se agrega siempre al final y, cuando hay más de 500, se borra el más viejo del principio. Con nodos enlazados y punteros a los dos extremos, las dos cosas son O(1). Con una lista de Python, borrar del principio es O(n) porque corre todos los elementos.

**¿Qué es el grafo de Gabriel?**
Dos barrios se conectan si no hay otro barrio dentro del círculo que tiene a esa calle como diámetro. Sale un grafo plano (sin cruces), conexo y parecido a una red vial. Una prueba verifica que ningún par de calles se cruce.

**¿Y si la IA se equivoca o inventa?**
- La respuesta está restringida por un **esquema JSON**: el barrio tiene que ser uno de la lista (enum) y la gravedad un entero de 1 a 5.
- Siempre muestra el **motivo**, así el operador puede auditar la decisión.
- Si falla, entra el plan B con regex.
- Corre **localmente** por la privacidad de los datos de salud (es el tema de ética de la unidad 8).

**¿Cómo evita la regex confundir "me golpeé la boca" con el barrio La Boca?**
Busca todas las menciones de barrios y se queda con la que tiene mejor **pista de lugar** antes:
1. Pista fuerte: "estamos en", "frente a".
2. Pista débil: "en".
3. Sin pista.

Las palabras que también son comunes ("boca", "once", "retiro") solo cuentan si tienen pista. Si se nombraron otros barrios, el motivo lo avisa. Además, una palabra de gravedad **negada** ("no hay heridos") no suma, y "paro de colectivos" no cuenta como paro cardíaco.

**¿Limitaciones o mejoras posibles?** (que lo digas vos suma)
- El despacho es **voraz**: elige la ambulancia libre más cercana *ahora*. No espera a una ocupada que se va a liberar al lado, ni reasigna.
- No hay **envejecimiento (aging)** en la cola: si el sistema se satura, una llamada leve puede esperar mucho (inanición).
- La regex sigue dependiendo de palabras clave fijas. Para frases raras conviene la IA.
- El tráfico es fijo y el mapa es aproximado.
- Mejoras posibles: A* con heurística euclídea, aging, tráfico según la hora.
