"""Read long strokes and text locations in sparse line drawings. Optional OpenCV worker."""
from math import dist
import json
import sys

import cv2
import numpy as np


def survey(img):
    h,w = img.shape[:2]
    gray = cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
    if np.mean(gray>215)<.70:
        return {}
    unit = max(h,w)
    ink = (gray<193).astype(np.uint8)
    labels = np.zeros_like(ink)
    features = []
    def coord(x,y):
        return [min(1000,max(0,round(x*1000/w))),min(1000,max(0,round(y*1000/h)))]
    def line(a,b):
        return [*coord(*a),*coord(*b)]
    def order(l):
        return (l[1]+l[3],l[0]+l[2])
    def add(kind,a,b):
        features.append(dict(kind=kind,line=line(a,b)))
    for p in cv2.findContours(ink,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]:
        x,y,dx,dy = cv2.boundingRect(p)
        if max(dx,dy)<.032*unit:
            if 1<dy<.031*unit:
                labels[y:y+dy,x:x+dx] = 1
            continue
        if max(dx,dy)<.085*unit:
            continue
        pts = [v.tolist() for v in cv2.approxPolyDP(p,.022*unit,True)[:,0,:]]
        if len(pts)>7 and min(dx,dy)/max(dx,dy)>.21:
            add("outline",(x,y),(x+dx,y+dy))
            continue
        if len(pts)>3 and min(dx,dy)/max(dx,dy)>.61 and max(dx,dy)<.17*unit:
            add("point",(x+dx/2,y+dy/2),(x+dx/2,y+dy/2))
            continue
        seen = []
        for a,b in zip(pts,pts[1:]+pts[:1]):
            if dist(a,b)<.085*unit or any(min(dist(a,i)+dist(b,j),dist(a,j)+dist(b,i))<.06*unit for i,j in seen):
                continue
            seen.append((a,b))
        if len(seen)>=3 and max(dx,dy)<.33*unit and min(dx,dy)>.065*unit:
            add("outline",(x,y),(x+dx,y+dy))
            continue
        for a,b in seen:
            if max(abs(a[1]-b[1]),abs(a[0]-b[0]))<.065*unit:
                continue
            add("edge",a,b)
    if not features or len(features)>55:
        return {}
    features.sort(key=lambda f:order(f["line"]))
    # Gaps between nearby parallel end strokes are plausible doorways, not solid walls.
    edges = [l for f in features if f["kind"]=="edge" for l in [f["line"]]]
    for i,u in enumerate(edges):
        for v in edges[:i]:
            horizontal = abs(u[2]-u[0])>abs(u[3]-u[1])*2
            if horizontal!= (abs(v[2]-v[0])>abs(v[3]-v[1])*2):
                continue
            shift = int(horizontal)
            for a in (u[:2],u[2:]):
                for b in (v[:2],v[2:]):
                    along,across = abs(a[shift]-b[shift]),abs(a[1-shift]-b[1-shift])
                    if 85<=along<=330 and across<40 and (max(a[1-shift],b[1-shift])<165 or min(
                            a[1-shift],b[1-shift])>835):
                        features.append(dict(kind="gap",line=[*a,*b]))
    words = []
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT,(max(3,int(unit*.011)),max(2,int(unit*.004))))
    for cnt in cv2.findContours(cv2.dilate(labels,kernel),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]:
        x,y,dx,dy = cv2.boundingRect(cnt)
        if dx>.028*unit and dy>.004*unit:
            words.append((coord(x+dx/2,y+dy/2),[max(0,x-3),max(0,y-3),min(w,x+dx+3),min(h,y+dy+3)]))
    words.sort(key=lambda p:(p[0][1],p[0][0]))
    # A small, separate colored annotation by the edge often marks an off-plan destination.
    # Keep it out of wall measurements and give the director its own text.
    colored = ((img.max(2).astype(int)-img.min(2))>70).astype(np.uint8)
    pointers = []
    for obj in cv2.findContours(colored,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]:
        x,y,dx,dy = cv2.boundingRect(obj)
        if .014*unit<max(dx,dy)<.09*unit and min(x,y,w-x-dx,h-y-dy)<.03*unit:
            pointers.append(coord(x+dx/2,y+dy/2))
    return dict(strokes={str(i+1):f for i,f in enumerate(features)},text_centres=[p[0] for p in words],
                boxes=[p[1] for p in words],margin_marks=pointers[:10])


if __name__=="__main__":
    print(json.dumps(survey(cv2.imdecode(np.frombuffer(sys.stdin.buffer.read(),np.uint8),cv2.IMREAD_COLOR))))
