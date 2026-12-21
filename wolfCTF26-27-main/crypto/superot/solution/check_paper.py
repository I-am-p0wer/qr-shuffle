from itertools import product, combinations
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1] / 'paper/sections'
q = 53
I = (1, 0, 0, 1)

def mul(x, y):
    a, b, c, d = x
    e, f, g, h = y
    return ((a * e + b * g) % q, (a * f + b * h) % q, (c * e + d * g) % q, (c * f + d * h) % q)

def det(x):
    a, b, c, d = x
    return (a * d - b * c) % q

def inv(x):
    a, b, c, d = x
    return tuple((t * pow(det(x), -1, q) % q for t in (d, -b, -c, a)))

def power(x, n):
    y = I
    for _ in range(n):
        y = mul(y, x)
    return y

def conj(h, x):
    return mul(mul(h, x), inv(h))

def tr(x):
    return (x[0] + x[3]) % q

def proj(x):
    return min(x, tuple((-t % q for t in x)))

def invol(i, j):
    return (i, j, (-1 - i * i) * pow(j, -1, q) % q, -i % q)

def phase(k):
    return tuple((conj(power(U, k), x) for x in (A, B))) + (C, D, T)

def sig(t):
    a, b, c, d, _ = t
    return tuple((tr(mul(x, y)) ** 2 % q for x, y in ((a, c), (a, d), (b, c), (b, d))))
u = pow(2, 4, q)
U = (u, 0, 0, pow(u, -1, q))
A = invol(0, 1)
B = mul(inv(A), U)
C = invol(1, 1)
D = invol(1, 3)
T = inv(mul(U, mul(C, D)))
N = (2, 0, 0, 1)

def rank(m, p):
    a = [list(row) for row in m]
    r = 0
    for c in range(len(a[0])):
        j = next((i for i in range(r, len(a)) if a[i][c] % p), None)
        if j is None:
            continue
        a[r], a[j] = (a[j], a[r])
        for i in range(r + 1, len(a)):
            z = a[i][c] * pow(a[r][c], -1, p) % p
            a[i] = [(v - z * w) % p for v, w in zip(a[i], a[r])]
        r += 1
    return r

def check_descent():
    def compose(x, y):
        i, j = x
        a, b = y
        return ((i + (-1)**j * a) % 13, (j+b) % 4)

    minus = (0, 2)
    for h in product(range(13), range(4)):
        assert compose(h, minus) == compose(minus, h)
        if h[1] % 2:
            assert compose(h, h) == minus
    print("4.2: all 26 reflection lifts square to the nonidentity centre.")


def check_frames():
    assert U[0] != U[3] and conj(N, U) == U
    diagonal = [(z, 0, 0, pow(z, -1, q)) for z in range(1, q)]
    assert pow(det(N), (q-1)//2, q) == q-1
    for k in range(13):
        row = phase(k)
        other = tuple(conj(N, x) for x in row)
        assert sig(row) == sig(other)
        assert not any(proj(conj(h, C)) == proj(other[2]) for h in diagonal)
    assert len({sig(phase(k)) for k in range(13)}) == 13
    print("6.1 / 6.2: 13 character rows, 26 marked PSL2 orbits.")


def check_mixer():
    m = [[{0: 1, 1: 3, 4: -4}.get((j-i) % 13, 0)
          for j in range(13)] for i in range(13)]
    assert rank(m, 13) == 11
    assert all(rank(rows, 13) == 11 for rows in combinations(m, 11))
    for column in zip(*m):
        assert sum(column) % 13 == 0
        assert sum(i*x for i, x in enumerate(column)) % 13 == 0
    assert rank(m + [[1, -1] + [0]*11], 13) == 12
    assert [row[0] % 13 for row in m] == [1] + [0]*8 + [9, 0, 0, 3]
    print("8.2: rank 11, all 78 projections onto 11 slots have full rank.")


def check_tables():
    assert 211 % 4 == 3 and 212 % 53 == 0
    assert power(U, 13) == power(T, 13) == I and U != I and T != I
    assert all(det(x) == 1 and power(x, 2) == (52, 0, 0, 52) for x in (A,B,C,D))
    assert mul(mul(U, mul(C, D)), T) == I
    assert T == (3, 21, 31, 23)
    source = (ROOT / '04_vectors.tex').read_text()
    rows = {}
    for line in source.splitlines():
        if line[:1].isdigit() and '&' in line:
            cells = [int(c) for c in line.split(chr(92))[0].split('&') if c.strip()]
            for pos in range(0, len(cells), 5):
                rows[cells[pos]] = tuple(cells[pos+1:pos+5])
    assert rows == {k: sig(phase(k)) for k in range(13)}
    for k, frame in [(0, I), (0, N), (3, mul((1, 5, 0, 1), N))]:
        record = ' '.join(bytes(proj(conj(frame, x))).hex() for x in phase(k))
        assert record in source
    print("10: checked all 13 rows and three encodings against the manuscript.")


def check_coordinates():
    import re
    section = ROOT / '01c_basis.tex'
    pattern = r'\$([ABCDTU])\$\s*&\s*(\d+)&(\d+)&(\d+)&(\d+)'
    rows = re.findall(pattern, section.read_text())
    expect = dict(zip('ABCDTU', (A, B, C, D, T, U)))
    for label, *entries in rows:
        a, b, c, d = map(int, entries)
        assert (a*a + b*b - c*c - d*d) % q == 1
        assert tuple(v % q for v in (a+c, b-d, -b-d, a-c)) == expect.pop(label)
    assert not expect
    assert all(sig(phase(k))[2:] == sig(phase(k+6))[:2] for k in range(13))
    for coeff, expected in [(-2, 13), (-1, 7)]:
        values = []
        for k in range(13):
            t = pow(u, 2*k, q)
            values.append(pow(coeff*t - pow(t, -1, q), 2, q))
        assert len(set(values)) == expected
        if coeff == -2:
            assert values == [sig(phase(k))[0] for k in range(13)]
    print("3.3 / 6.3: six coordinate conversions and both separation counts.")


def check_signs():
    counts = [0]*4
    for signs in product((1, -1), repeat=5):
        a, b, c, d, t = [tuple(s*x % q for x in mat)
                         for s, mat in zip(signs, (A, B, C, D, T))]
        counts[0] += 1
        if power(t, 13) != I:
            continue
        counts[1] += 1
        if power(mul(a, b), 13) != I:
            continue
        counts[2] += 1
        if mul(mul(mul(a, b), mul(c, d)), t) == I:
            counts[3] += 1
    assert counts == [32, 16, 8, 4]
    print("A: all sign choices counted", counts)


def check_replay():
    from hashlib import sha256
    import re
    src = (ROOT / '05_appendices.tex').read_text()
    letters = re.findall(r'\\texttt\{([A-Z]{13})\}', src)
    chosen, start = [[ord(c)-65 for c in word] for word in letters]
    assert len(letters) == 2
    frames = [mul((1,j,0,1), (1,0,j+1,1)) for j in range(13)]

    def replay(selected, public, bases, check_rows=False):
        block = bytearray()
        for j, frame in enumerate(bases):
            assert det(frame) == 1
            e, x = divmod(selected[j], 13)
            d, v = divmod(public[j], 13)
            m = (x + 3*selected[(j+1)%13] - 4*selected[(j+4)%13]) % 13
            k, h = (m + (-1)**e*v) % 13, e ^ d
            row = tuple(conj(frame, conj(N if h else I, x)) for x in phase(k))
            packed = b''.join(bytes(proj(x)) for x in row)
            assert sig(row) == sig(phase(k))
            if check_rows:
                label = chr(65 + k + 13*h)
                prefix = f'{j}&{m}&{k}&{h}&{label}&'
                assert prefix + r'\texttt{' + packed.hex() + '}' in src
            block.extend(packed)
        return bytes(block)

    data = replay(chosen, start, frames, check_rows=True)
    assert len(data) == 260 and sha256(data).hexdigest() in src
    for i in range(1, 13):
        shift = [xs[i:] + xs[:i] for xs in (chosen, start, frames)]
        assert replay(*shift) == data[20*i:] + data[:20*i]
    print("B / C / D: all slot shifts and 260 octets verified.", sha256(data).hexdigest())


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError("Run without -O so assertions are active.")
    check_descent()
    check_frames()
    check_mixer()
    check_tables()
    check_coordinates()
    check_signs()
    check_replay()
