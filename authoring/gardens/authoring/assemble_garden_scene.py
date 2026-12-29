from pathlib import Path
import gzip,hashlib
p=Path(__file__).resolve().parent
components=['Yomichi_RailLoop_Gardens.blend.gz.part1', 'Yomichi_RailLoop_Gardens.blend.gz.part2', 'Yomichi_RailLoop_Gardens.blend.gz.part3', 'Yomichi_RailLoop_Gardens.blend.gz.part4']
b=b''.join((p/n).read_bytes()for n in components)
assert hashlib.sha256(b).hexdigest()=='0f6c853df09a873f91c4fb0fa1203ea04197a000b90f6567679c17e04e57336b'
(p/'Yomichi_RailLoop_Gardens.blend').write_bytes(gzip.decompress(b))
print('Editable Blender scene assembled.')
