"""Exhaustive Logisim test vectors for the counter cells and KEY_SYNC."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from circ import write_project
from tv import TV, run, ROOT
import cells

VEC = os.path.join(ROOT, 'tests', 'vectors')


def counter_test(name, n, down, carry):
    t = TV({'CLK': 1, 'EN': 1, 'RST': 1, 'LOAD': 1, 'D': 4}, {'Q': 4, carry: 1})
    q = 0
    step = -1 if down else 1
    term = 0 if down else n - 1
    t.set(EN=1)
    t.expect(Q=0, **{carry: int(q == term)})
    for _ in range(2 * n + 3):                       # count through every state twice
        t.tick(1, exp={'Q': (q + step) % n})
        q = (q + step) % n
        t.expect(**{carry: int(q == term)})
    t.set(EN=0)
    t.expect(**{carry: 0})                           # carry needs EN
    t.tick(3, exp={'Q': q})                          # hold
    for d in range(n):                               # load every legal value
        t.set(LOAD=1, D=d)
        t.tick(1, exp={'Q': d})
        t.set(LOAD=0)
        q = d
    t.set(EN=1, LOAD=1, D=n - 1)                     # LOAD beats EN
    t.tick(1, exp={'Q': n - 1})
    t.set(LOAD=0)
    t.set(RST=1)
    t.expect(Q=0)                                    # async reset
    t.set(RST=0, EN=0)
    t.tick(1, exp={'Q': 0})
    return t


def mod32_test():
    t = TV({'CLK': 1, 'EN': 1, 'RST': 1, 'CLR': 1}, {'Q': 5, 'CO': 1})
    t.set(EN=1)
    q = 0
    for _ in range(70):
        t.expect(CO=int(q == 31))
        t.tick(1, exp={'Q': (q + 1) % 32})
        q = (q + 1) % 32
    t.set(EN=0)
    t.expect(CO=0)
    t.tick(2, exp={'Q': q})
    t.set(CLR=1)
    t.tick(1, exp={'Q': 0})
    t.set(CLR=0, EN=1)
    t.tick(5, exp={'Q': 5})
    return t


def keysync_test():
    t = TV({'CLK': 1, 'RST': 1, 'BTN': 1}, {'S': 1, 'P': 1})
    t.tick(2, exp={'S': 0, 'P': 0})
    t.set(BTN=1)
    t.expect(P=0)
    t.tick(1, exp={'S': 1, 'P': 1})                  # first edge after press -> pulse
    t.tick(1, exp={'S': 1, 'P': 0})                  # exactly one cycle long
    t.tick(5, exp={'S': 1, 'P': 0})                  # held: no more pulses
    t.set(BTN=0)
    t.tick(1, exp={'S': 0, 'P': 0})
    t.set(BTN=1)
    t.tick(1, exp={'P': 1})
    t.set(BTN=0)
    t.tick(1, exp={'P': 0})
    return t


def main():
    path = os.path.join(ROOT, 'CHRONOS.circ')        # always test the delivered file
    fails = 0
    for name, n, down, carry in [('MOD10_Counter', 10, False, 'CO'), ('MOD6_Counter', 6, False, 'CO'),
                                 ('MOD3_Counter', 3, False, 'CO'), ('MOD10_Down', 10, True, 'BO'),
                                 ('MOD6_Down', 6, True, 'BO')]:
        v = counter_test(name, n, down, carry).write(os.path.join(VEC, 'cell_%s.txt' % name))
        fails += run(name, v, path)[1]
    fails += run('MOD32_Prescaler', mod32_test().write(os.path.join(VEC, 'cell_MOD32.txt')), path)[1]
    fails += run('KEY_SYNC', keysync_test().write(os.path.join(VEC, 'cell_KEY_SYNC.txt')), path)[1]
    print('TOTAL FAILURES:', fails)
    return fails


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
