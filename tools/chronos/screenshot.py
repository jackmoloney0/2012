"""Open one circuit of CHRONOS in the real Logisim GUI (virtual display :99) and save a PNG.
   python3 tools/chronos/screenshot.py CIRCUIT_NAME out.png [crop WxH+X+Y]"""
import os, sys, subprocess, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from circ import write_project
from build import build_all, ROOT
from tv import JAR

name, out = sys.argv[1], sys.argv[2]
crop = sys.argv[3] if len(sys.argv) > 3 else None
ordered, _ = build_all()
first = [c for c in ordered if c.name == name][0]
rest = [c for c in ordered if c.name != name]
tmp = os.path.join(os.path.dirname(out), 'view_%s.circ' % name)
write_project(tmp, [first] + rest, os.path.join(ROOT, 'original', 'Lab4.circ'))
subprocess.run(['pkill', '-f', 'logisim-evolution-5.0.0-all.jar'])
time.sleep(1)
env = dict(os.environ, DISPLAY=':99')
p = subprocess.Popen(['java', '-jar', JAR, '--no-splash', '-m', '2400x1500+0+0', tmp], env=env,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(20)
cmd = ['import', '-window', 'root'] + (['-crop', crop] if crop else []) + [out]
subprocess.run(cmd, env=env)
p.kill()
print('saved', out)
