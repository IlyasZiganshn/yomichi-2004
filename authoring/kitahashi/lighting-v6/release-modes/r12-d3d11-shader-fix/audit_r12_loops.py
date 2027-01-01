from pathlib import Path
import re,json,sys
IMPLICIT={'texture','textureProj','textureOffset','textureProjOffset','dFdx','dFdy','fwidth'}
def close(s,i,a,b):
 d=1;j=i+1
 while d and j<len(s):
  d+=(s[j]==a)-(s[j]==b);j+=1
 if d:raise ValueError('unbalanced '+a)
 return j
def calls(s):return set(re.findall(r'\b([A-Za-z_]\w*)\s*\(',s))
def body_stmt(s,j):
 while j<len(s) and s[j].isspace():j+=1
 if s[j]=='{':return s[j+1:close(s,j,'{','}')-1]
 # The shader's single-line loop bodies terminate at a semicolon; nested for
 # headers are skipped by balancing parentheses, so no loop header is truncated.
 k=j
 while k<len(s):
  if s[k]=='(':k=close(s,k,'(',')');continue
  if s[k]=='{':k=close(s,k,'{','}');continue
  if s[k]==';':return s[j:k+1]
  k+=1
 return s[j:k]
def scan(src):
 # Remove single-line comments and block comments, preserving newlines.
 s=re.sub(r'/\*[\s\S]*?\*/',lambda m:'\n'*m.group(0).count('\n'),src)
 s=re.sub(r'//[^\n]*','',s)
 funs={}
 for m in re.finditer(r'\b(?:void|float|int|uint|bool|vec[234]|ivec[234]|uvec[234]|mat[234]|TownBlend|YDepthQuad)\s+([A-Za-z_]\w*)\s*\(',s):
  name=m.group(1);i=m.end()-1;j=close(s,i,'(',')')
  while j<len(s) and s[j].isspace():j+=1
  if j<len(s) and s[j]=='{':funs.setdefault(name,[]).append(s[j+1:close(s,j,'{','}')-1])
 graph={f:set().union(*(calls(x) for x in fs)) for f,fs in funs.items()}
 def expand(c,seen):
  out=set(c&IMPLICIT);desc=set(c)&graph.keys()-seen
  for k in desc:out|=expand(graph[k],seen|{k})
  return out
 issues=[];loops=0
 for f,fs in funs.items():
  for body in fs:
   for m in re.finditer(r'\b(for|while)\s*\(',body):
    loops+=1;j=close(body,m.end()-1,'(',')');bs=body_stmt(body,j);risk=expand(calls(bs),{f})
    if risk:issues.append({'function':f,'loop':m.group(1),'indirect_derivatives':sorted(risk),'body':bs[:180]})
 return {'loops':loops,'gradientLoopPaths':issues}
result={}
for path in sys.argv[1:]:
 f=Path(path)
 for p in sorted(f.glob('*.glsl')):
  s=p.read_text()
  if 'out vec4' not in s and 'outColour' not in s and 'outColor' not in s:continue
  result[str(p)] = scan(s)
print(json.dumps(result,indent=2))
print('SUMMARY',sum(r['loops'] for r in result.values()),'loops',sum(len(r['gradientLoopPaths'])for r in result.values()),'gradient-loop paths',file=sys.stderr)
