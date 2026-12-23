"""Decode an NNUE evaluation file that is distributed as an embedded C++ string (.cpp.gz).

The experiments used Suisho5 (水匠5) taken from
https://github.com/mizar/YaneuraOu/releases/download/resource/suisho5_20211123.halfkp.nnue.cpp.gz
which stores nn.bin as `gEmbeddedNNUEData = "\\x..\\x.." ... ;`.
This repository does NOT redistribute the evaluation file; check its terms of use yourself.

Usage: python tools/extract_nn_from_cpp.py suisho5_20211123.halfkp.nnue.cpp.gz eval/nn.bin
Expected for the file above: 64,217,066 bytes, md5 ac493583e40fd03d5143ce72eae79002.
"""
import gzip
import hashlib
import re
import sys

MARK = b"gEmbeddedNNUEData = "
HEX = re.compile(rb"\\x([0-9a-fA-F]{2})")


def main(src, dst):
    f = gzip.open(src, "rb")
    out = open(dst, "wb")
    started = done = False
    tail = b""
    total = 0
    while not done:
        chunk = f.read(1 << 22)
        if not chunk:
            break
        data = tail + chunk
        tail = b""
        if not started:
            k = data.find(MARK)
            if k < 0:
                tail = data[-64:]
                continue
            data = data[k + len(MARK):]
            started = True
        semi = data.find(b";")
        if semi >= 0:
            data = data[:semi]
            done = True
        else:
            # keep a possibly incomplete escape sequence for the next chunk
            cut = data.rfind(b"\\")
            if cut >= 0 and len(data) - cut < 4:
                tail, data = data[cut:], data[:cut]
        buf = bytearray()
        for part in data.split(b"\""):
            if not part.strip():
                continue
            if b"\\" in part:
                buf += HEX.sub(lambda m: bytes([int(m.group(1), 16)]), part)
            else:
                buf += part
        out.write(buf)
        total += len(buf)
    out.close()
    md5 = hashlib.md5(open(dst, "rb").read()).hexdigest()
    print(f"wrote {dst}: {total} bytes, md5 {md5}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
