"""Original ASTRO category artwork. Standard library only."""
from pathlib import Path
import math
import struct
import zlib

ROOT = Path(__file__).resolve().parent
W, H, S = 91, 66, 8

def polygon(x, y, points):
    inside = False
    for (a,b),(c,d) in zip(points,points[1:]+points[:1]):
        if (b > y) != (d > y) and x < (c-a)*(y-b)/(d-b)+a:
            inside = not inside
    return inside

def stroke(x,y,a,b,width):
    dx,dy=b[0]-a[0],b[1]-a[1]
    t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
    return math.hypot(x-a[0]-t*dx,y-a[1]-t*dy)<=width/2

def glyph(x,y):
    # Telescope body, eyepiece, objective rim, mount, tripod and a star.
    tube=[(27,31),(53,15),(59,25),(33,41)]
    rim=[(50,14),(55,11),(63,24),(58,27)]
    eyepiece=[(22,33),(27,30),(33,40),(28,43)]
    star=[(70,7),(72,13),(78,15),(72,17),(70,23),(68,17),(62,15),(68,13)]
    return (any(polygon(x,y,p) for p in (tube,rim,eyepiece,star))
        or stroke(x,y,(43,32),(43,44),4.5)
        or stroke(x,y,(43,42),(30,56),3.7)
        or stroke(x,y,(43,42),(56,56),3.7)
        or stroke(x,y,(43,43),(43,56),3.6))

def png(path,w,h,rows):
    def chunk(tag,data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))
                     +chunk(b'IDAT',zlib.compress(b''.join(b'\0'+r for r in rows),9))+chunk(b'IEND',b''))

mask=[]
for y in range(H):
    mask.append([round(255*sum(glyph(x+(i+.5)/S,y+(j+.5)/S)
                       for j in range(S) for i in range(S))/(S*S)) for x in range(W)])
# Recenter the glyph in the 91 x 66 placement rectangle.
bounds=[(x,y) for y,row in enumerate(mask) for x,a in enumerate(row) if a]
shift=round((W-1-min(x for x,y in bounds)-max(x for x,y in bounds))/2)
mask=[[(row[x-shift] if 0<=x-shift<W else 0) for x in range(W)] for row in mask]

for name,color in [('selected',255),('normal',160)]:
    png(ROOT/f'astro-icon-{name}.png',W,H,
        [bytes(v for a in row for v in (color,color,color,a)) for row in mask])
# Enlarged dark-background visual proof (not for loading onto camera).
scale=4
rows=[]
for y in range(H*scale):
    row=[]
    for x in range(W*scale*2):
        color=255 if x<W*scale else 160
        a=mask[y//scale][(x//scale)%W]
        v=round((color*a+30*(255-a))/255)
        row.extend((v,v,v,255))
    rows.append(bytes(row))
png(ROOT/'astro-icon-preview.png',W*scale*2,H*scale,rows)
print('Generated 2 RGBA assets and preview')
