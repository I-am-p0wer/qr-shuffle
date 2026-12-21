import argparse
from hashlib import sha256
from hmac import compare_digest
import json
import os
import socketserver
import sys
from time import monotonic

from judge import issue


def run(reader, writer, timeout):
    public, expected = issue()
    writer.write(json.dumps(public, separators=(',', ':')).encode('ascii') + b'\n')
    writer.flush()
    deadline = monotonic() + timeout
    try:
        line = reader.readline(128)
    except TimeoutError:
        return
    answer = line.removesuffix(b'\n').removesuffix(b'\r')
    ok = (monotonic() <= deadline and line.endswith(b'\n')
          and compare_digest(sha256(answer).digest(), expected))
    writer.write(b'OK\n' if ok else b'NG\n')
    writer.flush()


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(self.server.round_timeout)
        run(self.rfile, self.wfile, self.server.round_timeout)


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    round_timeout = 1800


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--tcp', action='store_true')
    parser.add_argument('--timeout', type=int, default=os.getenv('ROUND_SECONDS', '1800'))
    args = parser.parse_args()
    if args.timeout < 1:
        parser.error('timeout must be positive')
    if args.tcp:
        with Server(('0.0.0.0', 31337), Handler) as server:
            server.round_timeout = args.timeout
            server.serve_forever()
    else:
        run(sys.stdin.buffer, sys.stdout.buffer, args.timeout)
