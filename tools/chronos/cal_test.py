"""Geometry calibration: every component type / routing helper used by CHRONOS is
wired up here and checked with a real Logisim 5.0.0 test vector."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from circ import Circuit, write_project
from tv import TV, run, ROOT

c = Circuit('CAL')
y = 40
for name, w in [('CLK', 1), ('A', 7), ('S', 2), ('X', 24), ('Y', 24), ('EN', 1), ('D', 1), ('N4', 4)]:
    c.pin_in(name, 60, y, w); y += 40
y = 40
for name, w in [('OB', 1), ('OA', 1), ('OF', 1), ('OG', 1), ('OC', 1), ('OD', 1), ('OE', 1),
                ('M', 24), ('EQ', 1), ('LT', 1), ('TRI', 7), ('REG', 24), ('SUB', 4), ('DQ', 1), ('TQ', 1),
                ('G2', 1), ('G3', 1), ('G4', 1), ('XR', 1), ('NT', 1), ('JN', 8), ('HI', 4)]:
    c.pin_out(name, 1500, y, w); y += 40

# vertical splitters exactly as used to drive a 7-segment display (pins at display pin spots)
X0, Y0 = 400, 200
top = c.splitter(X0 + 20, Y0 - 20, 'S', 7, [[1], [0], [5], [6]])
bot = c.splitter(X0 + 10, Y0 + 80, 'N', 7, [[2], [3], [4]])
c.stub(top, 'comb', 'A'); c.stub(bot, 'comb', 'A')
for lbl, (px, py) in [('OG', (X0, Y0)), ('OF', (X0 + 10, Y0)), ('OA', (X0 + 20, Y0)), ('OB', (X0 + 30, Y0)),
                      ('OE', (X0, Y0 + 60)), ('OD', (X0 + 10, Y0 + 60)), ('OC', (X0 + 20, Y0 + 60))]:
    t = c.add('0', 'Tunnel', px, py, {'facing': 'north', 'label': lbl}, [('p', 0, 0, 'N', 1)])
# 4:1 mux with fanned inputs (two from pins, two constants)
c.mux(700, 200, ['X', 'Y', ('const', 0x123456, 24), ('const', 0xABCDEF, 24)], 'S', 'M', 24)
# comparator with two fanned outputs
c.comparator(700, 420, 'X', 'Y', 24, eq='EQ', lt='LT')
# controlled buffer
c.buf3(700, 520, 'A', 'EN', 'TRI', 7)
# register, subtractor, flip-flops
c.register(650, 600, 'X', 'REG', 'EN', 24)
c.subtractor(700, 760, 'N4', ('const', 2, 4) and 'TWO', 'SUB', 4, bin_='ZERO')
c.const(560, 860, 2, 4, label='TWO')
c.const(560, 900, 0, 1, label='ZERO')
c.dff(900, 200, 'D', 'DQ')
c.tff(900, 320, 'D', 'TQ')
c.gate('AND', 1000, 460, ['D', 'EN'], 'G2')
c.gate('OR', 1000, 560, ['D', 'EN', 'CLK'], 'G3')
c.gate('AND', 1000, 680, ['D', 'EN', 'D', 'EN'], 'G4')
c.gate('XOR', 1000, 780, ['D', 'EN'], 'XR')
c.NOT(1000, 860, 'D', 'NT')
c.join_bus(1200, 900, 'JN', 8, [([0, 1, 2, 3], 'N4'), ([4, 5, 6, 7], 'NHI')])
c.split_bus(1100, 1000, 'JN', 8, [([0, 1, 2, 3], 'LOWN'), ([4, 5, 6, 7], 'HI')])
c.NOT(1000, 1100, 'N4', 'NHI', 4)
c.tunnel('RST', 1300, 1200, 'E'); c.const(1240, 1200, 0, 1, label=None)
c.wire((1240, 1200), (1300, 1200))

out = os.path.join(ROOT, 'tests', 'cal.circ')
write_project(out, [c], os.path.join(ROOT, 'original', 'Lab4.circ'))

t = TV({'CLK': 1, 'A': 7, 'S': 2, 'X': 24, 'Y': 24, 'EN': 1, 'D': 1, 'N4': 4},
       {'OB': 1, 'OA': 1, 'OF': 1, 'OG': 1, 'OC': 1, 'OD': 1, 'OE': 1, 'M': 24, 'EQ': 1, 'LT': 1, 'TRI': 7,
        'REG': 24, 'SUB': 4, 'DQ': 1, 'TQ': 1, 'G2': 1, 'G3': 1, 'G4': 1, 'XR': 1, 'NT': 1, 'JN': 8, 'HI': 4})
t.set(A=0b1010101, S=0, X=0x111111, Y=0x222222, EN=0, D=1, N4=9)
t.expect(OA=1, OB=0, OC=1, OD=0, OE=1, OF=0, OG=1, M=0x111111, EQ=0, LT=1, TRI='Z', SUB=7, G2=0, G3=1,
         G4=0, XR=1, NT=0, JN=0x69, HI=6)
t.set(A=0b0101010, S=1, EN=1)
t.expect(OA=0, OB=1, OC=0, OD=1, OE=0, OF=1, OG=0, M=0x222222, TRI=0b0101010, G2=1, G4=1, XR=0)
t.set(S=2); t.expect(M=0x123456)
t.set(S=3, Y=0x111111); t.expect(M=0xABCDEF, EQ=1, LT=0)
t.tick(1, exp={'REG': 0x111111, 'DQ': 1, 'TQ': 1})
t.set(D=0, EN=0, X=0x999999)
t.tick(1, exp={'REG': 0x111111, 'DQ': 0, 'TQ': 1})
t.set(N4=3); t.expect(SUB=1, JN=0xC3, HI=0xC)
vec = t.write(os.path.join(ROOT, 'tests', 'vectors', 'cal.txt'))
p, f, _ = run('CAL', vec, out)
sys.exit(0 if f == 0 else 1)
