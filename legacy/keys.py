"""Only register the user-selected hotkey. No keyboard recording."""
import ctypes as c
import os
import sys
import time

WIN = sys.platform == "win32"
MAC = sys.platform == "darwin"
KEYS = [f"F{i}" for i in range(1,21 if MAC else 25)] + list("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
MODS = ["Single key", "Ctrl", "Alt", "Shift", "Ctrl + Shift", "Ctrl + Alt", "Alt + Shift"]
MASKS = [0,2,1,4,6,3,5]

def validate(mod,key):
    if key not in KEYS or mod not in MODS:
        raise ValueError("Choose a key from the list.")
    if key == "F12" or (mod == "Alt" and key == "F4"):
        raise ValueError("Reserved shortcut. Choose another key.")
    if len(key)==1 and mod in MODS[:4]:
        raise ValueError("Typing or common app shortcut. Try a function key or two modifiers.")
    if mod == "Ctrl + Shift" and key in ("T","W","N","P","S","I","B","O","Z","V","R","Q","L","J","E","C","K","A","D"):
        raise ValueError("Common app shortcut. Choose another key.")
    if mod == "Single key" and key in ("F1","F2","F3","F4","F5","F6","F7","F10","F11"):
        raise ValueError("Common function key. Try F8, F9 or F13 and above.")
    if not WIN and not MAC and (os.environ.get("XDG_SESSION_TYPE")=="wayland" or os.getenv("WAYLAND_DISPLAY")):
        raise ValueError("Wayland controls shortcuts. Use desktop Keyboard Settings with --start.")
    return MASKS[MODS.index(mod)]

class Binding:
    def __init__(self,root,callback):
        self.root=root
        self.callback=callback
        self.enabled=False
        self.last=0
        self.cleanup=None
        self.timer=None
        self.triggered=False

    def fire(self):
        if self.enabled and time.monotonic()-self.last>1:
            self.last=time.monotonic()
            self.triggered=True

    def bind(self,mod,key):
        mask=validate(mod,key)
        if WIN:
            import win32gui as gui
            import win32con as con
            self.window=gui.CreateWindow("STATIC","",0,0,0,0,0,-3,0,0,None)
            def proc(hwnd,msg,w,l):
                if msg==0x312:
                    self.fire()
                    return 0
                return gui.CallWindowProc(self.previous,hwnd,msg,w,l)
            self.previous=gui.SetWindowLong(self.window,con.GWL_WNDPROC,proc)
            user=c.windll.user32
            hwnd=c.c_void_p(self.window)
            vk=ord(key) if len(key)==1 else 111+int(key[1:])
            if not user.RegisterHotKey(hwnd,1,0x4000|mask,vk):
                gui.DestroyWindow(self.window)
                raise ValueError("Windows reports this shortcut is taken or reserved.")
            def cleanup():
                user.UnregisterHotKey(hwnd,1)
                gui.DestroyWindow(self.window)
            self.cleanup=cleanup
        elif MAC:
            self.mac(mask,key)
        else:
            from Xlib import display,X,XK
            d=display.Display()
            win=d.screen().root
            code=d.keysym_to_keycode(XK.string_to_keysym(key.lower() if len(key)==1 else key))
            errors=[]
            if not code:
                d.close()
                raise ValueError("Key unavailable on this keyboard layout.")
            mods=(X.Mod1Mask if mask&1 else 0)|(X.ControlMask if mask&2 else 0)|(X.ShiftMask if mask&4 else 0)
            for locks in (0,X.LockMask,X.Mod2Mask,X.LockMask|X.Mod2Mask):
                win.grab_key(code,mods|locks,False,X.GrabModeAsync,X.GrabModeAsync,
                             onerror=lambda e,r: errors.append(e) or True)
            d.sync()
            if errors:
                d.close()
                raise ValueError("X11 reports this shortcut is already in use.")
            self.cleanup=d.close
            def poll():
                while d.pending_events():
                    if d.next_event().type==X.KeyPress:
                        self.fire()
                self.timer=self.root.after(60,poll)
            poll()

    def mac(self,mask,key):
        carbon=c.CDLL("/System/Library/Frameworks/Carbon.framework/Carbon")
        P,U=c.c_void_p,c.c_uint32
        class Pair(c.Structure):
            _fields_=[("a",U),("b",U)]
        codes=[122,120,99,118,96,97,98,100,101,109,103,111,105,107,113,106,64,79,80,90]
        letters=[0,11,8,2,14,3,5,4,34,38,40,37,46,45,31,35,12,15,1,17,32,9,13,7,16,6,29,18,19,20,21,23,22,26,28,25]
        vk=letters["ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789".index(key)] if len(key)==1 else codes[int(key[1:])-1]
        mods=(2048 if mask&1 else 0)|(4096 if mask&2 else 0)|(512 if mask&4 else 0)
        carbon.GetApplicationEventTarget.restype=P
        target=P(carbon.GetApplicationEventTarget())
        ref,handler=P(),P()
        ident=id(self)&0xffffffff
        if carbon.RegisterEventHotKey(vk,mods,Pair(0x43434d52,ident),target,0,c.byref(ref)):
            raise ValueError("macOS could not reserve that shortcut.")
        @c.CFUNCTYPE(c.c_int,P,P,P)
        def event(_,ev,data):
            received=Pair()
            if carbon.GetEventParameter(P(ev),0x2d2d2d2d,0x686b6964,None,8,None,c.byref(received)) or received.b!=ident:
                return -9874
            self.fire()
            return 0
        self.event=event
        if carbon.InstallEventHandler(target,event,1,c.byref(Pair(0x6b657962,5)),None,c.byref(handler)):
            carbon.UnregisterEventHotKey(ref)
            raise ValueError("macOS could not attach the shortcut.")
        def cleanup():
            carbon.UnregisterEventHotKey(ref)
            carbon.RemoveEventHandler(handler)
        self.cleanup=cleanup

    def close(self):
        self.enabled=False
        if self.timer:
            self.root.after_cancel(self.timer)
        if self.cleanup:
            self.cleanup()
            self.cleanup=None
