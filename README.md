# BeeSense – Control térmico de lazo cerrado de una colmena inteligente

**Trabajo Final Integrador – Teoría de Control (Tecnologías de la Automatización)**
UTN FRBA · Curso K4572 · 2° cuatrimestre 2026 · Prof. Omar Oscár Civale
Alumno: Manuel Martínez (209.074-0)

Este programa simula el sistema de control de lazo cerrado que regula la temperatura de la cámara de cría de la colmena inteligente BeeSense. El controlador mueve con un servomotor la compuerta de la piquera para mantener la colmena en **35 °C ± 0,5 °C**, usando una ley de control **PD por umbrales**. La simulación ejecuta 300 ciclos de scan (1 ciclo = 15 s, 75 minutos en total). Incluye un arranque en frío y dos perturbaciones: una ola de calor y un frente frío.

![Resultado de la simulación](img/beesense_simulacion.png)

---

## Link al código

**Repositorio:** https://github.com/USUARIO/beesense-control-termico

**Archivo principal:** [`tp_tdc_v2.py`](tp_tdc_v2.py)

El repositorio es **público**, así que se puede ver, descargar y ejecutar sin cuenta de GitHub y sin pedir permisos.

---

## Recursos necesarios

| Recurso | Versión | Para qué se usa |
|---|---|---|
| Python | 3.9 o superior (probado con 3.13) | Lenguaje del programa |
| NumPy | 1.21 o superior (probado con 2.5) | Cálculo numérico y vectores de señales |
| Matplotlib | 3.5 o superior (probado con 3.11) | Gráficos de la respuesta dinámica |

- **Hardware:** cualquier PC. La simulación tarda menos de un segundo.
- **Sistema operativo:** Windows, macOS o Linux.
- **Alternativa sin instalar nada:** un navegador y una cuenta de Google, para correrlo en Google Colab (opción A).

---

## Instrucciones de acceso y ejecución

### Opción A – Google Colab (sin instalar nada)

1. Entrar a https://colab.research.google.com y crear un **cuaderno nuevo**.
2. Pegar esto en una celda y ejecutarla con **Shift + Enter**:

   ```python
   !wget -q https://raw.githubusercontent.com/USUARIO/beesense-control-termico/main/tp_tdc_v2.py
   %run tp_tdc_v2.py
   ```

3. Debajo de la celda aparecen el tablero de control, las métricas y el gráfico.

### Opción B – En la computadora, con Git

```bash
git clone https://github.com/USUARIO/beesense-control-termico.git
cd beesense-control-termico
pip install -r requirements.txt
python tp_tdc_v2.py
```

### Opción C – En la computadora, sin Git

1. En la página del repositorio, hacer clic en **Code → Download ZIP** y descomprimir el archivo.
2. Abrir una terminal en esa carpeta y ejecutar:

   ```bash
   pip install -r requirements.txt
   python tp_tdc_v2.py
   ```

> En algunos sistemas los comandos son `pip3` y `python3`.

---

## Qué produce el programa

1. **Tablero de control en consola.** Muestra las señales del lazo en tres ventanas: el arranque (ciclos 0–12), la ola de calor (99–108) y el frente frío (189–198). Por cada ciclo se ven la temperatura interior y exterior, la realimentación f(t), el error e(t), la señal de control u[kT] y el ángulo de la piquera α.
2. **Métricas de desempeño:** proceso linealizado Gp(s), ganancia de lazo, tiempo de establecimiento, sobreimpulso, error en estado estable, extremos ante cada perturbación, ciclos en falla y cantidad de maniobras del servo.
3. **Gráfico de tres paneles** (temperatura interna, apertura de la piquera y temperatura exterior). Se muestra en pantalla y se guarda como `beesense_simulacion.png` en la carpeta donde se ejecuta.

Resultados esperados:

| Métrica | Valor |
|---|---|
| Proceso linealizado | Gp(s) ≈ −1,06 / (29,1·s + 1) [°C/°] |
| Tiempo de establecimiento | 44 ciclos ≈ 11 min, sin sobreimpulso |
| Régimen normal | 34,72 – 34,93 °C (error ≈ +0,15 °C) |
| Ola de calor (35,5 °C exterior) | máx. 38,06 °C con α ≈ 73° |
| Frente frío (10,5 °C exterior) | mín. 32,49 °C con α = 0° (saturado) |
| Maniobras del servomotor | 22 |

---

## Estructura del programa

Cada iteración del lazo principal es un ciclo de scan. Cada bloque del código corresponde a un bloque del diagrama de control:

| Bloque | Elemento del lazo | Operación |
|---|---|---|
| A | Transductor (Hem = 0,1 V/°C) | °C → V |
| B | ADC de 10 bits | Cuantización a 1024 niveles |
| C | Punto suma | e = θi − f |
| D | Término derivativo | Δe / T |
| E | Ley de control PD por umbrales | Zonas, banda muerta y saturación 0°–90° |
| F | Proceso térmico | Balance de energía de la colmena (ecuación de diferencias) |

### Parámetros que se pueden modificar

Están al principio del archivo:

| Variable | Valor | Significado |
|---|---|---|
| `T_setpoint` | 35.0 | Consigna [°C] |
| `Kp`, `Kd` | 160, 220 | Ganancias proporcional y derivativa |
| `zona_muerta` | 0.5 | Banda de normalidad [°C] |
| `T_int[0]` | 22.0 | Temperatura inicial [°C] |
| `T_ext[P1[0]:P1[1]]` | 35.5 | Amplitud de la ola de calor [°C] |
| `T_ext[P2[0]:P2[1]]` | 10.5 | Amplitud del frente frío [°C] |

---

## Contenido del repositorio

```
beesense-control-termico/
├── README.md                  ← este archivo
├── tp_tdc_v2.py               ← programa de simulación
├── requirements.txt           ← bibliotecas necesarias
└── img/
    └── beesense_simulacion.png  ← gráfico de resultados
```

---

## Referencias

- Karunya Institute of Technology and Sciences (2024). *BeeSense: Smart Beehive Monitoring System for Sustainable Apiculture*. Conferencia IEEE.
- Apicultura y Miel. *BeeSense: propuesta de colmena inteligente digital*. https://apiculturaymiel.com/investigacion/beesense-propuesta-colmena-inteligente-digital/
