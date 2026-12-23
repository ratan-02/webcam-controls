"""Run in an interactive desktop session. Does not open a webcam or change login items."""
import tempfile
from pathlib import Path
import tkinter as tk
import unittest
from unittest.mock import patch
import shortcut
import keys

class Test(unittest.TestCase):
    def test_block(self):
        for pair in [("Ctrl","Y"),("Alt","F4"),("Single key","X"),("Single key","F12")]:
            with self.assertRaises(ValueError): keys.validate(*pair)

    @unittest.skipUnless(keys.WIN,"Windows registration test")
    def test_change(self):
        r=tk.Tk()
        r.withdraw()
        self.addCleanup(r.destroy)
        hits=[]
        with tempfile.TemporaryDirectory() as d, patch.object(shortcut,"config",Path(d)/"shortcut.json"), patch.object(shortcut,"autorun") as startup:
            s=shortcut.Shortcuts(r,lambda:hits.append(True))
            for pair in [["Single key","F19"],["Ctrl + Shift","F20"]]:
                b=s.reserve(pair)
                s.save(pair,b)
                self.assertEqual(shortcut.load(),pair)
                with self.assertRaises(ValueError): s.reserve(pair)
                if pair[1]=="F19":
                    u=keys.c.windll.user32
                    u.keybd_event(130,0,0,0)
                    u.keybd_event(130,0,2,0)
                    r.after(150,r.quit)
                    r.mainloop()
                    s.poll()
                    self.assertEqual(hits,[True])
            s.binding.close()
            s=shortcut.Shortcuts(r,lambda:None)
            self.assertTrue(s.binding.enabled)
            s.save(None)
            self.assertIsNone(shortcut.load())
            startup.assert_called_with(False)
            s.reserve(pair).close()

if __name__=="__main__":
    unittest.main()
