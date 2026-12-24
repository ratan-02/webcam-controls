"""Camera Controls 0.1.1"""
import sys
import os
from pathlib import Path
from shortcut import Shortcuts,WIN,MAC,base,load
import tkinter as tk
from tkinter import ttk

signal=base/"show"
lock=open(base/"instance.lock","a+b")
try:
    if WIN:
        import msvcrt
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    else:
        import fcntl
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except OSError:
    if "--background" not in sys.argv:
        signal.write_text("start" if "--start" in sys.argv else "show")
    raise SystemExit
signal.unlink(missing_ok=True)
background="--background" in sys.argv
if background and not load(): raise SystemExit
if WIN:
    from camera_device import Device, AUTO, MANUAL, EXPOSURE
else:
    AUTO,MANUAL,EXPOSURE=1,2,4
from camera_retouch import Stream, integrated,OUTPUT
from PIL import Image,ImageTk

root = tk.Tk()
root.title("Camera Controls 0.1.1")
if background: root.withdraw()
root.resizable(False, False)
root.attributes("-topmost", True)
root.configure(bg="#f4f7fb")
style = ttk.Style()
style.theme_use("clam")
style.configure(".", font=("Segoe UI", 10), background="#f4f7fb", foreground="#19334c")
style.configure("TButton", padding=7)
style.configure("Primary.TButton", background="#116659", foreground="white")
style.map("Primary.TButton", background=[("active", "#08483e")])
style.configure("TScale", troughcolor="#d4e2e9", background="#167c70")
body = ttk.Frame(root, padding=18)
body.pack(side="left")
ttk.Label(body, text="Camera Controls", font=("Segoe UI Semibold", 17)).grid(row=0,column=0,columnspan=2,sticky="w")
pin = tk.BooleanVar(value=True)
ttk.Checkbutton(body,text="On top",variable=pin,command=lambda: root.attributes("-topmost",pin.get())).grid(row=0,column=2,columnspan=2,sticky="e")
ttk.Label(body,text="For mirrored video, select "+OUTPUT+" in Meet.").grid(row=1,column=0,columnspan=4,sticky="w",pady=(3,14))
status = tk.StringVar(value="Close to undo changes made in this session.")
devices = []
stream = Stream()
rows = {}
original = {}
pending = {}

def selected(name):
    dev, prop, scale, _, _ = rows[name]
    if name == "Sharpness" and scale.get() < 0:
        return max(-5, round(scale.get()))
    return dev.ranges[prop].snap(scale.get())


def write(name, target):
    dev, prop, scale, number, auto = rows[name]
    value, mode = target
    try:
        hardware = dev.ranges[prop].snap(value)
        dev.set(prop, hardware, mode)
        actual, flags = dev.read(prop)
        if not flags & mode or (mode == MANUAL and actual != hardware):
            return False
        if name == "Sharpness":
            stream.sharpness = min(0,value)
            actual = value
        scale.configure(value=actual)
        number.set(actual)
        auto.set(bool(flags & AUTO))
        return True
    except OSError:
        return False

def apply_one(name):
    pending.pop(name, None)
    dev, prop, scale, number, auto = rows[name]
    target = (selected(name), AUTO if auto.get() else MANUAL)
    status.set("Applied to camera." if write(name, target) else name + " unavailable. Try Reapply.")

def queue(name, manual=False):
    dev, prop, scale, number, auto = rows[name]
    if manual:
        auto.set(False)
    number.set(selected(name))
    if name in pending:
        root.after_cancel(pending[name])
    pending[name] = root.after(60, apply_one, name)

def batch(action):
    if soft_scale is not None and action!="Reapply":
        soft_scale.set(0)
    for timer in pending.values():
        root.after_cancel(timer)
    pending.clear()
    failed = []
    for name, (dev, prop, scale, number, auto) in rows.items():
        spec = dev.ranges[prop]
        if action == "Undo":
            if prop not in dev.changed:
                scale.configure(value=spec.value)
                number.set(spec.value)
                auto.set(bool(spec.mode & AUTO))
                continue
            target = original[name]
        elif action == "Reset":
            target = (spec.default, AUTO if spec.modes & AUTO else MANUAL)
        else:
            target = (selected(name), AUTO if auto.get() else MANUAL)
        if not write(name, target):
            failed.append(name)
    messages = {"Undo":"Restored opening settings.", "Reset":"Camera defaults applied.", "Reapply":"Applied to camera."}
    status.set("Could not apply " + ", ".join(failed) if failed else messages[action])
    return not failed

soft_value=tk.IntVar(value=0)
soft_scale=None
def setup():
    global soft_scale
    if WIN:
        index=integrated()
        if index is not None:
            devices.extend([Device(index,video=True),Device(index)])
    for group, labels in enumerate(({0:"Brightness",1:"Contrast",3:"Saturation",4:"Sharpness",5:"Gamma",8:"Backlight",7:"White balance"}, {EXPOSURE:"Exposure"}) if devices else ()):
        dev = devices[group]
        for prop, name in labels.items():
            if prop not in dev.ranges:
                continue
            spec = dev.ranges[prop]
            line = 2 + len(rows)
            original[name] = (spec.value, spec.mode)
            number = tk.IntVar(value=spec.value)
            auto = tk.BooleanVar(value=bool(spec.mode & AUTO))
            ttk.Label(body,text=name).grid(row=line,column=0,sticky="w",pady=7)
            scale = ttk.Scale(body,from_=(-5 if name == "Sharpness" else spec.low),to=spec.high,length=166,value=spec.value)
            scale.grid(row=line,column=1,padx=10)
            ttk.Label(body,textvariable=number,width=5,anchor="e").grid(row=line,column=2)
            if spec.modes & AUTO:
                ttk.Checkbutton(body,text="Auto",variable=auto,command=lambda n=name:queue(n)).grid(row=line,column=3,padx=(8,0))
            rows[name] = (dev, prop, scale, number, auto)
            scale.configure(command=lambda v,n=name:queue(n, True))
    

    if "Sharpness" not in rows:
        def adjust(v):
            stream.sharpness=round(float(v))
            soft_value.set(stream.sharpness)
        line=2+len(rows)
        ttk.Label(body,text="Sharpness").grid(row=line,column=0,sticky="w")
        soft_scale=ttk.Scale(body,from_=-5,to=7,length=166,value=0,command=adjust)
        soft_scale.grid(row=line,column=1,padx=10)
        ttk.Label(body,textvariable=soft_value).grid(row=line,column=2)
        status.set("Software sharpness applies to virtual output.")
    if not rows:
        status.set("Start to preview software sharpness.")
    root.update_idletasks()

def show(start_video=False):
    if not devices and soft_scale is None: setup()
    root.deiconify()
    root.lift()
    if start_video and not stream.active(): stream.start()

shortcuts=Shortcuts(root,lambda:show(True))
buttons = ttk.Frame(body)
buttons.grid(row=20,column=0,columnspan=4,pady=(16,8),sticky="ew")
for action in ("Reset","Undo","Reapply"):
    ttk.Button(buttons,text=action,command=lambda a=action:batch(a),style="Primary.TButton" if action=="Reset" else "TButton",state="normal").pack(side="left",expand=True,fill="x",padx=3)

ttk.Label(body,textvariable=status,wraplength=370).grid(row=21,column=0,columnspan=4,sticky="w")
ttk.Label(body,text="Reset = camera defaults    |    Undo = opening settings",font=("Segoe UI",9)).grid(row=22,column=0,columnspan=4,sticky="w",pady=(4,0))

ttk.Separator(body).grid(row=23,column=0,columnspan=4,sticky="ew",pady=10)
ttk.Label(body,text="Mirrored video",font=("Segoe UI Semibold",10)).grid(row=24,column=0,columnspan=2,sticky="w")
preview = ttk.Label(root)
notice = ttk.Label(body,text=stream.message,wraplength=365)
notice.grid(row=25,column=0,columnspan=4,sticky="w",pady=(6,0))

def toggle():
    if stream.active():
        stream.stop.set()
        start.configure(state="disabled")
    else:
        stream.start()

start = ttk.Button(body,text="Start",width=6,command=toggle,style="Primary.TButton")
start.grid(row=24,column=3)

def refresh():
    shortcuts.poll()
    if signal.exists():
        try:
            request=signal.read_text()
            signal.unlink()
            show(request=="start")
        except OSError: pass
    active = stream.active()
    start.configure(text="Stop" if active else "Start",
                    state="disabled" if active and stream.stop.is_set() else "normal")
    notice.configure(text=stream.message)
    frame = stream.preview
    if frame is not None and active:
        preview.image = ImageTk.PhotoImage(Image.fromarray(frame))
        preview.configure(image=preview.image)
        if not preview.winfo_manager():
            preview.pack(side="right",padx=(0,15))
            root.geometry("+%d+%d" % (max(0,(root.winfo_screenwidth()-body.winfo_width()-500)//2),max(0,(root.winfo_screenheight()-body.winfo_height()-60)//2)))
    else:
        preview.pack_forget()
        preview.configure(image="")
        preview.image = None
    root.after(100,refresh)

def close(quit_app=False):
    global soft_scale
    stream.stop.set()
    if not batch("Undo"):
        from tkinter import messagebox
        if not messagebox.askyesno("Camera Controls",status.get()+"\nClose anyway?"): return
    for device in reversed(devices): device.close(restore=False)
    devices.clear()
    if quit_app or not shortcuts.binding:
        if shortcuts.binding: shortcuts.binding.close()
        root.destroy()
        return
    root.withdraw()
    for child in body.grid_slaves():
        if 2<=int(child.grid_info()["row"])<20: child.destroy()
    rows.clear()
    original.clear()
    soft_scale=None
    stream.sharpness=0
    status.set("Close to undo changes made in this session.")

footer=ttk.Frame(body)
footer.grid(row=26,column=0,columnspan=4,sticky="ew",pady=(12,0))
ttk.Label(footer,text="Shortcut  ").pack(side="left")
ttk.Button(footer,textvariable=shortcuts.label,command=shortcuts.dialog).pack(side="left")
ttk.Button(footer,text="Quit",command=lambda:close(True)).pack(side="right")
ttk.Label(footer,text="v0.1.1   ").pack(side="right")
if WIN:
    from updates import attach
    attach(root, body)
root.protocol("WM_DELETE_WINDOW",close)
if not background or not shortcuts.binding: show("--start" in sys.argv)
refresh()
if __name__=="__main__": root.mainloop()
