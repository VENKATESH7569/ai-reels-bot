"""CPU puppet animation. Units are in source panel coordinates. Bones use parent-space pivots."""
from pathlib import Path
from math import sin,cos,pi
import cv2 as cv
import numpy as np
from kaliya_art import mask,outline,SHAPES

S=2
W,H=333*S,591*S
TAU=2*pi
def ease(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)

def xf(x,y,angle=0,dx=0,dy=0,scale=1):
    a=cv.getRotationMatrix2D((x*S,y*S),angle,scale)
    a[:,2]+=np.array([dx,dy])*S
    return np.vstack((a,[0,0,1]))

def composite(dst,src,a):
    h,w=src.shape[:2]
    corners=cv.transform(np.float32([[[0,0],[w,0],[w,h],[0,h]]]),a[:2])[0]
    x,y=np.maximum(np.floor(corners.min(0)).astype(int),0)
    r,b=np.minimum(np.ceil(corners.max(0)).astype(int),[W,H])
    if r<=x or b<=y:return
    mat=a[:2].copy()
    mat[:,2]-=(x,y)
    rgba=cv.warpAffine(src,mat,(r-x,b-y),flags=cv.INTER_LINEAR)
    alpha=rgba[:,:,3].astype('float32')/255
    roi=dst[y:b,x:r]
    roi[:]=cv.blendLinear(rgba[:,:,:3],roi,alpha,1-alpha)

# Each distal bone inherits the rotation of its parent. Overlap at the joint closes seams.
RIG={
'jump':[
 ('head','root',200,160,"158 88 188 36 285 62 283 151 235 156 211 180 178 156"),
 ('left','root',178,153,"31 71 119 81 185 150 177 165 156 171 28 118"),
 ('elbow','left',113,125,"21 61 125 93 114 149 23 126"),
 ('right','root',239,170,"229 165 269 145 333 110 333 198 241 189"),
 ('leg','root',220,253,"195 235 251 228 263 287 171 372 111 343 171 294"),
 ('ankle','leg',182,305,"172 289 200 316 168 357 126 359 137 315"),
 ('sash','root',126,230,"22 178 104 191 136 223 104 256 36 252")],
'leap':[
 ('head','root',177,82,"64 1 211 0 216 64 199 86 165 78 130 65"),
 ('left','root',150,84,"11 27 102 53 152 74 157 94 131 100 11 82"),
 ('elbow','left',83,66,"5 29 99 33 84 96 11 83"),
 ('right','root',221,97,"217 79 323 72 318 131 224 117"),
 ('knee','root',245,199,"174 273 229 189 261 207 210 292 170 298"),
 ('leg','root',123,242,"45 328 108 234 136 248 96 361 48 360"),
 ('sash','root',141,176,"74 130 126 159 149 169 127 196 77 217")],
'dance':[
 ('head','root',161,88,"110 0 218 0 225 91 174 84 141 87 111 57"),
 ('left','root',130,92,"49 16 100 0 119 23 109 65 133 82 127 101 80 104 52 87"),
 ('elbow','left',85,79,"59 0 119 0 120 39 96 64 91 85 62 87"),
 ('right','root',194,102,"193 87 311 81 327 183 246 155 176 112"),
 ('wrist','right',265,131,"257 104 317 108 328 174 263 167"),
 ('sash','root',193,169,"191 144 267 156 275 220 207 180"),
 ('ankle','root',141,203,"129 208 144 191 175 211 177 241 145 238")],
'rise':[
 ('head','root',116,385,"15 263 175 286 164 386 114 399 60 406"),
 ('left','root',88,422,"8 414 71 409 101 425 60 504 18 503"),
 ('right','root',184,415,"180 375 273 410 286 498 170 425")],
'coil':[
 ('head','root',180,303,"55 136 247 115 246 287 197 316 121 302"),
 ('wrist','root',99,430,"76 447 111 419 187 444 181 518 94 503")],
'mercy':[
 ('head','root',282,125,"205 0 333 0 333 106 275 129 206 110"),
 ('left','root',257,181,"187 179 248 160 258 193 239 251 192 304 148 296 160 225"),
 ('wrist','left',213,251,"147 241 209 238 218 261 194 302 139 303")],
'victory':[('head','root',185,98,"115 0 241 0 242 89 192 107 118 94")],
'cobra':[('tongue','root',199,219,"186 213 207 218 203 292 146 293 155 257")],
'poison':[]}

class Puppet:
    def __init__(self,name,rgb):
        self.parts=[]
        self.joints=RIG[name]
        masks={'root':cv.resize(mask(name),(W,H))}
        for k,parent,x,y,poly in self.joints:
            piece=np.zeros((H,W),np.uint8)
            cv.fillPoly(piece,[(outline(poly)*S).astype('int32')],255)
            rad=6 if k in ('ankle','tongue','wrist','elbow','sash') else 10
            joint=np.zeros_like(piece)
            cv.circle(joint,(x*S,y*S),rad*S,255,-1)
            piece|=joint
            masks[k]=cv.bitwise_and(masks[parent],piece)
            inner=cv.erode(piece,np.ones((5,5),'uint8'))
            inner[joint>0]=0
            masks[parent][inner>0]=0
        for key,m in masks.items():
            x,y,w,h=cv.boundingRect(m)
            alpha=cv.GaussianBlur(m,(5,5),1)
            rgba=np.dstack((rgb,alpha))[y:y+h,x:x+w].copy()
            self.parts.append((key,rgba,xf(0,0,dx=x/S,dy=y/S)))
    def draw(self,dst,root,**angles):
        pose={'root':root}
        for name,parent,x,y,_ in self.joints:
            pose[name]=pose[parent]@xf(x,y,angles.get(name,0))
        for key,rgba,tf in self.parts:
            composite(dst,rgba,pose[key]@tf)

class Stage:
    def __init__(self,folder):
        self.original=[]
        self.clean=[]
        for i in range(8):
            for prefix,lst in [('',self.original),('b',self.clean)]:
                im=cv.imread(str(Path(folder)/f'{prefix}{i}.png'))
                if im is None:raise ValueError("Missing Kaliya art")
                lst.append(cv.resize(im,(W,H),interpolation=cv.INTER_CUBIC))
        self.rigs={n:Puppet(n,self.original[v[0]]) for n,v in SHAPES.items()}
        # The raised garland tip in the source lies beyond the moving silhouette.
        m=np.zeros((H,W),'uint8')
        cv.ellipse(m,(230*S,130*S),(17*S,27*S),0,0,360,255,-1)
        self.clean[5]=cv.inpaint(self.clean[5],m,5,cv.INPAINT_TELEA)
        self.drops=np.random.default_rng(201).random((145,6))
        self.extra={}
        for key,i,poly in [
            ('cow',1,'99 441 111 435 116 427 96 433 108 420 118 414 112 405 127 402 143 394 157 395 178 399 184 407 181 415 170 423 151 451 144 465 120 449'),
            ('serpent',4,'230 159 235 149 255 142 283 144 316 156 332 171 332 214 291 231 270 235 271 211 261 190 245 181 233 173'),
            ('calf',1,'154 467 170 451 168 444 188 437 210 439 218 446 211 457 189 481 186 503 171 487')]:
            m=np.zeros((H,W),np.uint8)
            cv.fillPoly(m,[(outline(poly)*S).astype('int32')],255)
            x,y,w,h=cv.boundingRect(m)
            self.extra[key]=(np.dstack([self.original[i],cv.GaussianBlur(m,(5,5),1)])[y:y+h,x:x+w],xf(0,0,dx=x/S,dy=y/S))
            self.clean[i]=cv.inpaint(self.clean[i],cv.dilate(m,np.ones((7,7),'uint8')),6,cv.INPAINT_TELEA)
    def spray(self,f,t,x,y,strength=1):
        for u,v,q,r,z,b in self.drops:
            a=(u+t*(1.1+v))%1
            px=x+(r-.5)*(80+340*a)*strength
            py=y-4*a*(1-a)*(10+z*z*115)*strength+q*29
            col=(255,245,220) if b>.45 else (211,182,107)
            cv.ellipse(f,(int(px*S),int(py*S)),(1+int(q*2),int(2+z*5)),(r-.5)*100,0,360,col,-1,cv.LINE_AA)
    def petals(self,f,t):
        for x,y,z,b,r,q in self.drops[:60]:
            py=(y+t*(.11+.14*b))%1*591
            px=333*x+17*sin(t*2+5*q+py/50)
            if 90<px<235 and 19<py<281:continue
            cv.ellipse(f,(int(px*S),int(py*S)),(2+int(4*z),1+int(3*r)),360*q+140*t,0,360,(142,87,255) if q>.4 else (146,235,255),-1,cv.LINE_AA)
    def glints(self,f,t,y):
        for a,b,c,e,q,r in self.drops[:94]:
            x=int(W*((a+t*.021)%1))
            yy=int(S*(y+(580-y)*b+1.6*sin(t*4+e*12)))
            v=.5+.5*sin(t*5+q*30)
            if v>.38:cv.line(f,(x,yy),(x+int(v*16*c),yy),(int(150+95*v),int(135+100*v),int(94+124*v)),1,cv.LINE_AA)
    def frame(self,shot,u,t):
        draw=lambda name,root,**kw:self.rigs[name].draw(f,root,**kw)
        i={'poison':1,'jump':2,'rise':3,'coil':4,'leap':5,'dance':6,'victory':0,'mercy':7,'river':1}[shot]
        f=self.clean[i].copy()
        b=sin(t*3.5)
        if shot=='poison':
            for key,mat in [('calf',xf(176,481,6*sin(t*2.6))),('cow',xf(132,448,10*sin(t*2.3)))]:
                rgba,offset=self.extra[key]
                composite(f,rgba,mat@offset)
            draw('poison',xf(257,250,6*sin(2*t),-3,12*cos(t*2)))
            for x,y,z,e,q,r in self.drops[:38]:
                a=(y+t*.46)%1
                cv.circle(f,(int((x*320+7*sin(t*2+q*29))*S),int((340-a*150)*S)),int(2+9*z),(210,123,205),1,cv.LINE_AA)
            self.glints(f,t,288)
        elif shot=='jump':
            v=ease(u)
            draw('jump',xf(184,190,13-24*v,-32+53*v, -42+332*v*v-90*v,.83+.13*v),
                 head=-8+13*v,left=19-36*v,elbow=-14*b,right=-19+35*v,
                 leg=-18+38*v,ankle=13*b,sash=9*sin(t*7))
            if u>.78:self.spray(f,t,166,543,ease((u-.78)/.22)*1.4)
        elif shot=='rise':
            draw('cobra',xf(243,292,5*sin(t*3),-6*b,25*cos(t*3)),tongue=20*sin(t*12))
            v=ease(u*2)
            draw('rise',xf(113,436,3*b,0,73*(1-v)+7*b),head=-8+12*v,left=-12+23*v,right=24*v-9)
            f[490*S:]=self.original[3][490*S:]
            self.spray(f,t,137,484,1.15)
            self.glints(f,t,520)
        elif shot=='coil':
            rgba,offset=self.extra['serpent']
            composite(f,rgba,xf(307,222,4+6*sin(t*3),-3,0)@offset)
            draw('coil',xf(162,398,1.6*b,1,1.7*b),head=-8+16*ease(u),wrist=11*sin(t*3))
            self.glints(f,t,506)
        elif shot=='leap':
            v=ease(u)
            draw('leap',xf(164,174,18-31*v,-20+39*v,201*(1-v)**2+18*v,.76+.24*v),left=24-43*v,head=-6+15*v,elbow=-10*b,right=32*v-26,knee=31-43*v,leg=-24+36*v,sash=9*b)
            self.spray(f,t,153,470,1.35-v)
        elif shot=='dance':
            beat=TAU*t*1.36
            wave=sin(beat)
            draw('dance',xf(150,324,4*sin(beat*.5),0,-8*max(0,wave)**2,.98),head=-9*cos(beat*.5),
                 left=12*wave,elbow=19*cos(beat),right=19*sin(beat*.5),wrist=20*wave,sash=8*wave,ankle=-12*wave)
            self.petals(f,t)
            self.glints(f,t,536)
        elif shot=='victory':
            draw('victory',xf(182,352,.9*b,0,0,1+.006*b),head=7-14*ease(u))
            self.spray(f,t,163,578,.83)
        elif shot=='mercy':
            draw('mercy',xf(308,321),head=6*ease(u),left=-13+20*ease(u),wrist=14-23*ease(u))
            self.petals(f,t)
        elif shot=='river':
            f=self.clean[2].copy()
            self.petals(f,t)
            self.glints(f,t,477)
        return f
