"""
Live Listen — a DIY assistive listening app for macOS
Pick a mic input (e.g. iPhone via Continuity Mic, AirPods, or built-in Mic)
and hear it live through your output (e.g. AirPods or headphones) with live audio meters.

Install once:
    pip install customtkinter sounddevice numpy

Run:
    python live_listen.py
"""

import sys
import numpy as np
import customtkinter as ctk
import sounddevice as sd


ctk.set_appearance_mode("light")          # "light" / "dark" / "system"
ctk.set_default_color_theme("blue")

APPLE_BLUE = "#007AFF"
APPLE_RED = "#FF3B30"
APPLE_GREEN = "#34C759"
APPLE_ORANGE = "#FF9500"
APPLE_GRAY_BG = "#F2F2F7"
APPLE_CARD_BG = "#FFFFFF"
TEXT_PRIMARY = "#000000"
TEXT_SECONDARY = "#8E8E93"
BORDER_COLOR = "#E5E5EA"


class LiveListenApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Live Listen")
        self.geometry("450x640")
        self.resizable(False, False)
        self.configure(fg_color=APPLE_GRAY_BG)

        # Audio stream state
        self.stream = None
        self.is_listening = False
        self.volume_val = 1.0           # Thread-safe volume setting
        self.current_rms = 0.0          # Thread-safe RMS audio level
        self.silent_counter = 0         # Consecutive zero-RMS checks for permission warning

        # Device mapping lists
        self.input_devices = []
        self.output_devices = []

        self._build_ui()
        self._refresh_devices()

        # Start periodic GUI updates for VU meter and status diagnostics (~30 FPS)
        self._gui_tick()

    # ---------- UI Construction ----------
    def _build_ui(self):
        # Header
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=24, pady=(24, 8))

        title = ctk.CTkLabel(
            header_frame,
            text="Live Listen",
            font=ctk.CTkFont(family="SF Pro Display", size=28, weight="bold"),
            text_color=TEXT_PRIMARY,
        )
        title.pack(anchor="w")

        subtitle = ctk.CTkLabel(
            header_frame,
            text="Amplify & stream your surroundings in real time",
            font=ctk.CTkFont(family="SF Pro Text", size=13),
            text_color=TEXT_SECONDARY,
        )
        subtitle.pack(anchor="w", pady=(2, 0))

        # Main Controls Card
        card = ctk.CTkFrame(self, fg_color=APPLE_CARD_BG, corner_radius=16)
        card.pack(padx=20, pady=8, fill="x")

        # Input Device Section
        ctk.CTkLabel(
            card,
            text="MICROPHONE INPUT",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=TEXT_SECONDARY,
        ).pack(anchor="w", padx=20, pady=(16, 4))

        self.input_menu = ctk.CTkOptionMenu(
            card,
            values=["Loading..."],
            fg_color=APPLE_GRAY_BG,
            text_color=TEXT_PRIMARY,
            button_color=APPLE_CARD_BG,
            button_hover_color=BORDER_COLOR,
            dropdown_fg_color=APPLE_CARD_BG,
            corner_radius=10,
            width=390,
            command=self._on_device_changed,
        )
        self.input_menu.pack(padx=20, pady=(0, 12))

        # Output Device Section
        ctk.CTkLabel(
            card,
            text="AUDIO OUTPUT",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=TEXT_SECONDARY,
        ).pack(anchor="w", padx=20, pady=(4, 4))

        self.output_menu = ctk.CTkOptionMenu(
            card,
            values=["Loading..."],
            fg_color=APPLE_GRAY_BG,
            text_color=TEXT_PRIMARY,
            button_color=APPLE_CARD_BG,
            button_hover_color=BORDER_COLOR,
            dropdown_fg_color=APPLE_CARD_BG,
            corner_radius=10,
            width=390,
            command=self._on_device_changed,
        )
        self.output_menu.pack(padx=20, pady=(0, 16))

        # Volume Section
        vol_header = ctk.CTkFrame(card, fg_color="transparent")
        vol_header.pack(fill="x", padx=20, pady=(0, 4))

        ctk.CTkLabel(
            vol_header,
            text="AMPLIFICATION VOLUME",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=TEXT_SECONDARY,
        ).pack(side="left")

        self.vol_label = ctk.CTkLabel(
            vol_header,
            text="100%",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=APPLE_BLUE,
        )
        self.vol_label.pack(side="right")

        self.volume_slider = ctk.CTkSlider(
            card,
            from_=0.0,
            to=2.0,
            number_of_steps=40,
            fg_color=APPLE_GRAY_BG,
            progress_color=APPLE_BLUE,
            button_color=APPLE_BLUE,
            width=390,
            command=self._on_volume_changed,
        )
        self.volume_slider.set(1.0)
        self.volume_slider.pack(padx=20, pady=(0, 16))

        # Refresh Devices Button
        refresh_btn = ctk.CTkButton(
            card,
            text="🔄 Refresh Audio Devices",
            fg_color="transparent",
            text_color=APPLE_BLUE,
            hover_color=APPLE_GRAY_BG,
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._refresh_devices,
        )
        refresh_btn.pack(pady=(0, 12))

        # Audio Level / VU Meter Card
        vu_card = ctk.CTkFrame(self, fg_color=APPLE_CARD_BG, corner_radius=16)
        vu_card.pack(padx=20, pady=8, fill="x")

        vu_header = ctk.CTkFrame(vu_card, fg_color="transparent")
        vu_header.pack(fill="x", padx=20, pady=(12, 4))

        ctk.CTkLabel(
            vu_header,
            text="LIVE INPUT METER",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=TEXT_SECONDARY,
        ).pack(side="left")

        self.vu_text = ctk.CTkLabel(
            vu_header,
            text="0%",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=TEXT_SECONDARY,
        )
        self.vu_text.pack(side="right")

        self.vu_bar = ctk.CTkProgressBar(
            vu_card,
            fg_color=APPLE_GRAY_BG,
            progress_color=APPLE_GREEN,
            width=390,
            height=12,
            corner_radius=6,
        )
        self.vu_bar.set(0.0)
        self.vu_bar.pack(padx=20, pady=(0, 14))

        # Diagnostic Banner / Feedback Warning
        self.banner = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=TEXT_SECONDARY,
            wraplength=400,
            justify="center",
        )
        self.banner.pack(padx=20, pady=(4, 4))

        # Big Action Button
        self.toggle_btn = ctk.CTkButton(
            self,
            text="Start Listening",
            command=self._toggle_listening,
            fg_color=APPLE_BLUE,
            hover_color="#0060DF",
            font=ctk.CTkFont(size=16, weight="bold"),
            corner_radius=26,
            height=52,
            width=240,
        )
        self.toggle_btn.pack(pady=(8, 16))

    # ---------- Event Handlers & Thread-Safe Volume ----------
    def _on_volume_changed(self, val):
        self.volume_val = float(val)
        percent = int(self.volume_val * 100)
        self.vol_label.configure(text=f"{percent}%")

    def _on_device_changed(self, choice):
        # Check feedback potential between built-in mic and speakers
        self._check_feedback_warning()
        # If currently listening, restart stream with new selected device
        if self.is_listening:
            self._start_listening()

    def _check_feedback_warning(self):
        in_label = self.input_menu.get().lower()
        out_label = self.output_menu.get().lower()

        if ("macbook" in in_label or "built-in" in in_label or "microphone" in in_label) and (
            "speakers" in out_label or "built-in" in out_label
        ):
            self.banner.configure(
                text="💡 Tip: Headphones/AirPods recommended to prevent audio feedback loop.",
                text_color=APPLE_ORANGE,
            )
        else:
            self.banner.configure(text="", text_color=TEXT_SECONDARY)

    # ---------- Device Refresh ----------
    def _refresh_devices(self):
        try:
            raw_devices = sd.query_devices()
        except Exception as e:
            self.banner.configure(text=f"Error querying audio devices: {e}", text_color=APPLE_RED)
            return

        self.input_devices = []
        self.output_devices = []

        in_options = []
        out_options = []

        for i, d in enumerate(raw_devices):
            name = d["name"]
            # Append device index to avoid duplicate string key collisions
            label = f"{name} (ID {i})"

            if d["max_input_channels"] > 0:
                self.input_devices.append({"index": i, "name": name, "label": label, "info": d})
                in_options.append(label)

            if d["max_output_channels"] > 0:
                self.output_devices.append({"index": i, "name": name, "label": label, "info": d})
                out_options.append(label)

        if not in_options:
            in_options = ["No input devices found"]
        if not out_options:
            out_options = ["No output devices found"]

        self.input_menu.configure(values=in_options)
        self.input_menu.set(in_options[0])

        self.output_menu.configure(values=out_options)
        self.output_menu.set(out_options[0])

        self._check_feedback_warning()

    def _get_selected_device_indices(self):
        in_label = self.input_menu.get()
        out_label = self.output_menu.get()

        in_idx = None
        for item in self.input_devices:
            if item["label"] == in_label:
                in_idx = item["index"]
                break

        out_idx = None
        for item in self.output_devices:
            if item["label"] == out_label:
                out_idx = item["index"]
                break

        return in_idx, out_idx

    # ---------- Audio Processing Callback ----------
    def _audio_callback(self, indata, outdata, frames, time, status):
        if status:
            print(f"[SoundDevice Status] {status}", file=sys.stderr)

        # Thread-safe volume multiplication
        vol = self.volume_val
        processed = indata * vol

        # Compute RMS volume level for live VU meter
        rms = float(np.sqrt(np.mean(indata**2)))
        self.current_rms = rms

        # Channel mapping: route mono input (1 ch) to stereo output (2 ch)
        if indata.shape[1] == 1 and outdata.shape[1] >= 2:
            outdata[:, 0] = processed[:, 0]
            outdata[:, 1] = processed[:, 0]
        else:
            outdata[:] = processed

    # ---------- Audio Stream Management ----------
    def _toggle_listening(self):
        if self.is_listening:
            self._stop_listening()
        else:
            self._start_listening()

    def _start_listening(self):
        # Stop existing stream if active
        if self.stream is not None:
            self._stop_listening(keep_ui_state=True)

        in_idx, out_idx = self._get_selected_device_indices()
        if in_idx is None or out_idx is None:
            self.banner.configure(text="Invalid audio input or output device selected.", text_color=APPLE_RED)
            return

        try:
            in_info = sd.query_devices(in_idx)
            out_info = sd.query_devices(out_idx)

            # Auto-detect optimal sample rate
            sr = int(in_info.get("default_samplerate", 48000))

            # Channels: Mono input to stereo output
            in_ch = min(1, int(in_info.get("max_input_channels", 1)))
            out_ch = min(2, int(out_info.get("max_output_channels", 2)))

            self.stream = sd.Stream(
                device=(in_idx, out_idx),
                samplerate=sr,
                channels=(in_ch, out_ch),
                latency="low",
                callback=self._audio_callback,
            )
            self.stream.start()

            self.is_listening = True
            self.silent_counter = 0

            self.toggle_btn.configure(
                text="Stop Listening", fg_color=APPLE_RED, hover_color="#D70015"
            )
            self.banner.configure(
                text=f"🟢 Streaming: {in_info['name']} ➔ {out_info['name']} ({sr} Hz)",
                text_color=APPLE_GREEN,
            )
        except Exception as e:
            self.is_listening = False
            self.banner.configure(
                text=f"⚠️ Audio Stream Error: {e}", text_color=APPLE_RED
            )

    def _stop_listening(self, keep_ui_state=False):
        if self.stream is not None:
            try:
                self.stream.stop()
                self.stream.close()
            except Exception:
                pass
            self.stream = None

        self.is_listening = False
        self.current_rms = 0.0
        self.vu_bar.set(0.0)
        self.vu_text.configure(text="0%", text_color=TEXT_SECONDARY)

        if not keep_ui_state:
            self.toggle_btn.configure(
                text="Start Listening", fg_color=APPLE_BLUE, hover_color="#0060DF"
            )
            self._check_feedback_warning()

    # ---------- GUI Mainloop Tick (30 FPS VU Meter & Diagnostics) ----------
    def _gui_tick(self):
        if self.is_listening:
            rms = self.current_rms
            # Scale RMS (typical voice RMS ~0.01 - 0.2) to percentage visually
            normalized_level = min(1.0, rms * 8.0)
            self.vu_bar.set(normalized_level)
            self.vu_text.configure(
                text=f"{int(normalized_level * 100)}%",
                text_color=APPLE_GREEN if normalized_level > 0.02 else TEXT_SECONDARY,
            )

            # Detect continuous silence (macOS Privacy Permission Block check)
            if rms == 0.0:
                self.silent_counter += 1
                if self.silent_counter > 40:  # ~1.3 seconds of absolute silence
                    self.banner.configure(
                        text="⚠️ Input level is 0%. If microphone is unmuted, grant Microphone permission to Python/Terminal in System Settings > Privacy & Security > Microphone.",
                        text_color=APPLE_ORANGE,
                    )
            else:
                self.silent_counter = 0

        # Re-schedule tick every 33 ms (~30 FPS)
        self.after(33, self._gui_tick)

    def on_close(self):
        self._stop_listening()
        self.destroy()


if __name__ == "__main__":
    app = LiveListenApp()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()
