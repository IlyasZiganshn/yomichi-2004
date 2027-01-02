import struct,tempfile,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from compile_native import cook_native,verify_native
def triangle(points):
    return b''.join(struct.pack('<3f',*p)+bytes(range(16)) for p in points)
class NativeTests(unittest.TestCase):
    def test_native_partition_retains_exact_ids_and_bytes(self):
        raw=triangle([[-25,0,-1],[0,0,0],[1,0,1]])+triangle([[30,0,30],[33,0,31],[30,0,33]])
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);c=cook_native(raw,24,path)
            result=verify_native(raw,c,path)
            self.assertEqual(result['triangleCount'],2);self.assertEqual(result['cells'],2);self.assertTrue(result['exactTriangleIdentity'])
            row=next(iter(c['cells'].values()));f=path/row['path'];b=f.read_bytes();f.write_bytes(b[:-1]+b'Z')
            with self.assertRaisesRegex(ValueError,'Packet digest failure'):verify_native(raw,c,path)
    def test_nan_rejected(self):
        raw=triangle([[float('nan'),0,0],[0,0,0],[0,1,0]])
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'Non-finite'):cook_native(raw,24,Path(d))
if __name__=='__main__':unittest.main()
