# -------- parser.py (or inside log_reader_packet) --------
import re, time
from typing import Dict, Any, List, Optional

_re_dsg        = re.compile(r'^(?:mvbMON>)?\s*dsg\s+(\d+)\s*$', re.IGNORECASE)
_re_not_cfg    = re.compile(r'^Port\s+(0x[0-9A-Fa-f]+)\s*\((\d+)\)\s+is\s+not\s+configured\.\s*$')
_re_sep        = re.compile(r'^\s*-+\s*$')
_re_fresh_line = re.compile(r'^\s*(\d+)\s*ms\b.*\(\s*(0x[0-9A-Fa-f]+)\s*\)\s*$')
_re_hex_byte   = re.compile(r'0x[0-9A-Fa-f]{2}')

def _new_block(port_dec: int) -> Dict[str, Any]:
    return {
        "port_dec": port_dec,
        "port_hex": f"0x{port_dec:X}",
        "fresh_ms": None,
        "fresh_hex": None,
        "values_hex": [],
        "timestamp": time.time(),
    }

def _complete(b: Optional[Dict[str, Any]]) -> bool:
    return (
        b is not None
        and b.get("port_dec") is not None
        and b.get("fresh_ms") is not None
        and b.get("fresh_hex") is not None
        and b.get("values_hex") 
        and len(b["values_hex"]) > 0
    ) # type: ignore

class MVBStreamParser:
    """Feed raw lines; get back 0..N completed blocks (dicts)."""
    def __init__(self, idle_flush_s: float = 0.75):
        self.block: Optional[Dict[str, Any]] = None
        self.want_fresh = False
        self.last_header_values = False
        self.in_values = False
        self._last_activity = time.monotonic()
        self._idle_flush_s = idle_flush_s   # flush a complete block if idle
        

    def feed(self, raw: str) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        line = raw.rstrip("\r\n")
        now = time.monotonic()

        # Handle the common prompt as a soft delimiter
        if line.strip() == "mvbMON>":
            if _complete(self.block):
                out.append(self.block)
            self._reset_state()
            return out

        # New command starts a new block (emit previous if complete)
        m = _re_dsg.match(line)
        if m:
            if _complete(self.block):
                out.append(self.block)
            self.block = _new_block(int(m.group(1)))
            self.want_fresh = False
            self.last_header_values = False
            self.in_values = False
            self._last_activity = now
            return out

        # Ignore until we have a block
        if self.block is None:
            return out

        # Not configured => discard; can’t be complete per your rule
        if _re_not_cfg.match(line):
            self._reset_state()
            return out

        # Headers
        low = line.lower()
        if low.startswith("freshness timer:"):
            self.want_fresh = True
            self.last_header_values = False
            self.in_values = False
            self._last_activity = now
            return out

        if low.startswith("dataset values:"):
            self.last_header_values = True   # after separators we’ll start values
            self.want_fresh = False
            self.in_values = False
            self._last_activity = now
            return out

        # Separators / blanks
        if not line or _re_sep.match(line):
            if self.last_header_values:
                self.in_values = True
            self._last_activity = now
            return out

        # Freshness numeric line (the line *after* header/separators)
        if self.want_fresh:
            m = _re_fresh_line.match(line.strip())
            if m:
                self.block["fresh_ms"]  = int(m.group(1))
                self.block["fresh_hex"] = m.group(2)
            self.want_fresh = False
            self._last_activity = now
            return out

        # Values lines
        if self.in_values:
            bytes_on_line = _re_hex_byte.findall(line)
            if bytes_on_line:
                self.block["values_hex"].extend(bytes_on_line)
                
            else:
                # Non-hex ends values section until next header
                self.in_values = False
                self.last_header_values = False
            self._last_activity = now
            return out

        # Idle flush (optional): if nothing else arrives for a while and block is complete, emit it
        if _complete(self.block) and (now - self._last_activity) > self._idle_flush_s:
            out.append(self.block)
            self._reset_state()

        return out

    def flush(self) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        if _complete(self.block):
            out.append(self.block)
        self._reset_state()
        return out

    def _reset_state(self):
        self.block = None
        self.want_fresh = False
        self.last_header_values = False
        self.in_values = False
        self._last_activity = time.monotonic()




teststring = """
mvbMON>dsg 801
freshness timer:
----------------
48ms (0x0030)

dataset values:
---------------
0x7C 0xFD 0x00 0x00 0x00 0x00 0x00 0x00 
0x3E 0x00 0x00 0x01 0x51 0x00 0x00 0x00 
0x00 0x16 0x08 0x14 0x8C 0x00 0x00 0x00 
0x00 0x00 0x00 0x00 0xA2 0x8A 0x85 0xC3 
mvbMON>dsg 802
freshness timer:
----------------
128ms (0x0080)

dataset values:
---------------
0x7C 0x67 0x0E 0x6D 0x1F 0x7F 0x7E 0x4F 
0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 
0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 
0x00 0x00 0x08 0x07 0x02 0x06 0xA3 0x3D 
mvbMON>dsg 803
freshness timer:
----------------
128ms (0x0080)

dataset values:
---------------
0x7D 0x93 0x00 0x00 0x07 0x00 0x00 0x07 
0x0B 0x40 0x6B 0x89 0x73 0x69 0x3E 0xF2 
mvbMON>dsg 804
freshness timer:
----------------
48ms (0x0030)

dataset values:
---------------
0x7C 0xFD 0x2C 0xE3 0x00 0x39 0x33 0x00 
0x00 0x32 0x00 0x00 0x00 0x00 0x00 0x00 
0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x20 
0x20 0x30 0x6B 0x89 0x66 0xCD 0x81 0x3F 
mvbMON>dsg 805
freshness timer:
----------------
16ms (0x0010)

dataset values:
---------------
0x7E 0x29 0x09 0x00 0x00 0x7F 0x7F 0x07 
0x00 0x00 0x6B 0x89 0x05 0x46 0xDD 0x8E 
mvbMON>dsg 806
freshness timer:
----------------
480ms (0x01E0)

dataset values:
---------------
0x7B 0xD1 0x00 0x00 0x01 0x00 0x00 0x00 
0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x0C 
0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 
0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 
mvbMON>dsg 2563
freshness timer:
----------------
64ms (0x0040)

dataset values:
---------------
0x09 0x00 0x1C 0x14 0x04 0x00 0x00 0x77 
mvbMON>dsg 2564
freshness timer:
----------------
128ms (0x0080)

dataset values:
---------------
0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x77 
mvbMON>dsg 2596
Port 0xA24 (2596) is not configured.
mvbMON>dsg 191
freshness timer:
----------------
224ms (0x00E0)

dataset values:
---------------
0x00 0x00 0x00 0x00 0x00 0x00 0x01 0x86 
mvbMON>dsg 192
freshness timer:
----------------
32ms (0x0020)

dataset values:
---------------
0x65 0xE9 0xC6 0xA2 0x00 0x00 0x00 0x00 
0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 
mvbMON>dsg 193
freshness timer:
----------------
112ms (0x0070)

dataset values:
---------------
0x00 0x02 0xD4 0x35 0x00 0x00 0x01 0x00 
mvbMON>dsg 194
freshness timer:
----------------
64ms (0x0040)
"""

if __name__ == "__main__":
    parser = MVBStreamParser()

    lines = [
        "dsg 100\r\n",
        "freshness timer:\r\n",
        "----------------\r\n",
        "432ms (0x01B0)\r\n",
        "\r\n",
        "dataset values:\r\n",
        "---------------\r\n",
        "0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00 \r\n",
        "0x00 0x01 0x00 0x00 0x00 0x00 0x01 0xB3 \r\n",
        "mvbMON>\r\n",
    ]

    out = []
    for ln in lines:
        out.extend(parser.feed(ln))
    print(out)


