# BeeSense – Control térmico de lazo cerrado de una colmena inteligente

**Trabajo Final Integrador – Teoría de Control (Tecnologías de la Automatización)**
UTN FRBA · Curso K4572 · 2° cuatrimestre 2026 · Prof. Omar Oscár Civale
Alumno: Manuel Martínez (209.074-0)

Este repositorio contiene la simulación del sistema de control de lazo cerrado que regula la temperatura de la cámara de cría de la colmena inteligente **BeeSense**. El controlador mueve con un servomotor la compuerta de la piquera para mantener la colmena en **35 °C ± 0,5 °C**, usando una ley de control **PD por umbrales**.

Hay dos programas:

| Programa | Para qué sirve |
|---|---|
| [`panel_beesense.py`](panel_beesense.py) | **Panel de control interactivo.** Permite cambiar los parámetros, iniciar, pausar, ver resultados parciales y reanudar con parámetros nuevos |
| [`k4572_link_tfi_+_readme_martínez_m_2026_ii.py`](https://github.com/ManuMar28/TFI---Teoria-de-Control---2C2026/blob/main/k4572_link_tfi_%2B_readme_mart%C3%ADnez_m_2026_ii.py) | **Simulación del informe.** Corre los 300 ciclos con los parámetros del TFI e imprime el tablero, las métricas y el gráfico |

Los dos usan el mismo modelo y la misma ley de control. Con los valores por defecto dan los mismos resultados.

![Panel de control interactivo](img/panel_beesense.png)

---

## Recursos necesarios

| Recurso | Versión | Para qué se usa |
|---|---|---|
| Python | 3.9 o superior (probado con 3.13) | Lenguaje de los programas |
| NumPy | 1.21 o superior | Cálculo numérico |
| Matplotlib | 3.5 o superior | Gráficos y panel interactivo |

- **Hardware:** cualquier PC. Cada simulación tarda menos de un segundo.
- **Sistema operativo:** Windows, macOS o Linux.
- **El panel interactivo necesita una computadora con pantalla**, porque abre una ventana. La simulación del informe también se puede correr en Google Colab, sin instalar nada.

---

## Instalación (una sola vez)

1. **Instalar Python** desde https://www.python.org/downloads/. En Windows, en la primera pantalla del instalador, **marcar la casilla "Add python.exe to PATH"**.
2. **Descargar este repositorio:** en esta página, **Code → Download ZIP**, y descomprimirlo. Si usás Git, también podés hacer `git clone https://github.com/ManuMar28/TFI---Teoria-de-Control---2C2026.git`.
3. **Abrir una terminal en la carpeta descomprimida.** En Windows: abrir la carpeta en el Explorador, escribir `cmd` en la barra de direcciones y presionar Enter.
4. **Instalar las bibliotecas:**

   ```bash
   pip install -r requirements.txt
   ```

> En macOS y Linux los comandos suelen ser `pip3` y `python3`.

---

## Uso del panel de control interactivo

```bash
python panel_beesense.py
```

Se abre una ventana con los gráficos a la izquierda (temperatura interior, apertura de la piquera y temperatura exterior) y los controles a la derecha.

### Controles

| Control | Qué hace |
|---|---|
| **Deslizadores** | Cambian la consigna, Kp, Kd, la banda muerta, la temperatura exterior, el calor metabólico, la inercia térmica, la temperatura inicial, la amplitud de la ola de calor y del frente frío, la velocidad y la duración. La marca roja de cada uno indica el valor original del TFI |
| **Casilla de perturbaciones** | Activa o desactiva la ola de calor (ciclos 100–135) y el frente frío (ciclos 190–225) |
| **Iniciar** | Arranca la simulación desde cero con los parámetros elegidos |
| **Pausar / Reanudar** | Detiene o continúa la simulación. Atajo: barra espaciadora |
| **+1 ciclo** | Avanza un solo ciclo de scan (15 s). Atajo: flecha derecha |
| **Reiniciar** | Borra la simulación y vuelve a cero |
| **Guardar** | Exporta `panel_beesense_resultados.png` (imagen del panel) y `panel_beesense_datos.csv` (datos ciclo a ciclo, se abre con Excel) |

### Resultados parciales

El cuadro inferior derecho se actualiza en todo momento. Muestra:

- el ciclo y el tiempo transcurrido;
- la temperatura actual y su zona: normalidad, error bajo, medio o alto, o falla;
- el error, la apertura de la piquera y la apertura de equilibrio αeq;
- el tiempo de establecimiento y el sobreimpulso;
- la temperatura máxima y mínima, y los ciclos en falla;
- el error medio y las maniobras del servo.

Al pausar, los resultados también se imprimen en la terminal.

### Cambiar parámetros y retomar

1. Pausar la simulación.
2. Mover los deslizadores que se quieran cambiar.
3. Reanudar.

Los cambios se aplican desde ese ciclo. En los gráficos queda una **línea vertical numerada** en el punto del cambio, y en el cuadro de resultados se anota qué cambió (por ejemplo, `ciclo 120: Kp 160→300`). Así se puede comparar el comportamiento antes y después.

### Ejemplo de uso

1. **Iniciar** con los valores por defecto.
2. Pausar cerca del ciclo 110, en plena ola de calor: la temperatura supera los 38 °C y entra en **falla**.
3. Subir **Kp** a 300 y reanudar: la piquera llega a 90° y la temperatura baja a 37,6 °C, el límite físico de la ventilación pasiva.
4. Probar luego con otra temperatura exterior, otra banda muerta u otra consigna, y observar cómo cambia la apertura de equilibrio αeq.

---

## Uso de la simulación del informe

### En la computadora

```bash
python "k4572_link_tfi_+_readme_martínez_m_2026_ii.py"
```

Las comillas son necesarias porque el nombre del archivo contiene `+` y una tilde.

### En Google Colab, sin instalar nada

1. Entrar a https://colab.research.google.com y crear un cuaderno nuevo.
2. Pegar esto en una celda y ejecutarla con **Shift + Enter**:

   ```python
   !wget -q -O simulacion.py "https://raw.githubusercontent.com/ManuMar28/TFI---Teoria-de-Control---2C2026/main/k4572_link_tfi_%2B_readme_mart%C3%ADnez_m_2026_ii.py"
   %run simulacion.py
   ```

El programa imprime el tablero de control en la consola, las métricas de desempeño y el gráfico de tres paneles. El gráfico también se guarda como `beesense_simulacion.png`.

![Resultado de la simulación](img/beesense_simulacion.png)

### Resultados esperados

| Métrica | Valor |
|---|---|
| Proceso linealizado | Gp(s) ≈ −1,06 / (29,1·s + 1) [°C/°] |
| Tiempo de establecimiento | 44 ciclos ≈ 11 min, sin sobreimpulso |
| Régimen normal | 34,72 – 34,93 °C (error ≈ +0,15 °C) |
| Ola de calor (35,5 °C exterior) | máx. 38,06 °C con α ≈ 73° |
| Frente frío (10,5 °C exterior) | mín. 32,49 °C con α = 0° (saturado) |
| Maniobras del servomotor | 22 |

---

## Estructura del lazo en el código

Cada ciclo de la simulación ejecuta los bloques del diagrama de control, en orden:

| Bloque | Elemento del lazo | Operación |
|---|---|---|
| A | Transductor (Hem = 0,1 V/°C) | °C → V |
| B | ADC de 10 bits | Cuantización a 1024 niveles |
| C | Punto suma | e = θi − f |
| D | Término derivativo | Δe / T |
| E | Ley de control PD por umbrales | Zonas de error, banda muerta y saturación de 0° a 90° |
| F | Proceso térmico | Balance de energía de la colmena (ecuación de diferencias) |

**Apertura de equilibrio (αeq):** es el ángulo de la piquera con el que el calor que generan las abejas es igual al que se pierde, por lo que la temperatura se mantiene en la consigna. Dentro de la banda muerta, el servo vuelve a αeq y queda quieto. Con 35 °C adentro y 20 °C afuera vale 3,86°.

---

## Solución de problemas

| Problema | Solución |
|---|---|
| `python` no se reconoce como comando | Reinstalar Python marcando "Add python.exe to PATH", o usar `py` en lugar de `python` |
| `No module named numpy` (o `matplotlib`) | Ejecutar `pip install -r requirements.txt` |
| El panel no abre ninguna ventana | El panel necesita una PC con pantalla; no funciona en Colab. Allí se puede usar `python panel_beesense.py --sin-ventana` para ver solo las métricas |

---

## Contenido del repositorio

```
TFI---Teoria-de-Control---2C2026/
├── README.md                                       ← este archivo
├── panel_beesense.py                               ← panel de control interactivo
├── k4572_link_tfi_+_readme_martínez_m_2026_ii.py   ← simulación del informe
├── requirements.txt                                ← bibliotecas necesarias
├── img/
│   ├── panel_beesense.png                          ← captura del panel
│   └── beesense_simulacion.png                     ← gráfico de resultados
└── K4572 - Link TFI + ReadMe - Martinez M - 2026-II.docx
```

---

## Referencias

- Karunya Institute of Technology and Sciences (2024). *BeeSense: Smart Beehive Monitoring System for Sustainable Apiculture*. Conferencia IEEE.
- Apicultura y Miel. *BeeSense: propuesta de colmena inteligente digital*. https://apiculturaymiel.com/investigacion/beesense-propuesta-colmena-inteligente-digital/
