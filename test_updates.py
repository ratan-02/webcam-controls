import unittest
from unittest.mock import patch
import updates


class Updates(unittest.TestCase):
    def release(self, tag):
        name = "Lenora-0.2.2-Windows-x64-Setup.exe"
        return {"tag_name": tag, "assets": [{
            "name": name, "state": "uploaded",
            "browser_download_url": f"https://github.com/{updates.PROJECT}/releases/download/{tag}/{name}",
        }]}

    def test_numeric(self):
        self.assertGreater(updates.version("v0.10"), updates.version("v0.2.2"))
        self.assertEqual(updates.version("v0.1"), updates.version("0.1.0"))

    def test_version_filter(self):
        for tag in ("v0.1", "v0.1.1"):
            self.assertIsNone(updates.available(self.release(tag)))
        self.assertEqual(updates.available(self.release("v0.2.2")), "v0.2.2")

    def test_unusable_releases(self):
        for field in ("prerelease", "draft"):
            self.assertIsNone(updates.available(dict(self.release("v0.2.2"), **{field:True})))
        self.assertIsNone(updates.available({"tag_name":"v1.0"}))
        data = self.release("v0.2.2")
        data["assets"][0]["browser_download_url"] = "https://example.org"
        self.assertIsNone(updates.available(data))

    def test_offline_retry(self):
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        try:
            updates.attach(root, root)
            status, button = root.winfo_children()[0].winfo_children()
            with patch.object(updates, "latest", side_effect=[TimeoutError(), "v0.2.2"]):
                for expected in ("Update check unavailable", "Update available"):
                    button.invoke()
                    root.after(450, root.quit)
                    root.mainloop()
                    self.assertIn(expected, status.cget("text"))
                with patch("webbrowser.open") as show:
                    button.invoke()
                    show.assert_called_once_with("https://github.com/ratan-02/webcam-controls/releases/tag/v0.2.2")
        finally:
            root.destroy()
