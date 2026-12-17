import unittest
from core.local_chat import LocalChat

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

if __name__ == "__main__":
    unittest.main()
