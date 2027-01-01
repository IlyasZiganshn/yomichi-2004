"""Retain full real houses, on real surveyed street blocks, with independently verified pre-2004 construction metadata."""
import sys,json,math
from pathlib import Path
import numpy as np
import os
H=Path(os.environ['YOMI_HORIZON_WORK'])
REG={
 # source centre x,z; ENU block size; target centre; orientation, permitted world extrema.
 'west':[[24,-188],[75,58],[-66,23],-3,[-105,-26,-7,54]],
 'north':[[-192,-360],[107,51],[0,-108],-5,[-55,55,-143,-81.9]],
 'southwest':[[-188,-148],[86,48],[1,71],5,[-43,47,46.2,102]],
 'southeast':[[-104,-76],[58,49],[65,72],-4,[39,99,47,104]]}
jsonr=lambda f:json.loads(Path(f).read_text())
def rot(v,a):
 a=np.deg2rad(a);return np.asarray(v)@np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
def target(p,r):a=REG[r];return rot(np.asarray(p)-np.array(a[0]),a[3])+a[2]
def inv(p,r):a=REG[r];return rot(np.asarray(p)-np.array(a[2]),-a[3])+a[0]
