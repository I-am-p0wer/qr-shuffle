import re
import subprocess
from hashlib import sha256
from itertools import permutations
from pathlib import Path

PDF = Path(__file__).resolve().parents[1] / "distfiles/superot.pdf"
ONE = (1, 0, 0, 0)
Q = 53


def product(*args):
    a, b, c, d = ONE
    for e, f, g, h in args:
        a, b, c, d = (
            (a*e - b*f + c*g + d*h) % Q,
            (a*f + b*e - c*h + d*g) % Q,
            (a*g + c*e - b*h + d*f) % Q,
            (a*h + d*e + b*g - c*f) % Q,
        )
    return a, b, c, d


def inverse(x):
    a, b, c, d = x
    z = pow(a*a + b*b - c*c - d*d, -1, Q)
    return tuple(z*t % Q for t in (a, -b, -c, -d))


def pack(x):
    a, b, c, d = x
    row = (a+c, b-d, -b-d, a-c)
    return min(bytes(sign*t % Q for t in row) for sign in (1, -1))


def characters(first):
    return tuple((2 * product(x, y)[0])**2 % Q
                 for x in first[:2] for y in first[2:4])


def main():
    if not __debug__:
        raise SystemExit('Enable assertions to run this check.')
    pages = subprocess.check_output(['pdftotext', '-layout', str(PDF), '-']).decode().split('\f')
    assert len([p for p in pages if p.strip()]) == 20
    lifts = {}
    for match in re.finditer(r'\b([ABCDTU])\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\b', pages[5]):
        lifts[match[1]] = tuple(map(int, match.groups()[1:]))
    a, b, c, d, t, u = [lifts[key] for key in "ABCDTU"]
    assert product(a,b) == u and product(u,c,d,t) == ONE
    assert all(product(x,x) == (52,0,0,0) for x in (a,b,c,d))
    assert all(product(*([x]*13)) == ONE and x != ONE for x in (u,t))

    phases = []
    for k in range(13):
        h = product(*([u]*k))
        phases.append((product(h,a,inverse(h)), product(h,b,inverse(h)), c,d,t))
    table = {}
    for line in pages[14].split('Table 4:')[1].split('Known answers')[0].splitlines():
        cells = line.split()
        if len(cells) in (5,10) and all(x.isdecimal() for x in cells):
            for i in range(0, len(cells), 5):
                table[int(cells[i])] = tuple(map(int, cells[i+1:i+5]))
    assert table == {k: characters(row) for k, row in enumerate(phases)}
    print('All 52 squared traces match the PDF.')
    same_word, same_product = [], []
    for k, row in enumerate(phases):
        for perm in list(permutations(range(4)))[1:]:
            seq = tuple(row[i] for i in perm)
            if characters(seq) in table.values():
                same_word.append((k, perm))
                if pack(product(*seq, t)) == pack(ONE):
                    same_product.append((k, perm))
    print('299 nonidentity reorderings with T fixed. Table matches:', len(same_word),
          'of which product also holds:', len(same_product))
    assert characters((b,a,d,c)) == table[9]
    assert not same_product

    def serialize(k, bit, top, bottom):
        upper = (1, 27*top, 0, -27*top)
        lower = (1, -27*bottom, 0, -27*bottom)
        frame = product(upper, lower, (28,0,27,0) if bit else ONE)
        return b''.join(pack(product(frame, x, inverse(frame))) for x in phases[k])

    printed = [bytes.fromhex(row) for row in re.findall(
        r'(?m)^\s*I{1,3}\s+((?:[0-9a-f]{8} +){4}[0-9a-f]{8})', pages[14])]
    assert printed == [serialize(0,0,0,0), serialize(0,1,0,0), serialize(3,1,5,0)]
    chosen, start = re.findall(r'\b[A-Z]{13}\b', pages[18])
    slots = re.findall(r'(?m)^\s*(\d+)\s+(\d+)\s+(\d+)\s+([01])\s+([A-Z])\s+([0-9a-f]{40})', pages[18])
    assert len(slots) == 13
    block = bytearray()
    for j, slot in enumerate(slots):
        def letter(pos):
            return ord(chosen[pos % 13]) - 65
        v = ord(start[j]) - 65
        m = (letter(j) + 3*letter(j+1) - 4*letter(j+4)) % 13
        k = (m + (-1)**(letter(j)//13)*v) % 13
        h = (letter(j)//13 + v//13) % 2
        raw = serialize(k, h, j, j+1)
        assert slot == (str(j),str(m),str(k),str(h),chr(65+13*h+k),raw.hex())
        block.extend(raw)
    assert len(block) == 260 and sha256(block).hexdigest() in pages[18]
    print('Three records, 13 slots, and SHA-256 match the PDF.')
    print('Edition SHA-256:', sha256(PDF.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
