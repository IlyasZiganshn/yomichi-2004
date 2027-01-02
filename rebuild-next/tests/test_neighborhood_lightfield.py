import sys,unittest,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build_neighborhood_lightfield import atlas,probe_info,ROOMS,DIMS
from bake_neighborhood_candidate import BOUNDS,domain,candidates,choose
class Atlas(unittest.TestCase):
 def test_distinct_domain_atlas_bands(self):
  d={}
  for i,n in enumerate(ROOMS,1):
   nx,ny,nz=DIMS[n][1];v=np.empty((nz,ny,nx,28),np.float32)
   for j in range(7):v[...,j*4:j*4+4]=10*i+j
   d[n]=v,np.full((nz,ny,nx,4),i,dtype=np.uint8)
  ir,sel,m=atlas(d)
  for i,n in enumerate(ROOMS,1):
   nx,ny,nz=DIMS[n][1];o=m[n]['irrZ'];z=m[n]['selZ']
   for j in range(7):self.assertTrue(np.all(ir[o+j*nz:o+(j+1)*nz,:ny,:nx]==10*i+j))
   self.assertTrue(np.all(sel[z:z+nz,:ny,:nx]==i))
  self.assertEqual(ir.shape,(455,12,26,4))
  self.assertEqual(sel.shape,(65,12,26,4))
 def test_probe_sh_abi(self):
  p=np.arange(12).reshape(4,3);s=np.arange(108).reshape(4,27);r=probe_info(p,s)
  np.testing.assert_equal(r[0,:,:3],p);np.testing.assert_equal(r[1:].transpose(1,0,2).reshape(4,28)[:,:27],s)
 def test_clear_candidate_domains_and_spatial_selection(self):
  for n,p in candidates().items():
   self.assertTrue(all(domain(x)==n for x in p));s=np.ones((len(p),3));s[:,1]=.1;ix=choose(p,s)
   self.assertEqual(len(set(ix)),18);self.assertEqual(len(set(p[i][1]for i in ix)),3)
 def test_separate_bounds(self):
  for n,(a,b)in BOUNDS.items():self.assertEqual(domain((np.array(a)+b)/2),n)
  self.assertEqual(domain([0,1,-8]),'outdoor')
