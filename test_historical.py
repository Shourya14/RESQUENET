"""Historical event provenance, model, and browser integration regressions."""
import json,hashlib,tempfile,unittest
from pathlib import Path
from imagery_model import analyze,load_package
from test_browser import BrowserTests
ROOT=Path(__file__).resolve().parent
class HistoricalDataTests(unittest.TestCase):
 def test_packages_and_geographic_bounds(self):
  catalog=json.loads((ROOT/'historical-data/catalog.json').read_text())
  expected={'PLK-FLOOD-2021-09':4,'PLK-RAMBANG-2021-11':0}
  for e in catalog['events']:
   with self.subTest(event=e['id']),tempfile.TemporaryDirectory() as folder:
    raw=(ROOT/'historical-data'/e['package']).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),e['sha256'])
    m,b,a=load_package(raw);self.assertFalse(m['simulated']);self.assertTrue(m['documentedEvent']['historical'])
    r=analyze(raw,folder);self.assertEqual(len(r['detections']),expected[e['id']])
    for d in r['detections']:
     self.assertTrue(113.910<=d['lon']<=113.941);self.assertTrue(-2.218<=d['lat']<=-2.190)
    if not expected[e['id']]:self.assertEqual(r['status'],'insufficient_clear_pixels')
class HistoricalBrowserTests(BrowserTests):
 # Reuse browser lifecycle; inherited original acceptance tests also run.
 def test_documented_report_and_image_attachment(self):
  p=self.page;p.locator('#tab-historical').click();p.wait_for_function('historicalCatalog.length===2')
  p.get_by_role('button',name='Add documented incident',exact=True).first.click()
  self.assertEqual(p.locator('#statIncidents').inner_text(),'1')
  p.get_by_role('button',name='Add documented incident',exact=True).first.click();self.assertEqual(p.locator('#statIncidents').inner_text(),'1')
  p.get_by_role('button',name='Analyse satellite pair',exact=True).first.click()
  p.wait_for_function('!el("analyseSample").disabled',timeout=60000)
  self.assertEqual(p.locator('#statIncidents').inner_text(),'1')
  self.assertEqual(p.evaluate('sim.incidents[0].imageAnalysis.detections.length'),4)
  self.assertTrue(p.evaluate('sim.incidents[0].historical'));self.assertFalse(p.evaluate('sim.incidents[0].verified'))
  p.locator('#tab-historical').click();p.get_by_role('button',name='Analyse satellite pair',exact=True).nth(1).click()
  p.wait_for_function('!el("analyseSample").disabled',timeout=60000)
  self.assertEqual(p.locator('#statIncidents').inner_text(),'2');self.assertFalse(p.evaluate('sim.incidents[1].imageEvidence'))
  self.assertEqual(p.evaluate('sim.incidents[1].imageAnalysis.status'),'insufficient_clear_pixels')
  self.assertIn('Cloud/coverage limits',p.locator('#satelliteStatus').inner_text())
 def test_known_upload_imports_one_historical_event(self):
  p=self.page;p.locator('#tab-satellite').click();p.wait_for_function('historicalCatalog.length===2')
  p.locator('#satelliteFile').set_input_files(str(ROOT/'historical-data/plk-flood-2021-09.zip'));p.locator('#analyseUpload').click()
  p.wait_for_function('!el("analyseSample").disabled',timeout=60000)
  self.assertEqual(p.locator('#statIncidents').inner_text(),'1');self.assertEqual(p.evaluate('sim.incidents[0].sourceEventId'),'PLK-FLOOD-2021-09')
if __name__=='__main__':unittest.main()
