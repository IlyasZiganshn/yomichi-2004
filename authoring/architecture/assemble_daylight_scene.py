from pathlib import Path
import gzip,hashlib
d=Path(__file__).resolve().parent
raw=gzip.decompress(b''.join((d/n).read_bytes()for n in ['Yomichi_Daylight_4b.blend.gz.part1', 'Yomichi_Daylight_4b.blend.gz.part2', 'Yomichi_Daylight_4b.blend.gz.part3', 'Yomichi_Daylight_4b.blend.gz.part4', 'Yomichi_Daylight_4b.blend.gz.part5', 'Yomichi_Daylight_4b.blend.gz.part6']))
assert hashlib.sha256(raw).hexdigest()=='d07f8297ecbdd9f9724b98cb441ca60c9ff0a8b6e7cea1f95087c57ec25e2d82'
(d/'Yomichi_Daylight_4b.blend').write_bytes(raw)
print('Editable daylight architecture created, with 33 packed textures.')
