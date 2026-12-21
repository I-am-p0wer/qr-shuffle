from io import BytesIO
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import random
import socket
import threading
import sys
import unittest
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'challenge'))
import geometry
import judge
import server

WORD = ' aZ09!?_[]{} '*4
OTHER = WORD[::-1]


def expected(word):
    return b'wolfctf{superot_' + sha256(word.encode('ascii')).hexdigest().encode() + b'}'


def request(word, line, elapsed=1):
    out = BytesIO()
    with patch.object(judge.SystemRandom, 'choices', return_value=list(word)), \
            patch.object(server, 'monotonic', side_effect=[0, elapsed]):
        server.run(BytesIO(line), out, 1800)
    question, verdict = out.getvalue().splitlines()
    return json.loads(question), verdict


class Round(unittest.TestCase):
    def test_ascii(self):
        self.assertEqual(judge.PRINTABLE, ''.join(chr(i) for i in range(32, 127)))
        for hi in range(128):
            for lo in range(128):
                word = (chr(hi) + chr(lo))*26
                digits = judge.symbols(word)
                self.assertEqual(len(digits), 78)
                self.assertTrue(all(0 <= t < 26 for t in digits))
                self.assertEqual(digits, digits[:3]*26)
                a,b,c = digits[:3]
                self.assertEqual(divmod((a*26+b)*26+c,128), (hi,lo))
        for invalid in ('é'*52, 'a'*53, 'a'*51, b'a'*52):
            self.assertRaises(ValueError, judge.symbols, invalid)
            self.assertRaises(ValueError, judge.flag_for, invalid)
        self.assertEqual(judge.table(0, [0]*26), '0'*169)

    def test_torsion(self):
        self.assertEqual(len(geometry.TABLES), 5)
        self.assertTrue(all(len(row) == 256 for row in geometry.TABLES))
        self.assertEqual(geometry.lift(1, 0), geometry.GENERATOR)
        self.assertEqual(geometry.lift(0, 1), geometry.iota(geometry.GENERATOR))
        self.assertIsNone(geometry.lift(geometry.ELL, -geometry.ELL))
        probe = geometry.Probe(random.Random(0))
        self.assertIsNone(probe.evaluate(geometry.quaternion(1, 0, 0, 0)))
        image = probe.evaluate(geometry.quaternion(0, 0, 1, 0))
        self.assertEqual(image, [geometry.frobenius(probe.point)] + [None]*4)

    def test_verdict(self):
        answer = expected(WORD)
        self.assertEqual(judge.flag_for(WORD).encode(), answer)
        for suffix in (b'\n', b'\r\n'):
            self.assertEqual(request(WORD, answer+suffix)[1], b'OK')
        for wrong in (answer.replace(b'wolfctf', b'wolf'), b'', WORD.encode(),
                      b'{}', b'Z'*500, answer+b' ', expected(OTHER)):
            self.assertEqual(request(WORD, wrong+b'\n')[1], b'NG')
        self.assertEqual(request(WORD, answer)[1], b'NG')
        self.assertEqual(request(WORD, answer+b'\n', elapsed=1801)[1], b'NG')

    def test_reconnect(self):
        q1, first = request(WORD, expected(WORD)+b'\n')
        q2, replay = request(OTHER, expected(WORD)+b'\n')
        _, second = request(OTHER, expected(OTHER)+b'\n')
        self.assertEqual((first, replay, second), (b'OK', b'NG', b'OK'))
        self.assertNotEqual(q1, q2)
        self.assertEqual(set(q1), {'blocks', 'format'})
        self.assertNotIn('wolfctf', json.dumps(q1))
        self.assertNotIn(WORD, json.dumps(q1))

    def test_random_instances(self):
        rounds = [judge.issue() for _ in range(20)]
        self.assertEqual(len({h for _, h in rounds}), len(rounds))
        for data, _ in rounds:
            self.assertEqual(data['format'], 'superot-7')
            self.assertEqual(len(data['blocks']), 6)
            self.assertLess(len(json.dumps(data)), 1024 * 1024)
            for row in data['blocks']:
                self.assertEqual(set(row), {'base','v','checks','extensions','records'})
                self.assertEqual(len(bytes.fromhex(row['base'])), 256)
                self.assertEqual(len(row['records']), 13)
                self.assertTrue(all(len(bytes.fromhex(r)) == 6400 for r in row['records']))
                self.assertTrue(all(len(c) == 169 and int(c,16) < 2**676 for c in row['extensions']))
                (a, z, _), (c, d, _) = row['checks']
                self.assertNotEqual((a*d-z*c)%13, 0)

    @unittest.skipUnless('--loopback' in sys.argv, 'use --loopback to enable TCP tests')
    def test_loopback(self):
        with server.Server(('127.0.0.1', 0), server.Handler) as srv:
            data = []
            cases = [(WORD, WORD, b'OK'), (OTHER, WORD, b'NG'), (OTHER, OTHER, b'OK')]
            for word, answer, status in cases:
                with patch.object(judge.SystemRandom, 'choices', return_value=list(word)):
                    thread = threading.Thread(target=srv.handle_request, daemon=True)
                    thread.start()
                    with socket.create_connection(srv.server_address,timeout=5) as s, s.makefile('rb') as f:
                        data.append(json.loads(f.readline()))
                        s.sendall(expected(answer)+b'\n')
                        self.assertEqual(f.readline(), status+b'\n')
                        self.assertEqual(f.read(), b'')
                    thread.join(5)
            self.assertNotEqual(data[0],data[1])


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0]], verbosity=2)
