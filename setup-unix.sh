#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -c 'import tkinter' || { echo "Install Python 3 with Tk first."; exit 1; }
case "$(uname)" in
 Darwin) dest="$HOME/Library/Application Support/CameraControls/app";;
 Linux) dest="$HOME/.local/share/camera-controls";;
 *) echo "Use the Windows installer."; exit 1;;
esac
mkdir -p "$dest"
cp camera_panel.py camera_retouch.py keys.py shortcut.py requirements.txt "$dest/"
python3 -m venv "$dest/venv"
"$dest/venv/bin/python" -m pip install -r "$dest/requirements.txt"
if [ "$(uname)" = Darwin ]; then
 mkdir -p "$HOME/Applications"
 cat > "$HOME/Applications/Camera Controls.command" <<'END'
#!/bin/sh
dir="$HOME/Library/Application Support/CameraControls/app"
exec "$dir/venv/bin/python" "$dir/camera_panel.py" "$@"
END
 chmod +x "$HOME/Applications/Camera Controls.command"
else
 mkdir -p "$HOME/.local/share/applications"
 cat > "$HOME/.local/share/applications/camera-controls.desktop" <<END
[Desktop Entry]
Name=Camera Controls
Type=Application
Exec="$dest/venv/bin/python" "$dest/camera_panel.py"
Icon=camera-web
Categories=AudioVideo;Video;
END
fi
exec "$dest/venv/bin/python" "$dest/camera_panel.py"
