#!/usr/bin/env python3
"""Select a source-bound Aki renderer-development corridor, not a released map."""
import argparse,gzip,json,math
from pathlib import Path
import numpy as np
from compile_world import compile_catalog,canonical,digest,require
from cook_terrain import read_model,cook,verify,MODEL_IDS

SOURCE_MANIFEST='a80905955b67e06cb09215d7ffd49212c84e74895acc2d1af920d8c88b3db266'
BOUND=[-32,-60,32,40]
def overlaps(b,r):return b[1][0]>=r[0] and b[0][0]<=r[2] and b[1][2]>=r[1] and b[0][2]<=r[3]
def sky_irradiance_sh(raw):
    """Upper hemisphere equal-solid-angle grid (phi, sin(elev)).
    Approximate unoccluded sky irradiance using l<=2 diffuse SH.
    No simulated bounced light, no old GI/lightmap fields."""
    a=np.frombuffer(raw,'<f2').astype(np.float64).reshape(48,96,4)[:,:,:3]
    require(np.isfinite(a).all() and (a>=0).all(),'Invalid sky radiance')
    y=(np.arange(48)+.5)/48;phi=(np.arange(96)+.5)*2*np.pi/96
    y,phi=np.meshgrid(y,phi,indexing='ij');x=np.sqrt(1-y*y)*np.cos(phi);z=np.sqrt(1-y*y)*np.sin(phi)
    basis=np.stack([np.ones_like(x)*.2820947918,.4886025119*y,.4886025119*z,.4886025119*x,1.0925484306*x*y,1.0925484306*y*z,.3153915653*(3*z*z-1),1.0925484306*x*z,.5462742153*(x*x-y*y)],axis=-1)
    c=np.einsum('hwk,hwc->kc',basis,a)*(2*np.pi/(48*96))
    c*=np.array([np.pi]+[2*np.pi/3]*3+[np.pi/4]*5)[:,None]
    return c.round(10).tolist()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
    raw=(a.root/'manifest.sha256.json').read_bytes();require(digest(raw)==SOURCE_MANIFEST,'Wrong source manifest')
    manifest=json.loads(raw)
    def exact(path):
        q=manifest['files'][path];b=(a.root/path).read_bytes();require(len(b)==q['bytes'] and digest(b)==q['sha256'],'Source mismatch '+path);return b
    placements=json.loads(exact('imports/placements.json'));catalog=compile_catalog(a.root,manifest,placements)
    items=[i for i in catalog['instances'] if overlaps(i['bounds'],BOUND) and i['model'] not in MODEL_IDS]
    mids={i['model'] for i in items};pfields={k:catalog['models'][k] for k in sorted(mids)}
    # Real source context, never invented skyline or fog mask. Source runtime
    # opts into reused models first, and separately into full distant context.
    outer=[i for i in catalog['instances']if not overlaps(i['bounds'],BOUND)and i['model'] not in MODEL_IDS]
    reused=[i for i in outer if i['model'] in mids];fresh=[i for i in outer if i['model'] not in mids]
    outerids={i['model'] for i in fresh}
    pack=lambda rows:[{'ordinal':i['legacyInstanceIndex'],'model':i['model'],'bounds':i['bounds'],'id':i['id']}for i in rows]
    require(len(reused)==557 and len(fresh)==236 and len(outerids)==44,'Frozen source context identity drift')
    context={'schema':'yomichi/aki-source-context/1','reusedInstances':pack(reused),'freshInstances':pack(fresh),'freshModels':{k:catalog['models'][k]for k in sorted(outerids)},'reusedTriangles':sum(catalog['models'][i['model']]['triangles']for i in reused),'freshTriangles':sum(catalog['models'][i['model']]['triangles']for i in fresh)}

    sky=gzip.decompress(exact('sky-angular.bin.gz'));require(len(sky)==48*96*8,'Unexpected sky grid')
    a.out.mkdir(parents=True,exist_ok=True)
    # Cook exact terrain here; far DEM uses coarse 96m cells, soil 24m.
    terra={}
    for model in MODEL_IDS:
        row=next(x for x in placements['models'] if x['id']==model)
        inst=[(j,x)for j,x in enumerate(placements['instances'])if x['model']==model];require(len(inst)==1,'Wrong terrain placement')
        ordinal,obj=inst[0];groups,mat=read_model(a.root,manifest,row,obj)
        out=a.out/'terrain'/model;cat=cook(groups,96 if model==MODEL_IDS[0] else 24,out);verify(groups,cat,out)
        cat.update(modelID=model,legacyInstanceOrdinal=ordinal,sourceModel=mat,sourceManifestSHA256=SOURCE_MANIFEST,materialIdentitySHA256=digest(canonical(mat)),allSourceFaceAndVertexBytesPreserved=True)
        (out/'terrain-catalog.json').write_bytes(canonical(cat)+b'\n')
        terra[model]={'catalog':'terrain/'+model+'/terrain-catalog.json','sha256':digest((out/'terrain-catalog.json').read_bytes())}
    d={'schema':'yomichi/aki-slice-direct/1','sourceManifestSHA256':SOURCE_MANIFEST,'sourceCatalogDigest':catalog['catalogDigestInputs'],
       'scope':'Development corridor, direct solar shadow and unoccluded source sky SH, no GI, not release',
       'boundsXZ':BOUND,'walkBoundsXZ':[-12,-39.5,12,18],'initialEye':[-.28,1.605,14.15],
       'models':pfields,'instances':[{'ordinal':i['legacyInstanceIndex'],'model':i['model'],'bounds':i['bounds'],'id':i['id']}for i in items],
       'context':context,'terrain':terra,'skyIrradianceSH':sky_irradiance_sh(sky),'skyAngularRawSHA256':digest(sky),'profileSHA256':digest(exact('lighting-profile.json'))}
    (a.out/'slice.json').write_bytes(canonical(d)+b'\n')
    print(json.dumps({'models':len(mids),'instances':len(items),'triangles':sum(catalog['models'][i['model']]['triangles']for i in items),'catalogSHA256':digest((a.out/'slice.json').read_bytes()),'scope':d['scope']},indent=2))
if __name__=='__main__':main()
