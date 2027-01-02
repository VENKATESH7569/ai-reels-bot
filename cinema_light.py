"""Depth-aware treatment for the painted renderer, before Telugu text compositing."""
import cv2 as cv
import numpy as np


def relight(image, depth, side=None):
    d = cv.GaussianBlur(depth.astype(np.float32)/255, (0,0), 2)
    h,w = d.shape
    y,x = np.mgrid[0:h,0:w].astype(np.float32)
    x /= w
    y /= h
    rgb = image.astype(np.float32)
    def blur(a,s):
        return cv.GaussianBlur(a,(0,0),s)
    def clip(a):
        return np.clip(a,0,1)
    def broad(a,s):
        return cv.resize(blur(cv.resize(a,(w//4,h//4),interpolation=cv.INTER_AREA),s/4),(w,h))
    # Choose the brighter side of the upper sky as the key light.
    lum = cv.cvtColor(image,cv.COLOR_BGR2GRAY)/np.float32(255)
    sky = lum[:h//3]
    if side is None:
        side = 1 if sky[:,:w//2].mean()>sky[:,w//2:].mean() else -1
    u = x if side==1 else 1-x
    # Blur only distant scenery. Retain ink edges on the heroes and their weapons.
    far = clip((.34-d)*3.6)*(1-.70*np.exp(-((x-.5)/.33)**2-((y-.39)/.32)**2))
    rgb += (blur(rgb,2.6)-rgb)*far[:,:,None]
    near = broad(d,18)
    occlusion = clip((near-d)*3.4)
    shade = clip((cv.warpAffine(near,np.float32([[1,0,14*side],[0,1,21]]),(w,h),
                     borderMode=cv.BORDER_REPLICATE)-d)*2.5)
    rim = clip(cv.Sobel(blur(d,4),cv.CV_32F,1,0)*side*5 - cv.Sobel(blur(d,4),cv.CV_32F,0,1)*-2)
    edge = clip((d-near)*5)
    # Light shafts converge beyond the top corner and fall behind the actor.
    angle=(u+.04)/(y+.26)
    beams = sum(weight*np.exp(-((angle-a)/width)**2) for a,width,weight in
                ((.29,.038,.42),(.44,.067,.80),(.55,.025,.28),(.71,.12,.74),(1.13,.075,.48)))
    glow = np.exp(-((u-.13)/.53)**2-((y+.02)/.58)**2)
    ambient = (.5+glow)*far
    rgb *= (1-.23*occlusion-.17*shade-.07*(2*x-1)**2+.05*d)[:,:,None]
    rgb += ambient[:,:,None]*np.float32([21,10,4])
    light = (beams*glow*(1-clip(d*1.7))*69 + glow*24 + (rim*.7+edge*.3)*55)
    light += broad(clip((lum-.76)*4),21)*46
    rgb += light[:,:,None]*np.float32([.50,.83,1.13])*clip(1-rgb/265)
    return np.clip(rgb,0,255).astype(np.uint8)
