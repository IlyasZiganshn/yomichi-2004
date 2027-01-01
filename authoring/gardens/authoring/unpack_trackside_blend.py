from pathlib import Path
import gzip,hashlib
P=Path(__file__).resolve().parent
b=b''.join((P/('Yomichi_Trackside_Gardens.blend.gz.part'+str(i))).read_bytes() for i in range(1,4))
assert hashlib.sha256(b).hexdigest()=='e9e4356a8343e2b723c6307bfbceb75668c7e73d0aae8c5c5640cf55b70f11f7'
(P/'Yomichi_Trackside_Gardens.blend').write_bytes(gzip.decompress(b))
