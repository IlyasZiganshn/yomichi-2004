#!/usr/bin/env python3
import math
def rt(c,n,T0):
 c=max(0,min(1,c));ct=math.sqrt(max(0.,1-(1-c*c)/(n*n)))
 f0=((1-n)/(1+n))**2;mx=(1-f0)/(1+f0);T0=max(0.,min(mx,T0))
 d=(1-f0)**2;A0=min(1.,2*T0/(d+math.sqrt(d*d+4*T0*T0*f0*f0)))
 F=.5*((c-n*ct)/(c+n*ct))**2+.5*((n*c-ct)/(n*c+ct))**2
 if F>=1-1e-12:return 1.,0.
 A=A0**(1/max(ct,1e-6));den=1-F*F*A*A
 return F+(1-F)**2*F*A*A/den,(1-F)**2*A/den
N=0
for i in range(1,49):
 n=1.01+i*.03
 for k in range(0,101):
  t0=k/100
  R,T=rt(1,n,t0)
  f0=((1-n)/(1+n))**2;assert abs(T-min(t0,(1-f0)/(1+f0)))<1e-10
  for j in range(101):
   r,t=rt(j/100,n,t0);assert 0<=r<=1.000000001 and 0<=t<=1.000000001 and r+t<=1.000000001;N+=1
print('Energy / normal-calibration PASS:',N,'cases')
for c in [1.,.8,.5,.2,0.]:
 r,t=rt(c,1.5,.82);print('green-booth example',c,'R',round(r,5),'T',round(t,5),'absorbed',round(1-r-t,5))
