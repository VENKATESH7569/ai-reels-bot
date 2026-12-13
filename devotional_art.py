"""Illustrated wide shot for the Govardhana shelter sequence."""
import math
from PIL import Image, ImageDraw


def govardhana(path):
    image = Image.new("RGB", (720, 1280), "#88b1ba")
    pen = ImageDraw.Draw(image)
    ink = "#323d45"
    def shape(points, fill):
        pen.polygon(points, fill)
        pen.line(points + [points[0]], fill=ink, width=4, joint="curve")
    def oval(box, fill):
        pen.ellipse(box, fill, outline=ink, width=3)
    def stroke(points, color, width):
        pen.line(points, fill=color, width=width, joint="curve")

    for x in range(-80, 800, 93):
        pen.ellipse((x, 65 + int(22*math.sin(x)), x+185, 230), "#647e91")
    for x in range(12, 720, 42):
        for y in range(252, 1070, 87):
            stroke([(x,y),(x-8,y+24)], "#abc9ce", 3)
    shape([(0,925),(170,875),(350,895),(540,871),(719,907),(719,1279),(0,1279)], "#85995b")
    # A broad rock ledge forms a roof, resting on Krishna's raised fingertip.
    shape([(25,515),(92,464),(170,450),(244,383),(324,359),(389,388),(461,345),
           (525,400),(586,421),(684,506),(622,542),(519,548),(444,568),
           (375,576),(285,560),(210,570),(111,542)], "#a47a55")
    shape([(25,515),(92,464),(170,450),(244,383),(324,359),(389,388),(461,345),
           (525,400),(586,421),(684,506),(578,480),(508,492),(413,460),
           (325,482),(253,462),(142,507)], "#507b50")
    for x,y in [(185,439),(270,377),(336,362),(465,348),(524,395)]:
        stroke([(x,y+14),(x,y-20)], "#594437", 8)
        oval((x-17,y-43,x+18,y-9), "#437554")
    # Cow silhouettes face the central figure.
    def cow(x,y,k):
        def pos(a,b): return (x+k*a,y+b)
        for a in [-27,-13,16,29]:
            stroke([pos(a,9),pos(a-2,42)],ink,6)
        oval((x-43,y-19,x+43,y+20),"#f2e3c3")
        hx,hy=pos(37,-17)
        oval((hx-14,hy-16,hx+14,hy+12),"#e9d5ac")
        for dx in [-8,8]:
            stroke([(hx+dx,hy-12),(hx+2*dx,hy-23)],ink,3)
        pen.ellipse((hx+3*k-2,hy-5,hx+3*k+2,hy-1),ink)
    for args in [(109,817,1),(196,850,1),(566,822,-1),(641,862,-1)]: cow(*args)
    for x,y,col in [(194,768,"#bb5c49"),(250,789,"#e0a94e"),(480,774,"#ac625f")]:
        shape([(x,y-30),(x-20,y+39),(x+22,y+39)],col)
        oval((x-11,y-52,x+11,y-29),"#ab7651")
    blue="#659bc1"
    stroke([(350,818),(341,882),(329,896)],ink,15)
    stroke([(374,818),(380,878),(397,890)],ink,15)
    shape([(344,729),(370,728),(382,792),(339,792)],blue)
    shape([(342,778),(376,778),(389,828),(361,816),(336,830)],"#f0c355")
    for col,w in [(ink,17),(blue,11)]:
        stroke([(369,739),(385,676),(375,593)],col,w)
        stroke([(345,741),(325,772),(306,760)],col,w)
    stroke([(375,596),(375,576)],blue,5)
    oval((339,694,372,734),blue)
    pen.pieslice((335,686,374,727),174,353,fill=ink)
    stroke([(341,702),(365,699)],"#e5b753",4)
    oval((351,671,363,692),"#378474")
    oval((355,678,360,685),"#376899")
    image.save(path, quality=95)
