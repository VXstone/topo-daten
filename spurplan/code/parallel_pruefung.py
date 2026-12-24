"""Parallel bleibt parallel über die ganze Länge (REGELN 2.7, Schritt F4, 24.12.2026).

  python3 parallel_pruefung.py <plan.svg> [...]                         einzelne Pläne
  python3 parallel_pruefung.py --alle <plaene_dir> [--json out.json] [--md out.md]
  python3 parallel_pruefung.py --selbsttest

Gemessen wird nur die gezeichnete Geometrie, für Bahnhofplan, Stummel und Regionalstrecke gleich: Linienstücke werden zu Gleisen
verkettet, jedes Gleis wird alle 1,5 px abgetastet und quer dazu das nächste Nachbargleis gesucht. Je Paar zählt:
  **GQ** = beide Gleise knicken gemeinsam und haben danach einen anderen Querabstand als davor (Toleranz 1 px oder 10 %), oder sie
  laufen auf einer Geraden über mehr als 4 Ebenen langsam auseinander. Das verletzt REGELN 2.7.
  FA = dasselbe an einem kurzen Weichenstück: dort bestimmt der Ort der Weiche den Abstand (Fächer, Leiter), kein Befund.
  EB = ein Gleis wechselt allein die Ebene (REGELN 1.4), kein Befund.
Stellen mit einem Perron zwischen den Gleisen zählen nicht. Bericht, keine Sperre.
"""
import collections, glob, json, math, os, sys
import numpy as np, shapely
from shapely.geometry import LineString, Polygon
from shapely.strtree import STRtree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grundpruefung as G
import pruefstand_messen as PM

SCHRITT = 1.5                       # Abtastung entlang des Gleises, px
EBENE, REGION = 24.0, 24.0 * 0.42   # Gleisabstand im Bahnhofplan und im Regionalplan


def ketten(polys,lane):
    """Linien an gemeinsamen Enden zu Gleisen verketten: nur wo sich genau zwei Enden treffen oder das Paar gerade (<4°) weiterläuft"""
    E=[]                                       # (punkt, richtung nach innen, linie, ende)
    for i,p in enumerate(polys):
        for e in (0,1):
            q=p if e==0 else p[::-1]; v=q[1]-q[0]; E.append((q[0],v/np.linalg.norm(v),i,e))
    P=np.array([x[0] for x in E]); used=set(); nach={}
    grp=collections.defaultdict(list)
    from scipy.spatial import cKDTree
    t=cKDTree(P); kand=[]
    for a,b in t.query_pairs(1.2):
        if E[a][2]==E[b][2]: continue
        w=PM._winkel(E[a][1],-E[b][1]); n=len(t.query_ball_point(P[a],1.2))
        if w<4 or (n==2 and w<90.5): kand.append((w,a,b))
    for w,a,b in sorted(kand):
        if a in used or b in used: continue
        used|={a,b}; nach[(E[a][2],E[a][3])]=(E[b][2],E[b][3]); nach[(E[b][2],E[b][3])]=(E[a][2],E[a][3])
    out=[];weg=set()
    def lauf(i,e):                             # starte an Ende e von i, laufe zum andern Ende
        L=[];st=(i,e)
        while st and st[0] not in weg:
            i,e=st; weg.add(i); L.append(polys[i] if e==0 else polys[i][::-1]); st=nach.get((i,1-e))
        return L
    for i in range(len(polys)):
        for e in (0,1):
            if i not in weg and (i,e) not in nach: out.append(lauf(i,e))
    for i in range(len(polys)):
        if i not in weg: out.append(lauf(i,0))
    R=[]
    for L in out:
        p=[L[0][0]]
        for q in L:
            for z in q:
                if np.linalg.norm(z-p[-1])>.05:p.append(z)
        if len(p)>1:R.append(PM._dp(np.array(p),.2))
    return R


def messen(svg, lane, weit=2.6):
    """Befunde eines Plans: Liste von dict(art GQ/FA/EB, x, y, d1, d2, knick, l1, l2, gap)"""
    linien,pfeile,perrons,punkte=PM.lesen(svg)
    polys=[]; seen=set()
    for p,w in linien:
        k=tuple(np.round(np.vstack([p[0],p[-1]]),1).ravel()); k2=tuple(np.round(np.vstack([p[-1],p[0]]),1).ravel())
        if (k in seen or k2 in seen) and len(p)==2: continue
        seen.add(k); polys.append(PM._dp(p,.2))
    K=[k for k in ketten(polys,lane) if np.linalg.norm(np.diff(k,axis=0),axis=1).sum()>1.5*lane]
    # Kettenenden, die an einem anderen Gleis liegen (Weiche): Richtung dieses Gleises dort
    G_=[LineString(k) for k in K]; B_=STRtree(G_); an_weiche={}
    for ki,k in enumerate(K):
        for e in (0,1):
            p_=shapely.Point(k[-e])
            for j in B_.query(p_,predicate='dwithin',distance=1.5):
                if j!=ki:
                    t=G_[j].project(p_); a_,b_=(np.array(G_[j].interpolate(z).coords[0]) for z in (max(0,t-2),t+2)); an_weiche[ki,e]=b_-a_
    laenge=[g.length for g in G_]
    segs=[];own=[];pos=[];ric=[]
    for ki,k in enumerate(K):
        s=0
        for a,b in zip(k,k[1:]):
            l=np.linalg.norm(b-a); segs.append(LineString([a,b]));own.append(ki);pos.append((s,a,(b-a)/l));ric.append((b-a)/l); s+=l
    if not segs: return []
    T=STRtree(segs); ric=np.array(ric); own=np.array(own)
    TP=STRtree([Polygon(p) for p in perrons]) if perrons else None
    def stueck(ki,z,a,b):
        """das parallele Stück z reicht auf Gleis ki vom Knick bis zu einer Weiche am Kettenende, ist kurz und zweigt dort schräg ab"""
        u,o=sorted((z[a],z[b])); L=laenge[ki]
        schraeg=lambda e: (ki,e) in an_weiche and 10<PM._winkel(z['u'],an_weiche[ki,e])%180<170
        if lane==EBENE and abs(z['u'][1])<.1: return False            # im Bahnhofplan liegt ein waagrechtes Stück auf seiner Ebene
        return o-u<4*lane and ((u<1.5*lane and schraeg(0)) or (L-o<1.5*lane and schraeg(1)))
    R={}
    for ki,k in enumerate(K):
        s0=0; S=[];Q=[];U=[]
        for a,b in zip(k,k[1:]):
            l=np.linalg.norm(b-a);u=(b-a)/l
            for t in np.arange(SCHRITT/2,l,SCHRITT): S.append(s0+t);Q.append(a+u*t);U.append(u)
            s0+=l
        S,Q,U=map(np.array,(S,Q,U)); N=np.stack([-U[:,1],U[:,0]],1)
        for seite in (1,-1):
            strahl=shapely.linestrings(np.stack([Q+N*seite*.8,Q+N*seite*weit*lane],1))
            ii,jj=T.query(strahl,predicate='intersects')
            best={}
            for i,j in zip(ii,jj):
                a=pos[j][1];v=pos[j][2]; den=N[i]@np.array([-v[1],v[0]])*seite
                if own[j]==ki and abs(den)>.99 and segs[j].distance(shapely.Point(Q[i]))<.7: continue
                if abs(den)<.05: d=0.8
                else: d=((a-Q[i])@np.array([-v[1],v[0]]))/den
                if d<.7: continue
                if i not in best or d<best[i][0]: best[i]=(d,own[j],abs(den)>.9986,pos[j][0]+((Q[i]+N[i]*seite*d-a)@v),j)   # <3°
            pb=set()
            if TP is not None:
                for i,_ in zip(*TP.query(strahl,predicate='intersects')): pb.add(i)
            # Läufe gleichen Nachbars mit gleichem Abstand
            L=[]
            for i in range(len(S)):
                b=best.get(i)
                if b is None or not b[2]: continue
                if L and L[-1]['n']==b[1] and abs(L[-1]['d']-b[0])<.35 and S[i]-L[-1]['s1']<SCHRITT*2.6 : L[-1]['s1']=S[i];L[-1]['i1']=i;L[-1]['q1']=b[3];L[-1]['p']|=(i in pb)
                else: L.append(dict(n=b[1],d=b[0],s0=S[i],s1=S[i],i0=i,i1=i,u=U[i],q0=b[3],q1=b[3],p=i in pb))
            # Spreizung: derselbe Nachbar läuft lang daneben, aber nicht parallel (0,4-8 Grad)
            i=0
            while i<len(S):
                b=best.get(i)
                if b is None or i in pb: i+=1; continue
                j=i
                while j+1<len(S) and j+1 in best and best[j+1][1]==b[1] and abs(U[j+1]@U[i])>.9999 and best[j+1][4]==b[4]: j+=1
                lg=S[j]-S[i]
                if lg>=4*lane and b[1]!=ki:
                    dd=best[j][0]-b[0]; w=math.degrees(math.atan2(abs(dd),lg))
                    if w<8 and abs(dd)>max(1.0,.1*min(b[0],best[j][0])) and min(b[0],best[j][0])<1.7*lane:
                        m=Q[(i+j)//2]; R.setdefault((min(ki,b[1]),max(ki,b[1]),'spreizt',round(m[0]/(3*lane)),round(m[1]/(3*lane))),dict(art='GQ',x=round(float(m[0]),1),y=round(float(m[1]),1),d1=round(float(b[0]),1),d2=round(float(best[j][0]),1),knick=round(w,1),l1=round(lg),l2=round(lg),gap=0))
                i=j+1
            L=[x for x in L if x['s1']-x['s0']>=.8*lane]
            for x,y in zip(L,L[1:]):
                if x['n']!=y['n'] or x['n']==ki: continue
                gap=y['s0']-x['s1']
                if gap>5*lane or x['p'] or y['p']: continue
                m=Q[(x['i1']+y['i0'])//2]; dd=y['d']-x['d']
                kn=PM._winkel(U[x['i1']],U[y['i0']])
                zw=[best[i][0] if i in best else None for i in range(x['i1']+1,y['i0'])]
                if abs(dd)<=max(1.0,.1*x['d']): continue
                if kn<5: art='EB'                                     # ein Gleis wechselt allein die Ebene (1.4)
                elif min(x['s1']-x['s0'],y['s1']-y['s0'])<2*lane or any(stueck(ki,z,'s0','s1') or stueck(z['n'],z,'q0','q1') for z in (x,y)): art='FA'
                else: art='GQ'
                key=(min(ki,x['n']),max(ki,x['n']),round(m[0]/(1.5*lane)),round(m[1]/(1.5*lane)))
                q=dict(art=art,x=round(float(m[0]),1),y=round(float(m[1]),1),d1=round(float(x['d']),1),d2=round(float(y['d']),1),knick=round(kn),l1=round(x['s1']-x['s0']),l2=round(y['s1']-y['s0']),gap=round(gap))
                R.setdefault(key,q)
    # Doppel (aus Sicht beider Gleise)
    out=[]
    for q in sorted(R.values(),key=lambda q:q['art']):
        if any(math.hypot(q['x']-o['x'],q['y']-o['y'])<2.5*lane and {q['d1'],q['d2']}=={o['d1'],o['d2']} for o in out): continue
        out.append(q)
    return out


def selbsttest():
    k = 24 * math.tan(math.radians(30))
    faelle = [
        ("Gehrung", 0, [(0, 0), (200, 0), (300, 173.2)], [(0, 24), (200 - k, 24), (300 - k, 197.2)]),
        ("gleiche Querlinie", 1, [(0, 0), (200, 0), (300, 173.2)], [(0, 24), (200, 24), (300, 197.2)]),
        ("kurze Schräge ungleich", 2, [(0, 0), (200, 0), (260, 103.9), (500, 103.9)], [(0, 24), (200, 24), (260, 127.9), (500, 127.9)]),
        ("kurze Schräge Gehrung", 0, [(0, 0), (200, 0), (260, 103.9), (500, 103.9)], [(0, 24), (200 - k, 24), (260 - k, 127.9), (500, 127.9)]),
        ("läuft auseinander", 1, [(0, 0), (400, 0)], [(0, 24), (400, 34)]),
        ("wechselt allein die Ebene", 0, [(0, 0), (400, 0)], [(0, 24), (200, 24), (214, 48), (400, 48)]),
        ("Weichenverbindungen einer Leiter", 0, [(0, 0), (500, 0)], [(0, 48), (500, 48)], [(100, 0), (127.7, 48)], [(140, 0), (167.7, 48)]),
    ]
    ok = True
    for name, soll, *L in faelle:
        svg = "<svg xmlns='http://www.w3.org/2000/svg'>" + "".join(
            '<path d="M' + " L".join(f"{x} {y}" for x, y in l) + '" stroke="#00862f" stroke-width="3" fill="none"/>' for l in L) + "</svg>"
        ist = sum(q["art"] == "GQ" for q in messen(svg, EBENE)); gut = (ist > 0) == (soll > 0); ok &= gut
        print(f"{'ok    ' if gut else 'FEHLER'} {name}: {ist} Befunde, erwartet {'mindestens 1' if soll else 0}")
    return ok


def _datei(p):
    b = os.path.basename(p)[:-4]
    return b, messen(open(p, encoding="utf-8").read(), REGION if b.startswith("region") else EBENE)


def main():
    a = sys.argv[1:]
    if "--selbsttest" in a: sys.exit(0 if selbsttest() else 1)
    wert = lambda n: a[a.index(n) + 1] if n in a else None
    if "--alle" in a:
        F = [p for p in sorted(glob.glob(os.path.join(wert("--alle"), "*.svg")))
             if (b := os.path.basename(p)[:-4]) not in G.NICHT_PLAENE and not b.endswith("_bare") and not b.startswith("blaup")]
    else: F = a
    from multiprocessing import Pool
    with Pool() as po: E = dict(po.map(_datei, F))
    zahl = collections.Counter(q["art"] for r in E.values() for q in r)
    Z = [f"Parallel (REGELN 2.7): {zahl['GQ']} Befunde GQ in {len(E)} Plänen (dazu {zahl['FA']} an Weichenstücken, {zahl['EB']} Ebenenwechsel)", ""]
    Z += [f"- {b}: Abstand {q['d1']} → {q['d2']} px bei {q['x']:.0f}/{q['y']:.0f}" for b, r in E.items() for q in r if q["art"] == "GQ"]
    print("\n".join(Z))
    if wert("--json"): json.dump(E, open(wert("--json"), "w"), indent=0, ensure_ascii=False)
    if wert("--md"): open(wert("--md"), "w", encoding="utf-8").write("\n".join(Z) + "\n")


if __name__ == "__main__": main()
