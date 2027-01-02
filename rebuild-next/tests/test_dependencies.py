import unittest,sys,tempfile,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from compile_dependencies import local_path,page_record,Verified,refs
from compile_world import digest
class TestDependencies(unittest.TestCase):
 def test_paths(self):
  self.assertEqual(local_path('imports/models/a.glb.gz','../maps/a.jpg?v=r1'),'imports/maps/a.jpg')
  for s in ['https://elsewhere/x','../../../x','/root/x','../x?redirect=y','%2e%2e/x','foo#bar']:
   with self.assertRaises(ValueError):local_path('imports/models/a.glb.gz',s)
 def test_mips(self):
  levels=[[8,8,32],[4,4,8],[2,2,8],[1,1,8]]
  p=[{'decodedBytes':32},{'decodedBytes':24}]
  r={'mode':'rgb','levels':levels,'segments':[[0,0,0,1],[1,0,1,4]]}
  self.assertEqual(page_record(r,p,4),({1},{0,1},24,56))
  for segs in [[[0,0,0,1],[1,1,1,4]],[[0,0,0,1],[1,0,2,4]],[[1,0,1,4],[1,0,1,4]]]:
   with self.assertRaises(ValueError):page_record({**r,'segments':segs},p,4)
 def test_hash_mismatch(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);(p/'a').write_bytes(b'a')
   v=Verified(p,{'files':{'a':{'bytes':1,'sha256':digest(b'a')}}})
   self.assertEqual(v.id('a'),digest(b'a'));(p/'a').write_bytes(b'b')
   with self.assertRaises(ValueError):v.id('a')
   with self.assertRaises(ValueError):v.id('absent')
 def test_texture_roles(self):
  d={'textures':[{'source':0,'extensions':{'EXT_texture_webp':{'source':1}}}],
     'images':[{},{}],'materials':[{'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicRoughnessTexture':{'index':0}},'extensions':{'KHR_materials_specular':{'specularTexture':{'index':0}}}}]}
  self.assertEqual(list(refs(d)),[(0,'s',1),(0,'m',1)])
  d['materials'][0]['extensions']['KHR_materials_specular']['specularTexture']['index']=1
  with self.assertRaises(ValueError):list(refs(d))
