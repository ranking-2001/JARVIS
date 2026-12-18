import unittest
from unittest.mock import Mock
from core.runtime10 import candidates, respond, audit

class Routing(unittest.TestCase):
    def test_budget(self):
        names=['q:1.5b','q:3b','q:7b','q:14b','q:3b-cloud','embed:3b']
        self.assertEqual(candidates(names,'analiza',8),['q:7b','q:3b'])
        self.assertEqual(candidates(names,'hola',5),['q:1.5b','q:3b'])
        self.assertFalse(candidates(names,'analiza',2))
        self.assertEqual(candidates(names,'explica',10,True),['q:3b'])
    def test_retry(self):
        chat=Mock(model='manual')
        chat.ask.side_effect=[OSError(),'bien']
        self.assertEqual(respond(chat,['a','b'],'q','',print,lambda:False,Mock()),'bien')
        self.assertEqual(chat.model,'manual')
    def test_no_mix(self):
        def fail(*a,on_chunk,**kw):
            on_chunk('partial')
            raise RuntimeError()
        chat=Mock(model='q')
        chat.ask.side_effect=fail
        with self.assertRaises(RuntimeError): respond(chat,['a','b'],'q','',Mock(),lambda:False,Mock())
        self.assertEqual(chat.ask.call_count,1)
    def test_audit(self):
        self.assertNotEqual(audit('voz','a'),audit('voz','b'))
        with self.assertRaises(ValueError):audit('modo','\u202etext')
