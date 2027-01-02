import unittest,sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build_hinata_lightfield import *
class TestOptics(unittest.TestCase):
 def test_constant_environment_invariant(self):
  a=np.ones((3,32,64,4),np.float32);a[:,:,:,:3]*=[.2,.4,1.1]
  for r in (.2,.6,1.):
   q=prefilter(a,16,8,r,128);self.assertTrue(np.allclose(q,[.2,.4,1.1],atol=1e-6))
 def test_directional_sampling_wrap(self):
  a=np.ones((1,32,64,4));a[...,0]=np.arange(64)[None,None,:]
  v=radiance_sample(a,np.array([[-1.,0,1e-7],[-1.,0,-1e-7]]))
  self.assertTrue(np.allclose(v[0,0],v[0,1],atol=1e-4))
 def test_brdf_white_furnace(self):
  q=brdf_lut(48,1024);self.assertGreaterEqual(q.min(),0);self.assertLessEqual((q.sum(axis=-1)).max(),1.02)
  self.assertGreater(q[0,-1,0],.98)
 def test_separate_domain(self):
  p=np.array([[4.2,1,-7],[1.0,1,-7]]);a=np.ones((2,32,64))*50;sh=np.ones((2,27));sh[0]*=3
  _,i=grid(p,a,sh,[4.2,1,-7],[1,1,1],.25,True);self.assertEqual(i[0,0,0,0],1);self.assertEqual(i[0,0,0,1],0)
  _,i=grid(p,a,sh,[4.2,1,-7],[1,1,1],1,False);self.assertEqual(i[0,0,0,0],2);self.assertEqual(i[0,0,0,1],0)
if __name__=='__main__':unittest.main()
