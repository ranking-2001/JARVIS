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

class Audio(unittest.TestCase):
    def test_echo(self):
        import numpy as np
        from core.runtime10 import EchoFilter
        f=EchoFilter()
        rng=np.random.default_rng(42)
        signal=rng.normal(0,.1,4096).astype('f')
        voice=rng.normal(0,.02,640).astype('f')
        f.play(signal,16000)
        mixed=signal[401:1041]*.6+voice
        residual=f.clean(mixed)
        self.assertLess(np.linalg.norm(residual-voice),.1*np.linalg.norm(voice))
        self.assertIs(f.clean(voice),voice)
        f.reset()
        self.assertIs(f.clean(mixed),mixed)
    def test_silence(self):
        import numpy as np
        from core.runtime10 import speech_positions
        self.assertEqual(speech_positions(np.array([1.,1.,0.,0.,1.,1.]),2),[0,None,.5])
