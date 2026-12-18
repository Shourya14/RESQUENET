"""Priority dispatch across every supported incident and resource category."""
import unittest
import test_browser

class FleetPriorityTests(unittest.TestCase):
 setUpClass=classmethod(test_browser.BrowserTests.setUpClass.__func__)
 tearDownClass=classmethod(test_browser.BrowserTests.tearDownClass.__func__)
 setUp=test_browser.BrowserTests.setUp
 tearDown=test_browser.BrowserTests.tearDown

 def prepare(self,category):
  self.page.evaluate('''category=>{
   resetSim();sim.paused=true;
   const unit=structuredClone(BASE_RESOURCES.find(r=>resourceCompatible({type:category},r)));
   unit.lat=NODES[0].lat;unit.lon=NODES[0].lon;sim.resources=[unit];
   window.addRequest=(id,type,severity)=>{
    const n=NODES[nearestNode(id==='LOW'?-2.2039:-2.2095,id==='LOW'?113.929:113.936)];
    const i={id,title:id,type,lat:n.lat,lon:n.lon,severity,people:20,sources:1,verified:true,evidence:[],status:'unassigned',assignedResource:null};
    sim.incidents.push(i);return dispatchInc(id);
   };
  }''',category)

 def test_redirect_and_serve_queue_for_every_category(self):
  p=self.page
  for category in ['wildfire','burn_scar','medical','flood','rescue']:
   with self.subTest(category=category):
    self.prepare(category)
    p.evaluate("type=>addRequest('LOW',type,1)",category)
    p.evaluate('''() => {const a=sim.assignments[0],r=sim.resources[0],u=NODES[a.route.path[0]],v=NODES[a.route.path[1]];a.progress=.4;r.lat=u.lat+(v.lat-u.lat)*.4;r.lon=u.lon+(v.lon-u.lon)*.4;}''')
    point=p.evaluate('[sim.resources[0].lat,sim.resources[0].lon]')
    p.evaluate("type=>addRequest('HIGH',type,5)",category)
    self.assertEqual(p.evaluate('sim.assignments[0].status'),'redirected')
    self.assertEqual(p.evaluate('[sim.resources[0].lat,sim.resources[0].lon]'),point)
    self.assertEqual(p.evaluate('sim.assignments.at(-1).incidentId'),'HIGH')
    self.assertEqual(p.evaluate('unitTimers.size'),1)
    p.evaluate("el('speedSlider').max=100000;el('speedSlider').value=100000;sim.paused=false")
    p.wait_for_function("sim.incidents[1].status==='on_scene'")
    p.evaluate("sim.paused=true;completeIncident('HIGH')")
    self.assertEqual(p.evaluate('sim.assignments.at(-1).incidentId'),'LOW')
    p.evaluate('sim.paused=false')
    p.wait_for_function("sim.incidents[0].status==='on_scene'")
    self.assertEqual(p.evaluate('unitTimers.size'),0)

 def test_incompatible_higher_incident_does_not_take_unit(self):
  for first,second in [('wildfire','medical'),('medical','flood'),('rescue','wildfire')]:
   with self.subTest(first=first,second=second):
    self.prepare(first)
    self.page.evaluate("type=>addRequest('LOW',type,1)",first)
    self.page.evaluate("type=>addRequest('HIGH',type,5)",second)
    self.assertEqual(self.page.evaluate('sim.assignments.length'),1)
    self.assertEqual(self.page.evaluate('sim.incidents[0].status'),'assigned')
    self.assertEqual(self.page.evaluate('sim.incidents[1].status'),'unassigned')

 def test_compatible_different_incidents_share_priority_queue(self):
  for first,second in [('wildfire','burn_scar'),('flood','rescue'),('rescue','flood')]:
   with self.subTest(first=first,second=second):
    self.prepare(first)
    self.page.evaluate("type=>addRequest('LOW',type,1)",first)
    self.page.evaluate("type=>addRequest('HIGH',type,5)",second)
    self.assertEqual(self.page.evaluate('sim.assignments[0].status'),'redirected')
    self.assertEqual(self.page.evaluate('sim.assignments.at(-1).incidentId'),'HIGH')
