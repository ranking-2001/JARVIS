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

class Integration(unittest.TestCase):
    def test_explicit(self):
        from core.local_chat import parse_user_action,action_description
        cmd=parse_user_action('Recuérdame de lunes a viernes a las 10:15 estudiar')
        self.assertEqual(cmd['weekdays'],list(range(5)))
        self.assertIn('viernes',action_description(cmd))
        self.assertEqual(parse_user_action('sube el volumen')['operation'],'volume_up')
        self.assertEqual(parse_user_action('minimiza vs code')['kind'],'window')
    def test_preferences(self):
        from core.local_chat import LocalStore
        fake=Mock()
        fake.notes.return_value=[('1','Corrección idioma: español'),('2','Preferencia idioma: inglés')]
        text=LocalStore.with_preferences(fake,'Preferencia idioma: inglés\nEstudiar')
        self.assertIn('español',text)
        self.assertNotIn('inglés',text)
    def test_repeated_evidence(self):
        from core.local_chat import evidence_report
        sources=[dict(id=i,title='Texto',url='https://example.org',text='uno dos tres cuatro') for i in [1,2]]
        report=evidence_report('tema',sources,[dict(claim='cuatro',quote='uno dos tres cuatro',source=1)])
        self.assertIn('Cita repetida',report)

class ScreenCrop(unittest.TestCase):
    def test_reverse_and_scale(self):
        from core.local_chat import screen_crop_bounds
        self.assertEqual(screen_crop_bounds((300,150),(100,50),(400,200),(1600,800)),(400,200,800,400))
    def test_clamp_and_invalid(self):
        from core.local_chat import screen_crop_bounds
        self.assertEqual(screen_crop_bounds((-30,-10),(450,120),(400,200),(1600,800)),(0,0,1600,480))
        self.assertIsNone(screen_crop_bounds((2,2),(4,5),(400,200),(1600,800)))
        self.assertIsNone(screen_crop_bounds((2,2),(30,40),(0,200),(1600,800)))
    def test_rounding(self):
        from core.local_chat import screen_crop_bounds
        self.assertEqual(screen_crop_bounds((1,1),(29,29),(30,30),(101,101)),(3,3,95,95))

class Reactor(unittest.TestCase):
    def test_render_and_cache(self):
        try:
            from PyQt6.QtGui import QImage, QPainter
            from core.reactor_pro import draw
        except ModuleNotFoundError as e:
            if e.name == 'PyQt6':
                self.skipTest("PyQt6 absent; Windows CI exercises this test")
            raise
        from types import SimpleNamespace
        hud=SimpleNamespace(audio_level=.5,state="THINKING",muted=False)
        image=QImage(320,320,QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(0)
        painter=QPainter(image)
        try:
            before=painter.transform()
            draw(hud,painter,160,160,120)
            self.assertEqual(before,painter.transform())
        finally:
            painter.end()
        self.assertGreater(image.pixelColor(160,160).alpha(),0)
        plate=hud._pro_plate
        hud.muted=True
        painter=QPainter(image)
        try:
            draw(hud,painter,160,160,120)
        finally:
            painter.end()
        self.assertIs(hud._pro_plate,plate)
