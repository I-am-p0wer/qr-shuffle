from pathlib import Path
import random
import json
import sys

from sage.all import GF, matrix, vector
from sage.repl.preparse import preparse

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'challenge'))
from judge import enc, flag_for, symbols, PRINTABLE

source = (root / 'distfiles/chall.sage').read_text()
assert source == (root / 'rawdistfiles/chall.sage').read_text()
ns = {'__name__': 'check'}
exec('from sage.all import *', ns)
exec(compile(preparse(source), 'chall.sage', 'exec'), ns)

M = ns['M']
F = GF(13)
assert M.rank() == 11
assert M.stack(matrix(F, [[F(t)**j for j in range(13)] for t in [2,3]])).rank() == 13
cases = [' ' * 52, chr(0) * 52, chr(127) * 52, ' aZ09!?_[]{} '*4]
for seed in range(12):
    rng = random.Random(100+seed)
    word = cases[seed] if seed < len(cases) else ''.join(rng.choices(PRINTABLE, k=52))
    digits = symbols(word)
    assert ns['symbols'](word) == digits
    sage_data = ns['enc'](word, random.Random(seed))
    backend_data = enc(word, random.Random(seed))
    assert json.loads(json.dumps(sage_data)) == backend_data
    assert ns['flag_for'](word) == flag_for(word)
    for j, b in enumerate(sage_data['blocks']):
        phases = vector(F, digits[13*j:13*j+13])
        for a, z, value in b['checks']:
            assert sum(phases[i]*(a*F(2)**i + z*F(3)**i) for i in range(13)) == value
print('12 complete Sage/Python comparisons passed. Augmented rank 13.')



K, E, P = ns['K'], ns['E'], ns['P']
J, pi = ns['iota'], ns['frobenius']
ell = ns['ell']
assert ell.nbits() == 40 and ell.is_prime(proof=True)
assert ns['p'].nbits() == 505 and ns['p'].is_prime(proof=True)
assert ns['p'] % 4 == 3 and (ns['p'] + 1) % ell == 0
assert E.is_supersingular() and not P.is_zero() and (ell*P).is_zero()
assert ns['WIDTH'] == 64
assert K.degree() == 5 and not K(2).is_square()
assert pi(P) == P and pi(J(P)) == -J(P) and J(J(P)) == -P
pairing = P.weil_pairing(-J(P), ell)
assert pairing != 1 and pairing**ell == 1
POINT_HEX = 8 * ns['WIDTH']
MARK_HEX = 5 * POINT_HEX
assert ns['pack'](E(0)) == 'f' * POINT_HEX


def split(q):
    a,b,c,d = q.coefficient_tuple()
    return matrix(K, [[a+c, b-d], [-b-d, a-c]])


def pack_vector(w):
    return ''.join(ns['pack'](int(a)*P - int(b)*J(P)) for a,b in zip(*map(list, w)))


def check_projection(k, h, rng):
    r, s = rng.randrange(1,ell), rng.randrange(1,ell)
    G = r*P + s*J(P)
    orbit = (G, J(G), pi(G), J(pi(G)))
    g = vector(K, [r,-s])
    while True:
        H = ns['frame'](rng)
        ciphertext = ns['marks'](k, h, H, orbit)
        if ciphertext is not None:
            break
    assert H.reduced_norm() == 1 and len(ciphertext) == 5 * MARK_HEX
    basis = split(H*ns['N']**h)
    assert basis.det().is_square() == (h == 0)
    twist = split(ns['U'])**k
    marks = [split(ns[x]) for x in 'ABCDT']
    marks[:2] = [twist*x*twist.inverse() for x in marks[:2]]
    expected = [basis*x*basis.inverse() for x in marks]
    lines = []
    for i, axis in enumerate(ns['axes']):
        axis = split(axis)
        y = expected[i]
        w = y*axis*y.inverse()*g
        assert pack_vector(w) == ciphertext[MARK_HEX*i:MARK_HEX*(i+1)]
        B = matrix(K, [g,w]).transpose()
        assert B.det() != 0
        z = matrix(K, [w,(axis**2)*g]).transpose()*B.inverse()
        assert z == y*axis*y.inverse()
        if i < 4:
            line = z + axis
            assert line.det() and (line*y.inverse()).is_scalar()
            lines.append(line)
        else:
            assert (lines[0]*lines[1]*lines[2]*lines[3]*y).is_scalar()
    ac = lines[0]*lines[2]
    signature = ac.trace()**2/ac.det()
    assert signature == (-2*u**(2*k)-u**(-2*k))**2


u = split(ns['U'])[0,0]
assert u != 1 and u**13 == 1
assert u == K(2)**((ell-1)//13)
assert split(ns['D'])[0,1]**2 == -u**2
assert ns['T'] != 1 and ns['T']**13 == 1
assert len({(-2*u**(2*k)-u**(-2*k))**2 for k in range(13)}) == 13
rng = random.Random(int(ell))
for k in range(13):
    for h in range(2):
        check_projection(k, h, rng)
print('All 26 labels passed the torsion, quaternion and projective checks.')


def check_parameter_ranges():
    from itertools import product
    import geometry as geo

    checks = matrix(F, [[F(t)**j for j in range(13)] for t in (2, 3)])
    cases = 0
    for a,b,c in product(range(1,13),range(13),range(1,13)):
        rows = matrix(F, [[a,b],[0,c]]) * checks
        assert M.stack(rows).rank() == 13
        cases += 1
    print(f'Augmented rank 13 for all {cases} check matrices.')

    assert geo.P == ns['p'] and geo.ELL == ell
    assert geo.lift(0,0) is None and geo.multiple(geo.ELL) is None
    assert geo.pack(geo.GENERATOR) == ns['pack'](P)
    bases = set()
    edges = [1, int(ell)-1]
    for shift in range(8, int(ell.nbits()), 8):
        edges.extend([(1 << shift)-1, 1 << shift])
    samples = set(product(edges, repeat=2))
    samples.update((rng.randrange(1,ell),rng.randrange(1,ell)) for _ in range(128))
    for r,s in samples:
        point = geo.lift(r,s)
        G = r*P + s*J(P)
        assert geo.pack(point) == ns['pack'](G)
        assert geo.pack(geo.frobenius(point)) == ns['pack'](pi(G))
        assert geo.pack(geo.iota(point)) == ns['pack'](J(G))
        bases.add(geo.pack(point))
    assert len(bases) == len(samples) and 'f' * POINT_HEX not in bases
    print(f'{len(bases)} sampled bases distinct and nonzero; both actions agree.')

    for axis in ns['axes']:
        assert axis.reduced_trace() == 0 and axis.reduced_norm() != 0
    for i in range(13):
        V = ns['U']**i
        row = [V*ns['A']/V, V*ns['B']/V, ns['C'], ns['D'], ns['T']]
        assert all(X.reduced_norm() == 1 for X in row)
        assert all(X.reduced_trace() == 0 for X in row[:4])
        assert row[0]*row[1]*row[2]*row[3]*row[4] == 1
    print('Five nondegenerate axes and 13 consistent reference tuples.')


check_parameter_ranges()
