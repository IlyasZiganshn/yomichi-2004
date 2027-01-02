import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build_aki_probe_grid import visible_ranges,interpolate,make_volume,pack_volume
class GridTests(unittest.TestCase):
 def test_near_occluder_rejects_probe_and_unknown(self):
  p=np.array([[0,0,0],[5,0,0]],float);r=np.ones((2,4,8))*2
  q=np.array([4.,0,0]);sh=np.vstack([np.full(27,99.),np.full(27,2.)])
  _,v=visible_ranges(q-p,r);self.assertEqual(v.tolist(),[False,True])
  a=interpolate(q,p,r,sh);np.testing.assert_allclose(a[:27],2);self.assertEqual(a[27],1.)
  self.assertFalse(interpolate(np.array([20.,0,0]),p,r,sh).any())
 def test_z_band_layout_and_confidence(self):
  p=np.array([[0.,0,0]]);r=np.full((1,4,8),400.);sh=np.ones((1,27))
  v=make_volume(p,r,sh,[0,0,0],[2,2,2],1.)
  q=np.frombuffer(pack_volume(v),'<f2').reshape(7,2,2,2,4)
  self.assertTrue((q[0,0,0,0]==1).all());self.assertEqual(q[-1,1,1,1,-1],1.)
 def test_precise_partial_visibility_fades(self):
  p=np.array([[0.,0,0]]);r=np.full((1,4,8),400.);sh=np.ones((1,27))
  a=interpolate(np.array([10.5,0,0]),p,r,sh)
  np.testing.assert_allclose(a,.5)
