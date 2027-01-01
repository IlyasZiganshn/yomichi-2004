#!/usr/bin/env python3
"""Derive dedicated fine-wall receiver from authoritative native legacy receiver.
Same physical job/address/transport/emitter equations, but independent Cranley-Patterson
angular rotation for explicit primary/holdout phase; all neighboring points share each run's
sequence. Output source must reside next to input to preserve include paths.
"""
from pathlib import Path
import sys
src,dst=map(Path,sys.argv[1:3]);assert src.parent.resolve()==dst.parent.resolve() and not dst.exists()
s=src.read_text();a='float A=(k+.5f)/spp,Vv=fract(ri(k)+.38467f);';b='float A=fract((k+.5f)/spp+rnd(uint32_t(phase)^0x1725u)),Vv=fract(ri(k)+.38467f+rnd(uint32_t(phase)^0xeab9u));';assert s.count(a)==1,'native receiver angular anchor changed; adapt explicitly, do not bypass physical sample';dst.write_text(s.replace(a,b))
