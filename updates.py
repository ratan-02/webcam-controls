"""Read public GitHub release metadata. No downloads or installs in the background."""
import http.client
import json
import queue
import re
import threading
import urllib.request
import webbrowser

VERSION = "0.1.1"
PROJECT = "ratan-02/webcam-controls"
ENDPOINT = f"https://api.github.com/repos/{PROJECT}/releases/latest"


def version(value):
    if not isinstance(value, str) or not re.fullmatch(r"v?[0-9]{1,6}(?:\.[0-9]{1,6}){1,2}", value):
        raise ValueError("Unexpected version")
    parts = tuple(map(int, value.lstrip("v").split(".")))
    return parts + (0,) * (3 - len(parts))


def available(release):
    if release.get("draft") or release.get("prerelease"):
        return None
    tag = release["tag_name"]
    if version(tag) <= version(VERSION):
        return None
    prefix = f"https://github.com/{PROJECT}/releases/download/{tag}/"
    for asset in release.get("assets", []):
        name = asset.get("name", "")
        if (name.endswith("-Windows-x64-Setup.exe") and asset.get("state") == "uploaded"
                and asset.get("browser_download_url") == prefix + name):
            return tag
    return None


def latest():
    request = urllib.request.Request(ENDPOINT, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "CameraControls/" + VERSION,
    })
    with urllib.request.urlopen(request, timeout=8) as response:
        return available(json.loads(response.read(524288)))


def attach(root, body):
    from tkinter import ttk
    results = queue.Queue()
    scheduled = None
    banner = ttk.Frame(body)
    banner.grid(row=27, column=0, columnspan=4, sticky="ew", pady=(8, 0))
    status = ttk.Label(banner, text="Camera Controls " + VERSION, wraplength=235)
    status.pack(side="left")
    button = ttk.Button(banner, text="Check for updates")
    button.pack(side="right")

    def worker():
        try:
            results.put((True, latest()))
        except (OSError, http.client.HTTPException, ValueError, KeyError, AttributeError, TypeError):
            results.put((False, None))

    def poll():
        nonlocal scheduled
        try:
            ok, tag = results.get_nowait()
        except queue.Empty:
            root.after(200, poll)
            return
        button.configure(state="normal")
        if tag:
            status.configure(text=f"Update available · Lenora {tag}")
            url = f"https://github.com/{PROJECT}/releases/tag/{tag}"
            button.configure(text="View update", command=lambda: webbrowser.open(url))
        else:
            status.configure(text="No newer Windows release" if ok else "Update check unavailable")
            button.configure(text="Check again", command=check)
        scheduled = root.after(86400000, when_visible)

    def check():
        nonlocal scheduled
        if button.instate(["disabled"]):
            return
        if scheduled:
            root.after_cancel(scheduled)
            scheduled = None
        status.configure(text="Checking GitHub…")
        button.configure(state="disabled")
        threading.Thread(target=worker, daemon=True).start()
        root.after(200, poll)

    def when_visible():
        nonlocal scheduled
        scheduled = None
        if root.winfo_viewable():
            check()
        else:
            scheduled = root.after(5000, when_visible)

    button.configure(command=check)
    scheduled = root.after(800, when_visible)
