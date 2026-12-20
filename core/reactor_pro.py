"""Reactor Pro · native PyQt6 centrepiece, no additional timer or network."""
import math,time
from PyQt6.QtCore import Qt,QPointF,QRectF,QLineF
from PyQt6.QtGui import QColor,QPainter,QPen,QBrush,QConicalGradient,QRadialGradient,QLinearGradient,QImage,QPainterPath
O=QPointF(0,0)
def pt(r,a):
    a=math.radians(a)
    return QPointF(r*math.cos(a),-r*math.sin(a))
def rect(r):return QRectF(-r,-r,r*2,r*2)
def paint(p,r,t,level=0,state='LISTENING',muted=False,base=False):
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(r/300,r/300)
    def color(c,a=255):
        q=QColor(c);q.setAlpha(max(0,min(255,int(a))));return q
    def pen(c,w,a=255):
        q=QPen(color(c,a));q.setWidthF(w);q.setCapStyle(Qt.PenCapStyle.FlatCap);p.setPen(q)
    def arc(radius,angle,span,w,c,a=255):
        pen(c,w,a);p.setBrush(Qt.BrushStyle.NoBrush);p.drawArc(rect(radius),round(angle*16),round(span*16))
    def disc(radius,g):
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QBrush(g));p.drawEllipse(O,radius,radius)
    def radial(radius,stops):
        g=QRadialGradient(O,radius)
        for pos,c,a in stops:g.setColorAt(pos,color(c,a))
        disc(radius,g)
    def ring(radius,w,c,a=255):arc(radius,0,360,w,c,a)
    def metal(radius,w):
        g=QConicalGradient(O,25)
        for x,c in enumerate(['#142333','#53788e','#c3e4ee','#314951','#0b1c2a','#426377','#1b303f','#779aaa','#152434','#0c1928','#7498a7','#233948','#142333']):
            g.setColorAt(x/12,QColor(c))
        p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(QBrush(g),w));p.drawEllipse(O,radius,radius)
    ice='#80faff';cyan='#23dffb';blue='#098ec4';white='#edffff'
    if base:
        radial(350,[(0,blue,0),(.54,blue,60),(.75,blue,25),(1,blue,0)])
        ring(285,.8,cyan,70);ring(265,.8,cyan,75)
        for i in range(180):
            a=i*2
            pen(ice,1.7 if i%5==0 else .85,195 if i%5==0 else 95)
            p.drawLine(QLineF(pt(270,a),pt(280 if i%5==0 else 274,a)))
        for i in range(4):
            a=90*i
            arc(293,a-13,26,2,cyan,160)
            arc(294,a-1,2,5,white)
            for s in (-1,1):
                arc(288,a+s*29-8,16,1.5,blue,155)
        radial(240,[(0,'#061322',255),(.76,'#020b15',255),(.95,'#122333',255),(1,'#020913',255)])
        metal(237,6);ring(241,.8,ice,140);ring(230,2,'#030912')
        for i in range(60):
            arc(225,i*6+.5,4.9,5,blue,100 if i%5 else 235)
        metal(217,4);ring(211,3,'#050a13')
        radial(211,[(0,cyan,0),(.62,cyan,0),(.8,blue,210),(.96,blue,105),(1,cyan,10)])
        for i in range(12):
            a=30*i
            for radius,w,c in [(181,50,'#002741'),(181,45,'#006795'),(181,39,'#0ebede'),(181,31,'#70f9ff'),(181,19,'#cdffff')]:
                arc(radius,a+4,22,w,c)
            for j in range(12):
                arc(181,a+4.4+j*1.9,.45,41,'#007598',125)
            arc(202,a+4,22,1.5,white);arc(159,a+4,22,1.5,white)
            p.save();p.rotate(-a)
            g=QLinearGradient(0,-17,0,17)
            for x,c in [(0,'#06121e'),(.12,'#8baebb'),(.23,'#354658'),(.45,'#101d2a'),(.72,'#192c3b'),(.9,'#49677b'),(1,'#040c16')]:g.setColorAt(x,QColor(c))
            path=QPainterPath();path.moveTo(143,-8)
            for x,y in [(155,-11),(201,-16),(211,-12),(211,12),(201,16),(155,11),(143,8)]:path.lineTo(x,y)
            path.closeSubpath();p.setBrush(QBrush(g));pen('#030b13',1.8);p.drawPath(path)
            pen('#07111b',4);p.drawLine(QLineF(161,0,196,0))
            pen(ice,1.8);p.drawLine(QLineF(168,0,190,0))
            p.setBrush(QColor('#07101b'));pen('#7496ab',1);p.drawEllipse(QPointF(202,0),3.7,3.7)
            p.restore()
        metal(147,10);ring(141,2,'#030c16');ring(138,1.2,ice)
        for i in range(72):arc(132,i*5+.6,3.8,5,cyan,115 if i%3 else 235)
        metal(125,3);ring(113,1,cyan,150)
        return
    amp=min(1,max(0,level))
    if muted:amp=0
    accent='#ffa856' if state in ('THINKING','PROCESSING') else ice
    for i in range(3):
        a=t*12+i*120
        arc(254,a,72,2,blue,180);arc(254,a+62,10,3,ice);arc(249,a+12,44,1,cyan,140)
        for j in range(6):arc(255,a+79+j*2.7,1.4,6,accent,215-j*25)
        arc(106,-a*1.65,87,3,cyan,210);arc(106,-a*1.65+60,27,3,white)
    for i in range(90):
        a=i*4
        arc(96,a,2.4,3+amp*(7+5*math.sin(t*7+a)),ice,170)
    pulse=.5+.5*math.sin(t*2.5)
    radial(214,[(0,cyan,0),(.62,cyan,0),(.84,ice,12+amp*110),(1,blue,0)])
    radial(150,[(0,white,255),(.24,ice,255),(.43,cyan,220),(.58,blue,130),(.8,blue,35),(1,blue,0)])
    for i in range(5):
        a=i*72+t*29
        arc(83,a,62,2,ice,180);arc(78,a-8,34,1,white,155)
    edge=58+4*pulse+amp*12
    radial(edge*1.38,[(0,white,255),(.48,white,255),(.64,'#c1ffff',255),(.71,cyan,255),(.78,'#049adb',195),(1,blue,0)])
    ring(edge,1.5,white,200)
    for i in range(2):
        p.save();p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus);p.scale(1,.018 if i==0 else .085)
        radial(290 if i==0 else 160,[(0,white,230),(.5,ice,95),(1,cyan,0)])
        p.restore()
    if muted:disc(243,color('#09131e',165))

def draw(hud,p,x,y,r):
    if r<6:return
    size=max(160,min(1800,round(r*2.4*p.device().devicePixelRatioF())))
    image=getattr(hud,'_pro_plate',None)
    if image is None or image.width()!=size:
        image=QImage(size,size,QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        q=QPainter(image)
        try:
            q.translate(size/2,size/2);paint(q,size/2.4,0,base=True)
        finally:q.end()
        hud._pro_plate=image
    p.save()
    try:
        p.translate(x,y)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage(rect(r*1.2),image,QRectF(image.rect()))
        paint(p,r,time.monotonic()%3600,hud.audio_level,hud.state,hud.muted)
    finally:p.restore()
