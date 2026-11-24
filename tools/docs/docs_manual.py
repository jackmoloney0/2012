"""User_Manual.pdf — a short, commercial-style operating booklet."""
import os
from htmlkit import table, figure, svg_figure, inline, md, callout, esc
from pdfbuild import Doc
import netdata

ROOT = netdata.ROOT
SCRDIR = os.path.join(ROOT, 'docs', 'pdf_assets', 'screens')
SCR = 'file://' + SCRDIR

# callout positions in panel-screenshot pixels (= circuit coordinates of main)
CALLOUTS = [
    (1, 60, 190, 'RESET ALL'), (2, 535, 128, '+1 setting keys'), (3, 232, 470, 'Mode legend'),
    (4, 740, 330, 'Main digits'), (5, 780, 470, '1/10 s digit'), (6, 850, 470, 'A / P'),
    (7, 1070, 410, 'Status lights'), (8, 380, 610, 'Background timer'), (9, 70, 785, 'Mode keys + lights'),
    (10, 150, 1050, 'CLOCK switches'), (11, 360, 1010, 'ALARM controls'), (12, 640, 1000, 'STOPWATCH'),
    (13, 1170, 905, 'TIMER'), (14, 30, 100, 'Master clock')]


def annotated_panel():
    w, h = 1190, 1135
    marks = []
    for n, x, y, _ in CALLOUTS:
        marks.append('<circle cx="%d" cy="%d" r="19" fill="#2f6db5" stroke="#ffffff" stroke-width="3"/>'
                     '<text x="%d" y="%d" font-family="Inter, sans-serif" font-size="20" font-weight="700" '
                     'fill="#ffffff" text-anchor="middle">%d</text>' % (x, min(y, h - 20), x, min(y, h - 20) + 7, n))
    return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 %d %d" '
            'style="width:100%%"><image href="%s/panel_power_on.png" x="0" y="0" width="%d" height="%d"/>%s</svg>'
            % (w, h, SCR, w, h, ''.join(marks)))


EXTRA_CSS = """
.booklet h2 { margin-top: 20pt; }
.qref td { font-size: 8.4pt; }
"""


def manual():
    d = Doc('User_Manual', 'CHRONOS · User manual', 'CHRONOS User Manual',
            'Clock · alarm · stopwatch · countdown timer — all running at once', 'CHRONOS · User manual',
            [('Product', 'CHRONOS multi-function digital clock (a Logisim-Evolution 5.0.0 circuit)'),
             ('You need', 'Logisim-Evolution 5.0.0 and the file `CHRONOS.circ`'),
             ('In this booklet', 'getting started, the panel, every function, the demonstration script, '
                                 'troubleshooting and a quick-reference card')],
            extra_css=EXTRA_CSS, booklet=True)
    d.h2('Welcome', num='1')
    d.md("""
CHRONOS is four instruments in one: a **clock** (12- or 24-hour), an **alarm**, a **stopwatch** with
tenths of a second and a split function, and a **countdown timer**. All four keep running all the time —
the display simply shows the one you choose, and a small second display keeps a running timer in view.

**The golden rule:** *you can only edit what is on the screen, but you can start, stop, reset or dismiss
anything from any screen.*
""")
    d.h2('Getting started', num='2')
    d.add('<ol class="big-steps">%s</ol>' % ''.join('<li>%s</li>' % inline(x) for x in [
        'Open `CHRONOS.circ` in **Logisim-Evolution 5.0.0** (File ▸ Open…).',
        'Check **Simulate ▸ Auto-Tick Frequency**: **64.0 Hz** must be ticked. (The file is saved with 64 Hz and '
        'Logisim normally selects it for you.) 64 Hz makes the clock run in real time.',
        'Start the clock: **Simulate ▸ Auto-Tick Enabled** (Ctrl+K).',
        'Choose the **hand tool** (top-left of the toolbar). Click a button to press it; click a switch to flip it '
        'between 0 and 1. Hold the mouse button down on a +1 key to make it repeat.',
    ]))
    d.md('At power-on the display shows **`CL 12:00:00 A`**: CLOCK mode, midnight, 12-hour format. **RESET ALL** '
         'returns everything to this state.')
    d.add(figure(SCR + '/gui_window_poweron.png', 'CHRONOS open in Logisim-Evolution 5.0.0 (front panel on the '
                 'left of the canvas, the CHRONOS_CORE block on the right).', 'shot'))
    d.h2('The panel at a glance', num='3')
    d.add('<figure>%s<figcaption><span class="tag shot">Logisim screenshot</span>The front panel at power-on, with '
          'numbered parts.</figcaption></figure>' % annotated_panel())
    d.add(table(['#', 'Part', 'What it does'], [
        ['1', 'RESET ALL (red)', 'Returns everything to power-on: 12:00:00 A, CLOCK shown, all timers cleared'],
        ['2', '+1 keys', 'Add one to the digit below — only for the function on screen (and the clock only while SET is on)'],
        ['3', 'Mode legend', '`CL` clock · `AL` alarm · `St` stopwatch · `Cd` countdown timer'],
        ['4', 'Main digits', 'HH:MM:SS of the chosen function. In 12-hour view a leading 0 is blank'],
        ['5', '1/10 s digit', 'Stopwatch tenths (with the decimal point); blank otherwise'],
        ['6', 'A / P', 'AM or PM in 12-hour view (clock and alarm); blank in 24-hour view and for timers'],
        ['7', 'Status lights', 'ERROR (a press was refused), 24-HOUR, SETTING CLOCK'],
        ['8', 'Background timer', 'The countdown while it is active, otherwise the stopwatch while it runs. MM:SS, '
                                  'or HH:MM above an hour. Lights show which one'],
        ['9', 'Mode keys', 'CLOCK, ALARM, STOPWATCH, TIMER — choose what the main display shows'],
        ['10', 'CLOCK switches', 'SET (stop the seconds and edit) and 24-HOUR'],
        ['11', 'ALARM controls', 'ALARM ON switch, COPY TIME, DISMISS; lights ARMED, RINGING, MISSED'],
        ['12', 'STOPWATCH controls', 'START/STOP, SPLIT, RESET; lights RUNNING, SPLIT HELD'],
        ['13', 'TIMER controls', 'START/PAUSE, RESET; lights RUNNING, PAUSED, DONE'],
        ['14', 'Master clock', 'Logisim’s clock (32 Hz) — runs when Auto-Tick is enabled'],
    ], cls='compact', widths=['5%', '22%', '73%']))
    d.h2('Choosing what to show', num='4')
    d.md("""
Press **CLOCK**, **ALARM**, **STOPWATCH** or **TIMER**. The light next to the key and the two-letter legend
confirm the choice. Changing what is shown never starts, stops or resets anything.
""")
    d.h2('Setting the clock', num='5')
    d.add('<ol class="big-steps">%s</ol>' % ''.join('<li>%s</li>' % inline(x) for x in [
        'In CLOCK mode turn **SET** on. The seconds stop and SETTING CLOCK lights.',
        'To start from zero, press **RESET ALL** now: the clock shows **12:00:00 A** and stays frozen because SET is '
        'on. (Or bring the seconds to 00 with the seconds +1 key — it wraps 9 → 0.)',
        'Press the **+1** key above each digit to step it. A digit wraps without changing its neighbour '
        '(minutes 9 → 0 leaves the tens alone). Hours never show 24–29. Hold a key for half a second to repeat.',
        'Set a time a little ahead of your reference clock and turn **SET** off exactly when the reference reaches '
        'it. The clock restarts on a full second.',
    ]))
    d.add('<div class="grid2"><div>%s</div><div>%s</div></div>' % (
        figure(SCR + '/panel_reset_with_set.png', 'SET on + RESET ALL: 12:00:00 A, frozen, SETTING CLOCK lit.',
               'shot'),
        figure(SCR + '/panel_set_time.png', 'Setting 14:23 with the +1 keys (shown as 2:23 P).', 'shot')))
    d.md('> NOTE: Pressing +1 in CLOCK mode **without** SET is refused (ERROR lights for 1 s), so the time cannot '
         'be changed by accident.')
    d.h2('12-hour or 24-hour', num='6')
    d.md("""
Flip the **24-HOUR** switch. Only the display changes — the clock always counts in 24-hour time, so
switching can never disturb it. Midnight shows `12:00:00 A`, noon `12:00:00 P`; in 24-hour view the A/P
letter is blank and the 24-HOUR light is on.
""")
    d.add(figure(SCR + '/disp_24h.png', '24-hour view: 14:23:04.', 'shot', width='120mm'))
    d.h2('Alarm', num='7')
    d.add('<ol class="big-steps">%s</ol>' % ''.join('<li>%s</li>' % inline(x) for x in [
        'Press **ALARM**. The display shows the alarm time (`AL`).',
        'Set it with the **+1** keys, or press **COPY TIME** first to start from the current time, then adjust.',
        'Turn **ALARM ON** on. The ARMED light comes on.',
        'At the alarm time the **RINGING** light flashes at 2 Hz, whatever is on the screen.',
        'Stop it with **DISMISS** (any mode) or by turning ALARM ON off. If you do nothing it stops by itself after '
        'exactly **30 seconds** and the **MISSED** light stays on until you press DISMISS.',
    ]))
    d.md('It will not ring again while the clock still shows the alarm time, and it stays silent while SET is on.')
    d.add(figure(SCR + '/disp_alarm.png', 'Alarm screen: AL 2:25:30 P.', 'shot', width='120mm'))
    d.h2('Stopwatch', num='8')
    d.add(table(['Key', 'Action'], [
        ['START/STOP', 'Start; press again to stop; again to continue (the fraction of a second is kept)'],
        ['SPLIT', 'Freeze the display while timing continues (SPLIT HELD lights); press again for the live time'],
        ['RESET', 'Stop and clear to 00:00:00.0'],
    ], cls='compact', widths=['22%', '78%']))
    d.md('Range 00:00:00.0 to 99:59:59.9. The stopwatch keeps running in every mode; while it runs and no timer is '
         'active, the background display shows it.')
    d.add(figure(SCR + '/disp_stopwatch.png', 'Stopwatch screen: St 00:00:10.2 (tenths on the right).', 'shot',
                 width='120mm'))
    d.h2('Countdown timer', num='9')
    d.add('<ol class="big-steps">%s</ol>' % ''.join('<li>%s</li>' % inline(x) for x in [
        'Press **TIMER**. While the timer is idle, set the duration with the **+1** keys (up to 99:59:59).',
        '**START/PAUSE** starts it (RUNNING). Press again to pause (PAUSED) and again to continue.',
        'In the last 10 seconds the digits flash.',
        'At 00:00:00 it stops by itself and **DONE** flashes at 4 Hz — a different rate from the alarm, so you can '
        'tell them apart. It never goes below zero.',
        '**RESET** clears DONE and reloads the duration you set. START after DONE runs the same duration again.',
    ]))
    d.md('ERROR lights if you try to edit the timer while it is running or paused, or press START with 00:00:00 '
         'set.')
    d.add('<div class="grid2"><div>%s</div><div>%s</div></div>' % (
        figure(SCR + '/panel_clock_pip.png', 'The timer keeps counting in the background display while the clock '
               'is shown.', 'shot'),
        figure(SCR + '/panel_both_lit.png', 'Alarm RINGING and timer DONE at the same time — two lamps, two rates.',
               'shot')))
    d.h2('Lights', num='10')
    d.add(table(['Light', 'Meaning'], [
        ['CLOCK / ALARM / STOPWATCH / TIMER', 'which function the main display shows'],
        ['ERROR', 'a key press was refused (lit for 1 s)'], ['24-HOUR', '24-hour view selected'],
        ['SETTING CLOCK', 'SET is on: the clock is stopped for editing'], ['ARMED', 'ALARM ON is on'],
        ['RINGING (2 Hz)', 'the alarm is ringing'], ['MISSED', 'the alarm stopped by itself after 30 s'],
        ['RUNNING (stopwatch)', 'stopwatch counting'], ['SPLIT HELD', 'the stopwatch display is frozen'],
        ['RUNNING / PAUSED (timer)', 'timer counting / paused'], ['DONE (4 Hz)', 'the timer reached 00:00:00'],
        ['showing TIMER / showing STOPWATCH', 'what the background display is showing'],
    ], cls='compact', widths=['35%', '65%']))
    d.h2('When ERROR lights', num='11')
    d.md("""
The ERROR light shows for one second when a press is refused:

- +1 in CLOCK mode without SET;
- +1 in STOPWATCH mode;
- +1 while the timer is running, paused or done;
- START on a timer set to 00:00:00;
- COPY TIME outside ALARM mode.
""")
    d.h2('Demonstration script', num='12')
    d.md('The required demonstration, using **14:23:00** as the example recording time (use your real time). '
         'Steps 1–8 must take less than 2 min 30 s.')
    d.add(table(['#', 'Do this', 'You should see'], [
        ['1', 'SET on, press RESET ALL. +1: hours tens ×1, hours units ×4, minutes tens ×2, minutes units ×3. SET off '
              'when your reference shows 14:23:00', '` 2:23:00 P`, then counting'],
        ['2', '24-HOUR on, then off', '`14:23:xx`, then ` 2:23:xx P`'],
        ['3', 'ALARM, COPY TIME, then +1 until 14:25:30 (start + 2:30); ALARM ON', '`AL  2:25:30 P`, ARMED'],
        ['4', 'STOPWATCH, START/STOP', 'counting'],
        ['5', 'At 10.0 s, START/STOP', '`00:00:10.0`'],
        ['6', 'TIMER; +1 minutes units ×1, seconds units ×5', '`Cd 00:01:05`'],
        ['7', 'START/PAUSE; wait about 15 s', 'counting down'],
        ['8', 'CLOCK', 'the clock; the timer continues in the background display'],
        ['9', 'Wait', 'about 1 min 05 s after step 7: DONE flashes, background display `00:00`'],
        ['10', 'At 14:25:30', 'RINGING flashes'],
        ['11', 'After about 10 s, DISMISS', 'RINGING stops; DONE keeps flashing'],
        ['12', 'TIMER', '`Cd 00:00:00`, DONE'],
    ], cls='compact', widths=['5%', '58%', '37%']))
    d.h2('Troubleshooting', num='13')
    d.add(table(['Problem', 'Solution'], [
        ['Nothing moves', 'Auto-tick is off: Simulate ▸ Auto-Tick Enabled (Ctrl+K)'],
        ['Seconds run fast or slow', 'Simulate ▸ Auto-Tick Frequency must be 64.0 Hz. On a slow computer Logisim may '
         'not keep up exactly'],
        ['A key seems ignored', 'Use the hand tool. Look at ERROR — the press may have been refused (section 11)'],
        ['Clock frozen, SETTING CLOCK lit', 'SET is still on'],
        ['Seconds not 00 after setting', 'SET freezes the seconds where they are: press RESET ALL while SET is on, '
         'or use the seconds +1 key'],
        ['Alarm did not ring', 'ALARM ON off? SET on at the alarm time? The alarm time already passed?'],
        ['Timer will not start', '00:00:00 is set (ERROR lights): set a duration first'],
    ], cls='compact', widths=['32%', '68%']))
    d.h2('Quick reference', num='14', newpage=True)
    d.add(table(['To …', 'Do this'], [
        ['Run the clock', 'Simulate ▸ Auto-Tick Frequency 64.0 Hz, then Ctrl+K'],
        ['Show a function', 'CLOCK / ALARM / STOPWATCH / TIMER'],
        ['Set the time', 'CLOCK mode, SET on, (RESET ALL), +1 keys, SET off on the second'],
        ['12 / 24 hour', '24-HOUR switch'],
        ['Set the alarm', 'ALARM mode, COPY TIME or +1 keys, ALARM ON'],
        ['Silence the alarm', 'DISMISS (any mode) or ALARM ON off'],
        ['Stopwatch', 'START/STOP · SPLIT · RESET (any mode)'],
        ['Timer', 'TIMER mode while idle: +1 keys; START/PAUSE · RESET (any mode)'],
        ['Start again', 'RESET ALL'],
    ], cls='compact qref', widths=['30%', '70%']))
    d.h2('Specifications', num='15')
    d.add(table(['Item', 'Value'], [
        ['Clock', '00:00:00–23:59:59, 12- or 24-hour view, A/P indicator, colon blinks once a second'],
        ['Alarm', 'HH:MM:SS, rings until DISMISS / ALARM ON off / 30 s, then MISSED'],
        ['Stopwatch', '00:00:00.0–99:59:59.9, split'],
        ['Timer', 'up to 99:59:59, preset memory, last-10-second flash, stops at zero'],
        ['Simulation', 'Logisim-Evolution 5.0.0, 64 Hz auto-tick (32 Hz clock)'],
        ['Inputs', '18 buttons, 3 switches'], ['Displays', '11 digits, 3 seven-segment letters, 23 lights'],
    ], cls='compact', widths=['22%', '78%']))
    return d
