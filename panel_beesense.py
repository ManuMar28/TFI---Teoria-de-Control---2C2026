# -*- coding: utf-8 -*-
"""
Panel de control interactivo - Simulación del lazo térmico BeeSense
TFI Teoría de Control - UTN FRBA - K4572 - 2026

Permite:
  * cambiar todos los parámetros con deslizadores,
  * iniciar, pausar, avanzar ciclo a ciclo y reanudar la simulación,
  * ver los resultados parciales en todo momento,
  * cambiar parámetros con la simulación pausada (o en marcha) y ver el efecto:
    cada cambio queda marcado en los gráficos con una línea vertical.

Uso:
  python panel_beesense.py               -> abre el panel (requiere entorno con ventanas)
  python panel_beesense.py --sin-ventana -> corre 300 ciclos con los valores por defecto
                                            y muestra las métricas en consola (sirve en Colab)

Atajos de teclado en el panel: barra espaciadora = pausar/reanudar, flecha derecha = un ciclo.
"""

import sys
import csv
import numpy as np

# =============================================================================
# 1. Modelo y lazo de control (mismas ecuaciones que tp_tdc_v2.py)
# =============================================================================
H_EM = 0.1           # [V/°C] transductor LM35 + acondicionador x10
K0 = 0.04            # pérdida base (madera + apertura residual)
KV = 0.35            # pérdida convectiva extra con piquera 100 % abierta
ALPHA_MIN, ALPHA_MAX = 0.0, 90.0
T_SCAN = 15.0        # [s] duración real de un ciclo de scan
OLA = (100, 136)     # ciclos de la ola de calor programada
FRIO = (190, 226)    # ciclos del frente frío programado

PARAMS_DEFECTO = {
    'setpoint': 35.0,   # [°C] consigna
    'kp': 160.0,        # [°/V] ganancia proporcional
    'kd': 220.0,        # [°·ciclo/V] ganancia derivativa
    'banda': 0.5,       # [°C] banda muerta (±)
    'text': 20.0,       # [°C] temperatura exterior nominal
    'calor': 16.5,      # calor metabólico de la colonia
    'tau': 16.0,        # inercia térmica (C = tau/10)
    't_inicial': 22.0,  # [°C] temperatura interior al iniciar
    'pert': True,       # perturbaciones programadas activas
    'ola': 35.5,        # [°C] temperatura exterior durante la ola de calor
    'frio': 10.5,       # [°C] temperatura exterior durante el frente frío
    'velocidad': 20.0,  # [ciclos por segundo] velocidad de la animación
    'duracion': 300,    # [ciclos] duración de la simulación
}


def alpha_equilibrio(p):
    """Apertura que hace dT/dt = 0 con T_int = consigna (punto de equilibrio)."""
    q_met = p['calor'] * 0.05
    salto = p['setpoint'] - p['text']
    if salto <= 0:                       # afuera hace más calor que la consigna
        return ALPHA_MAX
    k_total = q_met / salto
    return float(np.clip((k_total - K0) * 90.0 / KV, ALPHA_MIN, ALPHA_MAX))


class Simulacion:
    """Estado de la simulación. Cada llamada a paso() ejecuta un ciclo de scan."""

    def __init__(self, params):
        self.p = dict(params)
        self.reiniciar()

    def reiniciar(self):
        self.k = 0
        self.T = [self.p['t_inicial']]   # temperatura interior
        self.Text, self.alpha, self.u, self.e = [], [], [], []
        self.error_prev = None           # None evita el "derivative kick" del ciclo 0
        self.alpha_actual = ALPHA_MIN    # piquera cerrada al inicio
        self.eventos = []                # (ciclo, descripción) de cada cambio de parámetros

    def t_exterior(self, k):
        if self.p['pert'] and OLA[0] <= k < OLA[1]:
            return self.p['ola']
        if self.p['pert'] and FRIO[0] <= k < FRIO[1]:
            return self.p['frio']
        return self.p['text']

    def paso(self):
        p, k = self.p, self.k
        T_k = self.T[-1]
        T_ext = self.t_exterior(k)
        theta_i = p['setpoint'] * H_EM
        a_eq = alpha_equilibrio(p)

        # A. Transductor  B. ADC 10 bits
        f_t = T_k * H_EM
        adc = int(np.clip(round((f_t / 5.0) * 1023), 0, 1023))
        f_dig = adc / 1023.0 * 5.0
        # C. Punto suma
        e_v = theta_i - f_dig
        e_c = e_v / H_EM
        # D. Derivada
        de = 0.0 if self.error_prev is None else (e_v - self.error_prev)
        self.error_prev = e_v
        # E. Ley de control PD por umbrales
        if abs(e_c) <= p['banda']:
            u = 0.0
            self.alpha_actual = a_eq
        else:
            if abs(e_c) <= 1.5:
                fz = 0.8
            elif abs(e_c) <= 2.5:
                fz = 1.1
            else:
                fz = 1.4
            u = -(fz * p['kp'] * e_v + p['kd'] * de)
            self.alpha_actual = float(np.clip(a_eq + u, ALPHA_MIN, ALPHA_MAX))
        # F. Proceso térmico
        perdida = (K0 + KV * self.alpha_actual / 90.0) * (T_k - T_ext)
        dT = (p['calor'] * 0.05 - perdida) / (p['tau'] / 10.0)

        self.Text.append(T_ext)
        self.alpha.append(self.alpha_actual)
        self.u.append(u)
        self.e.append(e_v)
        self.T.append(T_k + dT)
        self.k += 1

    # ------------------------------------------------------------------ métricas
    def zona(self, T):
        d = abs(T - self.p['setpoint'])
        if d <= self.p['banda']:
            return 'Normalidad'
        if d > 3.0:
            return 'FALLA'
        if d <= 1.5:
            return 'Error bajo'
        if d <= 2.5:
            return 'Error medio'
        return 'Error alto'

    def metricas(self):
        p, k = self.p, self.k
        T = np.array(self.T[:k + 1])
        sp = p['setpoint']
        m = {'ciclo': k, 'minutos': k * T_SCAN / 60.0, 'T': T[-1],
             'error_c': sp - T[-1], 'alpha': self.alpha[-1] if self.alpha else self.alpha_actual,
             'alpha_eq': alpha_equilibrio(p), 'zona': self.zona(T[-1])}
        en_banda = np.where(np.abs(T - sp) <= p['banda'])[0]
        if len(en_banda):
            t0 = int(en_banda[0])
            m['t_est'] = t0
            post = T[t0:]
            m['T_max'], m['T_min'] = post.max(), post.min()
            m['sobreimpulso'] = max(0.0, T[:t0 + 40].max() - sp) if T[0] < sp else max(0.0, sp - T[:t0 + 40].min())
            m['falla'] = int(np.sum(np.abs(post - sp) > 3.0))
        else:
            m['t_est'] = None
        ult = T[-20:]
        m['e_ss'] = sp - ult.mean()
        a = np.array(self.alpha)
        m['maniobras'] = int(np.sum(np.abs(np.diff(a)) > 0.01)) if len(a) > 1 else 0
        return m

    def texto_metricas(self):
        m = self.metricas()
        lineas = [
            f"Ciclo {m['ciclo']:4d}  ({m['minutos']:5.1f} min)",
            f"T interior : {m['T']:6.2f} °C   [{m['zona']}]",
            f"Error      : {m['error_c']:+6.2f} °C   ({m['error_c'] * H_EM:+.3f} V)",
            f"Piquera α  : {m['alpha']:6.1f}°   (α_eq = {m['alpha_eq']:.2f}°)",
            "-" * 40,
        ]
        if m['t_est'] is None:
            lineas.append("Establecimiento : todavía no entró en banda")
        else:
            lineas += [
                f"Establecimiento : {m['t_est']} ciclos ({m['t_est'] * T_SCAN / 60:.1f} min)",
                f"Sobreimpulso    : {m['sobreimpulso']:.2f} °C",
                f"T máx / mín     : {m['T_max']:.2f} / {m['T_min']:.2f} °C",
                f"Ciclos en falla : {m['falla']}",
            ]
        lineas += [f"Error medio (últ. 20 ciclos): {m['e_ss']:+.2f} °C",
                   f"Maniobras del servo : {m['maniobras']}"]
        if self.eventos:
            lineas.append("-" * 40)
            lineas.append("Cambios aplicados:")
            for c, d in self.eventos[-3:]:
                lineas.append(f"  ciclo {c}: {d}"[:44])
        return "\n".join(lineas)

    def exportar_csv(self, ruta):
        with open(ruta, 'w', newline='', encoding='utf-8') as fh:
            w = csv.writer(fh)
            w.writerow(['ciclo', 'tiempo_min', 'T_int_C', 'T_ext_C', 'error_V', 'u', 'alpha_grados'])
            for i in range(self.k):
                w.writerow([i, round(i * T_SCAN / 60, 2), round(self.T[i], 3), self.Text[i],
                            round(self.e[i], 4), round(self.u[i], 2), round(self.alpha[i], 2)])


# =============================================================================
# 2. Modo sin ventana (consola / Colab)
# =============================================================================
def correr_sin_ventana():
    sim = Simulacion(PARAMS_DEFECTO)
    while sim.k < PARAMS_DEFECTO['duracion']:
        sim.paso()
    print("=== BeeSense - simulación con parámetros por defecto ===")
    print(sim.texto_metricas())


# =============================================================================
# 3. Panel de control gráfico
# =============================================================================
def abrir_panel():
    import matplotlib.pyplot as plt
    from matplotlib.widgets import Slider, Button, CheckButtons

    sim = Simulacion(PARAMS_DEFECTO)
    estado = {'corriendo': False, 'acum': 0.0, 'pendiente': [], 'lineas_evento': [], 'estaticos': []}

    fig = plt.figure(figsize=(15, 9))
    try:
        fig.canvas.manager.set_window_title('BeeSense - Panel de control de la simulación')
    except Exception:
        pass
    fig.suptitle('BeeSense - Panel de control del lazo térmico', fontsize=14, fontweight='bold', x=0.33, y=0.985)

    # ---------------------------------------------------------------- gráficos
    ax1 = fig.add_axes([0.06, 0.57, 0.55, 0.37])
    ax2 = fig.add_axes([0.06, 0.33, 0.55, 0.19], sharex=ax1)
    ax3 = fig.add_axes([0.06, 0.07, 0.55, 0.19], sharex=ax1)
    l_T, = ax1.plot([], [], color='#1f77b4', lw=2, label='Temperatura interior θo')
    l_a, = ax2.plot([], [], color='#d95f02', lw=1.8, label='Apertura de piquera α')
    l_e, = ax3.plot([], [], color='#7570b3', lw=1.8, label='Temperatura exterior')
    ax1.set_ylabel('Temp. interior [°C]')
    ax2.set_ylabel('Ángulo servo [°]')
    ax3.set_ylabel('Temp. exterior [°C]')
    ax3.set_xlabel(f'Tiempo [ciclos de scan, 1 ciclo = {T_SCAN:.0f} s]')
    ax2.set_ylim(-5, 95)
    for ax in (ax1, ax2, ax3):
        ax.grid(True, alpha=0.3)
    plt.setp(ax1.get_xticklabels(), visible=False)
    plt.setp(ax2.get_xticklabels(), visible=False)

    def dibujar_estaticos():
        for a in estado['estaticos']:
            a.remove()
        estado['estaticos'] = []
        p = sim.p
        sp, b = p['setpoint'], p['banda']
        E = estado['estaticos']
        E.append(ax1.axhspan(sp - b, sp + b, color='#2f9e44', alpha=0.12, label=f'Banda muerta (±{b:.1f} °C)'))
        E.append(ax1.axhline(sp, color='red', ls='--', lw=1.2, label=f'Consigna {sp:.1f} °C'))
        E.append(ax1.axhline(sp + 3, color='orange', ls='--', alpha=0.8, label='Límites de falla (±3 °C)'))
        E.append(ax1.axhline(sp - 3, color='orange', ls='--', alpha=0.8))
        E.append(ax2.axhline(alpha_equilibrio(p), color='gray', ls=':', lw=1, label='α equilibrio'))
        if p['pert']:
            for a, b2, c in ((OLA[0], OLA[1], '#e8590c'), (FRIO[0], FRIO[1], '#1971c2')):
                for ax in (ax1, ax2, ax3):
                    E.append(ax.axvspan(a, b2, color=c, alpha=0.07))
        ax1.legend(loc='lower right', fontsize=8, ncol=2)
        ax2.legend(loc='upper right', fontsize=8)
        ax3.legend(loc='upper right', fontsize=8)
        ax1.set_xlim(0, max(p['duracion'], sim.k + 1))

    def ajustar_ejes():
        k = sim.k
        x = np.arange(k + 1)
        l_T.set_data(x, sim.T[:k + 1])
        l_a.set_data(x[:k], sim.alpha)
        l_e.set_data(x[:k], sim.Text)
        T = np.array(sim.T[:k + 1])
        sp = sim.p['setpoint']
        lo, hi = min(T.min(), sp - 4), max(T.max(), sp + 4)
        ax1.set_ylim(lo - 0.5, hi + 0.5)
        te = sim.Text + [sim.p['text'], sim.p['ola'] if sim.p['pert'] else sim.p['text'], sim.p['frio'] if sim.p['pert'] else sim.p['text']]
        ax3.set_ylim(min(te) - 3, max(te) + 3)
        if k >= ax1.get_xlim()[1]:
            ax1.set_xlim(0, k + 50)

    # --------------------------------------------------------------- controles
    X0, W = 0.775, 0.16
    def seccion(y, texto):
        fig.text(0.665, y, texto, fontsize=10.5, fontweight='bold', color='#333')

    def deslizador(y, etiqueta, clave, vmin, vmax, paso, fmt):
        ax = fig.add_axes([X0, y, W, 0.022])
        s = Slider(ax, etiqueta, vmin, vmax, valinit=PARAMS_DEFECTO[clave], valstep=paso, valfmt=fmt)
        s.label.set_fontsize(9)
        s.valtext.set_fontsize(9)
        s.on_changed(lambda v, c=clave, et=etiqueta: cambio_param(c, et, v))
        return s

    seccion(0.945, 'Controlador')
    sliders = {
        'setpoint': deslizador(0.91, 'Consigna [°C]', 'setpoint', 30, 38, 0.5, '%.1f'),
        'kp': deslizador(0.88, 'Kp [°/V]', 'kp', 0, 400, 10, '%.0f'),
        'kd': deslizador(0.85, 'Kd [°·ciclo/V]', 'kd', 0, 500, 10, '%.0f'),
        'banda': deslizador(0.82, 'Banda muerta ±[°C]', 'banda', 0.1, 2.0, 0.1, '%.1f'),
    }
    seccion(0.785, 'Proceso y entorno')
    sliders.update({
        'text': deslizador(0.75, 'T exterior [°C]', 'text', 0, 40, 0.5, '%.1f'),
        'calor': deslizador(0.72, 'Calor metabólico', 'calor', 5, 30, 0.5, '%.1f'),
        'tau': deslizador(0.69, 'Inercia térmica', 'tau', 4, 40, 1, '%.0f'),
        't_inicial': deslizador(0.66, 'T inicial [°C]', 't_inicial', 10, 40, 0.5, '%.1f'),
    })
    seccion(0.625, 'Perturbaciones programadas')
    ax_chk = fig.add_axes([0.665, 0.585, 0.30, 0.032])
    ax_chk.set_frame_on(False)
    chk = CheckButtons(ax_chk, ['Activar ola de calor (ciclos 100-135) y frente frío (190-225)'], [PARAMS_DEFECTO['pert']])
    for t in chk.labels:
        t.set_fontsize(8.5)
    sliders.update({
        'ola': deslizador(0.555, 'Ola de calor [°C]', 'ola', 20, 45, 0.5, '%.1f'),
        'frio': deslizador(0.525, 'Frente frío [°C]', 'frio', -5, 25, 0.5, '%.1f'),
    })
    seccion(0.49, 'Simulación')
    sliders.update({
        'velocidad': deslizador(0.455, 'Velocidad [ciclos/s]', 'velocidad', 1, 100, 1, '%.0f'),
        'duracion': deslizador(0.425, 'Duración [ciclos]', 'duracion', 100, 1000, 50, '%.0f'),
    })

    nombres_btn = [('Iniciar', 0.665), ('Pausar', 0.725), ('+1 ciclo', 0.785), ('Reiniciar', 0.845), ('Guardar', 0.905)]
    botones = {}
    for nombre, x in nombres_btn:
        botones[nombre] = Button(fig.add_axes([x, 0.37, 0.055, 0.035]), nombre)
        botones[nombre].label.set_fontsize(9)

    ax_txt = fig.add_axes([0.665, 0.03, 0.31, 0.32])
    ax_txt.set_xticks([]); ax_txt.set_yticks([])
    ax_txt.set_facecolor('#f6f8fa')
    txt = ax_txt.text(0.03, 0.97, '', va='top', ha='left', family='monospace', fontsize=8.6, transform=ax_txt.transAxes)
    estado_txt = fig.text(0.665, 0.355, '', fontsize=9, color='#555')

    # ---------------------------------------------------------------- lógica
    def cambio_param(clave, etiqueta, valor):
        anterior = sim.p[clave]
        sim.p[clave] = int(valor) if clave == 'duracion' else float(valor)
        if clave in ('velocidad', 'duracion'):
            if clave == 'duracion':
                ax1.set_xlim(0, max(sim.p['duracion'], sim.k + 1))
            fig.canvas.draw_idle()
            return
        if clave == 't_inicial' and sim.k == 0:
            sim.T[0] = sim.p['t_inicial']
        if sim.k > 0 and clave != 't_inicial':
            estado['pendiente'].append(f"{etiqueta.split(' [')[0]} {anterior:g}→{valor:g}")
        dibujar_estaticos()
        actualizar_texto()
        fig.canvas.draw_idle()

    def cambio_check(_):
        sim.p['pert'] = chk.get_status()[0]
        if sim.k > 0:
            estado['pendiente'].append('perturb. ' + ('ON' if sim.p['pert'] else 'OFF'))
        dibujar_estaticos()
        fig.canvas.draw_idle()
    chk.on_clicked(cambio_check)

    def registrar_eventos():
        if estado['pendiente']:
            desc = ', '.join(estado['pendiente'])
            sim.eventos.append((sim.k, desc))
            for ax in (ax1, ax2, ax3):
                estado['lineas_evento'].append(ax.axvline(sim.k, color='#444', ls='-.', lw=0.9, alpha=0.7))
            estado['lineas_evento'].append(ax1.text(sim.k + 1, ax1.get_ylim()[1], f' {len(sim.eventos)}',
                                                    va='top', fontsize=8, color='#444'))
            estado['pendiente'] = []

    def actualizar_texto():
        txt.set_text(sim.texto_metricas())
        if sim.k >= sim.p['duracion']:
            estado_txt.set_text('Simulación finalizada (subí la duración para continuar)')
        elif estado['corriendo']:
            estado_txt.set_text('En marcha...')
        elif sim.k == 0:
            estado_txt.set_text('Listo para iniciar')
        else:
            estado_txt.set_text('En pausa: resultados parciales. Podés cambiar parámetros y reanudar.')

    def avanzar(n):
        for _ in range(n):
            if sim.k >= sim.p['duracion']:
                estado['corriendo'] = False
                botones['Pausar'].label.set_text('Pausar')
                break
            registrar_eventos()
            sim.paso()
        ajustar_ejes()
        actualizar_texto()
        fig.canvas.draw_idle()

    INTERVALO = 50  # ms
    timer = fig.canvas.new_timer(interval=INTERVALO)
    def tick():
        if not estado['corriendo']:
            return
        estado['acum'] += sim.p['velocidad'] * INTERVALO / 1000.0
        n = int(estado['acum'])
        if n:
            estado['acum'] -= n
            avanzar(n)
    timer.add_callback(tick)
    timer.start()

    def iniciar(_=None):
        limpiar()
        estado['corriendo'] = True
        botones['Pausar'].label.set_text('Pausar')
        actualizar_texto()

    def pausar(_=None):
        if sim.k == 0 and not estado['corriendo']:
            return
        estado['corriendo'] = not estado['corriendo']
        botones['Pausar'].label.set_text('Pausar' if estado['corriendo'] else 'Reanudar')
        if not estado['corriendo']:
            print("\n--- Resultados parciales (pausa) ---\n" + sim.texto_metricas())
        actualizar_texto()
        fig.canvas.draw_idle()

    def un_ciclo(_=None):
        estado['corriendo'] = False
        botones['Pausar'].label.set_text('Reanudar')
        avanzar(1)

    def limpiar():
        sim.reiniciar()
        estado['pendiente'] = []
        for a in estado['lineas_evento']:
            a.remove()
        estado['lineas_evento'] = []
        dibujar_estaticos()
        ajustar_ejes()

    def reiniciar(_=None):
        estado['corriendo'] = False
        botones['Pausar'].label.set_text('Pausar')
        limpiar()
        actualizar_texto()
        fig.canvas.draw_idle()

    def guardar(_=None):
        fig.savefig('panel_beesense_resultados.png', dpi=150)
        sim.exportar_csv('panel_beesense_datos.csv')
        estado_txt.set_text('Guardado: panel_beesense_resultados.png y panel_beesense_datos.csv')
        fig.canvas.draw_idle()

    botones['Iniciar'].on_clicked(iniciar)
    botones['Pausar'].on_clicked(pausar)
    botones['+1 ciclo'].on_clicked(un_ciclo)
    botones['Reiniciar'].on_clicked(reiniciar)
    botones['Guardar'].on_clicked(guardar)

    def tecla(ev):
        if ev.key == ' ':
            pausar() if sim.k > 0 or estado['corriendo'] else iniciar()
        elif ev.key == 'right':
            un_ciclo()
    fig.canvas.mpl_connect('key_press_event', tecla)

    dibujar_estaticos()
    ajustar_ejes()
    actualizar_texto()
    fig._beesense = (sim, avanzar, iniciar, pausar, sliders, estado)   # referencias vivas para los widgets
    return fig


if __name__ == '__main__':
    if '--sin-ventana' in sys.argv:
        correr_sin_ventana()
    else:
        import matplotlib.pyplot as plt
        abrir_panel()
        plt.show()
