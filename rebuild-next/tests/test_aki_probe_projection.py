import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from bake_aki_probes import projection
class ProbeProjection(unittest.TestCase):
 def test_uniform_radiance_units(self):
  a=np.ones((1,32,64,4),dtype=np.float32)
  sh,exact,approx=projection(a)
  self.assertEqual(sh.shape,(1,9,3))
  np.testing.assert_allclose(exact,np.pi,rtol=.003)
  np.testing.assert_allclose(approx,np.pi,rtol=.003)
 def test_zero(self):
  sh,exact,approx=projection(np.zeros((1,32,64,4)))
  self.assertTrue(np.all(sh==0)and np.all(exact==0)and np.all(approx==0))
