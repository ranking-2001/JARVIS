"""Shadelight MARK IX HUD with a local Ollama text/voice entry point."""
import os
import sys
import subprocess
import threading
from collections import deque
from pathlib import Path
import numpy as np
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QToolBar, QLabel, QLineEdit, QPushButton, QCheckBox, QMessageBox, QComboBox
import ui as upstream
from core.local_chat import LocalChat, VoiceGate, installed_models

class Signals(QObject):
    finished = pyqtSignal()
    models = pyqtSignal(list)
    devices = pyqtSignal(list, list)

def main():
    os.chdir(Path(__file__).resolve().parent)
    # Only this entry point skips the cloud setup and global cloud-capable dictation.
    upstream.MainWindow._check_config = lambda self: True
    upstream.MainWindow._init_dictado = lambda self, cfg: None
    hud = upstream.JarvisUI("face.png")
    window = hud._win
    window.setWindowTitle("JARVIS 8.0 · MARK IX | Voz local (preview)")
    chat = LocalChat()
    signals = Signals()
    busy = threading.Lock()
    cancelled = threading.Event()
    stopping = threading.Event()
    toolbar = QToolBar("Motor local", window)
    toolbar.setMovable(False)
    window.addToolBar(toolbar)
    toolbar.addWidget(QLabel("  Ollama local  "))
    model = QComboBox()
    model.setEditable(True)
    model.addItem(chat.model)
    model.setMaximumWidth(185)
    toolbar.addWidget(model)
    refresh = QPushButton("Detectar modelos")
    toolbar.addWidget(refresh)
    audio_toolbar = QToolBar("Audio local", window)
    audio_toolbar.setMovable(False)
    window.addToolBar(audio_toolbar)
    audio_toolbar.addWidget(QLabel("Micrófono: "))
    input_device = QComboBox()
    input_device.addItem("Predeterminado", None)
    audio_toolbar.addWidget(input_device)
    audio_toolbar.addWidget(QLabel("Salida: "))
    output_device = QComboBox()
    output_device.addItem("Predeterminada", None)
    audio_toolbar.addWidget(output_device)
    continuous = QCheckBox("Conversación continua")
    audio_toolbar.addWidget(continuous)
    continuous_on = threading.Event()
    mic = QPushButton("Hablar")
    toolbar.addWidget(mic)
    voice = QCheckBox("Voz activa")
    voice.setChecked(True)
    toolbar.addWidget(voice)
    stop = QPushButton("Interrumpir")
    toolbar.addWidget(stop)
    reset = QPushButton("Borrar conversación")
    toolbar.addWidget(reset)
    test_voice = QPushButton("Probar voz")
    toolbar.addWidget(test_voice)
    update = QPushButton("Actualizar")
    toolbar.addWidget(update)
    speech = {"enabled": True}
    selected = {"model": chat.model, "input": None, "output": None}
    recognizer = {"engine": None}
    voice.toggled.connect(lambda value: speech.update(enabled=value))
    model.currentTextChanged.connect(lambda value: selected.update(model=value.strip()))
    input_device.currentIndexChanged.connect(lambda _: selected.update(input=input_device.currentData()))
    output_device.currentIndexChanged.connect(lambda _: selected.update(output=output_device.currentData()))

    def finish_ui():
        continuous.blockSignals(True)
        continuous.setChecked(False)
        continuous.blockSignals(False)
        for widget in (mic, model, reset, input_device, output_device, refresh, test_voice):
            widget.setEnabled(True)
    signals.finished.connect(finish_ui)

    def update_models(names):
        previous = selected["model"]
        model.clear()
        model.addItems(names)
        if previous in names:
            model.setCurrentText(previous)
        elif names:
            model.setCurrentIndex(0)
        else:
            model.setEditText(previous)
        hud.write_log("SYS: " + str(len(names)) + " modelos locales detectados.")
    signals.models.connect(update_models)

    def update_devices(inputs, outputs):
        input_device.clear()
        input_device.addItem("Predeterminado", None)
        for label, index in inputs:
            input_device.addItem(label, index)
        output_device.clear()
        output_device.addItem("Predeterminada", None)
        for label, token in outputs:
            output_device.addItem(label, token)
    signals.devices.connect(update_devices)

    def discover():
        try:
            signals.models.emit(installed_models())
        except Exception as exc:
            hud.write_log("ERR: " + str(exc))

    def discover_audio():
        ins, outs = [], []
        try:
            import sounddevice as sd
            ins = [(d["name"], i) for i, d in enumerate(sd.query_devices()) if d["max_input_channels"] > 0]
        except Exception as exc:
            hud.write_log("ERR: No se pudieron enumerar micrófonos: " + str(exc)[:160])
        try:
            import pythoncom
            import win32com.client
            pythoncom.CoInitialize()
            try:
                speaker = win32com.client.Dispatch("SAPI.SpVoice")
                outs = [(t.GetDescription(), t.Id) for t in speaker.GetAudioOutputs()]
            finally:
                pythoncom.CoUninitialize()
        except Exception as exc:
            hud.write_log("ERR: No se pudieron enumerar salidas de voz: " + str(exc)[:160])
        signals.devices.emit(ins, outs)

    def lock_ui():
        for widget in (mic, model, reset, input_device, output_device, refresh, test_voice):
            widget.setEnabled(False)
    refresh.clicked.connect(lambda: threading.Thread(target=discover, daemon=True).start())

    def interrupt():
        continuous_on.clear()
        cancelled.set()
        hud.write_log("SYS: Conversación detenida. El micrófono se cerrará; la petición en curso no se mostrará.")
    stop.clicked.connect(interrupt)
    hud.on_interrupt = interrupt

    def speak(text):
        # Windows SAPI is offline and uses installed system voices only.
        if not speech["enabled"] or cancelled.is_set() or stopping.is_set():
            return
        try:
            import pythoncom
            import win32com.client
            pythoncom.CoInitialize()
            try:
                speaker = win32com.client.Dispatch("SAPI.SpVoice")
                if selected["output"]:
                    for token in speaker.GetAudioOutputs():
                        if token.Id == selected["output"]:
                            speaker.AudioOutput = token
                            break
                speaker.Volume = 100
                speaker.Rate = -1
                for token in speaker.GetVoices():
                    try:
                        languages = token.GetAttribute("Language").split(";")
                        if any((int(lang.strip(), 16) & 0x3ff) == 0x0a for lang in languages if lang.strip()):
                            speaker.Voice = token
                            break
                    except Exception:
                        continue
                hud.write_log("SYS: Voz de Windows: " + speaker.Voice.GetDescription())
                if cancelled.is_set():
                    return
                hud.set_state("SPEAKING")
                speaker.Speak(text, 1)
                while not speaker.WaitUntilDone(100):
                    if cancelled.is_set() or stopping.is_set():
                        speaker.Speak("", 3)
                        break
            finally:
                pythoncom.CoUninitialize()
        except Exception as exc:
            hud.write_log("ERR: Voz de Windows no disponible: " + str(exc)[:180])

    def capture_phrase():
        import sounddevice as sd
        if hud.muted:
            raise RuntimeError("Micrófono silenciado; actívalo antes de hablar.")
        if recognizer["engine"] is None:
            hud.write_log("SYS: Preparando Whisper local; la primera vez puede descargar el modelo.")
            from core.stt import WhisperSTT
            recognizer["engine"] = WhisperSTT("base", "es")
        if cancelled.is_set() or stopping.is_set():
            return ""
        hud.set_state("LISTENING")
        gate = VoiceGate()
        frames = []
        lead = deque(maxlen=8)
        # 40 ms frames, up to 10 seconds waiting and 30 seconds speaking.
        # The stream is CLOSED before transcription or speech synthesis begins.
        with sd.InputStream(samplerate=16000, channels=1, dtype="float32",
                            blocksize=640, device=selected["input"]) as stream:
            while not cancelled.is_set() and not stopping.is_set() and not hud.muted:
                samples, overflow = stream.read(640)
                samples = samples.reshape(-1).copy()
                rms = float(np.sqrt(np.mean(samples * samples)))
                state = gate.feed(rms)
                if state == "timeout":
                    return ""
                if state == "waiting":
                    lead.append(samples)
                elif state == "start":
                    frames.extend(lead)
                    frames.append(samples)
                else:
                    frames.append(samples)
                    if state == "end":
                        break
        if not frames or cancelled.is_set() or stopping.is_set() or hud.muted:
            return ""
        return recognizer["engine"].transcribe(np.concatenate(frames)).strip()

    def answer_turn(text):
        if not text or cancelled.is_set() or stopping.is_set():
            return
        hud.set_state("THINKING")
        answer = chat.ask(text)
        if not cancelled.is_set() and not stopping.is_set():
            hud.write_log("JARVIS: " + answer)
            hud.show_content("Conversación local", answer)
            speak(answer)

    def run(text=None, record=False, loop=False):
        if not busy.acquire(blocking=False):
            hud.write_log("SYS: Hay una solicitud en curso.")
            return
        try:
            if loop and not continuous_on.is_set():
                return
            current_model = selected["model"]
            if not current_model:
                raise ValueError("Selecciona un modelo instalado en Ollama.")
            if chat.model != current_model:
                chat.reset()
                chat.model = current_model
            if record or loop:
                hud.write_log("SYS: Micrófono activo únicamente durante la escucha. Interrumpir lo detiene.")
                while not cancelled.is_set() and not stopping.is_set():
                    phrase = capture_phrase()
                    if phrase:
                        hud.write_log("Tú: " + phrase)
                        answer_turn(phrase)
                    elif hud.muted:
                        break
                    if not loop or not continuous_on.is_set():
                        break
            else:
                answer_turn(text)
        except Exception as exc:
            if not cancelled.is_set():
                hud.write_log("ERR: " + str(exc)[:300])
        finally:
            continuous_on.clear()
            hud.set_state("SLEEPING" if hud.muted else "LISTENING")
            busy.release()
            signals.finished.emit()

    def record():
        if busy.locked():
            return
        cancelled.clear()
        lock_ui()
        threading.Thread(target=run, kwargs={"record": True}, daemon=True).start()

    def toggle_continuous(enabled):
        if not enabled:
            interrupt()
            return
        if busy.locked() or hud.muted:
            continuous.blockSignals(True)
            continuous.setChecked(False)
            continuous.blockSignals(False)
            hud.write_log("SYS: Termina la solicitud anterior y activa el micrófono.")
            return
        cancelled.clear()
        continuous_on.set()
        lock_ui()
        threading.Thread(target=run, kwargs={"loop": True}, daemon=True).start()

    def text_turn(text):
        if busy.locked():
            hud.write_log("SYS: Detén la conversación continua para escribir.")
            return
        cancelled.clear()
        run(text)

    def clear():
        if busy.locked():
            hud.write_log("SYS: Termina la solicitud antes de borrar la conversación.")
            return
        chat.reset()
        hud.write_log("SYS: Contexto local borrado; el registro visible permanece hasta cerrar.")

    def voice_demo():
        if not busy.acquire(blocking=False):
            hud.write_log("SYS: Hay una solicitud en curso.")
            return
        cancelled.clear()
        def demo():
            try:
                speak("A su servicio, señor. El sistema de voz está operativo.")
            finally:
                hud.set_state("SLEEPING" if hud.muted else "LISTENING")
                busy.release()
                signals.finished.emit()
        threading.Thread(target=demo, daemon=True).start()

    def update_app():
        if busy.locked():
            QMessageBox.information(window, "Actualizar", "Termina primero la conversación en curso.")
            return
        if QMessageBox.question(window, "Actualizar JARVIS",
                "Se cerrará JARVIS y se abrirá el actualizador. ¿Continuar?") != QMessageBox.StandardButton.Yes:
            return
        try:
            subprocess.Popen([sys.executable, str(Path(__file__).with_name("ACTUALIZAR_JARVIS.pyw"))],
                             cwd=str(Path(__file__).resolve().parent),
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            hud._app.quit()
        except OSError as exc:
            QMessageBox.warning(window, "Actualizar", str(exc))

    test_voice.clicked.connect(voice_demo)
    update.clicked.connect(update_app)
    mic.clicked.connect(record)
    continuous.toggled.connect(toggle_continuous)
    reset.clicked.connect(clear)
    hud.on_text_command = text_turn
    hud._app.aboutToQuit.connect(stopping.set)
    hud._app.aboutToQuit.connect(cancelled.set)
    hud._app.aboutToQuit.connect(continuous_on.clear)
    threading.Thread(target=discover, daemon=True).start()
    threading.Thread(target=discover_audio, daemon=True).start()
    hud.write_log("SYS: Voz activa. Prueba el sonido o activa conversación continua. La escucha no se inicia sola.")
    hud.set_state("LISTENING")
    hud.root.mainloop()

if __name__ == "__main__":
    main()
