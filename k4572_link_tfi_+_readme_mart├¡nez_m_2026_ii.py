# -*- coding: utf-8 -*-
"""
TP Integrador - Teoría de Control (UTN FRBA)
Simulación del lazo cerrado de control térmico de la colmena BeeSense
Versión 2 (corregida)

Cambios respecto de la versión 1:
  1. alpha_eq se CALCULA a partir del modelo (apertura de equilibrio real, ~3.86°)
     en lugar de fijarse a mano en 5° (con 5° la colmena se estabilizaba en 33.9 °C).
  2. Dentro de la banda muerta el servo vuelve a alpha_eq en lugar de quedarse
     en el último ángulo. Esto elimina el ciclo límite (serrucho) del régimen normal.
  3. Temperatura inicial = 22 °C (coincide con el informe).
  4. Se calculan y muestran las métricas de desempeño (tiempo de establecimiento,
     extremos ante cada perturbación, error en estado estable, maniobras del servo,
     ciclos en falla) para la sección de Resultados del informe.
  5. Se calcula la linealización del proceso Gp(s) = K / (tau_eff·s + 1).
  6. Gráficos: zonas de perturbación sombreadas y exportación a PNG.
"""

import numpy as np
import matplotlib.pyplot as plt

# =============================================================================
# 1. Parámetros generales de simulación
# =============================================================================
ciclos = 300
T_scan = 15.0            # [s] tiempo real de cada ciclo de scan (solo para informar)
dt = 1.0                 # paso temporal normalizado: 1 = un ciclo de scan
t = np.arange(0, ciclos, dt)

# =============================================================================
# 2. Parámetros del lazo de control BeeSense
# =============================================================================
T_setpoint = 35.0        # [°C] consigna de la cámara de cría
H_em = 0.1               # [V/°C] transductor (sensor + acondicionador x10)
theta_i = T_setpoint * H_em   # 3.5 V -> entrada de referencia (escalón 3.5 V·1/s)

Kp = 160.0               # [°/V] ganancia proporcional
Kd = 220.0               # [°·ciclo/V] ganancia derivativa
zona_muerta = 0.5        # [°C] banda de normalidad (±0.5 °C  ==  ±0.05 V)

ALPHA_MIN, ALPHA_MAX = 0.0, 90.0   # [°] recorrido del servo (0° = apertura mínima residual)

# =============================================================================
# 3. Modelo físico del proceso térmico (colmena)
#    dT/dt = [Q_met - (k0 + kv·alpha/90)·(T_int - T_ext)] / C
# =============================================================================
tau = 16.0               # parámetro de inercia térmica (C = tau/10)
calor_metabolico = 16.5  # aporte térmico de la colonia
coef_ventilacion = 0.35  # pérdida convectiva extra con piquera 100% abierta
k0 = 0.04                # pérdida base (madera + apertura residual)

Q_met = calor_metabolico * 0.05
C_term = tau / 10.0
T_ext_nominal = 20.0

def calcular_alpha_eq(T_int_obj, T_ext):
    """Apertura que hace dT/dt = 0 con T_int = T_int_obj (punto de equilibrio)."""
    k_total = Q_met / (T_int_obj - T_ext)
    return float(np.clip((k_total - k0) * 90.0 / coef_ventilacion, ALPHA_MIN, ALPHA_MAX))

alpha_eq = calcular_alpha_eq(T_setpoint, T_ext_nominal)   # ≈ 3.86°

# Linealización alrededor del punto de trabajo (35 °C int / 20 °C ext / alpha_eq)
k_eq = k0 + coef_ventilacion * alpha_eq / 90.0
tau_eff = C_term / k_eq                                            # [ciclos]
K_term = -(coef_ventilacion / 90.0) * (T_setpoint - T_ext_nominal) / k_eq   # [°C/°]

# =============================================================================
# 4. Vectores de registro y perturbaciones
# =============================================================================
T_int = np.zeros(ciclos)
T_int[0] = 22.0                       # arranque en frío
T_ext = np.ones(ciclos) * T_ext_nominal
angulo_servo = np.zeros(ciclos)
senal_control = np.zeros(ciclos)

P1 = (100, 136)   # Perturbación 1: ola de calor / sol directo (pulso)
P2 = (190, 226)   # Perturbación 2: frente frío / viento nocturno (pulso)
T_ext[P1[0]:P1[1]] = 35.5
T_ext[P2[0]:P2[1]] = 10.5

error_v_prev = 0.0
alpha_actual = 0.0        # piquera cerrada al inicio para calentar

def imprimir_log(k, T_o, T_amb, f_v, err_v, u_pd, alpha):
    print(f"Ciclo: {k:3d} | Temp. Int: {T_o:5.2f}°C | Temp. Ext: {T_amb:4.1f}°C | f(t): {f_v:4.2f}V")
    print(f"Error e(t): {err_v:+6.3f}V | Señal Control u[kT]: {u_pd:+6.2f} | Ángulo Piquera α: {alpha:5.1f}°")
    print("-" * 78)

print("=== TABLERO DE CONTROL BEESENSE - INICIO DE SIMULACIÓN ===\n")
print(f"Apertura de equilibrio calculada alpha_eq = {alpha_eq:.2f}°\n")

# =============================================================================
# 5. Lazo de control (un ciclo de scan por iteración)
# =============================================================================
for k in range(ciclos - 1):
    # A. Transductor: °C -> V
    f_t = T_int[k] * H_em

    # B. ADC de 10 bits (0..5 V -> 0..1023): señal analógica -> digital
    adc_val = int(np.clip(round((f_t / 5.0) * 1023), 0, 1023))
    f_digital = (adc_val / 1023.0) * 5.0

    # C. Punto suma: e = theta_i - f
    error_v = theta_i - f_digital
    error_c = error_v / H_em

    # D. Término derivativo
    de_dt = (error_v - error_v_prev) / dt
    error_v_prev = error_v

    # E. Ley de control PD por umbrales (acción inversa: u = -(...))
    if abs(error_c) <= zona_muerta:
        u_kt = 0.0
        alpha_actual = alpha_eq          # vuelve al equilibrio y queda quieto
    else:
        if abs(error_c) <= 1.5:
            factor_umbral = 0.8          # zona de error bajo
        elif abs(error_c) <= 2.5:
            factor_umbral = 1.1          # zona de error medio
        else:
            factor_umbral = 1.4          # zona de error alto
        u_kt = -(factor_umbral * Kp * error_v + Kd * de_dt)
        alpha_actual = float(np.clip(alpha_eq + u_kt, ALPHA_MIN, ALPHA_MAX))

    senal_control[k] = u_kt
    angulo_servo[k] = alpha_actual

    if (0 <= k <= 12) or (99 <= k <= 108) or (189 <= k <= 198):
        imprimir_log(k, T_int[k], T_ext[k], f_digital, error_v, u_kt, alpha_actual)

    # F. Proceso térmico Gp
    perdida_convectiva = (k0 + coef_ventilacion * (alpha_actual / 90.0)) * (T_int[k] - T_ext[k])
    dT = (Q_met - perdida_convectiva) / C_term
    T_int[k + 1] = T_int[k] + dT * dt

angulo_servo[-1] = angulo_servo[-2]

# =============================================================================
# 6. Métricas de desempeño (para la sección Resultados)
# =============================================================================
en_banda = np.abs(T_int - T_setpoint) <= zona_muerta
t_est = int(np.argmax(en_banda))
reg = slice(60, P1[0])                         # régimen normal ya establecido
e_ss = T_setpoint - T_int[reg].mean()
maniobras = int(np.sum(np.abs(np.diff(angulo_servo)) > 0.01))
falla_alta = int(np.sum(T_int > 38.0))
falla_baja = int(np.sum(T_int[t_est:] < 32.0))  # se excluye el arranque en frío

def eq_temp(Te, a):
    return Te + Q_met / (k0 + coef_ventilacion * a / 90.0)

print("\n=== RESULTADOS ===")
print(f"Linealización:  Gp(s) ≈ {K_term:.2f} / ({tau_eff:.1f}·s + 1)  [°C/°]"
      f"  (tau_eff ≈ {tau_eff:.0f} ciclos ≈ {tau_eff*T_scan/60:.1f} min)")
print(f"Ganancia de lazo (zona baja): {0.8*Kp*abs(K_term)*H_em:.1f}  (adimensional)")
print(f"Tiempo de establecimiento a ±0.5 °C: {t_est} ciclos ≈ {t_est*T_scan/60:.1f} min")
print(f"Sobreimpulso en el arranque: {max(0, T_int[:P1[0]].max()-T_setpoint):.2f} °C")
print(f"Régimen normal: {T_int[reg].min():.2f} – {T_int[reg].max():.2f} °C  |  e_ss ≈ {e_ss:+.2f} °C")
print(f"Ola de calor:  T_max = {T_int[P1[0]:P1[1]+5].max():.2f} °C | α ≈ {angulo_servo[P1[0]+15:P1[1]].mean():.0f}°"
      f" | mínimo posible con α=90°: {eq_temp(35.5, 90):.2f} °C")
print(f"Frente frío:   T_min = {T_int[P2[0]:P2[1]+5].min():.2f} °C | α = {angulo_servo[P2[0]+5:P2[1]].mean():.0f}° (saturado)"
      f" | equilibrio si persiste: {eq_temp(10.5, 0):.2f} °C")
print(f"Ciclos en falla (>38 °C): {falla_alta}  |  (<32 °C, tras arranque): {falla_baja}")
print(f"Maniobras del servo: {maniobras}")

# =============================================================================
# 7. Gráficos para el informe
# =============================================================================
fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(11, 8.5), sharex=True)

for ax in (ax1, ax2, ax3):
    ax.axvspan(*P1, color='#e8590c', alpha=0.08)
    ax.axvspan(*P2, color='#1971c2', alpha=0.08)
    ax.grid(True, alpha=0.3)

ax1.axhspan(34.5, 35.5, color='#2f9e44', alpha=0.10, label='Banda de normalidad (±0.5 °C)')
ax1.plot(t, T_int, color='#1f77b4', linewidth=2, label='Temperatura interna θo(t)')
ax1.axhline(35.0, color='red', linestyle='--', linewidth=1.2, label='Setpoint 35 °C')
ax1.axhline(38.0, color='orange', linestyle='--', alpha=0.8, label='Límites de falla (32 / 38 °C)')
ax1.axhline(32.0, color='orange', linestyle='--', alpha=0.8)
ax1.text(P1[0] + 1, 39.0, 'Ola de calor', fontsize=9, color='#c2410c')
ax1.text(P2[0] + 1, 39.0, 'Frente frío', fontsize=9, color='#1864ab')
ax1.set_ylim(21, 40)
ax1.set_ylabel('Temp. interna [°C]')
ax1.set_title('Simulación lazo cerrado BeeSense - Respuesta dinámica ante perturbaciones')
ax1.legend(loc='lower right', fontsize=8.5, ncol=2)

ax2.plot(t, angulo_servo, color='#d95f02', linewidth=1.8, label='Apertura de piquera α')
ax2.axhline(alpha_eq, color='gray', linestyle=':', linewidth=1, label=f'α equilibrio ({alpha_eq:.1f}°)')
ax2.set_ylabel('Ángulo servo [°]')
ax2.set_ylim(-5, 95)
ax2.legend(loc='upper right', fontsize=9)

ax3.plot(t, T_ext, color='#7570b3', linewidth=1.8, label='Perturbación: temp. exterior')
ax3.set_ylabel('Temp. exterior [°C]')
ax3.set_xlabel(f'Tiempo [ciclos de scan, 1 ciclo = {T_scan:.0f} s]')
ax3.legend(loc='upper right', fontsize=9)

plt.tight_layout()
plt.savefig('beesense_simulacion.png', dpi=200)
plt.show()
