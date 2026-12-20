"""Original Mithila court performance, drawn and articulated on the shared Skia rig."""
from math import sin, cos, pi
from pathlib import Path
import json
import sudama_motion as g
from sudama_motion import at, sk, ease, path, line, oval, dot, gem, rect, rosette, actor, GOLD, LIGHT
from surasa_motion import verify_segments, prepare

def dhanush(x,y,s,angle,pull=0,split=0):
    with at(x,y,s,angle):
        for side in (-1,1):
            with at(0,side*(6-55*split),1,side*44*split):
                g.C.scale(1, side)
                # A mirrored recurve, wound in gold and set with emeralds.
                with at(0,0):
                    bend=96+pull*.24
                    curve=[(0,0),(-19,-73,3,-154,-bend,-207),(-bend-19,-218,-bend+3,-242)]
                    for width,c in [(24,'41162c'),(19,GOLD),(12,'0c5a63'),(3,LIGHT)]:
                        path(c,*curve,w=width)
                    for j in range(5):
                        a=(j+1)/6
                        b=-57*a*(1-a)**2+9*a*a*(1-a)-bend*a**3
                        gem(b,-219*a+(-24*a*a+36*a**3),7)
                    rosette(-bend+3,-242,12)
                    if split<.02:
                        line((-bend+3,-242),(-96-pull,-6),2,LIGHT)
                    rect(-13,-47,26,51,'74303a',7)
                    for k in range(5):
                        rect(-14,-46+k*10,28,4,GOLD,2)
        if split<.02:
            gem(0,0,14)

def cart(x,y,s,d,show=True):
    with at(x,y,s):
        for j in range(8):
            with at(-184+j*52,42,1,d*2.2):
                dot(0,0,26,'472338')
                oval(0,0,21,21,GOLD,3)
                for k in range(6):
                    with at(0,0,1,k*60):
                        line((0,0),(0,21),3,GOLD)
                gem(0,0,8)
        rect(-223,-31,446,64,('bb3f38','562034',-30,34),10)
        for h in [-31,-23,21,29]:
            rect(-225,h,450,4,GOLD,2)
        for j in range(13):
            rosette(-198+33*j,1,10)
        if show:
            dhanush(0,-43,.85,90)

def elder(x,y,s,nod,king=True,lift=0,talk=False):
    with at(x,y,s):
        if king:
            oval(0,89,120,186,'8d1939')
            oval(0,89,120,186,GOLD,7)
        actor('s',0,0,1,hands=((-74+65*lift,202-92*lift),(73-64*lift,204-95*lift) if king else (132,137-111*lift)),nod=nod,talk=talk,reach_out=not king,palm=-73)
        if king:
            with at(0,2*sin(g.T*2),1,nod+2*sin(g.T*2)):
                g.crown(False)
        else:
            dot(-18,-76,24,'eee3ca')
            line((-39,-65),(4,-65),6,'d97427')
        for j in range(16):
            dot(-48+j*6.4,70+86*sin(j*pi/15),6,GOLD if king else '7c3320')

def flowers(t):
    for j in range(59):
        with at((79*j+26*sin(j+t*2))%540,(103*j+83*t)%801,1,130*t+j*41):
            oval(0,0,3,8,('ffb1b1','dc2058',-7,6))

def shot(i,u):
    t=g.T
    v=ease(u)
    w=sin(t*2.8)
    g.C.save()
    zoom=1+.085*(v if i%2 else 1-v)
    # Cut to a detail on the gesture, keeping the subtitles in screen space.
    close = {2:(270,491),3:(111,315),4:(191,280),5:(260,368),8:(183,300),9:(270,292)}
    detail = i in close and (.34 < u < .68 if i in (2,5,9) else u < .36)
    cx,cy=close[i] if detail else (270,355)
    if g.set_scene:
        zoom,cx,cy=1+.025*v,270,355
    elif detail:
        zoom*=1.39
    g.C.translate(max(540*(1-zoom),min(0,270-cx*zoom)),max(960*(1-zoom),min(0,355-cy*zoom)))
    g.C.scale(zoom,zoom)
    g.background("hall")
    g.courtyard()
    if i==0:
        for j in range(5):
            actor('s',-118+150*v+j*112,293,.75,walk=200*v,hands=((54,145),(131,133)))
        cart(114+161*v,566,1.1,161*v)
    elif i==1:
        lift=ease(u*1.32)
        g.sun(170,253,100+16*lift)
        actor('k',159,243,1.47,hands=((-42,138),(128,166-94*lift)),nod=11-19*lift,peacock=False)
        dhanush(159+128*1.47,243+(166-94*lift+2*sin(t*2))*1.47,.99,64-64*lift)
    elif i==2:
        for j in range(5):
            actor('r' if j%2 else 'w',70+j*101,253,.59,nod=7*sin(t+j))
        for side in [-1,1]:
            with at(270,0,1,0,side):
                actor('s',-124-84*v,319,.76,walk=-110*v,hands=((-53,137),(73,114)))
        cart(220+59*v,570,.96,59*v)
    elif i==3:
        actor('r',272,283,.68,nod=9+w*4,hands=((-9,124),(10,124)))
        elder(103,302,.81,12*w,True,v)
        with at(414,289,1,0,-1):
            elder(0,0,.96,-9+5*w,False,ease(u*2),True)
    elif i==4:
        elder(74,271,.74,6*w,False,.75)
        cart(460,565,.64,0)
        advance=ease((u-.32)*1.5)
        if u<.32:
            actor('k',218,267,.93,face=-1,hands=((-10,109),(9,109)),eyes=True,nod=23*sin(u*pi/.32),peacock=False)
        else:
            actor('k',218+123*advance,267,.93,walk=132*advance,nod=-3+4*w,peacock=False)
    elif i==5:
        lift=ease((u-.14)*1.24)
        cart(267,551,.97,0,False)
        hand=(124,222-155*lift)
        actor('k',184,274,1.02,hands=((-59+78*lift,196-87*lift),hand),nod=12-19*lift,peacock=False)
        x,y=184+hand[0]*1.02,274+(hand[1]+2*sin(t*2))*1.02
        dhanush(x,y,.84,90-90*lift)
    elif i==6:
        pull=ease(u*2)
        split=ease((u-.54)*3.2)
        actor('k',203,245,1.19,hands=((67-pull*87-55*split,100+31*split),(157,100)),nod=-8*pull,peacock=False)
        dhanush(390,364+2*sin(2*t),1.05,0,98*pull,split)
        if .54<u<.8:
            g.sun(389,364,5+72*sin((u-.54)*pi/.26))
    elif i==7:
        shock=sin(58*t)*10*(1-v)
        with at(shock,abs(shock)):
            for j in range(5):
                fall=ease((u-.12-.036*j)*3.1)
                with at(64+j*103,241+.5*shock+132*fall,.58,(-1)**j*57*fall):
                    actor('w',0,0,1,eyes=fall>.45,nod=11*sin(t+j),hands=((-60,31+w*16+133*fall),(66,38-w*16+133*fall)))
            elder(117,347,.88,-9+w*5,True,.77)
            elder(422,355,.72,-9*w,False,.86)
            dhanush(269,561+44*ease(4*u),.77,90,0,1)
        for j in range(3):
            oval(260,453,10+((t*120+112*j)%370),8+((t*120+112*j)%370)*.6,'68ffe6af',2)
    elif i==8:
        elder(178,270,1.08,9*w,True,ease(3*u),True)
        with at(395,302,1,0,-1):
            elder(0,0,.82,8*w,False,.72)
        flowers(t)
    elif i==9:
        g.sun(269,270,113)
        for side in [-1,1]:
            with at(270,0,1,0,side):
                actor('k' if side==1 else 'r',-94,262+(side==-1)*27,1 if side==1 else .94,
                      hands=((-9,137),(12,137)),nod=6+7*sin(t),peacock=False)
                for j in range(25):
                    rosette(-144+4.2*j,314+28*(side==-1)+(109+6*w)*sin(pi*j/24),8,j%4==0)
        flowers(t)
    g.C.restore()
    g.finish()



def load_take(root):
    return prepare(root,[
        ("script.json","0cbf2878f28cb6991a0009b414840e087670df7f5e3f62be7f3fa6897a140cfc"),
        ("story.m4a","f61e0af672c78582de880377ef6d843237e29f5935185fec46092b32a7ccd407")
    ],"reels-slots/2026-12-18-evening")

if __name__=="__main__":
    g.shot=shot
    import video,publication
    root=Path("take")
    s=load_take(root)
    out=Path("output/reel.mp4")
    (root/"script.json").write_text(json.dumps(s))
    g.render(root,out)
    video.check_picture(str(out))
    s["duration_seconds"]=video.check_runtime(video.duration(str(out)))
    verify_segments(out,s,"mithila_motion.py")
    publication.check(s,json.loads(Path("posted.json").read_text()),rendered=True)
    g.T=12.1
    surface=sk.Surface(1080,1920)
    g.C=surface.getCanvas()
    g.C.scale(2,2)
    shot(5,1)
    surface.makeImageSnapshot().save("hero.jpg",sk.kJPEG,97)
    video.add_cover(out,s,artwork=Path("hero.jpg").resolve())
    out.with_name("script.json").write_text(json.dumps(s,ensure_ascii=False),encoding="utf8")

