"""Data for the CHRONOS 2.0 two-person build plan: sessions, owners, hour estimates.

Hour estimates are COMPUTED from the finished reference circuit (parts and tunnels counted by
netdata), not guessed per step:
    minutes = 0.75 x parts + 0.40 x tunnels (each with its short wire) + 0.25 x text labels
              then x REUSE (copy-paste of an earlier drawing), + 15 minutes of testing,
rounded to the nearest quarter hour.
"""
import collections
import netdata
import guidekit as G

PER_PART, PER_TUNNEL, PER_TEXT, TEST_MIN = 0.75, 0.40, 0.25, 15
REUSE = {'MOD6_Counter': 0.6, 'MOD3_Counter': 0.6, 'MOD10_Down': 0.6, 'MOD6_Down': 0.6,
         'MOD32_Prescaler': 0.8, 'INPUT_CONDITIONER': 0.75, 'KEY_ROUTER': 0.75, 'CHRONOS_CORE': 0.8}

PHASES = [  # (key, label, colour) - reference categorical palette, fixed order (validated)
    ('cells', 'Counter cells', '#257de0'),
    ('inputs', 'Timing & inputs', '#f47230'),
    ('control', 'Control', '#00b894'),
    ('engines', 'Timing engines', '#f2a600'),
    ('display', 'Display & panel', '#ee7fac'),
    ('finish', 'Integrate & verify', '#008a17'),
]
PHASE_COLOR = {k: c for k, _, c in PHASES}
PHASE_LABEL = {k: l for k, l, _ in PHASES}

CIRCUIT_PHASE = {'MOD10_Counter': 'cells', 'MOD6_Counter': 'cells', 'MOD3_Counter': 'cells', 'MOD10_Down': 'cells',
                 'MOD6_Down': 'cells', 'MOD32_Prescaler': 'inputs', 'KEY_SYNC': 'inputs', 'TIMEBASE': 'inputs',
                 'INPUT_CONDITIONER': 'inputs', 'MODE_CONTROL': 'control', 'KEY_ROUTER': 'control',
                 'ERROR_LIGHT': 'control', 'CLOCK_ENGINE': 'engines', 'ALARM_ENGINE': 'engines',
                 'STOPWATCH_ENGINE': 'engines', 'COUNTDOWN_ENGINE': 'engines', 'HOUR12_CONVERTER': 'display',
                 'ALERT_FLASHER': 'display', 'DISPLAY_CONTROLLER': 'display', 'main': 'display',
                 'CHRONOS_CORE': 'finish'}

VECTOR = {'MOD10_Counter': 'cell_MOD10_Counter.txt', 'MOD6_Counter': 'cell_MOD6_Counter.txt',
          'MOD3_Counter': 'cell_MOD3_Counter.txt', 'MOD10_Down': 'cell_MOD10_Down.txt',
          'MOD6_Down': 'cell_MOD6_Down.txt', 'MOD32_Prescaler': 'cell_MOD32.txt', 'KEY_SYNC': 'cell_KEY_SYNC.txt',
          'TIMEBASE': 'block_TIMEBASE.txt', 'INPUT_CONDITIONER': 'block_INPUT_CONDITIONER.txt',
          'MODE_CONTROL': 'block_MODE_CONTROL.txt', 'KEY_ROUTER': 'block_KEY_ROUTER.txt',
          'ERROR_LIGHT': 'block_ERROR_LIGHT.txt', 'CLOCK_ENGINE': 'block_CLOCK_ENGINE.txt',
          'ALARM_ENGINE': 'block_ALARM_ENGINE.txt', 'STOPWATCH_ENGINE': 'block_STOPWATCH_ENGINE.txt',
          'COUNTDOWN_ENGINE': 'block_COUNTDOWN_ENGINE.txt', 'HOUR12_CONVERTER': 'block_HOUR12.txt',
          'ALERT_FLASHER': 'block_FLASHER.txt', 'DISPLAY_CONTROLLER': 'block_DISPLAY.txt',
          'CHRONOS_CORE': 'system_demo.txt'}

GUIDE = {'MOD10_Counter': '02', 'MOD6_Counter': '02', 'MOD3_Counter': '02', 'MOD10_Down': '02', 'MOD6_Down': '02',
         'MOD32_Prescaler': '03', 'KEY_SYNC': '03', 'TIMEBASE': '03', 'INPUT_CONDITIONER': '03', 'MODE_CONTROL': '04',
         'KEY_ROUTER': '04', 'ERROR_LIGHT': '04', 'CLOCK_ENGINE': '05', 'ALARM_ENGINE': '06', 'STOPWATCH_ENGINE': '07',
         'COUNTDOWN_ENGINE': '08', 'HOUR12_CONVERTER': '09', 'ALERT_FLASHER': '09', 'DISPLAY_CONTROLLER': '09',
         'CHRONOS_CORE': '10', 'main': '10'}

_cache = {}


def counts():
    if not _cache:
        ordered, docs = netdata.load_all()
        for c in ordered:
            d = docs[c.name]
            _cache[c.name] = (len(d.parts), sum(1 for x in c.comps if x.name == 'Tunnel'), len(d.texts))
    return _cache


def estimate_h(name):
    p, t, x = counts()[name]
    build = (PER_PART * p + PER_TUNNEL * t + PER_TEXT * x) * REUSE.get(name, 1.0)
    return round((build + TEST_MIN) / 15.0) / 4.0          # quarter hours


def results():
    return G.results()


# ---------------------------------------------------------------- the schedule
SHORT = {'MOD10_Counter': 'MOD10', 'MOD6_Counter': 'MOD6', 'MOD3_Counter': 'MOD3', 'MOD10_Down': 'MOD10 down',
         'MOD6_Down': 'MOD6 down', 'MOD32_Prescaler': 'MOD32', 'KEY_SYNC': 'KEY_SYNC', 'TIMEBASE': 'TIMEBASE',
         'INPUT_CONDITIONER': 'INPUTS', 'MODE_CONTROL': 'MODE', 'KEY_ROUTER': 'ROUTER', 'ERROR_LIGHT': 'ERROR',
         'CLOCK_ENGINE': 'CLOCK', 'ALARM_ENGINE': 'ALARM', 'STOPWATCH_ENGINE': 'STOPWATCH',
         'COUNTDOWN_ENGINE': 'COUNTDOWN', 'HOUR12_CONVERTER': 'HOUR12', 'ALERT_FLASHER': 'FLASHER',
         'DISPLAY_CONTROLLER': 'DISPLAY', 'CHRONOS_CORE': 'CORE', 'main': 'PANEL'}
NEUTRAL = '#a7afb8'          # team set-up and merges (a neutral, not a categorical hue)

# segment = (who, key, hours or None, label or None); key is a circuit name or a special task
SESSIONS = [
    dict(id='S1', week=1, segs=[('AB', 'KICKOFF', 1.0, 'Kick-off'), ('AB', 'MOD10_Counter', None, None)]),
    dict(id='S2', week=1, segs=[('A', 'MOD6_Counter', None, None), ('A', 'MOD3_Counter', None, None),
                                ('A', 'MOD32_Prescaler', None, None),
                                ('B', 'MOD10_Down', None, None), ('B', 'MOD6_Down', None, None),
                                ('B', 'KEY_SYNC', None, None)], merge='M1'),
    dict(id='S3', week=1, segs=[('A', 'TIMEBASE', None, None), ('A', 'ERROR_LIGHT', None, None),
                                ('A', 'MODE_CONTROL', None, None),
                                ('B', 'INPUT_CONDITIONER', None, None), ('B', 'ALERT_FLASHER', None, None)], merge='M2'),
    dict(id='S4', week=2, segs=[('A', 'CLOCK_ENGINE', None, None), ('B', 'ALARM_ENGINE', None, None)], merge='M3'),
    dict(id='S5', week=2, segs=[('A', 'STOPWATCH_ENGINE', None, None), ('B', 'COUNTDOWN_ENGINE', None, None)],
         merge='M4'),
    dict(id='S6', week=2, segs=[('A', 'HOUR12_CONVERTER', None, None), ('A', 'DISPLAY_CONTROLLER', 1.0, 'DISPLAY 1/2'),
                                ('B', 'KEY_ROUTER', None, None), ('B', 'main', 1.0, 'PANEL 1/2')]),
    dict(id='S7', week=3, segs=[('A', 'DISPLAY_CONTROLLER', 'rest', 'DISPLAY 2/2'), ('B', 'main', 'rest', 'PANEL 2/2')],
         merge='M5'),
    dict(id='S8', week=3, segs=[('AB', 'CHRONOS_CORE', None, None), ('AB', 'POWERON', 0.25, 'Power-on')]),
    dict(id='S9', week=3, segs=[('AB', 'VERIFY', 3.0, 'Verify + rehearse demo')]),
]
SPECIAL_PHASE = {'KICKOFF': 'setup', 'POWERON': 'finish', 'VERIFY': 'finish'}
MERGE_H = 0.25


def phase_of(key):
    return SPECIAL_PHASE.get(key) or CIRCUIT_PHASE[key]


def color_of(phase):
    return NEUTRAL if phase == 'setup' else PHASE_COLOR[phase]


def schedule():
    """Sessions with resolved segments: dict(who, key, hours, label, phase)."""
    out, done = [], collections.Counter()
    for s in SESSIONS:
        segs = []
        for (who, key, hours, label) in s['segs']:
            if hours is None:
                h = estimate_h(key)
            elif hours == 'rest':
                h = max(0.5, estimate_h(key) - done[key])
            else:
                h = hours
            done[key] += h
            segs.append(dict(who=who, key=key, hours=h, label=label or SHORT.get(key, key), phase=phase_of(key)))
        out.append(dict(id=s['id'], week=s['week'], segs=segs, merge=s.get('merge')))
    return out


def lane_hours(sess, who):
    return sum(g['hours'] for g in sess['segs'] if g['who'] in (who, 'AB'))


def totals(sched):
    per = {'A': collections.Counter(), 'B': collections.Counter()}
    for s in sched:
        for g in s['segs']:
            for w in ('A', 'B'):
                if g['who'] in (w, 'AB'):
                    per[w][g['phase']] += g['hours']
        if s['merge']:
            per['A']['setup'] += MERGE_H
    return per


if __name__ == '__main__':
    for n in counts():
        print('%-20s %5.2f h' % (n, estimate_h(n)))
    sched = schedule()
    for s in sched:
        print(s['id'], [(g['who'], g['label'], g['hours']) for g in s['segs']], s['merge'],
              'A=%.2f B=%.2f' % (lane_hours(s, 'A'), lane_hours(s, 'B')))
    t = totals(sched)
    print({w: (dict(v), sum(v.values())) for w, v in t.items()})
