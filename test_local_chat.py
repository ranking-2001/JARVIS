import unittest
from core.local_chat import LocalChat, VoiceGate, LocalStore, read_document
import tempfile
from pathlib import Path

class LocalTests(unittest.TestCase):
    def test_context_and_model(self):
        calls = []
        def fake(payload):
            calls.append(payload)
            return {"message": {"content": "Respuesta local"}}
        chat = LocalChat("modelo-prueba", request=fake)
        self.assertEqual(chat.ask("Hola"), "Respuesta local")
        chat.ask("Otra pregunta")
        self.assertEqual(calls[-1]["model"], "modelo-prueba")
        self.assertFalse(calls[-1]["stream"])
        self.assertEqual(calls[-1]["messages"][1]["content"], "Hola")
        chat.reset()
        self.assertEqual(chat.history, [])

    def test_cancel_no_history(self):
        chat = LocalChat(request=lambda _: {"message":{"content":"ok"}})
        with self.assertRaises(RuntimeError):
            chat.ask("Hola", cancelled=lambda: True)
        self.assertEqual(chat.history, [])

    def test_empty(self):
        chat = LocalChat(request=lambda _: self.fail("no request"))
        self.assertEqual(chat.ask("  "), "")

    def test_error_no_history(self):
        chat = LocalChat(request=lambda _: {})
        with self.assertRaises(RuntimeError):
            chat.ask("Hola")
        self.assertEqual(chat.history, [])

    def test_bounded_context(self):
        chat = LocalChat(request=lambda _: {"message": {"content": "ok"}})
        for i in range(12):
            chat.ask(str(i))
        self.assertEqual(len(chat.history), 8)

class VoiceGateTests(unittest.TestCase):
    def test_silence_timeout(self):
        gate = VoiceGate(wait_frames=3)
        self.assertEqual([gate.feed(0) for _ in range(3)], ["waiting", "waiting", "timeout"])

    def test_speech_and_end(self):
        gate = VoiceGate(start_frames=2, silence_frames=3)
        self.assertEqual(gate.feed(.1), "waiting")
        self.assertEqual(gate.feed(.1), "start")
        self.assertEqual(gate.feed(.1), "speech")
        self.assertEqual([gate.feed(0) for _ in range(3)], ["speech", "speech", "end"])

    def test_cloud_refused(self):
        chat = LocalChat("model:cloud", request=lambda _: self.fail("network call"))
        with self.assertRaises(ValueError):
            chat.ask("Hola")

class StoreTests(unittest.TestCase):
    def test_memory_and_reminders(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = LocalStore(Path(tmp)/"data.db", lambda s:s.encode(), lambda b:b.decode())
            ident = store.remember("nota")
            self.assertEqual(store.notes(), [(ident,"nota")])
            self.assertTrue(store.forget(ident))
            self.assertEqual(store.notes(), [])
            rid = store.schedule("estudiar", 1)
            self.assertEqual(store.due(now=0), [])
            self.assertEqual(store.due(now=10**12), [(rid,"estudiar")])
            self.assertEqual(store.due(now=10**12), [])
    def test_document(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"test.txt"
            p.write_text("hola", encoding="utf-8")
            self.assertEqual(read_document(p),"hola")
            with self.assertRaises(ValueError):
                read_document(Path(tmp)/"program.exe")
    def test_context_and_image_not_persisted(self):
        calls=[]
        def fake(payload):
            calls.append(payload)
            return {"message":{"content":"ok"}}
        chat=LocalChat(request=fake)
        chat.ask("describe",context="nota",images=["abc"])
        self.assertIn("nota",calls[-1]["messages"][0]["content"])
        self.assertEqual(calls[-1]["messages"][-1]["images"],["abc"])
        self.assertNotIn("images",chat.history[0])

if __name__ == "__main__":
    unittest.main()
