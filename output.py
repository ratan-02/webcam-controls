import ctypes
import mmap
import struct
import cv2
import numpy as np

N=1920*1080*3
clock=ctypes.windll.kernel32.GetTickCount64
clock.restype=ctypes.c_uint64

class Output:
    def __init__(self):
        self.buffer=mmap.mmap(-1,64+2*N,tagname=r"Local\LenoraVideo02")
        self.back=1
    def send(self,frame):
        assert frame.shape==(1080,1920,3)
        view=np.ndarray(frame.shape,np.uint8,self.buffer,64+N*self.back)
        cv2.flip(frame,0,dst=view)
        self.buffer[8]=self.back
        struct.pack_into("Q",self.buffer,0,clock())
        self.back ^= 1
    def clear(self):
        self.buffer[:64]=bytes(64)
    def close(self):
        self.clear()
        self.buffer[64:]=bytes(2*N)
        self.buffer.close()

if __name__=="__main__":
    from cv2_enumerate_cameras import enumerate_cameras
    devices=list(enumerate_cameras(cv2.CAP_DSHOW))
    print([x.name for x in devices],flush=True)
    idx=next(x.index for x in devices if x.name=="Lenora Camera")
    camera=cv2.VideoCapture(idx,cv2.CAP_DSHOW)
    assert camera.isOpened()
    output=Output()
    frame=np.zeros((1080,1920,3),np.uint8)
    frame[:540,:960]=(22,55,99)
    for i in range(10):
        output.send(frame)
        ok,f=camera.read()
    print(ok,f.shape,f[0,0],flush=True)
    assert np.array_equal(f,frame)
    output.close()
    for i in range(6):ok,f=camera.read()
    assert ok and not np.any(f)
    camera.release()
    print("PASS")
