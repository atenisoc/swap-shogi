"""Minimal USI engine wrapper used by all experiments.

Scores are always reported from the point of view of the side to move
(USI convention). Conversion to Sente's expected score is done in
``winprob.py``.
"""
from __future__ import annotations

import subprocess
import threading
import queue
from dataclasses import dataclass, field

MATE_CP = 100000  # cp value used to represent a mate score


@dataclass
class PV:
    move: str
    cp: int              # side-to-move perspective; mate -> +-MATE_CP
    mate: int | None     # plies to mate (signed) or None
    depth: int
    nodes: int
    pv: list[str] = field(default_factory=list)


@dataclass
class SearchResult:
    bestmove: str
    lines: list[PV]       # sorted by multipv index (1 = best)

    @property
    def best(self) -> PV | None:
        return self.lines[0] if self.lines else None


class USIEngine:
    def __init__(self, path: str, options: dict[str, str] | None = None, name: str = "engine"):
        self.path = path
        self.name = name
        self.proc = subprocess.Popen(
            [path], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, bufsize=1)
        self._q: queue.Queue[str] = queue.Queue()
        self._t = threading.Thread(target=self._reader, daemon=True)
        self._t.start()
        self.id_name = ""
        self.send("usi")
        for line in self._until("usiok"):
            if line.startswith("id name"):
                self.id_name = line[len("id name "):]
        self.options = dict(options or {})
        for k, v in self.options.items():
            self.send(f"setoption name {k} value {v}")
        self.isready()
        self._multipv = None

    # -- low level -------------------------------------------------------
    def _reader(self):
        assert self.proc.stdout is not None
        for line in self.proc.stdout:
            self._q.put(line.rstrip("\n"))
        self._q.put("__EOF__")

    def send(self, cmd: str):
        assert self.proc.stdin is not None
        self.proc.stdin.write(cmd + "\n")
        self.proc.stdin.flush()

    def _until(self, token: str):
        while True:
            line = self._q.get()
            if line == "__EOF__":
                raise RuntimeError(f"engine {self.name} terminated")
            yield line
            if line.startswith(token):
                return

    def isready(self):
        self.send("isready")
        for _ in self._until("readyok"):
            pass

    def new_game(self):
        self.send("usinewgame")
        self.isready()

    def close(self):
        try:
            self.send("quit")
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()

    # -- search ----------------------------------------------------------
    def set_multipv(self, n: int):
        if self._multipv != n:
            self.send(f"setoption name MultiPV value {n}")
            self._multipv = n

    def search(self, sfen: str, moves: list[str] | None = None, nodes: int = 100000,
               multipv: int = 1, searchmoves: list[str] | None = None) -> SearchResult:
        self.set_multipv(multipv)
        pos = f"position sfen {sfen}"
        if moves:
            pos += " moves " + " ".join(moves)
        self.send(pos)
        go = f"go nodes {nodes}"
        if searchmoves:
            go += " searchmoves " + " ".join(searchmoves)
        self.send(go)
        latest: dict[int, PV] = {}
        bestmove = ""
        for line in self._until("bestmove"):
            if line.startswith("info") and " pv " in line and " score " in line:
                pv = _parse_info(line)
                if pv is not None:
                    idx, item = pv
                    latest[idx] = item
            elif line.startswith("bestmove"):
                bestmove = line.split()[1]
        lines = [latest[k] for k in sorted(latest)]
        return SearchResult(bestmove=bestmove, lines=lines)


def _parse_info(line: str):
    tok = line.split()
    try:
        idx = 1
        depth = nodes = 0
        cp = 0
        mate = None
        pv: list[str] = []
        i = 1
        while i < len(tok):
            t = tok[i]
            if t == "multipv":
                idx = int(tok[i + 1]); i += 2
            elif t == "depth":
                depth = int(tok[i + 1]); i += 2
            elif t == "nodes":
                nodes = int(tok[i + 1]); i += 2
            elif t == "score":
                kind, val = tok[i + 1], tok[i + 2]
                if kind == "cp":
                    cp = int(val)
                else:  # mate
                    if val in ("+", "+0"):
                        mate = 1
                    elif val in ("-", "-0"):
                        mate = -1
                    else:
                        mate = int(val)
                    cp = MATE_CP if mate > 0 else -MATE_CP
                i += 3
                if i < len(tok) and tok[i] in ("lowerbound", "upperbound"):
                    i += 1  # bound lines are kept; the final line per multipv wins
            elif t == "pv":
                pv = tok[i + 1:]
                break
            else:
                i += 1
        if not pv:
            return None
        return idx, PV(move=pv[0], cp=cp, mate=mate, depth=depth, nodes=nodes, pv=pv)
    except (ValueError, IndexError):
        return None


def default_options(eval_dir: str, hash_mb: int = 256) -> dict[str, str]:
    return {
        "EvalDir": eval_dir,
        "Threads": "1",
        "USI_Hash": str(hash_mb),
        "BookFile": "no_book",
        "NetworkDelay": "0",
        "NetworkDelay2": "0",
        "MinimumThinkingTime": "0",
        "ConsiderationMode": "true",
        "OutputFailLHPV": "false",
    }
