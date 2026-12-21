from sage.all import GF, EllipticCurve, QuaternionAlgebra, matrix, vector, PolynomialRing, polygen
from hashlib import sha256
from random import SystemRandom
import json

ell = 1099511627293
p = 29 * ell * 2**460 - 1
WIDTH = int((p.nbits() + 7) // 8)
z = polygen(GF(p))
L = GF(p**2, 'i', modulus=z**2+1)
E = EllipticCurve(L, [1, 0])
P = ((p+1)//ell) * E(2, pow(10, (p+1)//4, p))
t = polygen(GF(ell))
K = GF(ell**5, 't', modulus=t**5+t+10)
Q = QuaternionAlgebra(K, -1, -p)
I, J, IJ = Q.gens()
A = I
B = 801958981929*I + 1040558856160*IJ
C = (3*I + 2*J + IJ)/2
D = 197105914296*I + J + 302713968098*IJ
T = 297552645364 + 839414413773*I + 590701743720*J + 934341793344*IJ
U = A*B
N = (3+J)/2
axes = (I, J, IJ, I+J+IJ, I-J+2*IJ)
F = GF(13)
R = PolynomialRing(F, 'X')
S = matrix(F, 13, 13, lambda i, j: int((j-i) % 13 == 1))
M = S**0 + 3*S - 4*S**4


WORD_LENGTH = 52
FORMAT = 'superot-7'


def ascii_bytes(word):
    if not isinstance(word, str) or len(word) != WORD_LENGTH or not word.isascii():
        raise ValueError('expected exactly 52 ASCII characters')
    return word.encode('ascii')


def symbols(word):
    raw = ascii_bytes(word)
    out = []
    for hi, lo in zip(raw[::2], raw[1::2]):
        upper, z = divmod(128*hi + lo, 26)
        x, y = divmod(upper, 26)
        out.extend((x, y, z))
    return out


def flag_for(word):
    return 'wolfctf{superot_' + sha256(ascii_bytes(word)).hexdigest() + '}'


def central_table(bit, rng):
    q = [0] + [rng.randrange(2) for _ in range(25)]
    out = []
    for i in range(26):
        for j in range(26):
            z = (i + (-1)**(i//13)*j) % 13 + 13*((i//13 + j//13) % 2)
            out.append(str((q[i] + q[j] + q[z] + bit*(i//13)*(j//13)) % 2))
    return format(int(''.join(out), 2), '0169x')


def frame(rng):
    def draw():
        return K([rng.randrange(ell) for _ in range(5)])

    u, v = draw(), draw()
    while not (u or v):
        u, v = draw(), draw()
    if u:
        w = draw()
        z = (1-v*w)/u
    else:
        w, z = 1/v, draw()
    return Q([(u+z)/2, (v+w)/2, (u-z)/2, (w-v)/2])


def iota(G):
    return E(-G[0], L.gen()*G[1])


def frobenius(G):
    return E(G[0]**p, G[1]**p)


def pack(G):
    if G.is_zero():
        return 'ff' * int(4 * WIDTH)
    return b''.join(int(a).to_bytes(WIDTH, 'big') for c in (G[0], G[1]) for a in c).hex()


def marks(k, h, H, orbit):
    V = U**int(k)
    W = H*N**int(h)
    row = (V*A/V, V*B/V, C, D, T)
    result = []
    for X, axis in zip(row, axes):
        Y = W*X/W
        Z = Y*axis/Y
        if Z == -axis:
            return None
        points = [sum((int(a)*point for point, a in zip(orbit, coeff)), E(0))
                  for coeff in zip(*(list(c) for c in Z.coefficient_tuple()))]
        if all(orbit[0].weil_pairing(point, ell) == 1 for point in points):
            return None
        result.extend(pack(point) for point in points)
    return ''.join(result)


def record(k, h, orbit, rng):
    while True:
        data = marks(k, h, frame(rng), orbit)
        if data is not None:
            return data


def one_block(letters, rng):
    x = vector(F, [a % 13 for a in letters])
    e = [a//13 for a in letters]
    m = M*x
    while True:
        d = [rng.randrange(2) for _ in range(13)]
        v = [rng.randrange(1, 13) for _ in range(13)]
        h = [(a+b) % 2 for a,b in zip(e,d)]
        k = [a + (-1)**b*c for a,b,c in zip(m,e,v)]
        if len(set(d)) == 2 and len(set(zip(k,h))) > len(set(k)):
            break

    a, b, c = rng.randrange(1,13), rng.randrange(13), rng.randrange(1,13)
    f = R(list(x))
    G = rng.randrange(1,ell)*P + rng.randrange(1,ell)*iota(P)
    pi = frobenius(G)
    orbit = (G, iota(G), pi, iota(pi))
    return dict(base=pack(G), v=v,
                extensions=[central_table(bit,rng) for bit in d],
                records=[record(i,bit,orbit,rng) for i,bit in zip(k,h)],
                checks=[[a,b,int(a*f(2)+b*f(3))], [int(0),c,int(c*f(3))]])


def enc(word, rng=None):
    digits = symbols(word)
    if rng is None:
        rng = SystemRandom()
    return dict(format=FORMAT,
                blocks=[one_block(digits[j:j+13],rng) for j in range(0,len(digits),13)])


if __name__ == '__main__':
    print(json.dumps(enc('aZ 09!?_+[]{}'*4), separators=(',', ':')))
