"""Install playwright and Chromium; run python -m unittest -v test_browser."""
import os,shutil,subprocess,sys,time,unittest,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
class BrowserTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.server=subprocess.Popen([sys.executable,'server.py','--port','8765'],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  for _ in range(100):
   try:urllib.request.urlopen('http://127.0.0.1:8765');break
   except OSError:time.sleep(.1)
  cls.p=sync_playwright().start();exe=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium')
  cls.browser=cls.p.chromium.launch(**({'executable_path':exe} if exe else {}),headless=True)
 @classmethod
 def tearDownClass(cls):
  cls.browser.close();cls.p.stop();cls.server.terminate();cls.server.wait(timeout=10)
 def setUp(self):
  self.page=self.browser.new_page(viewport={'width':1440,'height':1000});self.errors=[]
  self.page.on('pageerror',lambda e:self.errors.append(str(e)));self.page.goto('http://127.0.0.1:8765')
 def tearDown(self):
  self.page.close();self.assertEqual(self.errors,[])
 def test_manual(self):
  p=self.page;p.locator('#tab-manual').click();p.wait_for_function('!uiBusy');p.locator('#intakePlace').fill('Medical assistance <test>');p.locator('#intakeDescription').fill('Two people injured');p.locator('#intakeType').select_option('medical')
  p.get_by_role('button',name='Create incident',exact=True).click();p.wait_for_function('!uiBusy');self.assertEqual(p.locator('#statIncidents').inner_text(),'1')
  p.get_by_role('button',name='View incident',exact=True).click();p.wait_for_function('!uiBusy');self.assertIn('Medical assistance <test>',p.locator('#sec-incidents').inner_text())
  p.get_by_role('button',name='Verify evidence').click();p.wait_for_function('!uiBusy');p.get_by_role('button',name='Recommend & Dispatch Resource').click();p.wait_for_function('!uiBusy')
  self.assertEqual(p.evaluate('sim.assignments.length'),1);self.assertEqual(p.locator('#statDispatched').inner_text(),'1')
 def test_satellite(self):
  p=self.page;p.locator('#tab-satellite').click();p.wait_for_function('!uiBusy')
  def wait():p.wait_for_function('!document.getElementById("analyseSample").disabled',timeout=60000)
  p.locator('#analyseSample').click();p.wait_for_function('!uiBusy');wait();self.assertEqual(p.locator('#statIncidents').inner_text(),'5');self.assertEqual(p.locator('#satelliteResult img').count(),3)
  self.assertTrue(p.evaluate('sim.incidents.every(i=>!i.verified)'));self.assertEqual(p.evaluate('layerDetections.getLayers()[0].getLayers().length'),5)
  p.locator('#analyseSample').click();p.wait_for_function('!uiBusy');wait();self.assertEqual(p.locator('#statIncidents').inner_text(),'5');self.assertIn('no duplicates',p.locator('#satelliteStatus').inner_text())
  p.locator('#satelliteFile').set_input_files({'name':'broken.zip','mimeType':'application/zip','buffer':b'invalid'});p.locator('#analyseUpload').click();p.wait_for_function('!uiBusy');wait()
  self.assertIn('Analysis failed',p.locator('#satelliteStatus').inner_text());self.assertTrue(p.evaluate('analysis===null'));self.assertEqual(p.locator('#statIncidents').inner_text(),'5')
  p.locator('#btnReset').click();p.wait_for_function('!uiBusy');p.locator('#satelliteFile').set_input_files(str(ROOT/'satellite-tests/02-river-crop.zip'));p.locator('#analyseUpload').click();p.wait_for_function('!uiBusy');wait();self.assertEqual(p.locator('#statIncidents').inner_text(),'3')
 def test_rerouting(self):
  p=self.page;p.locator('#tab-reroute').click();p.wait_for_function('!uiBusy');p.get_by_role('button',name='Start rerouting demo',exact=True).click();p.wait_for_function('!uiBusy');p.evaluate('sim.paused=true')
  before=p.evaluate('({path:[...sim.assignments[0].route.path],lat:sim.resources.at(-1).lat,lon:sim.resources.at(-1).lon})')
  p.get_by_role('button',name='Block road ahead',exact=True).click();p.wait_for_function('!uiBusy')
  after=p.evaluate('({path:sim.assignments[0].route.path,lat:sim.resources.at(-1).lat,lon:sim.resources.at(-1).lon,closed:routeEdges(sim.assignments[0].route.path).some(e=>sim.blockedSegs.includes(e.seg))})')
  self.assertNotEqual(before['path'],after['path']);self.assertFalse(after['closed']);self.assertEqual(before['lat'],after['lat']);self.assertEqual(before['lon'],after['lon'])
  p.evaluate('sim.blockedSegs=EDGES.map(e=>e.seg);recalculate()');self.assertEqual(p.evaluate('sim.assignments[0].status'),'held');self.assertEqual(p.evaluate('unitTimers.size'),0)
  p.evaluate('sim.blockedSegs=[];recalculate()');self.assertEqual(p.evaluate('sim.assignments[0].status'),'dispatched')
  p.evaluate("el('speedSlider').max=100000;el('speedSlider').value=100000;sim.paused=false")
  p.wait_for_function("sim.assignments[0].status==='on_scene'",timeout=10000);self.assertEqual(p.evaluate('unitTimers.size'),0)
  p.evaluate('recalculate()');self.assertEqual(p.evaluate('sim.assignments[0].status'),'on_scene')
  p.evaluate('completeIncident(sim.incidents[0].id)');self.assertEqual(p.evaluate('sim.resources.at(-1).status'),'available')
  p.locator('#btnReset').click();p.wait_for_function('!uiBusy');p.wait_for_timeout(300);self.assertEqual(p.locator('#statIncidents').inner_text(),'0');self.assertEqual(p.evaluate('unitTimers.size'),0)
 def test_unreachable_from_road_node(self):
  p=self.page;p.evaluate('sim.paused=true;startRerouteDemo()')
  p.evaluate('sim.blockedSegs=EDGES.map(e=>e.seg);recalculate()')
  self.assertEqual(p.evaluate('sim.assignments[0].status'),'held')
  self.assertIn('No accessible route',p.evaluate('sim.assignments[0].holdReason'))
  self.assertEqual(p.evaluate('unitTimers.size'),0)
  p.evaluate('sim.blockedSegs=[];recalculate()')
  self.assertEqual(p.evaluate('sim.assignments[0].status'),'dispatched')
 def test_reset_ignores_inflight_analysis(self):
  p=self.page;p.locator('#tab-satellite').click();p.wait_for_function('!uiBusy')
  p.evaluate("window.realFetch=fetch;window.finishAnalysis=null;window.fetch=(...args)=>new Promise(resolve=>{window.finishAnalysis=()=>realFetch(...args).then(resolve)});void analyseSatellite(true)")
  p.locator('#btnReset').click();p.wait_for_function('!uiBusy')
  p.evaluate('window.finishAnalysis();window.fetch=window.realFetch')
  p.wait_for_timeout(1500)
  self.assertEqual(p.locator('#statIncidents').inner_text(),'0')
  self.assertTrue(p.evaluate('analysis===null'))
  self.assertEqual(p.locator('#satelliteResult').inner_text(),'')
 def test_walkthrough(self):
  p=self.page
  for _ in range(6):p.locator('#btnNext').click();p.wait_for_function('!uiBusy')
  p.wait_for_function('!uiBusy');self.assertEqual(p.evaluate('sim.stage'),6)
  self.assertTrue(p.locator('#btnNext').is_disabled())
  p.evaluate("el('speedSlider').max=100000;el('speedSlider').value=100000")
  p.wait_for_function('!nextGate()',timeout=10000)
  p.locator('#btnNext').click();p.wait_for_function('!uiBusy');p.locator('#btnNext').click();p.wait_for_function('!uiBusy');p.wait_for_function('!uiBusy')
  self.assertEqual(p.locator('#statIncidents').inner_text(),'4');self.assertTrue(p.locator('#btnNext').is_disabled())
  self.assertTrue(p.evaluate("sim.assignments.every(a=>a.status!=='completed'||sim.incidents.find(i=>i.id===a.incidentId).status==='resolved')"))
if __name__=='__main__':unittest.main()
