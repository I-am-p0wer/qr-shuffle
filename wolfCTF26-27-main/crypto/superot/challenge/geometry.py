from functools import lru_cache

ELL = 1099511627293
P = 29 * ELL * 2**460 - 1
HALF = (ELL+1)//2
WIDTH = (P.bit_length() + 7) // 8
DEGREE = 5
ZERO = (0,) * DEGREE


def add_fp(x, y):
    return ((x[0]+y[0]) % P, (x[1]+y[1]) % P)


def sub_fp(x, y):
    return ((x[0]-y[0]) % P, (x[1]-y[1]) % P)


def mul_fp(x, y):
    a, b = x
    c, d = y
    return ((a*c-b*d) % P, (a*d+b*c) % P)


def inv_fp(z):
    a, b = z
    n = pow(a*a+b*b, -1, P)
    return (a*n % P, -b*n % P)


def ec_add(left, right):
    if left is None:
        return right
    if right is None:
        return left
    x, y = left
    u, v = right
    if x == u:
        if y != v or y == (0, 0):
            return None
        num = add_fp(mul_fp((3, 0), mul_fp(x, x)), (1, 0))
        den = add_fp(y, y)
    else:
        num, den = sub_fp(v, y), sub_fp(u, x)
    slope = mul_fp(num, inv_fp(den))
    new_x = sub_fp(sub_fp(mul_fp(slope, slope), x), u)
    return new_x, sub_fp(mul_fp(slope, sub_fp(x, new_x)), y)


def iota(point):
    x, y = point
    return sub_fp((0, 0), x), mul_fp((0, 1), y)


def frobenius(point):
    (a, b), (c, d) = point
    return (a, -b % P), (c, -d % P)


def pack(point):
    if point is None:
        return 'ff' * (4 * WIDTH)
    x, y = point
    return b''.join(a.to_bytes(WIDTH, 'big') for a in x+y).hex()


def generator():
    point = ((2, 0), (pow(10, (P+1)//4, P), 0))
    result = None
    for bit in bin((P+1)//ELL)[2:]:
        result = ec_add(result, result)
        if bit == '1':
            result = ec_add(result, point)
    return result


GENERATOR = generator()


def windows(point):
    tables = []
    for _ in range((ELL.bit_length()+7)//8):
        row = [None]
        for _ in range(255):
            row.append(ec_add(row[-1], point))
        tables.append(tuple(row))
        point = ec_add(row[-1], point)
    return tuple(tables)


TABLES = windows(GENERATOR)


def multiple(n):
    point = None
    for row in TABLES:
        point = ec_add(point, row[n & 255])
        n >>= 8
    return point


def lift(r, s):
    left = multiple(r % ELL)
    right = multiple(s % ELL)
    return ec_add(left, iota(right) if right is not None else None)


def scale(n, a):
    return tuple(n*x % ELL for x in a)


def plus(a, b):
    return tuple((x+y) % ELL for x, y in zip(a, b))


def minus(a, b):
    return tuple((x-y) % ELL for x, y in zip(a, b))


def times(a, b):
    poly = [0] * (2*DEGREE-1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                poly[i+j] += x*y
    for i in range(len(poly)-1, DEGREE-1, -1):
        poly[i-DEGREE] -= 10*poly[i]
        poly[i-DEGREE+1] -= poly[i]
    return tuple(x % ELL for x in poly[:DEGREE])


def inverse(a):
    if a == ZERO:
        raise ZeroDivisionError
    power = ELL**DEGREE - 2
    y = (1, 0, 0, 0, 0)
    while power:
        if power & 1:
            y = times(y, a)
        a = times(a, a)
        power >>= 1
    return y


def quaternion(*coords):
    return tuple((x % ELL, 0, 0, 0, 0) for x in coords)


def product(x, y):
    a, b, c, d = x
    e, f, g, h = y
    return (
        plus(minus(times(a, e), times(b, f)), plus(times(c, g), times(d, h))),
        plus(plus(times(a, f), times(b, e)), minus(times(d, g), times(c, h))),
        plus(plus(times(a, g), times(c, e)), minus(times(d, f), times(b, h))),
        plus(plus(times(a, h), times(d, e)), minus(times(b, g), times(c, f))),
    )


def adjoint(q, x, norm=1):
    a, b, c, d = q
    unit = pow(norm, -1, ELL)
    inv = (scale(unit, a), scale(-unit, b), scale(-unit, c), scale(-unit, d))
    return product(product(q, x), inv)


def frame(rng):
    def draw():
        return tuple(rng.randrange(ELL) for _ in range(DEGREE))
    u, v = draw(), draw()
    while u == v == ZERO:
        u, v = draw(), draw()
    one = (1, 0, 0, 0, 0)
    if u != ZERO:
        w = draw()
        z = times(minus(one, times(v, w)), inverse(u))
    else:
        w, z = inverse(v), draw()
    return (scale(HALF, plus(u, z)), scale(HALF, plus(v, w)),
            scale(HALF, minus(u, z)), scale(HALF, minus(w, v)))


A = quaternion(0, 1, 0, 0)
B = quaternion(0, 801958981929, 0, 1040558856160)
C = quaternion(0, 1+HALF, 1, HALF)
D = quaternion(0, 197105914296, 1, 302713968098)
T = quaternion(297552645364, 839414413773, 590701743720, 934341793344)
U = product(A, B)
N = quaternion(1+HALF, 0, HALF, 0)
AXES = (A, quaternion(0, 0, 1, 0), quaternion(0, 0, 0, 1),
        quaternion(0, 1, 1, 1), quaternion(0, 1, -1, 2))


@lru_cache(maxsize=13)
def phase(k):
    u = quaternion(1, 0, 0, 0)
    for _ in range(k):
        u = product(u, U)
    return adjoint(u, A), adjoint(u, B), C, D, T


class Probe:
    def __init__(self, rng):
        self.r = rng.randrange(1, ELL)
        self.s = rng.randrange(1, ELL)
        self.point = lift(self.r, self.s)

    def evaluate(self, q):
        r, s = self.r, self.s
        pairs = [(((a+c)*r + (d-b)*s) % ELL, ((b+d)*r + (a-c)*s) % ELL)
                 for a, b, c, d in zip(*q)]
        if all((r*y - s*x) % ELL == 0 for x, y in pairs):
            return None
        return [lift(x, y) for x, y in pairs]

    def record(self, k, h, rng):
        while True:
            f = frame(rng)
            if h:
                f = product(f, N)
            result = []
            for x, axis in zip(phase(k), AXES):
                conjugate = adjoint(f, x, 1+h)
                rotated = adjoint(conjugate, axis)
                if all(plus(a, b) == ZERO for a, b in zip(rotated, axis)):
                    break
                points = self.evaluate(rotated)
                if points is None:
                    break
                result.extend(map(pack, points))
            else:
                return ''.join(result)
