from hashlib import sha256
from random import SystemRandom

from geometry import Probe, pack

SIZE = 13
PRINTABLE = ''.join(map(chr, range(32, 127)))


def group(i, j):
    return (i + (-1)**(i//13)*j) % 13 + 13*((i//13) ^ (j//13))


PAIRS = [(i, j, group(i, j)) for i in range(26) for j in range(26)]


def table(bit, signs):
    bits = ''.join(str(signs[i] ^ signs[j] ^ signs[k] ^ (bit & (i//13) & (j//13)))
                   for i, j, k in PAIRS)
    return format(int(bits, 2), '0169x')


def mix(x):
    return [(x[i]+3*x[(i+1)%13]-4*x[(i+4)%13]) % 13 for i in range(13)]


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


def enc(word, rng):
    blocks = []
    digits = symbols(word)
    for i in range(0, len(digits), SIZE):
        letters = digits[i:i+SIZE]
        x = [z % 13 for z in letters]
        values = [sum(a*pow(t, j, 13) for j, a in enumerate(x)) % 13 for t in (2, 3)]
        blocks.append(fresh_block(mix(x), [z//13 for z in letters], values, rng))
    return {'format': FORMAT, 'blocks': blocks}


def fresh_block(m, e, values, rng):
    while True:
        d = [rng.randrange(2) for _ in range(13)]
        v = [rng.randrange(1, 13) for _ in range(13)]
        h = [a ^ b for a, b in zip(e, d)]
        k = [(a + (-1)**b * c) % 13 for a, b, c in zip(m, e, v)]
        if len(set(d)) == 2 and len(set(zip(k, h))) > len(set(k)):
            break
    a, b, c = rng.randrange(1, 13), rng.randrange(13), rng.randrange(1, 13)
    y, z = values
    probe = Probe(rng)
    return {
        'base': pack(probe.point),
        'v': v,
        'extensions': [table(bit, [0] + [rng.randrange(2) for _ in range(25)]) for bit in d],
        'records': [probe.record(i, bit, rng) for i, bit in zip(k, h)],
        'checks': [[a, b, (a*y+b*z) % 13], [0, c, c*z % 13]],
    }


def issue():
    rng = SystemRandom()
    word = ''.join(rng.choices(PRINTABLE, k=WORD_LENGTH))
    public = enc(word, rng)
    return public, sha256(flag_for(word).encode('ascii')).digest()
