from modelio import *
R=HOME/'ready2';p=json.loads((OUT/'placements.json').read_text());g=json.loads((OUT/'geometry-changes.json').read_text());remove=['Licensed building: Restored merchant house','Licensed building: Narrow Showa street cafe'];g['cut']=[s for s in g['cut'] if s[-1] not in remove];q=json.loads((R/'chuo-open.provenance.json').read_text());i=next(v for v in p['models']if v['id']=='arch-chuo');i['url']='architecture/chuo-open.glb'
for i in p['instances']:
 if i.get('label')=='Narrow Showa street cafe':
  i['position']=[22.10,.075,19.51];i['yaw']=math.radians(-47)
# A rectangle collision proxy must not seal the triangular walk-up in front of the diagonal corner storefront. Fit ten transverse raster bands INSIDE its shell.
def diagonal(cx,cz,deg,sz,local):
 a=rmat(deg);out=[]; poly=np.array([[x,0,z]for x,z in local])@a.T+[cx,0,cz];x0,x1=poly[:,0].min(),poly[:,0].max();n=14
 for j in range(n):
  l=x0+(x1-x0)*j/n;r=x0+(x1-x0)*(j+1)/n;sx=l+(r-l)*.5;zs=[]
  for i,P in enumerate(poly):
   Q=poly[(i+1)%len(poly)]
   if min(P[0],Q[0])<=sx<=max(P[0],Q[0]) and abs(P[0]-Q[0])>1e-6:zs.append(P[2]+(sx-P[0])/(Q[0]-P[0])*(Q[2]-P[2]))
  if len(zs)>=2:out.append([round(sx,3),round(sum(zs)/2,3),round(r-l+.01,3),round(max(zs)-min(zs),3),6.22,.075,f'Licensed cafe oriented wall {j:02}'])
 return out
g['cut']+=diagonal(22.10,19.51,-47,1,[(-1.91,-1.02),(1.92,-1.02),(1.92,-6.17),(-1.91,-6.17)])
# Front face of the merchant house + actual scanned side/back walls; no invisible full-footprint proxy.
xc,zc=57.16,20.95
for label,x,z,wx,wz in [('front-left',-1.98,-.94,2.64,.16),('front-right',1.97,-.94,2.60,.16),('tatami-west',-2.103,-2.76,.13,3.66),('tatami-east',2.077,-2.76,.13,3.66),('tatami-back',0.,-4.32,4.24,.14),('unopened-west-wing',-2.96,-2.80,1.54,3.77),('unopened-east-wing',2.95,-2.80,1.53,3.77)]:
 g['cut'].append([xc+x,zc+z,wx,wz,2.38,.075,'Merchant house '+label])
g['extraWalk']+=[[xc,20.72,2.1],[xc,18.55,2.5]];g['actions']=[{'pos':[56.05,.76,17.56],'action':'read','label':'Рассмотреть токонома','text':'На границе татами темнеет деревянный порог. В нише оставили свободное место для свитка и сезонной ветки.', 'range':1.50,'front':[0,0,1]}]
for name,data in [('placements',p),('geometry-changes',g)]: (R/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2))
q=json.loads((QA/'alcove-ready.json').read_text());(R/'CREDITS-extra.txt').write_text(q['name']+' — '+q['author']+' ('+q['author_url']+'). '+q['page']+' • CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ . Cropped, fitted, re-lit as 3D tatami room inside a second credited merchant model.\n')
