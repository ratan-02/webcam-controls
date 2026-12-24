# Camera Controls v0.1.1

[Download the Windows x64 patch](https://github.com/ratan-02/webcam-controls/releases/download/v0.1.1/Camera-Controls-0.1.1-Windows-x64-Setup.exe) · [Get Lenora v0.2.2 directly](https://github.com/ratan-02/webcam-controls/releases/tag/v0.2.2)

Quit the original app and install v0.1.1 once for in-app update notices. This patch retains the classic controls. It checks the latest public GitHub release on opening the window and daily while visible. Select **View update** to review a newer Windows release. The original v0.1 app cannot receive these notices. You can also install Lenora directly without applying the patch.

Adjust your webcam before a call, mirror the video other people see, and start your camera with a keyboard shortcut. Built for **laptops and desktop PCs only**. No Android or iOS app.

## Download v0.1

| Your computer | Download | Status |
| --- | --- | --- |
| Windows 11 or 10, x64 | [Windows installer · 67 MiB](https://github.com/ratan-02/webcam-controls/releases/download/v0.1/Camera-Controls-0.1-Windows-x64-Setup.exe) | Tested on Windows 11. Unsigned. Python included. |
| Mac | [macOS source setup](https://github.com/ratan-02/webcam-controls/releases/download/v0.1/Camera-Controls-0.1-Source.zip) | Experimental, untested. Requires Python and Tk. |
| Linux | [Linux source setup](https://github.com/ratan-02/webcam-controls/releases/download/v0.1/Camera-Controls-0.1-Source.zip) | Experimental, untested. X11 for global shortcuts. |

[Release notes and SHA-256 checksums](https://github.com/ratan-02/webcam-controls/releases/tag/v0.1) · [Setup guide](GUIDE.md)

Mac and Linux share a source archive. Extract it, open a terminal in the CameraControls folder and run `sh setup-unix.sh`. See the [requirements and launch instructions](GUIDE.md) first.

## Use it in Google Meet, Zoom or Microsoft Teams

1. Install Camera Controls. For mirrored output and software softening, install [OBS Studio](https://obsproject.com/) on Windows or macOS, or configure [v4l2loopback](https://github.com/v4l2loopback/v4l2loopback) on Linux.
2. Open Camera Controls and select **Start**. Leave OBS Studio’s own virtual output stopped.
3. In your meeting app, select **OBS Virtual Camera** or the Linux loopback camera. If the panel says **Preview only**, check the virtual camera installation.
4. Adjust sharpness down to **−5** for a softer image. Supported Windows cameras also expose controls such as brightness, contrast, exposure and white balance. **Reset** restores defaults. **Undo** restores the opening settings.

The outgoing video is mirrored, including text. Some meeting apps flip your own preview again. Camera Controls processes frames locally and does not record video.

## Launch with one key

Select **Set up shortcut**, choose a function key or custom combination, then select **Check availability**. Confirm to enable the shortcut at sign-in. The system checks global registrations. Shortcuts used only inside individual apps may still conflict. Use **Remove shortcut** to disable it.

## Support the project

If you find Camera Controls helpful, please consider starring this repository on GitHub. Your support helps others discover the project.

[Report an issue](https://github.com/ratan-02/webcam-controls/issues) with your operating system, camera model and steps to reproduce the problem. Please exclude private images and meeting details.

Released under the [MIT License](LICENSE).
