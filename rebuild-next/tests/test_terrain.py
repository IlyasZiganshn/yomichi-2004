import sys,tempfile,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cook_terrain import cook,verify
class TerrainTests(unittest.TestCase):
 def groups(self):
  p=np.zeros((6,12),dtype='<f4');p[:,0:3]=[[-1,0,0],[1,0,0],[1,0,1],[25,0,0],[26,1,0],[26,0,1]]
  p[:,4]=1.;p[:,6]=np.arange(6)*.1;p[:,8]=1.;p[:,11]=1.
  return [(0,p.view(np.uint8).reshape(6,48),np.array([[0,1,2],[3,4,5]],dtype='<u4'))]
 def test_indexed_partition_keeps_cross_cell_triangle(self):
  g=self.groups()
  with tempfile.TemporaryDirectory()as t:
   p=Path(t);c=cook(g,24,p);self.assertTrue(verify(g,c,p));self.assertEqual(c['triangleCount'],2)
   self.assertEqual(set(c['cells']),{'0:0','1:0'});self.assertLess(c['cells']['0:0']['bounds'][0][0],-1)
 def test_tamper(self):
  g=self.groups()
  with tempfile.TemporaryDirectory()as t:
   p=Path(t);c=cook(g,24,p);f=p/next(iter(c['cells'].values()))['path'];f.write_bytes(f.read_bytes()+b'bad')
   with self.assertRaises(ValueError):verify(g,c,p)
