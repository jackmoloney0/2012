"""CHRONOS_CORE (the motherboard) and main (the front panel)."""
from circ import Circuit
from engines import KEYS, SWITCHES, UPKEYS


def conns(child, **override):
    """Connect every pin of `child` to a CORE tunnel with the same name, except overrides."""
    m = {}
    for (_, _, lbl, _) in child.in_pins + child.out_pins:
        m[lbl] = override.get(lbl, lbl)
    return m


CORE_OUTS = [('D_H10', 4, None), ('D_H1', 4, None), ('D_M10', 4, None), ('D_M1', 4, None), ('D_S10', 4, None),
             ('D_S1', 4, None), ('D_T', 4, None), ('DP', 1, None), ('COLON', 1, None), ('LEG1', 7, None),
             ('LEG2', 7, None), ('AP', 7, None), ('P1', 4, None), ('P2', 4, None), ('P3', 4, None),
             ('P4', 4, None), ('PIP_COL', 1, None), ('PIP_CD', 1, None), ('PIP_SW', 1, None),
             ('LED_CLOCK', 1, 'M_CLOCK'), ('LED_ALARM', 1, 'M_ALARM'), ('LED_SW', 1, 'M_SW'), ('LED_CD', 1, 'M_CD'),
             ('LED_24H', 1, 'S_24H'), ('LED_SET', 1, 'S_SET'), ('LED_ARMED', 1, 'S_ARM'), ('LED_RING', 1, None),
             ('LED_MISSED', 1, 'MISSED'), ('LED_SW_RUN', 1, 'SW_RUN'), ('LED_SPLIT', 1, 'SW_HOLD'),
             ('LED_CD_RUN', 1, 'CD_RUN'), ('LED_CD_PAUSE', 1, 'CD_PAUSED'), ('LED_CD_DONE', 1, 'LED_DONE'),
             ('LED_ERR', 1, 'ERR_LED')]


def chronos_core(b):
    """b = dict of block circuits by name."""
    c = Circuit('CHRONOS_CORE')
    c.text(1700, 20, 'CHRONOS_CORE  -  the motherboard', 22, bold=True)
    c.text(1700, 50, 'Every block below runs ALL THE TIME from the same 32 Hz clock.  MODE (the display selection) only', 12)
    c.text(1700, 68, 'reaches KEY_ROUTER and DISPLAY_CONTROLLER - never CLOCK, ALARM, STOPWATCH or COUNTDOWN.', 12)
    c.text(1700, 86, 'That is why every function keeps running in the background (feature #27 frame buses carry the times).', 12)
    c.text(1700, 104, 'These rules are PROVEN on the saved file by tools/check_design.py (feature #28).', 12)
    c.step('PINS')
    for i, k in enumerate(['CLK', 'RST'] + KEYS + SWITCHES):
        c.pin_in(k, 120, 140 + 40 * i)
    for i, (lbl, w, net) in enumerate(CORE_OUTS):
        c.pin_out(lbl, 3500, 140 + 40 * i, w, net=net)
    # column 1: inputs and control
    c.text(700, 170, 'INPUTS + CONTROL', 14, bold=True)
    c.sub(b['TIMEBASE'], 800, 220, conns(b['TIMEBASE']), 'TB')
    c.sub(b['INPUT_CONDITIONER'], 800, 400, conns(b['INPUT_CONDITIONER']), 'INPUTS')
    c.sub(b['MODE_CONTROL'], 800, 1000, conns(b['MODE_CONTROL']), 'MODE')
    c.sub(b['KEY_ROUTER'], 800, 1240, conns(b['KEY_ROUTER']), 'ROUTER')
    c.sub(b['ERROR_LIGHT'], 800, 1780, conns(b['ERROR_LIGHT']), 'ERROR')
    # column 2: the four independent timing engines
    c.text(1700, 170, 'TIMING ENGINES (independent)', 14, bold=True)
    c.sub(b['CLOCK_ENGINE'], 1750, 220, conns(b['CLOCK_ENGINE'], SET='S_SET'), 'CLOCK')
    c.sub(b['ALARM_ENGINE'], 1750, 520, conns(b['ALARM_ENGINE'], SET='S_SET', ARM='S_ARM', DISMISS='P_DISMISS'),
          'ALARM')
    c.sub(b['STOPWATCH_ENGINE'], 1750, 920, conns(b['STOPWATCH_ENGINE'], SS='P_SW_SS', SPLIT='P_SW_SPLIT',
                                                  RESET='P_SW_RST', SW='SW_FRAME', LIVE='SW_LIVE', RUN='SW_RUN',
                                                  HOLD='SW_HOLD'), 'STOPWATCH')
    c.sub(b['COUNTDOWN_ENGINE'], 1750, 1160, conns(b['COUNTDOWN_ENGINE'], SS='P_CD_SS', RESET='P_CD_RST',
                                                   CD='CD_FRAME', RUN='CD_RUN', PAUSED='CD_PAUSED', DONE='CD_DONE',
                                                   IDLE='CD_IDLE', WARN='CD_WARN'), 'COUNTDOWN')
    # column 3: what is shown
    c.text(2700, 170, 'DISPLAY (only decides what is shown)', 14, bold=True)
    c.sub(b['DISPLAY_CONTROLLER'], 2750, 220, conns(b['DISPLAY_CONTROLLER'], SW='SW_FRAME', CD='CD_FRAME'), 'DISPLAY')
    c.sub(b['ALERT_FLASHER'], 2750, 700, conns(b['ALERT_FLASHER']), 'FLASHER')
    return c


def panel(core):
    c = Circuit('main', sim_freq=64.0)
    c.auto_steps = False
    c.step('TITLE + OPERATING NOTE')
    c.text(620, 30, 'CHRONOS  -  multi-function digital clock  (evolution of my Lab 4 clock)', 22, bold=True)
    c.text(620, 62, 'BEFORE USE:  Simulate > Auto-Tick Frequency = 64 Hz,  then Simulate > Auto-Tick Enabled (Ctrl+K).'
           '   The Clock then runs at 32 Hz = real time.', 12)
    # master clock + reset
    c.step('MASTER CLOCK + RESET ALL')
    c.text(110, 105, 'MASTER CLOCK', 12, bold=True)
    c.clock(110, 130, 'CLK', 'CLK_32HZ')
    c.button(110, 190, 'RST', None, '#ff0000')
    c.text(80, 225, 'RESET ALL', 11, bold=True)
    # ---------------------------------------------------------------- display
    c.step('+1 SETTING KEYS (one above each digit)')
    c.text(535, 160, 'HOURS          MINUTES          SECONDS', 13, bold=True)
    xs = {'H10': 370, 'H1': 420, 'M10': 510, 'M1': 560, 'S10': 650, 'S1': 700}
    for i, (k, x) in enumerate(xs.items()):
        c.button(x, 240, 'K_' + k, None, '#c0c0c0', facing='N', length=20 + 25 * (i % 2))
        c.text(x, 280, '+1', 11, bold=True)
    c.step('MODE LEGEND (two 7-segment displays)')
    c.seg7(200, 300, 'LEG1')
    c.seg7(250, 300, 'LEG2')
    c.text(232, 450, 'MODE', 11)
    c.step('MAIN DIGITS (hex digit displays)')
    for i, (k, x) in enumerate(xs.items()):
        c.hexdisp(x, 360, 'D_' + k, dp='DP' if k == 'S1' else None, length=20 + 25 * (i % 2))
    c.hexdisp(780, 360, 'D_T')
    c.text(780, 450, '1/10 s', 11)
    c.step('COLONS (four LEDs on one tunnel)')
    for x in (460, 600):                                  # the two colons
        c.led(x, 320, None, stub=False)
        c.wire((x, 320), (x, 290))
        c.tunnel('COLON', x, 290, 'S')
        c.led(x, 345, None, stub=False)
        c.wire((x, 345), (x, 430))
        c.tunnel('COLON', x, 430, 'N')
    c.step('A/P INDICATOR (7-segment display)')
    c.seg7(830, 300, 'AP')
    c.text(850, 450, 'AM/PM', 11)
    c.step('STATUS LIGHTS (ERROR, 24-HOUR, SETTING CLOCK)')
    c.text(1060, 300, 'STATUS LIGHTS (#21)', 11, bold=True)
    for i, (net, cap, col) in enumerate([('LED_ERR', 'ERROR', '#ff0000'), ('LED_24H', '24-HOUR', None),
                                         ('LED_SET', 'SETTING CLOCK', None)]):
        c.led(1010, 320 + 30 * i, net, color=col)
        c.text(1040, 325 + 30 * i, cap, 11, halign='left')
    # ------------------------------------------------------------ PiP display
    c.step('BACKGROUND TIMER DISPLAY (picture-in-picture)')
    c.text(520, 485, 'BACKGROUND TIMER  (picture-in-picture, #22)', 12, bold=True)
    for i, (k, x) in enumerate((('P1', 420), ('P2', 470), ('P3', 550), ('P4', 600))):
        c.hexdisp(x, 600, k, length=20 + 25 * (i % 2))
    c.led(505, 555, None, stub=False)
    c.wire((505, 555), (505, 530))
    c.tunnel('PIP_COL', 505, 530, 'S')
    c.led(505, 580, None, stub=False)
    c.wire((505, 580), (505, 680))
    c.tunnel('PIP_COL', 505, 680, 'N')
    c.led(720, 555, 'PIP_CD')
    c.text(750, 560, 'showing TIMER', 11, halign='left')
    c.led(720, 585, 'PIP_SW')
    c.text(750, 590, 'showing STOPWATCH', 11, halign='left')
    # -------------------------------------------------------------- mode keys
    c.step('MODE KEYS + MODE LIGHTS')
    c.text(110, 745, 'SHOW:', 13, bold=True)
    for i, (k, cap, led) in enumerate([('K_CLOCK', 'CLOCK', 'LED_CLOCK'), ('K_ALARM', 'ALARM', 'LED_ALARM'),
                                       ('K_SW', 'STOPWATCH', 'LED_SW'), ('K_CD', 'TIMER', 'LED_CD')]):
        x = 240 + 170 * i
        c.text(x - 10, 720, cap, 12, bold=True)
        c.button(x, 740, k)
        c.led(x - 10, 785, led)
    # --------------------------------------------------------------- clusters
    def btn(x, y, net, cap, col=None):
        c.button(x, y, net, None, col)
        c.text(x - 30, y + 5, cap, 11, halign='right')

    def lamp(x, y, net, cap, col=None):
        c.led(x, y, net, color=col)
        c.text(x + 30, y + 5, cap, 11, halign='left')

    def toggle(x, y, net, cap):
        c.switch(x, y, net)
        c.text(x - 30, y + 5, cap, 11, halign='right')

    c.step('CLOCK CONTROLS')
    c.text(150, 840, 'CLOCK', 14, bold=True)
    toggle(200, 880, 'SW_SET', 'SET (stop + edit)')
    toggle(200, 940, 'SW_24H', '24-HOUR')
    c.text(150, 990, 'SET on: +1 keys edit the', 10)
    c.text(150, 1005, 'clock; seconds stop.', 10)
    c.step('ALARM CONTROLS + LIGHTS')
    c.text(450, 840, 'ALARM', 14, bold=True)
    toggle(480, 880, 'SW_ARM', 'ALARM ON')
    btn(480, 940, 'K_COPY', 'COPY TIME')
    btn(480, 1000, 'K_DISMISS', 'DISMISS', '#ff0000')
    lamp(420, 1050, 'LED_ARMED', 'ARMED')
    lamp(420, 1080, 'LED_RING', 'RINGING (2 Hz)', '#ff0000')
    lamp(420, 1110, 'LED_MISSED', 'MISSED', '#ff8000')
    c.step('STOPWATCH CONTROLS + LIGHTS')
    c.text(720, 840, 'STOPWATCH', 14, bold=True)
    btn(740, 890, 'K_SW_SS', 'START/STOP', '#00c000')
    btn(740, 950, 'K_SW_SPLIT', 'SPLIT')
    btn(740, 1010, 'K_SW_RST', 'RESET', '#ffff00')
    lamp(680, 1050, 'LED_SW_RUN', 'RUNNING', '#00c000')
    lamp(680, 1080, 'LED_SPLIT', 'SPLIT HELD')
    c.step('TIMER CONTROLS + LIGHTS')
    c.text(990, 840, 'TIMER (countdown)', 14, bold=True)
    btn(1010, 890, 'K_CD_SS', 'START/PAUSE', '#00c000')
    btn(1010, 950, 'K_CD_RST', 'RESET', '#ffff00')
    lamp(950, 1050, 'LED_CD_RUN', 'RUNNING', '#00c000')
    lamp(950, 1080, 'LED_CD_PAUSE', 'PAUSED')
    lamp(950, 1110, 'LED_CD_DONE', 'DONE (4 Hz)', '#ff0000')
    # ------------------------------------------------------------------ core
    c.step('CHRONOS_CORE INSTANCE')
    c.text(1850, 90, 'CHRONOS_CORE  (double-click / right-click > View to open the motherboard)', 12, bold=True)
    core_conns = {k: k for k in ['CLK', 'RST'] + KEYS + SWITCHES}
    core_conns.update({lbl: lbl for (lbl, _, _) in CORE_OUTS})

    c.sub(core, 1900, 140, core_conns, 'CORE')
    return c
