"""Shadelight MARK IX HUD with a local Ollama text/voice entry point."""
import os
import threading
from pathlib import Path
import numpy as np
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QToolBar, QLabel, QLineEdit, QPushButton, QCheckBox, QMessageBox
import ui as upstream
from core.local_chat import LocalChat

class Signals(QObject):
    finished = pyqtSignal()

def main():
    os.chdir(Path(__file__).resolve().parent)
    # Only this entry point skips the cloud setup and global cloud-capable dictation.
    upstream.MainWindow._check_config = lambda self: True
    upstream.MainWindow._init_dictado = lambda self, cfg: None
    hud = upstream.JarvisUI("face.png")
    window = hud._win
    window.setWindowTitle("JARVIS — MARK IX | Local (experimental)")
    chat = LocalChat()
    signals = Signals()
    busy = threading.Lock()
    cancelled = threading.Event()
    stopping = threading.Event()
    toolbar = QToolBar("Motor local", window)
    toolbar.setMovable(False)
    window.addToolBar(toolbar)
    toolbar.addWidget(QLabel("  Ollama local  "))
    model = QLineEdit(chat.model)
    model.setMaximumWidth(185)
    toolbar.addWidget(model)
    mic = QPushButton("Hablar (6 s)")
    toolbar.addWidget(mic)
    voice = QCheckBox("Leer respuestas")
    toolbar.addWidget(voice)
    stop = QPushButton("Interrumpir")
    toolbar.addWidget(stop)
    reset = QPushButton("Borrar conversación")
    toolbar.addWidget(reset)
    speech = {"enabled": False}
    selected = {"model": chat.model}
    recognizer = {"engine": None}
    voice.toggled.connect(lambda value: speech.update(enabled=value))
    model.textChanged.connect(lambda value: selected.update(model=value.strip()))
    signals.finished.connect(lambda: (mic.setEnabled(True), model.setEnabled(True), reset.setEnabled(True)))

    def interrupt():
        cancelled.set()
        hud.write_log("SYS: Interrupción solicitada. La petición en curso terminará sin mostrar su respuesta.")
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
                for token in speaker.GetVoices():
                    if any(lang.strip().lower().endswith("0a") or lang.strip().lower().endswith("0a;")
                           for lang in token.GetAttribute("Language").split(";")):
                        speaker.Voice = token
                        break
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

    def run(text=None, record=False):
        if not busy.acquire(blocking=False):
            hud.write_log("SYS: Espera a que termine la solicitud anterior.")
            return
        cancelled.clear()
        try:
            current_model = selected["model"]
            if not current_model:
                raise ValueError("Escribe el nombre de un modelo instalado en Ollama.")
            if chat.model != current_model:
                chat.reset()
                chat.model = current_model
            if record:
                if hud.muted:
                    raise RuntimeError("Micrófono silenciado; actívalo antes de hablar.")
                import sounddevice as sd
                if recognizer["engine"] is None:
                    hud.write_log("SYS: Preparando Whisper local; la primera vez puede descargar el modelo.")
                    from core.stt import WhisperSTT
                    recognizer["engine"] = WhisperSTT("base", "es")
                if cancelled.is_set():
                    return
                hud.set_state("LISTENING")
                hud.write_log("SYS: Grabando durante 6 segundos.")
                audio = sd.rec(16000 * 6, samplerate=16000, channels=1, dtype="float32")
                sd.wait()
                if cancelled.is_set() or hud.muted:
                    return
                text = recognizer["engine"].transcribe(np.asarray(audio).reshape(-1))
                if not text.strip():
                    hud.write_log("SYS: No se detectó una frase.")
                    return
                hud.write_log("Tú: " + text)
            if cancelled.is_set():
                return
            hud.set_state("THINKING")
            answer = chat.ask(text or "")
            if not cancelled.is_set() and not stopping.is_set():
                hud.write_log("JARVIS: " + answer)
                hud.show_content("Conversación local", answer)
                speak(answer)
        except Exception as exc:
            if not cancelled.is_set():
                hud.write_log("ERR: " + str(exc)[:300])
        finally:
            hud.set_state("SLEEPING" if hud.muted else "LISTENING")
            busy.release()
            signals.finished.emit()

    def record():
        if busy.locked():
            return
        mic.setEnabled(False)
        model.setEnabled(False)
        reset.setEnabled(False)
        threading.Thread(target=run, kwargs={"record": True}, daemon=True).start()

    def clear():
        if busy.locked():
            hud.write_log("SYS: Termina la solicitud antes de borrar la conversación.")
            return
        chat.reset()
        hud.write_log("SYS: Contexto local borrado; el registro visible permanece hasta cerrar.")

    mic.clicked.connect(record)
    reset.clicked.connect(clear)
    hud.on_text_command = lambda text: run(text)
    hud._app.aboutToQuit.connect(stopping.set)
    hud.write_log("SYS: Modo local experimental. No se usa Gemini. El micrófono solo se graba al pulsar Hablar.")
    hud.set_state("LISTENING")
    hud.root.mainloop()

if __name__ == "__main__":
    main()
