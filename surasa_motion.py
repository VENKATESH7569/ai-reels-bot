"""Original cel animation for the Dec 18 Hanuman and Surasa recovery."""
from math import sin, cos, pi, atan2, degrees
from joints import stride, hinge
from pathlib import Path
import hashlib, json, subprocess
import sudama_motion as g
from sudama_motion import sk, at, line, dot, oval, path, rect, sun, gem, rosette, ease

gold, light, red, ink = 'ffc445','fff2bd','b81836','341732'
skin, shade = 'ef924b','a13c28'

def ocean(i):
    t=g.T
    if g.set_scene:
        g.set_scene()
        x=330+80*sin(i*4)
    else:
        rect(0,0,540,960,('281a59' if i in [2,4,6] else '234685','ff9454',0,530))
        x=330+80*sin(i*4)
        for j in range(20):
            with at(x,433,1,j*18+t*1.6):
                path('16ffed99',(0,0),(-39,-680),(51,-680))
        sun(x,433,105)
        for j in range(28):
            a=(j*163-t*12)%790-125
            b=70+(j*83)%460
            for k in range(4):
                oval(a+k*30,b-7*sin(k),47,5+10*sin(k),'28fff7cc')
    if i==9:
        for j in range(7):
            g.palace(290+j*49,565,.45+.6*sin(j*.58))
    rect(0,566,540,400,('47c9c3','101334',566,871))
    for j in range(16):
        y=574+j*19
        for k in range(7):
            a=(k*107+53*j+t*(8+j))%730-100
            b=y+6*sin(a/25+t*3)
            path('88ffefb1' if abs(a-x)<57 else '8552dcea',(a-45,b),(a,b-10,a+42,b+2),w=1+j/6)
    for j in range(39):
        dot((j*79+22*t)%540,640-(j*39+t*39)%640,1.6+sin(t+j),'caffdb7b')

def snake(x,y,s,gape):
    t=g.T
    g.C.save()
    g.C.clipRect(sk.Rect.MakeXYWH(0,0,540,601))
    with at(x,y+8*sin(t*2),s):
        for j in reversed(range(31)):
            a=48+24*sin(t*2-j*.43)
            oval(a,75+j*22,67,49,('448a96','31306d','160f3f',a-22,55+j*22,84))
            oval(a-27,88+j*22,30,25,('fdc155','974243',66+j*22,105+j*22))
        oval(58,13,98,158,('29cfc4','423c8c','191235',61,2,145))
        for k in range(3):
            oval(61,14,91-k*9,149-k*15,'daa352',1.8)
        for j in range(15):
            gem(62+77*cos(j*.38-2.7),15+125*sin(j*.38-2.7),6)
        a=gape*pi/180
        path(("360e36","980e45",0,100),(36,0),(-117*cos(.72*a),-117*sin(.72*a)),(-54,0,-116*cos(a),116*sin(a)))
        with at(0,0,1,-gape):
            path('181333',(58,-29),(-52,-31),(-173,-12),(-142,17),(3,39),(60,5))
            path('ce5364',(14,-9),(-90,-28,-156,0,-194,-24),(-165,-2),(-199,-6),(-123,24,-72,18,14,7))
            for j in range(6):
                a=-138+22*j
                path(light,(a,0),(a+7,-24),(a+15,0))
            path(('31b4aa','27205b',0,42),(-166,-6),(-56,3,44,-16),(63,3),(4,53,-129,41,-166,-6))
        with at(0,0,1,gape*.72):
            path(ink,(-173,0),(-168,-34,-153,-39,-110,-43),(-27,-138,62,-87,65,3),(8,24,-66,-16,-173,0))
            for j in range(6):
                a=-154+j*24
                path(('fffcec','ebae6b',6,52),(a,-10),(a+1,32,a+17,58 if not j else 22),(a+19,-9))
            path(('59ded1','282362',-104,-6),(-170,-8),(-165,-45,-133,-37,-106,-54),(-41,-126,45,-99,71,-42),(92,2),(10,-32,-24,2,-170,-8))
            path(gold,(-97,-68),(-57,-26,-12,-69),(-62,-53,-97,-68))
            oval(-62,-51,22,12,'ffad21')
            oval(-66,-51,4,12,ink)
            dot(-71,-55,3,light)
            oval(-145,-26,7,4,ink)
            path(gold,(-173,-7),(-108,-19,-14,7,37,-15),w=4)
            for j in range(5):
                rosette(13+j*9,-68+j*11,5)
    g.C.restore()
    for j in range(4):
        oval(x+40,602+j*3,88+j*15+10*sin(t*4),6+j*2,"96d0ffff",2)
    for j in range(17):
        p=(t*1.5+j*.21)%1
        dot(x+sin(j*17)*143*p,595-390*p*(1-p)*(1+.6*sin(j)),6*(1-p),'b9fffdec')

def limb(x,y,angle,bend,leg=False,far=False):
    c=shade if far else skin
    with at(x,y,1,angle):
        line((0,0),(0,69),43 if leg else 32,shade)
        line((-3,0),(-3,69),37 if leg else 26,('ffdf50','f27422',4,65) if leg else c)
        rect(-19,23,38,11,gold,4)
        gem(0,28,5)
        with at(0,69,1,bend):
            line((0,0),(0,63),25,shade)
            line((-2,1),(-2,62),20,c)
            for j in range(3):
                rect(-15,42+j*6,30,5,light if j==1 else gold,2)
            oval(3,69,14,14,c)
            if leg:
                line((1,72),(29,70),16,c)
            else:
                for j in range(4):
                    line((-7+j*6,72),(-9+j*7,88-abs(j-1)*3),5,c)
                line((12,67),(20,77),7,c)

def hero(x,y,s,tilt,pose,travel=None):
    t=g.T
    w=sin(4*t)
    fly=pose=='fly'
    with at(x,y,s,tilt):
        g.fit_cast(-184,-208,180,238)
        tail=[(-25,82),(-142,143,-209,58+33*w,-145,-41),(-104,-116,-191,-129-22*w,-186,-80),(-184,-60,-166,-59,-162,-77)]
        for col,r in [(shade,15),(skin,9)]:
            path(col,*tail,w=r)
        if travel is not None:
            for side in (-1,1):
                root=(16*side,85)
                point,_,_=stride(travel,side)
                knee,foot=hinge(root,(point[0],point[1]-184),69,-1)
                upper=degrees(atan2(root[0]-knee[0],knee[1]-root[1]))
                lower=degrees(atan2(knee[0]-foot[0],foot[1]-knee[1]))
                limb(*root,upper,lower-upper,True,side==1)
        else:
            limb(16,85,(-5 if fly else -66)+8*w,43+16*w,True,True)
            limb(-21,86,42+9*w,20-23*w,True)
        swing=24*cos(travel*pi/54) if travel is not None else None
        limb(36,-23, swing if swing is not None else (-153 if fly else -74)+9*w,-15 if fly else -51,False,True)
        for j in range(2):
            with at(0,-39,1,13*j+4*w):
                path(('ff6922',red,-62,30),(0,0),(-109,65,-123,-100+41*w,-245,-29),(-224,-25),(-247,3),(-114,-63+50*w,-110,106,0,24))
        path(('ffbf6d',shade,-39,96),(-53,-22),(-34,-65,42,-54,59,-20),(34,88),(-34,88))
        oval(2,86,47,27,('fff375','fa7916',57,105))
        rect(-40,65,82,15,gold,6)
        gem(10,72,12)
        for j in range(13):
            dot(-42+j*7,-25+68*sin(pi*j/12),8,red if j%4==2 else light)
        gem(0,46,10)
        with at(9,-78,1,5*w-tilt*.32+(21 if pose=='bow' else 0)):
            oval(-6,-4,60,57,'732c27')
            for j in range(6):
                path('f4ce8a',(-28,j*11-29),(-82,j*8-35),(-42,j*9+4))
            oval(5,-3,50,49,('ffda8a','c3542a',-39,44))
            oval(-41,2,16,21,skin)
            oval(-43,27,10,13,gold,4)
            oval(33,20,35,22,'ffba83')
            path(red,(22,22),(43,33,62,20),w=3)
            oval(50,4,12,6,'822e29')
            with at(25,-12,1,-8):
                if t%3.4>.14 and pose!='bow':
                    oval(0,0,15,9,'fffde9')
                    dot(6,0,8,ink)
                    dot(8,-3,2.6,'ffffff')
                path(ink,(-17,-14),(0,-17,16,-6),w=5)
            path(light,(42,-34),(45,-6,50,-34),w=3)
            with at(-5,-10,.95):
                g.crown(False)
        a,b={'fly':(44,41),'bow':(-49,-65),'think':(-26,-126),'rise':(71,67),'stop':(12,-63)}[pose]
        limb(-41,-18,a+7*w if swing is None else -swing,b-11*w if swing is None else -32)


def shot(i,u):
    ocean(i)
    t=g.T
    v=ease(u)
    bob=13*sin(t*2)
    if i==0:
        snake(419,610-254*ease(u*1.6),.88,8+40*v)
        hero(56+101*v,340+bob,.64,53-57*v,'fly')
    if i==1:
        hero(197+75*v,412+bob,1.43,37-47*v,'stop')
    if i==2:
        snake(427-44*v,352+bob,1.24+.22*v,26+15*sin(5*t)+10*v)
        hero(108,398-bob,.53,-15,'stop')
    if i==3:
        snake(452,406+63*v,.63,27+bob)
        sun(202,320,59+70*v)
        hero(175+34*v,472-74*v+bob,.48+1.08*v,-9+16*v,'rise')
    if i==4:
        snake(451,350,1.16+1.17*v,13+44*v+4*sin(t*4))
        hero(118-46*v,383+bob,.77-.43*v,-7,'stop')
    if i==5:
        hero(213+32*v,448+bob,1.85+.26*v,-7+8*v,'think' if u<.76 else 'rise')
        with at(424,218, ease((u-.67)*6),t*23):
            sun(0,0,17)
            for j in range(8):
                with at(0,0,1,j*45):
                    line((0,-31),(0,-54+6*sin(t*5)),3,light)
    if i==6:
        snake(470,358,1.85,47+6*sin(t*3))
        def flight(q):
            return 109+350*ease((q-.36)*3.4)-343*ease((q-.68)*3.7),380+48*sin(q*9)-134*ease((q-.69)*4)
        for j in range(18):
            dot(*flight(u-j*.005),10-j*.52,'6cffdd63')
        x,y=flight(u)
        size=1.12-ease(u*3)*1.01+.26*ease((u-.8)*5)
        sun(x,y,21)
        with at(x,y,1,0,1 if u<.67 else -1):
            hero(0,0,size,8+56*ease(u*3),'fly')
    if i==7:
        snake(413,354,1.11,8+24*(1-v)+3*sin(t*4))
        hero(125,342+bob,.68+.18*v,7+17*sin(pi*u),'bow')
    if i==8:
        sun(381,282,116)
        g.actor('w',382,285+bob,.97,face=-1,hands=((-94,184),(142,93+bob)),palm=-82,reach_out=True,nod=4*sin(t))
        with at(382,285+bob,.98):
            g.crown(False)
        hero(113,396+bob,.65,20-22*v,'bow')
        for j in range(23):
            rosette(40+(j*131+t*17)%460, (j*71+92*t)%688,5+3*sin(j))
    if i==9:
        for j in range(25):
            x=(j*83-517*t)%750
            line((x,90+j*24),(x-110,106+j*24),2,'66ffe48c')
        hero(131+182*ease(u*2)+102*ease((u-.81)*6),424+bob-164*v,1.1+.23*sin(u*5),56+7*sin(3*t),'fly')


def frame(i,u,width=540):
    surface=sk.Surface(width,width*16//9)
    g.C=surface.getCanvas()
    g.C.scale(width/540,width/540)
    shot(i,u)
    return surface.makeImageSnapshot()


def verify_segments(movie,s,source="surasa_motion.py"):
    import cv2
    import numpy as np
    reader=cv2.VideoCapture(str(movie))
    fps=reader.get(cv2.CAP_PROP_FPS)
    assert fps==24
    rows=s["scenes"]
    s["frame_hashes"]=[]
    number=0
    for i,row in enumerate(rows):
        stop=rows[i+1]["start"] if i+1<len(rows) else s["length"]
        digest=hashlib.sha256()
        previous=None
        changes=[]
        while number/fps < stop:
            ok,picture=reader.read()
            if not ok:
                raise ValueError("Incomplete scene "+str(i))
            digest.update(picture)
            crop=cv2.resize(picture[220:1340],(135,140),interpolation=cv2.INTER_AREA)
            if crop.std()<10:
                raise ValueError("Blank frame")
            if number%6==0:
                if previous is not None:
                    changes.append(np.mean(cv2.absdiff(previous,crop)>20))
                previous=crop
            if number==round(fps*(row["start"]+row["duration"]*.5)):
                s["frame_hashes"].append(hashlib.sha256(picture.tobytes()).hexdigest()[:16])
            number+=1
        if len(changes)<4 or np.median(changes)<.01:
            raise ValueError("Insufficient animation "+str(i))
        print("Motion", i, round(float(np.median(changes)),3))
        row.update(camera_renderer="verified-motion", clip_source=dict(
            license="original",source=source,sha256=digest.hexdigest(),format="bgr24"))
        for cue in row["captions"]:
            for key in ("startMs","endMs"):
                cue[key]+=round(row["start"]*1000)
    reader.release()
    s["animated_scene_count"]=len(rows)

def prepare(root, pins=None, slot="reels-slots/2026-12-18-morning"):
    for name,expected in pins or [
        ("script.json","c0783d4c2dcf6660e06313496902334b962c26bd876e800a302923c5faf7e1ce"),
        ("story.m4a","e580bceb5e8b32387bcae85cf4f02bcfb491cc436c75a603089e9e90b515c07f")]:
        if hashlib.sha256((root/name).read_bytes()).hexdigest()!=expected:
            raise ValueError("Wrong take")
    s=json.loads((root/"script.json").read_text(encoding="utf8"))
    assert len(s["scenes"])==10 and s["review_slot"]==slot
    for i,row in enumerate(s["scenes"]):
        row["action"]=i
        assert row["captions"][0]["startMs"]==0
        for c in row["captions"]:
            assert (root/c["file"]).is_file()
    return s

if __name__=="__main__":
    g.shot=shot
    import video,publication
    root=Path("take")
    s=prepare(root)
    out=Path("output/reel.mp4")
    (root/"script.json").write_text(json.dumps(s))
    g.render(root,out)
    video.check_picture(str(out))
    s["duration_seconds"]=video.check_runtime(video.duration(str(out)))
    verify_segments(out,s)
    publication.check(s,json.loads(Path("posted.json").read_text()),rendered=True)
    g.T=12.1
    frame(3,.72,1080).save("hero.jpg",sk.kJPEG,97)
    video.add_cover(out,s,artwork=Path("hero.jpg").resolve())
    out.with_name("script.json").write_text(json.dumps(s,ensure_ascii=False),encoding="utf8")

