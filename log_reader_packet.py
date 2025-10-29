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


