import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tkinter as tk
from tkinter import ttk,messagebox
from keys import Binding,WIN,MAC,KEYS,MODS

home=Path.home()
base=(Path(os.environ["LOCALAPPDATA"]) if WIN else home/"Library/Application Support" if MAC else Path(os.getenv("XDG_CONFIG_HOME",home/".config")))/"CameraControls"
base.mkdir(parents=True,exist_ok=True)
config=base/"shortcut.json"
cmd=[sys.executable] if getattr(sys,"frozen",False) else [sys.executable,str(Path(__file__).with_name("camera_panel.py"))]
if WIN and cmd[0].endswith("\\python.exe"):
    cmd[0]=str(Path(sys.executable).with_name("pythonw.exe"))

def autorun(on):
    args=cmd+["--background"]
    if WIN:
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Run") as k:
            if on:
                winreg.SetValueEx(k,"CameraControls01",0,winreg.REG_SZ,subprocess.list2cmdline(args))
            else:
                try: winreg.DeleteValue(k,"CameraControls01")
                except FileNotFoundError: pass
        return
    if MAC:
        path=home/"Library/LaunchAgents/local.cameracontrols.launch.plist"
        content=plistlib.dumps(dict(Label="local.cameracontrols.launch",ProgramArguments=args,RunAtLoad=True))
    else:
        path=base.parent/"autostart/cameracontrols.desktop"
        quoted=" ".join('"'+x.replace("\\","\\\\").replace('"','\\"').replace("%","%%")+'"' for x in args)
        content=("[Desktop Entry]\nType=Application\nName=Camera Controls\nExec="+quoted+"\n").encode()
    if on:
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(content)
    else:
        path.unlink(missing_ok=True)

def load():
    try:
        pair=json.loads(config.read_text())
        if isinstance(pair,list) and len(pair)==2 and pair[0] in MODS and pair[1] in KEYS:
            return pair
    except (OSError,ValueError): pass
    return None

def describe(pair):
    if not pair: return "Set up shortcut"
    return pair[1] if pair[0]==MODS[0] else " + ".join(pair)

class Shortcuts:
    def __init__(self,root,callback):
        self.root=root
        self.callback=callback
        self.pair=load()
        self.binding=None
        self.label=tk.StringVar(value=describe(self.pair))
        if self.pair:
            try: self.binding=self.reserve(self.pair)
            except Exception as e:
                self.label.set("Fix shortcut")
                self.pair=None
                root.after(200,lambda reason=str(e):messagebox.showwarning("Shortcut unavailable",reason,parent=root))
            else: self.binding.enabled=True

    def reserve(self,pair):
        b=Binding(self.root,self.callback)
        b.bind(*pair)
        return b

    def poll(self):
        if self.binding and self.binding.triggered:
            self.binding.triggered=False
            self.callback()

    def save(self,pair,new=None):
        if pair:
            tmp=config.with_suffix(".tmp")
            tmp.write_text(json.dumps(pair))
            autorun(True)
            tmp.replace(config)
        else:
            autorun(False)
            config.unlink(missing_ok=True)
        if self.binding: self.binding.close()
        self.pair,self.binding=pair,new
        if new: new.enabled=True
        self.label.set(describe(pair))

    def dialog(self):
        w=tk.Toplevel(self.root)
        w.title("Camera shortcut")
        w.transient(self.root)
        w.resizable(False,False)
        pane=ttk.Frame(w,padding=20)
        pane.pack()
        def line(txt,**opts):
            t=ttk.Label(pane,text=txt,wraplength=390,justify="left",**opts)
            t.pack(anchor="w",pady=5)
            return t
        line("Start camera from anywhere",font=("Segoe UI",15,"bold"))
        line("Choose a single function key or a custom combination. Use a key your keyboard can send.")
        fields=ttk.Frame(pane)
        fields.pack(fill="x",pady=10)
        mod=ttk.Combobox(fields,values=MODS,width=16,state="readonly")
        key=ttk.Combobox(fields,values=KEYS,width=10,state="readonly")
        mod.set((self.pair or [MODS[0],"F9"])[0])
        key.set((self.pair or [MODS[0],"F9"])[1])
        mod.pack(side="left")
        ttk.Label(fields,text="   +   ").pack(side="left")
        key.pack(side="left")
        line("The system checks global shortcuts. Individual apps, keyboard firmware and future bindings can still conflict.")
        line("Saving runs the shortcut listener at sign-in. Closing the panel stops video and keeps the shortcut active.")
        feedback=line("",foreground="#99351e")
        def check():
            pair=[mod.get(),key.get()]
            if self.pair==pair:
                feedback.configure(text="This shortcut is already active.")
                return
            try: trial=self.reserve(pair)
            except Exception as e:
                feedback.configure(text=str(e))
                return
            try:
                if messagebox.askokcancel("Shortcut available",f"The system accepted {describe(pair)}. Use it to start the camera and enable launch at sign-in?",parent=w):
                    self.save(pair,trial)
                    w.destroy()
            except OSError as e: feedback.configure(text=str(e))
            finally:
                if trial is not self.binding: trial.close()
        def remove():
            try: self.save(None)
            except OSError as e: feedback.configure(text=str(e))
            else: w.destroy()
        bar=ttk.Frame(pane)
        bar.pack(fill="x",pady=5)
        ttk.Button(bar,text="Check availability",command=check,style="Primary.TButton").pack(side="left")
        ttk.Button(bar,text="Remove shortcut",command=remove).pack(side="right")
        w.grab_set()
        w.focus_set()

