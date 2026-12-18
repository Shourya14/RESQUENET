import tempfile,unittest
from pathlib import Path
from imagery_model import infer,analyze,load_package
ROOT=Path(__file__).resolve().parent
class ImageryTests(unittest.TestCase):
 def test_real_packages(self):
  for name,expected in [('01-full-scene',5),('02-river-crop',3),('03-vegetation-crop',1)]:
   with self.subTest(name=name),tempfile.TemporaryDirectory() as folder:
    r=analyze((ROOT/'satellite-tests'/(name+'.zip')).read_bytes(),folder)
    self.assertFalse(r['manifest']['simulated']);self.assertEqual(len(r['detections']),expected)
    self.assertTrue((Path(folder)/'detections.geojson').exists())
    self.assertTrue(all(d['verification']=='unverified' for d in r['detections']))
 def test_no_change(self):
  _,b,_=load_package((ROOT/'satellite-sample.zip').read_bytes())
  self.assertEqual(infer(b['pixels'],b['pixels'])['totalRegions'],0)
 def test_clouds_excluded(self):
  _,b,a=load_package((ROOT/'satellite-sample.zip').read_bytes());b['pixels'][6]=9;a['pixels'][6]=9
  r=infer(b['pixels'],a['pixels']);self.assertFalse(r['valid'].any());self.assertEqual(r['totalRegions'],0)
 def test_invalid_zip(self):
  with self.assertRaises(ValueError):load_package(b'not a satellite package')
if __name__=='__main__':unittest.main()
