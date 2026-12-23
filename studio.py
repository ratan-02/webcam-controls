import time,sys,threading,os
from pathlib import Path
import cv2
import numpy as np
from cv2_enumerate_cameras import enumerate_cameras
from output import Output

ROOT=Path(__file__).parent
DEFAULT=dict(Brightness=0,Contrast=0,Saturation=0,Temperature=0,Sharpness=0,Zoom=100,Blur=0,Noise=0,Mirror=True,Mode="Balanced")
LIMITS=dict(Sharpness=(-10,10),Brightness=(-70,70),Contrast=(-60,60),
            Saturation=(-100,100),Temperature=(-100,100),Zoom=(100,400),
            Blur=(0,100),Noise=(0,100))
MODES=("Eco","Balanced","Detail")

def normalized(config):
    result=DEFAULT.copy()
    if not isinstance(config,dict):return result
    for name,(lo,hi) in LIMITS.items():
        value=config.get(name)
        if type(value) is int:result[name]=max(lo,min(value,hi))
    if type(config.get("Mirror")) is bool:result["Mirror"]=config["Mirror"]
    if config.get("Mode") in MODES:result["Mode"]=config["Mode"]
    return result
PROFILES={"Natural":DEFAULT,"Meeting":dict(DEFAULT,Brightness=6,Contrast=5,Sharpness=1,Noise=22),
          "Portrait":dict(DEFAULT,Blur=65,Sharpness=-2,Temperature=9),"Low light":dict(DEFAULT,Brightness=30,Noise=60,Contrast=-6)}

def sources(backend):
    try:
        return [x for x in enumerate_cameras(backend) if x.name and not any(word in x.name.lower() for word in ('virtual','lenora camera','loopback'))]
    except (OSError,RuntimeError,cv2.error):
        return []

def soften_details(frame, sharpness):
    """Reduce fine, low-contrast texture without broadening strong edges."""
    if sharpness >= 0:
        return frame
    # Vary the mix, never the radius. Even at -10 keep 40% of the input.
    amount = min(-sharpness, 10) * 0.06
    smooth = cv2.bilateralFilter(frame, 3, 30, 1.2)
    return cv2.addWeighted(frame, 1.0 - amount, smooth, amount, 0)

class Processor:
    def __init__(self):
        self.session=self.mask=None
        self.geometry=None
        self.last=0

    def portrait(self,f,amount):
        if self.session is None:
            import onnxruntime as ort
            opt=ort.SessionOptions()
            opt.intra_op_num_threads=2
            self.session=ort.InferenceSession(str(ROOT/"person.onnx"),opt,providers=['CPUExecutionProvider'])
        if self.mask is None or time.monotonic()-self.last>.09:
            blob=cv2.dnn.blobFromImage(f,1/127.5,(192,192),(127.5,127.5,127.5),swapRB=True)
            pred=self.session.run(None,{self.session.get_inputs()[0].name:blob})[0][0,1]
            pred=np.clip((pred-.18)*1.65,0,1)
            self.mask=pred if self.mask is None else self.mask*.28+pred*.72
            self.last=time.monotonic()
        mask=cv2.resize(self.mask,(1280,720))
        blur=cv2.resize(cv2.GaussianBlur(cv2.resize(f,(320,180)),(0,0),.5+amount/18),(1280,720))
        return cv2.blendLinear(f,blur,mask,1-mask)

    def process(self,frame,s):
        h,w=frame.shape[:2]
        z=s["Zoom"]/100
        a,b=int(min(w,h*16/9)/z/2),int(min(h,w*9/16)/z/2)
        orig=cv2.resize(frame[h//2-b:h//2+b,w//2-a:w//2+a],(1280,720))
        if s["Mirror"]:orig=cv2.flip(orig,1)
        f=orig
        if s["Noise"]:
            k=s["Noise"]/100
            f=cv2.addWeighted(f,1-k,cv2.bilateralFilter(f,5,42,3),k,0)
        if s["Brightness"] or s["Contrast"] or s["Temperature"]:
            gain=1+s["Contrast"]/100
            v=s["Brightness"]+128*(1-gain)
            t=s["Temperature"]*.4
            f=cv2.transform(f,np.float32([[gain,0,0,v-t],[0,gain,0,v],[0,0,gain,v+t]]))
        if s["Saturation"]:
            gray=cv2.cvtColor(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY),cv2.COLOR_GRAY2BGR)
            k=s["Saturation"]/100
            f=cv2.addWeighted(f,1+k,gray,-k,0)
        geometry=(s["Mirror"],s["Zoom"],w,h)
        if self.geometry!=geometry:
            self.mask=None
            self.geometry=geometry
        if s["Blur"]:f=self.portrait(f,s["Blur"])
        else:self.mask=None
        k=s["Sharpness"]
        if k<0:f=soften_details(f,k)
        if k>0:f=cv2.addWeighted(f,1+k*.16,cv2.GaussianBlur(f,(0,0),1.2),-k*.16,0)
        f=cv2.resize(f,(1920,1080),interpolation={"Eco":cv2.INTER_LINEAR,"Balanced":cv2.INTER_CUBIC,"Detail":cv2.INTER_LANCZOS4}[s["Mode"]])
        if s["Mode"]=="Detail":f=cv2.addWeighted(f,1.28,cv2.GaussianBlur(f,(5,5),1),-.28,0)
        return orig,f

class Stream:
    def __init__(self):
        self.config=DEFAULT.copy()
        self.frames=None
        self.stop=threading.Event()
        self.thread=None
        self.note="Camera off"
        self.fps=0

    def active(self):return bool(self.thread and self.thread.is_alive())

    def start(self,name):
        if self.active():return
        if not name:
            self.note="No camera found. Connect a webcam and try again."
            return
        self.stop.clear()
        self.note="Connecting…"
        self.thread=threading.Thread(target=self.run,args=(name,),daemon=True)
        self.thread.start()

    def run(self,name):
        out=cap=None
        try:
            proc=Processor()
            out=Output()
            for backend in (cv2.CAP_MSMF,cv2.CAP_DSHOW):
                if self.stop.is_set():break
                cam=next((x for x in sources(backend) if x.name==name),None)
                if cam is None:continue
                cap=cv2.VideoCapture(cam.index,backend)
                if not cap.isOpened():
                    cap.release()
                    cap=None
                    continue
                cap.set(3,1280);cap.set(4,720)
                started=time.monotonic()
                count=blank=0
                while not self.stop.is_set():
                    ok,f=cap.read()
                    if not ok or f is None:break
                    if f[::20,::20].std()<.8:
                        if not blank:
                            self.frames=None
                            self.fps=0
                            out.clear()
                            self.note="Blank video. Check the camera shutter."
                        blank+=1
                        if blank>25:break
                        continue
                    blank=0
                    frames=proc.process(f,self.config.copy())
                    if self.stop.is_set():break
                    out.send(frames[1])
                    self.frames=frames
                    self.note=f"{f.shape[1]} × {f.shape[0]}   →   1920 × 1080"
                    count+=1
                    dt=time.monotonic()-started
                    if dt>=1:self.fps=round(count/dt);count=0;started=time.monotonic()
                self.frames=None
                self.fps=0
                out.clear()
                proc.mask=None
                cap.release()
                cap=None
                if self.stop.is_set():break
            self.note="Camera off" if self.stop.is_set() else "Camera unavailable. Check shutter or close other camera apps."
        except Exception as e:self.note=str(e)[:120]
        finally:
            if out:out.close()
            if cap is not None:cap.release()
            self.frames=None
            self.fps=0
