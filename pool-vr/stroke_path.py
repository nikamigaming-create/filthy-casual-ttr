"""Shared cue motion in native game units and seconds."""
import math
import numpy as np
CONTACT=4.62
CUE_SLOPE=0.088
BALL_RADIUS=2.66666675
CONTACT_PULL=BALL_RADIUS/math.sqrt(1+CUE_SLOPE*CUE_SLOPE)
# Cue tip distance behind the ball centre. Delivery continues beyond impact.
KEYS=[(0,12),(.9,3.5),(1.4,3.5),(1.8,7),(2.15,3.5),(2.5,6),(2.85,3.5),(3.55,3.5),(4.1,9),(4.3,9),(4.62,CONTACT_PULL),(4.88,-5),(5.5,-5),(5.95,8),(7.2,8)]
def ease(x):
 x=float(np.clip(x,0,1));return x*x*x*(10+x*(-15+6*x))
def pull(t):
 for (t0,v0),(t1,v1) in zip(KEYS,KEYS[1:]):
  if t<=t1:
   u=float(np.clip((t-t0)/(t1-t0),0,1));h=t1-t0
   m0=-42 if t0==CONTACT else 0;m1=-42 if t1==CONTACT else 0
   if m0 or m1:return (2*u**3-3*u*u+1)*v0+(u**3-2*u*u+u)*h*m0+(-2*u**3+3*u*u)*v1+(u**3-u*u)*h*m1
   return v0+(v1-v0)*ease(u)
 return KEYS[-1][1]
