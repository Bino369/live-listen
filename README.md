# Live Listen for macOS 🎧

A DIY real-time assistive listening application for macOS built with Python, `customtkinter`, `sounddevice`, and `numpy`.

Inspired by Apple's Live Listen feature, this desktop application captures live audio from any input microphone (e.g., iPhone via Continuity Camera/Mic, AirPods microphone, or built-in Mac microphone) and streams low-latency amplified audio directly to your output device (e.g., AirPods, headphones, or external speakers).

---

## ✨ Features

- 🎙️ **Multi-Device Support**: Select any connected microphone input and audio output device.
- 🔊 **Real-time Amplification**: Dynamic slider control to adjust amplification from 0% up to 200%.
- 📊 **Live VU Meter**: High-refresh (~30 FPS) visual audio level indicator displaying real-time input levels.
- ⚡ **Low-Latency Streaming**: Efficient audio callback streaming powered by `sounddevice` and PortAudio.
- 💡 **Feedback Loop Prevention**: Automatic detection and helpful tips when built-in mic and speakers are both selected.
- 🔒 **macOS Permission Diagnostics**: Detects silent input streams and alerts you if macOS Microphone privacy permissions need to be granted.
- 🎨 **Apple Design Aesthetics**: Clean, modern card-based interface styled with `customtkinter`.

---

## 🛠️ Prerequisites & Installation

### Requirements
- macOS 10.15 (Catalina) or newer
- Python 3.8 or higher

### 1. Clone or Open Project
Navigate to your project folder in your terminal:
```bash
cd "path/to/live lis"
```

### 2. Create and Activate a Virtual Environment (Recommended)
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
Install the required Python packages:
```bash
pip install customtkinter sounddevice numpy
```

> **Note**: `sounddevice` uses PortAudio. On macOS, PortAudio comes bundled with the wheel for `sounddevice`. If you encounter any audio backend issues, you can also install PortAudio via Homebrew: `brew install portaudio`.

---

## 🚀 Running the Application

Launch the application using Python:

```bash
python live_listen.py
```

### How to Use:
1. **Select Microphone Input**: Choose your source microphone from the **MICROPHONE INPUT** dropdown.
2. **Select Audio Output**: Choose your listening device (e.g., AirPods or headphones) from the **AUDIO OUTPUT** dropdown.
3. **Set Volume**: Adjust the **AMPLIFICATION VOLUME** slider to your preferred listening level.
4. **Start Listening**: Click **Start Listening** to toggle real-time audio passthrough.
5. **Monitor Levels**: Check the **LIVE INPUT METER** to confirm audio capture.

---

## ⚠️ Troubleshooting & Tips

### Microphone Privacy Permissions
If the audio stream starts but the input meter stays at `0%` while speaking:
1. Open macOS **System Settings**.
2. Go to **Privacy & Security** > **Microphone**.
3. Ensure **Terminal** (or your Python IDE / Python executable) is toggled **ON** to allow microphone access.
4. Restart the application.

### Preventing Audio Feedback Loop
Using built-in speakers alongside the built-in microphone can cause high-pitched audio feedback loops. For optimal experience:
- Use **AirPods**, **wired headphones**, or **Bluetooth headsets** as your output device.

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).
# live-listen
