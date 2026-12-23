"""Windows regression tests. Synthetic frames and isolated settings only."""
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import numpy as np
import cv2
from PySide6.QtTest import QTest
import Lenora as ui
import studio

class Frames(unittest.TestCase):
    def setUp(self):
        self.processor=studio.Processor()
        self.frame=np.zeros((720,1280,3),np.uint8)
        self.frame[:,:640]=[22,55,99]

    def test_mirror_and_all_scaling_modes(self):
        for mode in studio.MODES:
            for flip in [True,False]:
                cfg=dict(studio.DEFAULT,Mode=mode,Mirror=flip)
                raw,out=self.processor.process(self.frame,cfg)
                self.assertEqual(out.shape,(1080,1920,3))
                self.assertTrue(np.array_equal(out[0,0],self.frame[0,-1 if flip else 0]))
                self.assertTrue(np.array_equal(out[0,0],raw[0,0]))

    def test_portrait_restart_and_zoom(self):
        portrait=studio.PROFILES["Portrait"]
        self.processor.process(self.frame,portrait)
        self.processor.process(self.frame,studio.DEFAULT)
        self.assertIsNone(self.processor.mask)
        with patch("studio.time.monotonic",return_value=self.processor.last+.02):
            self.processor.process(self.frame,portrait)
            self.assertIsNotNone(self.processor.mask)
            self.processor.process(self.frame,dict(portrait,Zoom=300,Mirror=False))
            self.assertEqual(self.processor.geometry[:2],(False,300))

    def test_negative_sharpness_softens_texture_without_smearing_edges(self):
        frame=np.full((120,240,3),155,np.uint8)
        # A thin dark line represents a high-contrast feature such as a lash.
        frame[80:83,20:220]=36
        frame[10:60]=np.random.default_rng(5).integers(147,164,(50,240,1),dtype=np.uint8)
        baseline=frame.copy()
        deviations=[]
        for k in range(0,-11,-1):
            soft=studio.soften_details(frame,k)
            self.assertTrue(np.array_equal(soft[75:88],baseline[75:88]))
            deviations.append(soft[15:55].std())
        self.assertTrue(np.array_equal(frame,baseline))
        self.assertTrue(np.array_equal(studio.soften_details(frame,0),baseline))
        self.assertLess(deviations[-1],deviations[0]*.85)
        self.assertGreater(deviations[-1],deviations[0]*.5)
        self.assertTrue(all(b<=a+.01 for a,b in zip(deviations,deviations[1:])))

    def test_clear_foreground_at_minimum_sharpness(self):
        frame=np.full_like(self.frame,160)
        frame[340:343,500:780]=35
        for mode in studio.MODES:
            cfg=dict(studio.DEFAULT,Mode=mode,Noise=38)
            _,normal=self.processor.process(frame,cfg)
            _,soft=self.processor.process(frame,dict(cfg,Sharpness=-10))
            self.assertEqual(soft.shape,(1080,1920,3))
            self.assertLessEqual(cv2.norm(normal,soft,cv2.NORM_INF),2)

    def test_min_max_controls(self):
        for index in (0,1):
            cfg=studio.normalized({k: bounds[index] for k,bounds in studio.LIMITS.items()})
            _,out=self.processor.process(self.frame,cfg)
            self.assertEqual(out.shape,(1080,1920,3))

    def test_blank_feed_and_backend_recovery(self):
        worker=studio.Stream()
        outputs=Mock()
        first,second=Mock(),Mock()
        calls=[]
        def read():
            self.assertIsNone(worker.frames)
            self.assertTrue(outputs.clear.called)
            calls.append(True)
            return True,self.frame
        first.read.side_effect=[(True,self.frame),(True,np.zeros_like(self.frame)),(False,None)]
        second.read.side_effect=read
        def send(frame):
            if calls:worker.stop.set()
        outputs.send.side_effect=send
        with patch("studio.Output",return_value=outputs),patch("studio.sources",return_value=[SimpleNamespace(index=0,name="cam")]),patch("studio.cv2.VideoCapture",side_effect=[first,second]):
            worker.run("cam")
        self.assertEqual(outputs.send.call_count,2)
        self.assertEqual(worker.note,"Camera off")
        outputs.close.assert_called_once()
        first.release.assert_called_once()
        second.release.assert_called_once()

    def test_stopped_worker_skips_camera(self):
        w=studio.Stream()
        w.stop.set()
        with patch("studio.Output"),patch("studio.sources") as find:
            w.run("cam")
            find.assert_not_called()

class Panel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ui.app=ui.QApplication.instance() or ui.QApplication([])
        ui.app.setWindowIcon(ui.QIcon(ui.mark()))
        ui.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        directory=tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        folder=Path(directory.name)
        self.cameras=[SimpleNamespace(name="test")]
        for item in (patch.object(ui,"settings",folder/"preferences.json"),
                     patch.object(ui,"signal",folder/"launch"),
                     patch.object(ui,"sources",return_value=self.cameras)):
            item.start()
            self.addCleanup(item.stop)
        self.w=ui.Window()
        self.w.show()
        QTest.qWait(60)
        self.addCleanup(self.destroy)

    def destroy(self):
        self.w.timer.stop()
        self.w.tray.hide()
        self.w.hide()
        self.w.deleteLater()
        QTest.qWait(15)

    def test_malformed_preferences(self):
        for raw in ["{","[]","null",'{"last":null}','{"last":{"Zoom":null,"Mirror":"no","Mode":"bad"},"custom":[],"key":[1]}']:
            ui.settings.write_text(raw)
            self.assertEqual(ui.preferences()["last"],studio.DEFAULT)
        ui.settings.write_text('{"last":{"Zoom":0,"Blur":999,"Temperature":5}}')
        cfg=ui.preferences()["last"]
        self.assertEqual((cfg["Zoom"],cfg["Blur"],cfg["Temperature"]),(100,100,5))

    def test_custom_reset_and_restore(self):
        w=self.w
        w.sliders["Zoom"].setValue(160)
        w.sliders["Sharpness"].setValue(-5)
        w.mirror.click()
        w.quality.setCurrentText("Detail")
        custom=w.stream.config.copy()
        w.saveCustom()
        w.apply(studio.DEFAULT)
        self.assertEqual(w.stream.config,studio.DEFAULT)
        w.profile.setCurrentText("Custom")
        w.selectProfile()
        self.assertEqual(w.stream.config,custom)
        self.assertEqual(ui.preferences()["custom"],custom)
        QTest.mouseDClick(w.sliders["Zoom"],ui.Qt.LeftButton)
        self.assertEqual(w.stream.config["Zoom"],100)

    def test_tiny_mini_and_compare(self):
        w=self.w
        w.showMaximized()
        QTest.qWait(50)
        for switch in (w.tiny,w.compact):
            switch()
            QTest.qWait(60)
            self.assertFalse(w.isMaximized())
            if switch==w.tiny:
                self.assertFalse(w.canvas.isVisible())
                self.assertTrue(w.tinyStatus.isVisible())
                w.tinyMirror.click()
                self.assertFalse(w.stream.config["Mirror"])
            switch()
            QTest.qWait(60)
            self.assertTrue(w.isMaximized())
        w.stream.frames=(np.zeros((720,1280,3),np.uint8),np.ones((1080,1920,3),np.uint8))
        w.tick()
        w.compare.click()
        QTest.qWait(50)
        QTest.mouseClick(w.canvas,ui.Qt.LeftButton,pos=w.canvas.rect().center())
        self.assertTrue(w.canvas.compare)
        self.assertTrue(w.stream.frames[1].all())

    def test_no_dialog_accumulation(self):
        for _ in range(4):
            ui.QTimer.singleShot(20,lambda:ui.app.activeModalWidget().accept())
            self.w.options()
            QTest.qWait(25)
        self.assertFalse(self.w.findChildren(ui.QDialog))

    def test_unplugged_device(self):
        self.cameras[0].name="different"
        with patch.object(self.w.stream,"start") as start:
            self.w.startStream()
            start.assert_not_called()
            self.assertEqual(self.w.cam.currentIndex(),-1)
            self.w.cam.setCurrentIndex(0)
            self.w.startStream()
            start.assert_called_once_with("different")

    def test_restart_pending_stop(self):
        w=self.w
        with patch.object(w.stream,"active",return_value=True) as active,patch.object(w.stream,"start") as start:
            w.stopStream()
            w.toggle()
            self.assertTrue(w.restart)
            active.return_value=False
            w.tick()
            w.tick()
            start.assert_called_once_with("test")

    def test_reserved_shortcut(self):
        with self.assertRaises(ValueError):
            self.w.reserve(["Ctrl","Y"])

if __name__=="__main__":unittest.main()
