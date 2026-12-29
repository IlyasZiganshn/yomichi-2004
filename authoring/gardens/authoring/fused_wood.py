"""Continuous cambium envelope. Physically tapered sweep arms are smoothly joined in a 3cm SDF.
Surface extracted once offline, preserving individual branch directions, then quadric-decimated."""
import math,numpy as np
from vtkmodules.vtkCommonDataModel import vtkImageData
from vtkmodules.vtkFiltersCore import vtkFlyingEdges3D,vtkQuadricDecimation
from vtkmodules.util.numpy_support import vtk_to_numpy,numpy_to_vtk
def shell(paths,step=.029,budget=1550):
    starts=[v for pp,rr in paths for v in pp]; low=np.min(starts,axis=0)-.43;high=np.max(starts,axis=0)+.43;shape=(np.ceil((high-low)/step).astype(int)+1).tolist();field=np.full(shape,.095,dtype=np.float32); segments=[]
    for path,radii in paths:
        ss=0
        for a,b,ra,rb in zip(path,path[1:],radii,radii[1:]):
            a=np.array(a);b=np.array(b);v=b-a;vv=v@v
            if vv<1e-8:continue
            pad=max(ra,rb)+.1;lo=np.floor((np.minimum(a,b)-pad-low)/step).astype(int).clip(0,shape); hi=np.ceil((np.maximum(a,b)+pad-low)/step).astype(int).clip(0,shape)
            xx,yy,zz=np.ogrid[lo[0]:hi[0],lo[1]:hi[1],lo[2]:hi[2]];x,y,z=xx*step+low[0]-a[0],yy*step+low[1]-a[1],zz*step+low[2]-a[2]
            t=np.clip((x*v[0]+y*v[1]+z*v[2])/vv,0,1);d=np.sqrt((x-v[0]*t)**2+(y-v[1]*t)**2+(z-v[2]*t)**2)-(ra+(rb-ra)*t)
            # Smooth minimum; the physical collar's width follows the smaller radial scale.
            k=min(.067,max(.013,min(ra,rb)*.42));reg=field[lo[0]:hi[0],lo[1]:hi[1],lo[2]:hi[2]];h=np.maximum(0,(k-abs(reg-d)))/k;reg[:]=np.minimum(reg,d)-h*h*k*.25
            segments.append((a,b,ra,rb,ss));ss+=np.linalg.norm(v)
    # The planted flare terminates below the verge, never a spherical pad at ground.
    yplane=.027-(low[1]+np.arange(shape[1])*step);field=np.maximum(field,yplane[None,:,None]).astype(np.float32)
    im=vtkImageData();im.SetDimensions(*shape);im.SetSpacing(step,step,step);im.SetOrigin(*low);im.GetPointData().SetScalars(numpy_to_vtk(field.ravel(order='F'),deep=1))
    iso=vtkFlyingEdges3D();iso.SetInputData(im);iso.SetValue(0,0.);iso.ComputeNormalsOff();iso.Update()
    dec=vtkQuadricDecimation();dec.SetInputConnection(iso.GetOutputPort());dec.SetTargetReduction(max(0.,1-budget/max(1,iso.GetOutput().GetNumberOfPolys())));dec.VolumePreservationOn();dec.Update();out=dec.GetOutput()
    pts=vtk_to_numpy(out.GetPoints().GetData());faces=vtk_to_numpy(out.GetPolys().GetConnectivityArray()).reshape(-1,3)
    a=np.array([s[0] for s in segments]);b=np.array([s[1] for s in segments]);ra=np.array([s[2] for s in segments]);rb=np.array([s[3] for s in segments]);v=b-a;ll=np.linalg.norm(v,axis=1);u=v/ll[:,None]
    for ids in faces:
        f=pts[ids].copy(); mid=f.mean(0); t=np.clip(((mid-a)*v).sum(1)/(ll**2),0,1)
        closest=a+t[:,None]*v; sd=np.linalg.norm(mid-closest,axis=1)-(ra+t*(rb-ra));j=np.argmin(abs(sd))
        # vtk winding can face the negative SDF. Enforce outward geometry normals consistently.
        nm=np.cross(f[1]-f[0],f[2]-f[0]); 
        if np.dot(nm,mid-closest[j])<0:f=f[[0,2,1]]
        T=u[j];U=np.cross(T,[0,0,1] if abs(T[2])<.92 else [1,0,0]);U/=max(1e-6,np.linalg.norm(U));W=np.cross(T,U)
        dx=f-a[j];tx=dx@T;ang=np.unwrap(np.arctan2(dx@W,dx@U));uv=np.stack([ang*(ra[j]+t[j]*(rb[j]-ra[j]))/1.6,(tx+segments[j][4])/1.6],axis=1)
        yield [*f,f[2]], [*uv,uv[2]]
