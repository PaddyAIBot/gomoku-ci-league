"""Compact Rapfi-inspired Gomoku prototype for local experiments only."""
import sys
D=((1,0),(0,1),(1,1),(1,-1))

def run(b,x,y,c,dx,dy):
 n=1
 for s in (1,-1):
  a,z=x+s*dx,y+s*dy
  while b.get((a,z))==c:n+=1;a+=s*dx;z+=s*dy
 return n

def shape(b,x,y,c):
 v=0
 for dx,dy in D:
  n=run(b,x,y,c,dx,dy); a=(x-dx,y-dy) not in b; z=(x+dx,y+dy) not in b
  o=a+z
  v+=(1000000 if n>=5 else 24000 if n==4 and o==2 else 6000 if n==4 else 1800 if n==3 and o==2 else 350 if n==3 else 120 if n==2 else 8)*max(1,o)
 return v

def win(b,p,c):
 b[p]=c; q=any(run(b,p[0],p[1],*d,c)>=5 for d in []) if False else any(run(b,p[0],p[1],c,dx,dy)>=5 for dx,dy in D); del b[p]; return q

def legal(b,p,c,sz,r):
 if p in b:return False
 if not(r and c==1):return True
 b[p]=c; bad=any(run(b,p[0],p[1],c,dx,dy)>5 for dx,dy in D); del b[p]
 return not bad

def pool(b,sz):
 if not b:return [(sz//2,sz//2)]
 q=set()
 for x,y in b:
  for dx in range(-2,3):
   for dy in range(-2,3):
    p=x+dx,y+dy
    if 0<=p[0]<sz and 0<=p[1]<sz and p not in b:q.add(p)
 return list(q)

def moves(b,me,op,sz,r):
 ps=[p for p in pool(b,sz) if legal(b,p,me,sz,r)]
 if not ps:return []
 # Immediate win and mandatory block are outside the heuristic.
 w=[p for p in ps if win(b,p,me)]
 if w:return w
 ow=[p for p in pool(b,sz) if legal(b,p,op,sz,r) and win(b,p,op)]
 if ow:return [p for p in ps if p in ow] or ps
 cen=(sz-1)/2
 def val(p):
  b[p]=me;a=shape(b,*p,me);del b[p]
  b[p]=op;t=shape(b,*p,op);del b[p]
  return a*3+t*2-int(abs(p[0]-cen)+abs(p[1]-cen))*12
 return sorted(ps,key=val,reverse=True)[:9]

def choose(b,me,op,sz,r):
 ps=moves(b,me,op,sz,r)
 if not ps:return None
 # One-ply opponent reply search over the strongest threats.
 best=ps[0]; bv=-10**18
 for p in ps:
  b[p]=me
  if any(run(b,p[0],p[1],me,dx,dy)>=5 for dx,dy in D):s=10**12
  else:
   replies=moves(b,op,me,sz,r); worst=min((shape(b,*q,op) for q in replies),default=0)
   s=shape(b,*p,me)*3-worst
  del b[p]
  if s>bv:bv,best=s,p
 return best

def main():
 h=sys.stdin.readline().split()
 if len(h)!=4 or h[0]!='start':return
 try:sz=int(h[2])
 except ValueError:return
 me=1 if h[1]=='black' else 2;op=3-me;r=h[3]=='renju';b={}
 a=sys.stdin.readline().split()
 if not a or a[0]!='opening':return
 try:
  z=[int(x) for x in a[1:]]
  for i in range(0,len(z)-1,2):b[z[i],z[i+1]]=1 if i//2%2==0 else 2
 except ValueError:return
 while True:
  a=sys.stdin.readline().split()
  if not a:return
  try:x,y=map(int,a)
  except ValueError:return
  if x>=0:b[x,y]=op
  p=choose(b,me,op,sz,r)
  if p is None:return
  b[p]=me;print(p[0],p[1],flush=True)
if __name__=='__main__':main()
