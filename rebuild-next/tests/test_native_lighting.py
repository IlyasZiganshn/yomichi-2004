import json,struct,sys,tempfile,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cook_native_lighting import parse_surface, SURFACE, RECT
class NativeLightTests(unittest.TestCase):
 def atlas(self,rects,px=None,n=8,w=8,h=8):
  return SURFACE.pack(b'YFS3',n,len(rects),w,h)+b''.join(RECT.pack(*r)for r in rects)+(np.zeros((h,w,4),dtype='<f2')if px is None else px).tobytes()
 def test_exact_tile_ownership(self):
  px=np.arange(8*8*4,dtype='<f2').reshape(8,8,4)
  a=self.atlas([(2,1,1,3),(5,4,4,2)],px)
  rows,report=parse_surface(a,8)
  self.assertEqual(rows[2][2],px[1:4,1:4].tobytes());self.assertEqual(report['charts'],2)
 def test_invalid_overlap_duplicate_overflow(self):
  for rows in [[(2,0,0,3),(3,2,2,3)],[(2,0,0,3),(2,4,4,2)],[(8,0,0,3)],[(1,7,7,2)]]:
   with self.assertRaises(ValueError):parse_surface(self.atlas(rows),8)
 def test_source_bound_solar(self):
  atlas=self.atlas([(2,0,0,3)]);proof={'version':2,'charts':[{'id':2,'x':0,'y':0,'size':3,'solarX':4,'solarY':4,'solarSize':3}]}
  r,q=parse_surface(atlas,8,proof);self.assertEqual(len(r[2][3]),72);self.assertEqual(q['directCharts'],1)
  proof['charts'][0]['id']=3
  with self.assertRaises(ValueError):parse_surface(atlas,8,proof)
 def test_extrapolation_not_claimed_negative_surface(self):
  a=np.zeros((8,8,4),dtype='<f2');a[2,2,0]=-1
  _,q=parse_surface(self.atlas([(2,0,0,3)],a),8)
  self.assertEqual(q['negativeInsideReceiverCentres'],0);self.assertEqual(q['negativeExtrapolationTexelsOutsideTriangle'],1)
