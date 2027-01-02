import gzip, hashlib, json, math, struct, tempfile, unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from compile_world import *

def fixture_glb():
    doc={'asset':{'version':'2.0'},'scenes':[{'nodes':[0]}],'nodes':[{'translation':[1,0,0],'children':[1]},{'mesh':0,'scale':[2,1,1]}],'meshes':[{'primitives':[{'attributes':{'POSITION':0}}]}],'accessors':[{'type':'VEC3','componentType':5126,'count':3,'min':[-1,-1,-1],'max':[1,1,1]}]}
    body=canonical(doc);body+=b' '*((-len(body))%4)
    return struct.pack('<IIIII',0x46546c67,2,20+len(body),len(body),0x4e4f534a)+body
class CompilerTests(unittest.TestCase):
    def test_cell_overlap_negative_and_boundary(self):
        self.assertEqual(set(cell_keys([[-1,0,-1],[24,1,24]],24)),{f'{x}:{z}' for x in [-1,0,1] for z in [-1,0,1]})
    def test_large_is_global(self):
        self.assertIsNone(cell_keys([[0,0,0],[1000,5,1000]],24))
    def test_hierarchy_and_rotation(self):
        parts,_,_=model_geometry(glb_document(fixture_glb()))
        b,m=parts[0]
        self.assertEqual(transform_bounds(b,m),[[-1,-1,-1],[3,1,1]])
        box=transform_bounds(b,mul(trs([10,0,0],[0,math.sin(math.pi/4),0,math.cos(math.pi/4)],[1,1,1]),m))
        self.assertAlmostEqual(box[0][2],-3)
        self.assertAlmostEqual(box[1][2],1)
    def test_normalized_accessors(self):
        a={'accessors':[{'type':'VEC3','componentType':5120,'normalized':True,'min':[-128,-127,0],'max':[127,0,127]}]}
        self.assertEqual(primitive_bounds(a,{'attributes':{'POSITION':0}}),[[-1,-1,0],[1,0,1]])
    def test_metadata_and_verified_compilation(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'imports').mkdir();raw=fixture_glb();packed=gzip.compress(raw,mtime=0);(root/'imports/model.glb.gz').write_bytes(packed)
            f={'bytes':len(packed),'sha256':digest(packed)}
            m={'files':{'imports/model.glb.gz':f,'night/model.glb.gz':f}}
            row={'id':'tree','url':'model.glb.gz?v=v1','decodedBytes':len(raw),'transferBytes':len(packed),'sourceSha256':digest(raw)}
            item={'model':'tree','position':[23.9,0,0],'yaw':0,'scale':[1,1,1]}
            doc={'models':[row],'instances':[item,item.copy()]}
            c=compile_catalog(root,m,doc)
            self.assertEqual(c['report']['duplicateAliasBytes'],len(packed)); self.assertFalse(c['streamingReady'])
            self.assertEqual(len(c['cells']),4);self.assertEqual(c['report']['globalInstances'],0)
            self.assertNotEqual(c['instances'][0]['id'],c['instances'][1]['id'])
            self.assertEqual(canonical(c),canonical(compile_catalog(root,m,doc)))
            self.assertEqual(compile_catalog(root,m,doc,metadata_only=True)['report']['globalInstances'],2)
            (root/'imports/model.glb.gz').write_bytes(packed[:-1]+b'x')
            with self.assertRaisesRegex(ValueError,'Transport digest'):compile_catalog(root,m,doc)
    def test_invalid_path_and_animation(self):
        for p in ['../a','/abs','foo%2f..','https://site/x']:
            with self.assertRaises(ValueError):safe_path(p)
        d=glb_document(fixture_glb());d['animations']=[{}]
        with self.assertRaisesRegex(ValueError,'Animated'):model_geometry(d)
if __name__=='__main__':unittest.main()
