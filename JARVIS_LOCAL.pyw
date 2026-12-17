"""Shadelight MARK IX HUD with a local Ollama text/voice entry point."""
import os
import sys
import subprocess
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
    reset.clicked.connect(clear)
    hud.on_text_command = lambda text: run(text)
    hud._app.aboutToQuit.connect(stopping.set)
    hud.write_log("SYS: Voz activada. Pulsa Probar voz para comprobar el sonido sin Ollama. Micrófono bajo demanda.")
    hud.set_state("LISTENING")
    hud.root.mainloop()

if __name__ == "__main__":
    main()
