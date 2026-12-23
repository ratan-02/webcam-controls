"""Lenora 0.2.2 • Windows desktop studio."""
import os,sys,json,time,threading,subprocess,winreg,urllib.request,webbrowser,msvcrt
from pathlib import Path
from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *
import psutil
from studio import *
from keys import Binding,KEYS,MODS
from camera_device import Device

home=Path(os.environ["LOCALAPPDATA"])/"Lenora"
home.mkdir(exist_ok=True)
settings=home/"preferences.json"
signal=home/"launch"
VERSION="0.2.2"

def preferences():
    try:data=json.loads(settings.read_text())
    except (OSError,ValueError):data={}
    if not isinstance(data,dict):data={}
    data["last"]=normalized(data.get("last"))
    if isinstance(data.get("custom"),dict):
        data["custom"]=normalized(data["custom"])
    else:data.pop("custom",None)
    if data.get("profile") not in [*PROFILES,"Custom"]:data["profile"]="Natural"
    if data.get("theme") not in ("Light","Dark","System"):data["theme"]="Dark"
    key=data.get("key")
    if not (isinstance(key,list) and len(key)==2 and key[0] in MODS and key[1] in KEYS):
        data.pop("key",None)
    return data

def write(data):
    tmp=settings.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(settings)

def image(a):
    return QImage(a.data,a.shape[1],a.shape[0],a.strides[0],QImage.Format_BGR888)

def mark():
    pic=QPixmap(128,128);pic.fill(Qt.transparent)
    p=QPainter(pic);p.setRenderHint(QPainter.Antialiasing)
    g=QLinearGradient(20,0,108,120);g.setColorAt(0,QColor("#aa91ff"));g.setColorAt(1,QColor("#61dbfd"))
    p.setBrush(g);p.setPen(Qt.NoPen);p.drawRoundedRect(0,0,128,128,34,34)
    p.setPen(QPen(QColor("#141225"),13,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
    p.drawPolyline([QPoint(40,32),QPoint(40,89),QPoint(90,89)])
    p.drawEllipse(QPoint(83,45),14,14);p.end()
    return pic

def btn(text,fn,role=""):
    b=QPushButton(text);b.setObjectName(role);b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda:fn());return b
def label(text,role=""):
    l=QLabel(text);l.setObjectName(role);return l
def row(parent,*widgets):
    r=QHBoxLayout();r.setSpacing(9)
    for w in widgets:
        if w is None:r.addStretch()
        else:r.addWidget(w)
    parent.addLayout(r)
    return r

class Slider(QSlider):
    def mouseDoubleClickEvent(self,e):self.setValue(self.default)
    def wheelEvent(self,e):
        if self.hasFocus():super().wheelEvent(e)
        else:e.ignore()

class Canvas(QWidget):
    def __init__(self):
        super().__init__()
        self.frames=None;self.compare=False;self.split=.5
        self.setMinimumSize(320,190)
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self.phase=0
        self.pulse=QVariantAnimation(self,startValue=0.,endValue=1.,duration=2300,loopCount=-1)
        self.pulse.valueChanged.connect(self.animate)
        self.pulse.start()
    def animate(self,t):
        self.phase=t
        if self.frames is None and self.isVisible():self.update()
    def mousePressEvent(self,e):self.mouseMoveEvent(e)
    def mouseMoveEvent(self,e):
        if self.compare:
            self.split=min(.98,max(.02,(e.position().x()-self.area.left())/self.area.width()))
            self.update()
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        w=min(self.width(),self.height()*16/9);h=w*9/16
        a=self.area=QRectF((self.width()-w)/2,(self.height()-h)/2,w,h)
        path=QPainterPath();path.addRoundedRect(a,19,19);p.setClipPath(path)
        if self.frames is not None:
            p.drawImage(a,image(self.frames[1]))
            if self.compare:
                x=int(a.left()+w*self.split)
                p.save();p.setClipRect(QRectF(a.left(),a.top(),w*self.split,h),Qt.IntersectClip)
                p.drawImage(a,image(self.frames[0]));p.restore()
                p.setPen(QPen(Qt.white,2));p.drawLine(x,int(a.top()),x,int(a.bottom()))
                p.setBrush(QColor('#7350db'));p.drawEllipse(QPointF(x,a.center().y()),14,14)
                p.drawText(QRectF(x-15,a.center().y()-15,30,30),Qt.AlignCenter,"↔")
                for pos,name in [(a.left()+12,"Original"),(a.right()-98,"Lenora")]:
                    rect=QRectF(pos,a.top()+12,86,27);p.fillRect(rect,QColor(0,0,0,165));p.drawText(rect,Qt.AlignCenter,name)
        else:
            c=a.center();g=QRadialGradient(c,w*.62)
            g.setColorAt(0,QColor("#302952"));g.setColorAt(1,QColor("#111520"));p.fillPath(path,g)
            p.translate(c.x(),c.y()-22)
            for i in range(3):
                m=(self.phase+i/3)%1
                p.setPen(QPen(QColor(161,156,255,int(120*(1-m))),1.4))
                p.drawEllipse(QPointF(0,0),46+70*m,46+70*m)
            p.drawPixmap(-32,-32,64,64,app.windowIcon().pixmap(96,96))
            p.setPen(QColor("#edeaff"));p.setFont(QFont("Segoe UI",13,600))
            p.drawText(QRect(-150,48,300,34),Qt.AlignCenter,"Camera is off")
        p.end()

class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.prefs=preferences()
        self.restart=False
        self.stream=Stream();self.binding=None;self.updateMsg=None;self.mini=False
        self.stream.config.update(self.prefs.get("last",{}))
        self.setWindowTitle("Lenora  •  Camera Studio");self.resize(1150,725)
        self.tray=QSystemTrayIcon(app.windowIcon(),self);menu=QMenu(self)
        menu.addAction("Open Lenora",self.reveal);menu.addAction("Stop camera",self.stopStream)
        menu.addAction("Quit",self.quit);self.tray.setContextMenu(menu);self.tray.show()
        self.tray.activated.connect(lambda why:self.reveal() if why==QSystemTrayIcon.Trigger else None)
        layout=QVBoxLayout(self);layout.setContentsMargins(22,16,22,18);layout.setSpacing(13)
        icon=QLabel();icon.setPixmap(app.windowIcon().pixmap(34,34))
        self.pin=btn("Pin",self.top);self.pin.setCheckable(True)
        self.fold=btn("Controls",self.foldPanel);self.fold.setCheckable(True);self.fold.setChecked(True)
        self.head=QWidget();top=QHBoxLayout(self.head);top.setContentsMargins(0,0,0,0)
        top.addWidget(icon);top.addWidget(label("Lenora","title"));top.addWidget(label("  /  STUDIO    "+VERSION,"muted"));top.addStretch()
        for item in (self.pin,btn("Mini preview",self.compact),btn("Controls only",self.tiny),self.fold,btn("Settings",self.options)):top.addWidget(item)
        layout.addWidget(self.head)
        split=QHBoxLayout();layout.addLayout(split,1);split.setSpacing(18)
        self.left=QWidget();main=QVBoxLayout(self.left);main.setContentsMargins(0,0,0,0);split.addWidget(self.left,1)
        self.cam=QComboBox();self.refreshCameras()
        self.cam.setMinimumWidth(170)
        self.stats=label("","muted")
        self.bar=QWidget();bar=QHBoxLayout(self.bar);bar.setContentsMargins(0,0,0,0)
        bar.addWidget(self.cam);bar.addStretch();bar.addWidget(self.stats)
        main.addWidget(self.bar)
        self.canvas=Canvas();main.addWidget(self.canvas,1)
        self.info=label("Camera off","muted");self.info.setWordWrap(True)
        main.addWidget(self.info)
        self.start=btn("Start camera",self.toggle,"main")
        self.restore=btn("Expand",self.compact);self.restore.hide()
        self.compare=btn("Compare",self.compareVideo);self.compare.setCheckable(True)
        self.snap=btn("Snapshot",self.snapshot)
        self.mirror=btn("Mirror",self.changeMirror);self.mirror.setCheckable(True)
        row(main,self.start,self.restore,None,self.mirror,self.compare,self.snap)
        self.panel=QFrame();self.panel.setObjectName("panel");self.panel.setMaximumWidth(318)
        self.panel.setMinimumWidth(0);self.panel.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Expanding)
        split.addWidget(self.panel,1)
        side=QVBoxLayout(self.panel);side.setContentsMargins(16,14,16,14)
        self.tinyBar=QWidget()
        tinyLayout=QHBoxLayout(self.tinyBar);tinyLayout.setContentsMargins(0,0,0,0)
        self.tinyStart=btn("Start",self.toggle,"main")
        self.tinyMirror=btn("Mirror",self.mirror.click);self.tinyMirror.setCheckable(True)
        for w in (self.tinyStart,self.tinyMirror,btn("Expand",self.tiny)):tinyLayout.addWidget(w)
        side.addWidget(self.tinyBar);self.tinyBar.hide()
        row(side,label("Adjustments","section"),None,btn("Reset",lambda:self.apply(DEFAULT)))
        self.profile=QComboBox();self.profile.addItems([*PROFILES,"Custom"]);self.profile.setCurrentText(self.prefs.get("profile","Natural"))
        self.profile.model().item(len(PROFILES)).setEnabled("custom" in self.prefs)
        self.profile.activated.connect(self.selectProfile)
        row(side,self.profile,btn("Save custom",self.saveCustom))
        self.quality=QComboBox();self.quality.addItems(MODES)
        self.quality.currentTextChanged.connect(lambda v:self.setval("Mode",v))
        row(side,label("1080p scaling","muted"),None,self.quality)
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content=QWidget();self.controls=QVBoxLayout(content);self.controls.setContentsMargins(1,6,10,2);self.controls.setSpacing(4)
        scroll.setWidget(content);side.addWidget(scroll,1)
        self.sliders={}
        for name,(lo,hi) in LIMITS.items():
            self.addslider(name,lo,hi)
        self.controls.addStretch()
        side.addWidget(btn("Camera hardware",self.hardware))
        self.tinyStatus=label("Camera off","muted")
        self.tinyStatus.setWordWrap(True)
        self.tinyStatus.hide()
        side.addWidget(self.tinyStatus)
        side.addWidget(label("Double-click a slider to reset","muted"))
        self.anim=QPropertyAnimation(self.panel,b"maximumWidth",self);self.anim.setDuration(260);self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.apply(self.stream.config.copy())
        self.theme()
        self.timer=QTimer(self);self.timer.timeout.connect(self.tick);self.timer.start(30)
        self.last=0;self.feedback=0
        if self.prefs.get('key'):
            try:
                self.binding=self.reserve(self.prefs['key']);self.binding.enabled=True
            except Exception as e:
                self.show();QMessageBox.warning(self,"Shortcut unavailable",str(e))
    def theme(self):
        light=self.prefs.get("theme")=="Light" or (self.prefs.get("theme")=="System" and app.styleHints().colorScheme()==Qt.Light)
        bg,panel,text,muted,field=("#f1f3fc","#ffffff","#161831","#595d75","#e4e7f5") if light else ("#0e1019","#191c29","#f0effb","#a5abc3","#282d40")
        self.setStyleSheet(f"""
        QWidget{{font:10pt 'Segoe UI';color:{text};background:{bg};}}
        QFrame#panel,QFrame#panel QWidget,QScrollArea{{background:{panel};border-radius:15px}}
        QLabel#title{{font: bold 18pt 'Segoe UI';}} QLabel#section{{font:bold 13pt 'Segoe UI'}}
        QLabel#muted{{color:{muted};font:9pt 'Segoe UI';}}
        QLabel#number{{color:#9980ff;font:bold 10pt 'Segoe UI'}}
        QPushButton,QComboBox,QFrame#panel QPushButton,QFrame#panel QComboBox{{background:{field};padding:8px 12px;border-radius:9px;border:none}}
        QPushButton:hover,QFrame#panel QPushButton:hover,QPushButton:checked{{background:#473979;color:white}}
        QPushButton#main{{background:#7755ef;color:white;font:bold 11pt 'Segoe UI';padding:11px 19px}}
        QPushButton#main:hover{{background:#906fff}}
        QPushButton:disabled{{color:{muted}}}
        QSlider::groove:horizontal{{height:5px;background:{field};border-radius:2px}}
        QSlider::sub-page:horizontal{{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #7a5bff,stop:1 #68c8fa);border-radius:2px}}
        QSlider::handle:horizontal{{background:#b9aaff;border:2px solid #7454ee;width:12px;margin:-6px 0;border-radius:8px}}
        QScrollBar:vertical{{width:6px;background:{panel}}}QScrollBar::handle:vertical{{background:{field};min-height:34px}}
        """)
    def addslider(self,n,lo,hi):
        val=label("","number");row(self.controls,label({"Noise":"Noise reduction","Blur":"Background blur"}.get(n,n)),None,val)
        s=Slider(Qt.Horizontal);s.setRange(lo,hi);s.default=DEFAULT[n];s.setMinimumHeight(26)
        if n=="Sharpness":
            s.setToolTip("Below zero softens fine texture while keeping edges clear. Double-click for 0.")
        def change(v):
            self.setval(n,v);val.setText(str(v)+("%" if n in ["Zoom","Blur","Noise"] else ""))
        s.valueChanged.connect(change);change(self.stream.config[n]);self.sliders[n]=s;self.controls.addWidget(s)
    def setval(self,n,v):self.stream.config[n]=v
    def selectProfile(self):
        name=self.profile.currentText()
        if name=="Custom" and "custom" not in self.prefs:
            self.notify("Adjust the sliders and click Save custom first.")
            return
        self.apply(PROFILES.get(name,self.prefs.get("custom",DEFAULT)))
    def saveCustom(self):
        self.prefs["custom"]=self.stream.config.copy()
        self.profile.model().item(len(PROFILES)).setEnabled(True)
        self.profile.setCurrentText("Custom")
        if self.save():self.notify("Custom profile saved")
    def apply(self,s):
        # Apply a full profile in one operation, even while frames are being processed.
        self.stream.config=s.copy()
        for n,v in self.sliders.items():v.setValue(s[n])
        self.mirror.setChecked(s["Mirror"]);self.changeMirror();self.quality.setCurrentText(s["Mode"])
        if s is DEFAULT:self.profile.setCurrentText("Natural")
    def changeMirror(self):self.setval("Mirror",self.mirror.isChecked())
    def compareVideo(self):
        self.canvas.compare=self.compare.isChecked();self.canvas.setCursor(Qt.SplitHCursor if self.canvas.compare else Qt.ArrowCursor)
        if self.canvas.compare:self.notify("Drag the divider to compare. Output stays enhanced.")
    def foldPanel(self):
        self.anim.stop();self.anim.setStartValue(self.panel.width());self.anim.setEndValue(318 if self.fold.isChecked() else 0);self.anim.start()
    def tiny(self):
        self.anim.stop()
        if self.tinyBar.isHidden():
            self.wasMaximized=self.isMaximized()
            if self.wasMaximized:self.showNormal()
            self.oldRect=self.geometry()
            self.tinyStatus.show()
            self.head.hide();self.left.hide()
            self.layout().setContentsMargins(4,4,4,4)
            self.panel.setMaximumWidth(16777215);self.tinyBar.show()
            self.setWindowFlag(Qt.WindowStaysOnTopHint,True);self.show()
            self.resize(322,466)
            a=self.screen().availableGeometry()
            self.move(a.right()-self.width()-24,a.top()+40)
        else:
            self.tinyStatus.hide()
            self.tinyBar.hide();self.head.show();self.left.show()
            self.layout().setContentsMargins(22,16,22,18)
            self.panel.setMaximumWidth(318 if self.fold.isChecked() else 0)
            self.setWindowFlag(Qt.WindowStaysOnTopHint,self.pin.isChecked());self.show()
            self.setGeometry(self.oldRect)
            if self.wasMaximized:self.showMaximized()
    def compact(self):
        if not self.mini:
            self.miniMaximized=self.isMaximized()
            if self.miniMaximized:self.showNormal()
            self.fullSize=self.geometry()
        self.mini=not self.mini
        for w in [self.panel,self.head,self.bar,self.compare,self.snap,self.mirror]:w.setVisible(not self.mini)
        self.restore.setVisible(self.mini)
        if self.mini:self.resize(460,350)
        else:
            self.setGeometry(self.fullSize)
            if self.miniMaximized:self.showMaximized()
    def top(self):
        self.setWindowFlag(Qt.WindowStaysOnTopHint,self.pin.isChecked());self.show()
    def notify(self,msg):self.info.setText(msg);self.feedback=time.monotonic()+3
    def snapshot(self):
        f=self.stream.frames
        if not f:return
        path,_=QFileDialog.getSaveFileName(self,"Save snapshot",str(Path.home()/"Pictures"/time.strftime("Lenora-%Y%m%d-%H%M%S.png")),"PNG (*.png)")
        if path:self.notify("Saved snapshot" if image(f[1]).save(path) else "Could not save")
    def refreshCameras(self):
        name=self.cam.currentText() or self.prefs.get("source")
        names=[x.name for x in sources(cv2.CAP_DSHOW)]
        if not names:names=[x.name for x in sources(cv2.CAP_MSMF)]
        self.cam.clear()
        self.cam.addItems(names)
        if name in names:self.cam.setCurrentText(name)
        elif name:
            self.cam.setPlaceholderText("Select a camera")
            self.cam.setCurrentIndex(-1)
    def startStream(self):
        if self.stream.active():
            if self.stream.stop.is_set():self.restart=True
            return
        self.feedback=0
        self.restart=False
        self.refreshCameras()
        if self.cam.count() and self.cam.currentIndex()<0:
            self.stream.note="Selected camera unavailable. Select another camera."
            return
        self.stream.start(self.cam.currentText())
    def stopStream(self):
        self.restart=False
        self.feedback=0
        self.stream.stop.set()
        self.canvas.frames=None
        self.canvas.update()
    def toggle(self):
        if self.stream.active() and not self.stream.stop.is_set():self.stopStream()
        else:self.startStream()
    def reveal(self):self.showNormal();self.raise_();self.activateWindow()
    def launch(self):self.reveal();self.startStream()
    def tick(self):
        if signal.exists():
            try:
                cmd=signal.read_text();signal.unlink()
                self.launch() if cmd=="start" else self.reveal()
            except OSError:pass
        if self.binding and self.binding.triggered:self.binding.triggered=False;self.launch()
        if self.updateMsg:
            text=self.updateMsg;self.updateMsg=None
            if text.startswith("Available"):
                if QMessageBox.question(self,"Lenora",text+" Open GitHub releases?")==QMessageBox.Yes:webbrowser.open("https://github.com/ratan-02/webcam-controls/releases")
            else:QMessageBox.information(self,"Lenora",text)
        if not self.isVisible():return
        if self.restart and not self.stream.active():self.startStream()
        f=None if self.stream.stop.is_set() else self.stream.frames
        if f is not self.canvas.frames:self.canvas.frames=f;self.canvas.update()
        live=self.stream.active() and not self.stream.stop.is_set()
        if self.tinyStatus.isVisible():
            self.tinyStatus.setText(self.info.text() if self.feedback>time.monotonic() else self.stream.note)
        self.tinyStart.setText("Stop" if live else "Start");self.tinyMirror.setChecked(self.mirror.isChecked())
        self.cam.setEnabled(not live);self.start.setText("Stop camera" if live else "Start camera")
        self.compare.setEnabled(bool(f));self.snap.setEnabled(bool(f))
        now=time.monotonic()
        if now-self.last>.6:
            self.stats.setText(f"1080p    /    {self.stream.fps} FPS    /    CPU {psutil.cpu_percent():.0f}%");self.last=now
        if now>self.feedback:self.info.setText(self.stream.note+"    ·    Select Lenora Camera in your meeting app.")
    def hardware(self):
        idx=next((x.index for x in sources(cv2.CAP_DSHOW) if x.name==self.cam.currentText()),None)
        if idx is None:return
        if not hasattr(self,"devices"):self.devices={}
        devices=self.devices.setdefault(idx,[])
        if not devices:devices.extend([Device(idx,video=True),Device(idx)])
        d=QDialog(self);d.setWindowTitle("Hardware • session only");d.setMinimumWidth(380);l=QVBoxLayout(d)
        for dev,names in zip(devices,[{0:"Brightness",1:"Contrast",3:"Saturation",4:"Sharpness",5:"Gamma",7:"White balance",8:"Backlight"},{4:"Exposure",6:"Focus"}]):
            for k,n in names.items():
                if k not in dev.ranges:continue
                spec=dev.ranges[k]
                try:v,mode=dev.read(k)
                except OSError:continue
                s=Slider(Qt.Horizontal);s.setRange(spec.low,spec.high);s.default=spec.default;s.setValue(v)
                auto=QCheckBox("Auto");auto.setChecked(bool(mode&1));auto.setEnabled(bool(spec.modes&1));value=label(str(v))
                def update(_,dev=dev,k=k,s=s,auto=auto,spec=spec,value=value):
                    try:dev.set(k,spec.snap(s.value()),1 if auto.isChecked() else 2);value.setText(str(dev.read(k)[0]))
                    except OSError:value.setText("Busy")
                s.setDisabled(auto.isChecked())
                auto.toggled.connect(s.setDisabled)
                s.valueChanged.connect(update);auto.toggled.connect(update);row(l,label(n),s,value,auto)
        l.addWidget(btn("Done",d.accept));d.exec();d.deleteLater()
    def reserve(self,pair):
        b=Binding(None,None);b.bind(*pair);return b
    def options(self):
        d=QDialog(self);d.setWindowTitle("Lenora settings");d.setMinimumWidth(425);l=QVBoxLayout(d)
        themes=QComboBox();themes.addItems(["Dark","Light","System"]);themes.setCurrentText(self.prefs.get("theme","Dark"))
        def settheme(t):self.prefs["theme"]=t;self.theme();self.save()
        themes.currentTextChanged.connect(settheme)
        row(l,label("Appearance"),None,themes)
        l.addWidget(label("Global camera shortcut","section"))
        mod,key=QComboBox(),QComboBox();mod.addItems(MODS);key.addItems(KEYS)
        pair=self.prefs.get("key") or ["Single key","F9"]
        mod.setCurrentText(pair[0]);key.setCurrentText(pair[1]);row(l,mod,key)
        state=label("Active: "+" + ".join(pair) if self.binding else "Optional • app-specific shortcuts may still conflict.","muted");state.setWordWrap(True);l.addWidget(state)
        def assign(remove=False):
            pair=[mod.currentText(),key.currentText()]
            new=None
            if not remove:
                if self.binding and pair==self.prefs["key"]:return
                try:new=self.reserve(pair)
                except Exception as e:state.setText(str(e));return
                if QMessageBox.question(d,"Shortcut available","Use "+" + ".join(pair)+" and enable the listener at sign-in?")!=QMessageBox.Yes:new.close();return
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Run") as r:
                if remove:
                    try:winreg.DeleteValue(r,"Lenora")
                    except FileNotFoundError:pass
                else:
                    args=[sys.executable]+([] if getattr(sys,"frozen",False) else [__file__])+["--background"]
                    winreg.SetValueEx(r,"Lenora",0,winreg.REG_SZ,subprocess.list2cmdline(args))
            if self.binding:self.binding.close()
            self.binding=new
            if new:new.enabled=True
            self.prefs["key"]=None if remove else pair;self.save();d.accept()
        row(l,btn("Check availability",assign,"main"),btn("Remove",lambda:assign(True)))
        row(l,btn("Check for updates",lambda:threading.Thread(target=self.check,daemon=True).start()),None,btn("Done",d.accept))
        d.exec();d.deleteLater()
    def check(self):
        try:
            with urllib.request.urlopen("https://api.github.com/repos/ratan-02/webcam-controls/releases/latest",timeout=8) as res:
                tag=json.load(res)["tag_name"]
            self.updateMsg=("Available: "+tag if tuple(map(int,tag.lstrip("v").split(".")))>tuple(map(int,VERSION.split("."))) else "No newer release found.")
        except Exception:self.updateMsg="Could not check GitHub. Please try later."
    def save(self):
        if self.cam.currentText():self.prefs["source"]=self.cam.currentText()
        self.prefs.update(last=self.stream.config.copy(),profile=self.profile.currentText())
        try:
            write(self.prefs)
            return True
        except OSError:
            self.notify("Could not save preferences. Check available disk space and permissions.")
            return False
    def closeEvent(self,e):
        self.stopStream();self.save()
        for ds in getattr(self,"devices",{}).values():
            for dev in reversed(ds):dev.close()
        self.devices={}
        if self.binding and not getattr(self,"exiting",False):e.ignore();self.hide()
        else:self.tray.hide();e.accept();app.quit()
    def quit(self):self.exiting=True;self.close()

if __name__=="__main__":
    lock=open(home/"instance.lock","a+b");lock.seek(0)
    try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    except OSError:
        if "--background" not in sys.argv:signal.write_text("start" if "--start" in sys.argv else "show")
        sys.exit()
    signal.unlink(missing_ok=True)
    app=QApplication(sys.argv);app.setWindowIcon(QIcon(mark()))
    window=Window()
    if "--background" not in sys.argv or not window.binding:window.show()
    if "--start" in sys.argv:window.launch()
    app.exec()
    if window.binding:window.binding.close()
    if window.stream.thread:window.stream.thread.join(2)
