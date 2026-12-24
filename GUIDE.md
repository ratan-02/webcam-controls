# Camera Controls 0.1

## Windows x64

Run Camera-Controls-0.1-Windows-x64-Setup.exe. This is an unsigned per-user build. Python is bundled. Start Camera Controls from the Start menu. The desktop icon is optional. Install OBS Studio separately for virtual output.

## Starting the camera

1. Open Set up shortcut. Choose Single key and a function key such as F9, or choose a modifier combination and a key. Some keyboards require Fn. The app cannot verify which physical keys your keyboard has.
2. Select Check availability. The app holds a temporary system registration during confirmation. Cancel releases it. If a shortcut is taken, choose a different one. Ctrl+Y and common typing shortcuts are blocked. A successful check cannot detect every in-app binding, firmware action or later conflict.
3. Confirm to enable the shortcut and start the listener at future sign-ins. Pressing the shortcut opens the panel and starts video. Pressing it again brings the panel forward. Stop ends video. Closing the panel restores settings and leaves a configured shortcut listening. Quit exits the listener until the next launch. Click the current shortcut to change or remove it.
4. In your meeting choose OBS Virtual Camera on Windows or macOS. Keep OBS's own virtual output stopped. On Linux select your v4l2loopback device. Preview only indicates that other apps are not receiving the output. The app mirrors the outgoing image, including text. Some meeting apps mirror self-view again.
5. Sharpness below 0 softens the entire image in software. Supported Windows hardware controls depend on the camera. Without hardware controls the software Sharpness slider is available. No face detection or recording is used.

## macOS and Linux source setup (experimental, untested)

Install Python 3.11–3.13 with Tk, pip and venv. Extract the archive and run `sh setup-unix.sh` from its directory. This installs Python dependencies in a per-user virtual environment. On macOS open Camera Controls.command in your home Applications folder and allow camera access. Set up OBS virtual camera separately. On Linux use the desktop launcher and configure v4l2loopback separately. The included global shortcut check targets macOS Carbon and Linux X11. On Wayland use your desktop keyboard settings instead. The custom command is the absolute path to ~/.local/share/camera-controls/venv/bin/python followed by the absolute path to ~/.local/share/camera-controls/camera_panel.py and --start.

## Maintenance

Remove the shortcut before deleting a source installation. On Windows choose Quit and uninstall from Installed apps. For a Windows rebuild use a clean Python environment, install requirements.txt and PyInstaller, install Inno Setup 6 and run build.ps1 with -Python pointing to the environment's python.exe. Run test_shortcut.py in an interactive Windows session to test registration. No pre-existing Copilot mapping is shipped.

## Windows update notices

Version 0.1.1 checks GitHub Releases when the window opens and once a day while visible. You can also select Check for updates. View update opens the release page. You choose whether to download and run the installer. The request sends no pictures, video or saved settings. Network access is optional for camera use. The original 0.1 installer has no update checker.
