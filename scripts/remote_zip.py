#!/usr/bin/env python3
"""List or extract single members of a large remote ZIP using HTTP range requests.

  remote_zip.py list  URL
  remote_zip.py get   URL MEMBER OUTFILE
"""
import collections, io, shutil, sys, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor


class HttpFile(io.RawIOBase):
    def __init__(self, url, block=8 << 20, ahead=0):
        r = urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60)
        self.url, self.size, self.pos, self.block = url, int(r.headers["Content-Length"]), 0, block
        self.start, self.buf = 0, b""
        self.ahead, self.queue = ahead, collections.deque()   # blocks fetched in advance
        self.pool = ThreadPoolExecutor(max(1, ahead))

    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos

    def seek(self, off, whence=0):
        self.pos = off + (0, self.pos, self.size)[whence]
        return self.pos

    def _fetch(self, a, n):
        b = min(self.size, a + n) - 1
        for attempt in range(8):
            try:
                req = urllib.request.Request(self.url, headers={"Range": f"bytes={a}-{b}"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    if r.status != 206:
                        raise OSError(f"server ignored Range (status {r.status})")
                    data = r.read()
                if len(data) == b - a + 1:
                    return data
            except OSError as e:
                print("retry", attempt, e, file=sys.stderr)
        raise OSError("download failed")

    def _next(self, a):
        if not self.ahead or self.size - a < 2 * self.block:
            return self._fetch(a, self.block)
        if not self.queue or self.queue[0][0] != a:
            self.queue.clear()
            self.queue.append((a, self.pool.submit(self._fetch, a, self.block)))
        while len(self.queue) < self.ahead and self.queue[-1][0] + self.block < self.size:
            b = self.queue[-1][0] + self.block
            self.queue.append((b, self.pool.submit(self._fetch, b, self.block)))
        return self.queue.popleft()[1].result()

    def readinto(self, out):
        if self.pos >= self.size:
            return 0
        if not self.start <= self.pos < self.start + len(self.buf):
            self.start = self.pos
            self.buf = self._next(self.pos)
        o = self.pos - self.start
        d = self.buf[o:o + len(out)]
        out[:len(d)] = d
        self.pos += len(d)
        return len(d)


def main():
    small = sys.argv[1] == "list"
    z = zipfile.ZipFile(HttpFile(sys.argv[2], block=(1 << 18) if small else (8 << 20), ahead=0 if small else 6))
    if small:
        for i in z.infolist():
            print(i.compress_type, i.compress_size, i.file_size, i.filename)
    else:
        with z.open(sys.argv[3]) as s, open(sys.argv[4], "wb") as d:   # CRC checked at EOF
            shutil.copyfileobj(s, d, 4 << 20)
        print("ok", sys.argv[4])
        sys.stdout.flush()
        import os; os._exit(0)   # do not wait for blocks fetched beyond the member


main()
