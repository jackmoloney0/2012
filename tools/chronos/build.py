"""Build CHRONOS.circ (Logisim-Evolution 5.0.0).   python3 tools/chronos/build.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from circ import write_project
import cells, engines, display, core

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def build_all():
    cl = {c.name: c for c in cells.all_cells()}
    h12 = display.hour12()
    blocks = {b.name: b for b in [
        engines.timebase(cl), engines.input_conditioner(cl), engines.mode_control(), engines.key_router(),
        engines.error_light(cl), engines.clock_engine(cl), engines.alarm_engine(cl),
        engines.stopwatch_engine(cl), engines.countdown_engine(cl),
        display.display_controller(h12), display.alert_flasher(), h12]}
    corec = core.chronos_core(blocks)
    main = core.panel(corec)
    ordered = [main, corec] + list(blocks.values()) + list(cl.values())
    problems = []
    for c in ordered:
        problems += c.lint() + c.geo_lint()
    return ordered, problems


def main():
    ordered, problems = build_all()
    if problems:
        print('\n'.join(problems))
        print('BUILD FAILED: %d problems' % len(problems))
        return 1
    out = os.path.join(ROOT, 'CHRONOS.circ')
    write_project(out, ordered, os.path.join(ROOT, 'original', 'Lab4.circ'))
    n = sum(len(c.comps) for c in ordered)
    print('wrote %s  (%d subcircuits, %d components incl. tunnels)' % (os.path.relpath(out, ROOT), len(ordered), n))
    return 0


if __name__ == '__main__':
    sys.exit(main())
