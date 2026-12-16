"""Run from the root with python tests/production31.py. Requires Pillow and FFmpeg."""
from pathlib import Path
import tempfile
import json
import subprocess as sp
import unittest
import xml.etree.ElementTree as ET
import sys

skills = Path('.agents/skills')
chart = skills/'infographic-design/scripts/bars.py'
audit = skills/'production-audit/scripts/audit.py'


class Production(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def invoke_chart(self, **args):
        data = dict(title="До & после",unit="%",source="Тест <1>",rows=[["А",20],["Б",25]])
        data.update(args)
        source = self.root/'in.json'
        source.write_text(json.dumps(data))
        return sp.run([sys.executable,chart,source,self.root/'out.svg'],capture_output=True)

    def test_scale_and_labels(self):
        self.invoke_chart().check_returncode()
        doc = ET.parse(self.root/'out.svg')
        self.assertEqual(doc.find('{*}title').text,'До & после')
        widths = [float(doc.find(f'.//*[@id="bar-{i}"]').attrib['width']) for i in range(2)]
        self.assertEqual(widths,[188,235])
        self.assertNotEqual(self.invoke_chart().returncode,0)

    def test_bad_data(self):
        for args in [dict(rows=[["A",0],["A",1]]),dict(rows=[["A",-1],["B",3]]),
                     dict(rows=[["A",101],["B",3]]),dict(highlight=2),dict(title='W'*250)]:
            with self.subTest(args=args):
                self.assertNotEqual(self.invoke_chart(**args).returncode,0)
                self.assertFalse((self.root/'out.svg').exists())

    def test_silent_video(self):
        file = self.root/'sample.mp4'
        sp.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=128x72:r=25:d=1',
                '-an','-c:v','libx264',file],check=True)
        def run(*opts):
            r=sp.run([sys.executable,audit,file,*opts],capture_output=True)
            data=json.loads(r.stdout)
            self.assertEqual(bool(r.returncode),bool(data['errors']))
            return data
        self.assertTrue(run('--audio','absent','--fps','25','--size','128x72','--duration','1')['decoded'])
        self.assertEqual(run('--audio','required','--fps','30','--size','100x100','--duration','2')['errors'],
                         ['size','fps','duration','audio'])
        file.write_bytes(b'broken file')
        self.assertTrue(run()['errors'])

    def test_entry_points(self):
        flow = (skills/'production-manager/SKILL.md').read_text()
        for name in ['video-editor','motion-director','infographic-design','motion-qa','production-audit']:
            self.assertIn(name,flow)
            self.assertIn(name,Path('AGENTS.md').read_text())
            self.assertIn(name,Path('PROJECT-INSTRUCTIONS.md').read_text())
        self.assertIn('Дождись явного «ок»',(skills/'motion-director/SKILL.md').read_text())


if __name__ == '__main__':
    unittest.main()
