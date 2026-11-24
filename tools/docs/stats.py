"""Design statistics computed from the generator objects (flattened instance counts)."""
import collections
import netdata

ORDERED, DOCS = None, None


def load():
    global ORDERED, DOCS
    if ORDERED is None:
        ORDERED, DOCS = netdata.load_all()
    return ORDERED, DOCS


def flattened():
    """Total count of every primitive component type when the hierarchy is expanded from main."""
    ordered, docs = load()
    by = {c.name: c for c in ordered}
    memo = {}

    def count(name):
        if name in memo:
            return memo[name]
        tot = collections.Counter()
        for comp in by[name].comps:
            if comp.name in ('Tunnel', 'Text'):
                continue
            if comp.lib is None:
                tot.update(count(comp.name))
            else:
                tot[comp.name] += 1
        memo[name] = tot
        return tot
    return count('main')


def instances():
    ordered, docs = load()
    by = {c.name: c for c in ordered}
    memo = {}

    def inst(name):
        if name in memo:
            return memo[name]
        tot = collections.Counter()
        for comp in by[name].comps:
            if comp.lib is None:
                tot[comp.name] += 1
                tot.update(inst(comp.name))
        memo[name] = tot
        return tot
    return inst('main')


def per_circuit():
    ordered, docs = load()
    rows = []
    for c in ordered:
        d = docs[c.name]
        cnt = collections.Counter(x.name for x in d.parts)
        rows.append((c.name, len(d.parts), cnt, len([x for x in c.comps if x.name == 'Tunnel'])))
    return rows


if __name__ == '__main__':
    f = flattened()
    print(sorted(f.items(), key=lambda kv: -kv[1]))
    gates = sum(v for k, v in f.items() if k.endswith('Gate'))
    print('gates', gates, 'FFs', f['D Flip-Flop'] + f['T Flip-Flop'])
    print(instances())
