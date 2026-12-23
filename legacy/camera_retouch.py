"""Mirrored webcam stream with optional full-frame softening."""
import threading
import time
import cv2
import pyvirtualcam
import sys
from cv2_enumerate_cameras import enumerate_cameras
WIN=sys.platform=="win32"
MAC=sys.platform=="darwin"
BACKENDS=(cv2.CAP_MSMF,cv2.CAP_DSHOW) if WIN else ((cv2.CAP_AVFOUNDATION,) if MAC else (cv2.CAP_V4L2,))
OUTPUT="OBS Virtual Camera" if WIN or MAC else "v4l2loopback"


def integrated(backend=BACKENDS[-1]):
    try:
        devices=[d for d in enumerate_cameras(backend)
                 if not any(x in d.name.lower() for x in ("virtual","obs camera","loopback","dummy video"))]
        if devices:
            return min(devices,key=lambda d:not any(x in d.name.lower() for x in ("integrated","built-in","facetime","front"))).index
    except Exception:
        if not WIN: return 0
    return None


def camera_frames(stop):
    for backend in BACKENDS:
        index = integrated(backend)
        if index is None or stop.is_set():
            continue
        cap = cv2.VideoCapture(index,backend)
        try:
            cap.set(cv2.CAP_PROP_FRAME_WIDTH,1280)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT,720)
            blank = 0
            while not stop.is_set():
                ok, frame = cap.read()
                if not ok or frame is None:
                    break
                sample = frame[::16,::16]
                if sample.max() < 5 or sample.std() < 0.8:
                    blank += 1
                    yield None
                    if blank >= 24:
                        break
                    stop.wait(.02)
                    continue
                blank = 0
                yield frame
        finally:
            cap.release()


def soften(frame, sharpness):
    if sharpness > 0:
        return cv2.addWeighted(frame,1+sharpness*.18,cv2.GaussianBlur(frame,(0,0),1.5),-sharpness*.18,0)
    if sharpness == 0:
        return frame
    return cv2.GaussianBlur(frame, (0, 0), 0.25 - 0.55 * sharpness)


class Stream:
    def __init__(self):
        self.sharpness = 0
        self.stop = threading.Event()
        self.worker = None
        self.message = "Meet camera: "+OUTPUT
        self.preview = None

    def active(self):
        return self.worker is not None and self.worker.is_alive()

    def start(self):
        if self.active():
            return
        self.stop.clear()
        self.message = "Starting camera..."
        self.worker = threading.Thread(target=self.run,daemon=True)
        self.worker.start()

    def run(self):
        frames = camera_frames(self.stop)
        out = None
        try:
            try:
                out = pyvirtualcam.Camera(width=1280,height=720,fps=30,
                    fmt=pyvirtualcam.PixelFormat.BGR,backend="obs" if WIN or MAC else "v4l2loopback")
            except (RuntimeError,OSError):
                pass
            last = 0
            for frame in frames:
                if frame is None:
                    self.message = "Blank camera feed. Retrying..."
                    self.preview = None
                    continue
                h,w = frame.shape[:2]
                cw,ch = min(w,h*16//9),min(h,w*9//16)
                a,b = (w-cw)//2,(h-ch)//2
                frame = cv2.resize(frame[b:b+ch,a:a+cw],(1280,720))
                sharpness = self.sharpness
                frame = soften(frame, sharpness)
                state = f"Sharpness {sharpness}" if sharpness < 0 else "Live"
                if self.stop.is_set():
                    break
                frame = cv2.flip(frame, 1)
                if out:
                    out.send(frame)
                self.message = (OUTPUT+"  |  "+state if out else
                                "Preview only. Check "+OUTPUT+" setup.")
                if time.monotonic()-last>.08:
                    self.preview = cv2.cvtColor(cv2.resize(frame,(480,270)),cv2.COLOR_BGR2RGB)
                    last = time.monotonic()
            self.message = ("Stopped  |  Meet camera: "+OUTPUT if self.stop.is_set()
                            else "Camera busy or blank. Close Windows Camera, check shutter and press Start.")
        except Exception as exc:
            self.message = "Camera error: "+str(exc)[:80]
        finally:
            if out:
                out.close()
            frames.close()
            self.preview = None
