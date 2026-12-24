# Lenora • webcam controls for Windows

Lenora is an open-source Windows x64 webcam studio for laptops and desktop PCs. It sends mirrored, enhanced video directly to **Lenora Camera**, its own DirectShow virtual camera. No OBS, cloud processing or separate connector is needed.

## Downloads

| Windows x64 | Installer | Release notes and source |
| --- | --- | --- |
| **Lenora v0.2.2** · recommended | [Download Lenora](https://github.com/ratan-02/webcam-controls/releases/download/v0.2.2/Lenora-0.2.2-Windows-x64-Setup.exe) | [v0.2 series](https://github.com/ratan-02/webcam-controls/releases/tag/v0.2.2) |
| Camera Controls v0.1.1 · classic interface with update notices | [Download classic with notices](https://github.com/ratan-02/webcam-controls/releases/download/v0.1.1/Camera-Controls-0.1.1-Windows-x64-Setup.exe) | [v0.1.1](https://github.com/ratan-02/webcam-controls/releases/tag/v0.1.1) |
| Camera Controls v0.1 · original | [Download original](https://github.com/ratan-02/webcam-controls/releases/download/v0.1/Camera-Controls-0.1-Windows-x64-Setup.exe) | [v0.1](https://github.com/ratan-02/webcam-controls/releases/tag/v0.1) |

The installers are unsigned. Classic uses OBS for virtual output. [Experimental macOS and Linux source setup](https://github.com/ratan-02/webcam-controls/releases/download/v0.1/Camera-Controls-0.1-Source.zip) is available for v0.1 only. Lenora v0.2 is Windows only.

### Upgrading from v0.1

Quit Camera Controls and install Lenora directly. You can skip v0.1.1. Lenora installs separately and keeps its own preferences. To reuse the same shortcut, remove it from Camera Controls first. Switch your meeting app to **Lenora Camera**.

To keep the classic interface, install v0.1.1 over v0.1 once. Original v0.1 installations have no network update checker. The Windows patch checks GitHub Releases when the window opens and daily while visible. **View update** opens the release page. Nothing installs automatically. No camera footage or saved preferences are sent. [Classic source and build scripts](https://github.com/ratan-02/webcam-controls/tree/v0.1.1)

## Take a call

1. Run the unsigned Lenora Windows installer as your normal user. Open Lenora from Start.
2. Select the physical webcam and press **Start camera**. Choose Natural, Meeting, Portrait or Low light. Save custom settings for next time.
3. Select **Lenora Camera** in the video settings of your meeting app. If it was running during installation, reopen it. The app must support 64-bit DirectShow capture. Chrome was tested locally. Meeting services may resize the stream.
4. Choose **Controls only** for a small always-on-top panel. Hide the preview while keeping the camera live. Click **Expand** to return. **Mini preview** keeps a small video window instead.
5. Press **Stop camera** after the call. As with any webcam, other apps with camera access can read the live output. Closing the meeting alone does not stop Lenora.

![Compact controls panel](controls-only.png)

## Picture settings

The camera pipeline requests 720p and outputs 1920 × 1080 at up to 30 FPS. Eco, Balanced and Detail use linear, cubic and Lanczos scaling respectively. Detail adds sharpening. Software upscaling cannot recover all native 1080p detail. Background blur uses the local PP-HumanSeg model. Portrait mode takes extra CPU time.

**Compare** lets you drag a divider across your preview. The outgoing picture stays enhanced. Mirror flips outgoing text too. Double-click sliders to reset them. Hardware settings depend on the webcam and are restored on close. Snapshots are saved only when requested.

**Settings** includes theme, manual GitHub update checks and an optional global shortcut. Availability checks cover system registrations, but individual apps may use the same key. Saving a shortcut enables the listener at sign-in. Use the tray menu to exit.

## Changes in 0.2.2

Negative Sharpness now softens fine texture with a small edge-preserving filter. Lowering the slider increases the blend without widening the filter. Zero and positive values keep their previous behavior. Background blur remains a separate adjustment.

## Changes in 0.2.1

- Fixed a camera interruption when blur was switched off and back on quickly.
- Clear stale video during camera failure and queue restart while the camera shuts down.
- Recover from invalid preferences, preserve maximized window state, and show camera status in Controls only.
- Release closed settings dialogs. Recheck available devices before starting the camera.

Run `python -m unittest -v test_lenora` for the synthetic regression tests. They use temporary settings and do not capture webcam images.

## Windows development

Use Python 3.13 x64, Inno Setup 6 and a fresh virtual environment. Run these commands in PowerShell.

```powershell
python -m pip install -r requirements.txt
python -m pip install pyinstaller==6.22.3 ziglang==0.13.0
.\build.ps1 -Python (Get-Command python).Source
```

The installer goes into the sibling release directory. For source testing, build the DLL with native/build.ps1, then run native/register.ps1 and python output.py. The test checks frame orientation and black output on stop. Run python Lenora.py to start. Use native/register.ps1 -Remove to unregister a development DLL. The installer registers the same device for the current user. Avoid using both registrations at once.

Lenora source uses the MIT license. Third-party notices are under notices and PERSON-LICENSE.txt. The prior application is archived under legacy and excluded from this build.

If you find Lenora useful, please consider starring this repository on GitHub. Your support helps others discover the project.
