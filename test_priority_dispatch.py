"""One compatible unit, competing incidents, real C ranking and routing."""
import unittest
import test_browser

class PriorityDispatchTests(unittest.TestCase):
 setUpClass=classmethod(test_browser.BrowserTests.setUpClass.__func__)
 tearDownClass=classmethod(test_browser.BrowserTests.tearDownClass.__func__)
 tearDown=test_browser.BrowserTests.tearDown
 def setUp(self):
  test_browser.BrowserTests.setUp(self)
  self.page.evaluate('''() => {
   sim.paused=true;
   const boat=structuredClone(BASE_RESOURCES.find(r=>r.type==='rescue_team'));
   boat.lat=NODES[0].lat;boat.lon=NODES[0].lon;sim.resources=[boat];
   window.addFlood=(id,severity,people=5)=>{
    const n=NODES[nearestNode(id==='LOW'?-2.2039:-2.2095,id==='LOW'?113.929:113.936)];
    const i={id,title:id,type:'flood',lat:n.lat,lon:n.lon,severity,people,sources:1,verified:true,evidence:[],status:'unassigned',assignedResource:null};
    sim.incidents.push(i);return i;
   };
  }''')

 def test_higher_priority_redirects_mid_edge_without_teleport(self):
  p=self.page
  p.evaluate("addFlood('LOW',1);dispatchInc('LOW')")
  point=p.evaluate('''() => {const a=sim.assignments[0],r=sim.resources[0];a.progress=.4;
   const u=NODES[a.route.path[0]],v=NODES[a.route.path[1]];
   r.lat=u.lat+(v.lat-u.lat)*.4;r.lon=u.lon+(v.lon-u.lon)*.4;
   return [r.lat,r.lon];}''')
  p.evaluate("addFlood('HIGH',5,100);dispatchInc('HIGH')")
  self.assertEqual(p.evaluate('sim.assignments[0].status'),'redirected')
  self.assertEqual(p.evaluate('sim.resources.map(r=>[r.lat,r.lon])[0]'),point)
  self.assertEqual(p.evaluate('sim.assignments.at(-1).progress'),.4)
  self.assertEqual(p.evaluate('sim.assignments.at(-1).incidentId'),'HIGH')
  self.assertEqual(p.evaluate('sim.incidents[0].assignedResource'),None)
  self.assertTrue(p.evaluate('sim.incidents[0].dispatchRequested'))
  self.assertEqual(p.evaluate('unitTimers.size'),1)
  self.assertEqual(p.evaluate('sim.assignments.filter(activeAssignment).length'),1)
  self.assertFalse(p.evaluate('routeEdges(sim.assignments.at(-1).route.path).some(e=>sim.blockedSegs.includes(e.seg))'))
  p.evaluate("el('speedSlider').max=100000;el('speedSlider').value=100000;sim.paused=false")
  p.wait_for_function("sim.incidents.find(i=>i.id==='HIGH').status==='on_scene'")
  p.evaluate("sim.paused=true;completeIncident('HIGH')")
  self.assertEqual(p.evaluate('sim.assignments.at(-1).incidentId'),'LOW')
  self.assertEqual(p.evaluate('sim.incidents[0].status'),'assigned')
  self.assertEqual(p.evaluate('unitTimers.size'),1)
  p.evaluate('sim.paused=false')
  p.wait_for_function("sim.incidents[0].status==='on_scene'")
  self.assertEqual(p.evaluate('unitTimers.size'),0)

 def test_equal_or_lower_priority_does_not_interrupt(self):
  p=self.page;p.evaluate("addFlood('FIRST',4);dispatchInc('FIRST');addFlood('TIE',4);dispatchInc('TIE');addFlood('LOW',1);dispatchInc('LOW')")
  self.assertEqual(p.evaluate('sim.assignments.length'),1)
  self.assertEqual(p.evaluate('sim.assignments[0].incidentId'),'FIRST')
  self.assertTrue(p.evaluate('sim.incidents.slice(1).every(i=>i.dispatchRequested&&i.status===\'unassigned\')'))

 def test_on_scene_response_finishes_then_highest_queue_wins(self):
  p=self.page;p.evaluate("addFlood('ACTIVE',1);dispatchInc('ACTIVE');el('speedSlider').max=100000;el('speedSlider').value=100000;sim.paused=false")
  p.wait_for_function("sim.incidents[0].status==='on_scene'")
  p.evaluate("sim.paused=true;addFlood('MEDIUM',3);dispatchInc('MEDIUM');addFlood('HIGH',5,100);dispatchInc('HIGH')")
  self.assertEqual(p.evaluate('sim.assignments.length'),1)
  p.evaluate("completeIncident('ACTIVE')")
  self.assertEqual(p.evaluate('sim.assignments.at(-1).incidentId'),'HIGH')
  self.assertEqual(p.evaluate('sim.incidents[1].status'),'unassigned')

 def test_closed_occupied_edge_prevents_redirect_then_restore_retries(self):
  p=self.page;p.evaluate("addFlood('LOW',1);dispatchInc('LOW')")
  p.evaluate('''() => {const a=sim.assignments[0],r=sim.resources[0],u=NODES[a.route.path[0]],v=NODES[a.route.path[1]];a.progress=.5;r.lat=(u.lat+v.lat)/2;r.lon=(u.lon+v.lon)/2;toggleRoad(roadEdge(u.id,v.id).seg);}''')
  p.evaluate("addFlood('HIGH',5,100);dispatchInc('HIGH')")
  self.assertEqual(p.evaluate('sim.assignments.length'),1)
  self.assertEqual(p.evaluate('sim.assignments[0].status'),'held')
  self.assertEqual(p.evaluate('unitTimers.size'),0)
  p.evaluate('restoreAllRoads()')
  self.assertEqual(p.evaluate('sim.assignments.at(-1).incidentId'),'HIGH')
  self.assertEqual(p.evaluate('unitTimers.size'),1)

 def test_unreachable_high_priority_does_not_cancel_lower_trip(self):
  p=self.page;p.evaluate("addFlood('LOW',1);dispatchInc('LOW');addFlood('HIGH',5,100)")
  p.evaluate("sim.blockedSegs=EDGES.map(e=>e.seg);dispatchInc('HIGH')")
  self.assertEqual(p.evaluate('sim.assignments.length'),1)
  self.assertEqual(p.evaluate('sim.incidents[0].status'),'assigned')
  self.assertEqual(p.evaluate('sim.incidents[1].status'),'unassigned')

 def test_redirect_during_final_approach_returns_to_access_node(self):
  p=self.page;p.evaluate("const low=addFlood('LOW',1);low.lat+=.0002;dispatchInc('LOW')")
  point=p.evaluate('''() => {const a=sim.assignments[0],r=sim.resources[0],i=sim.incidents[0],n=NODES[a.route.path.at(-1)];a.edgeIndex=a.route.path.length-1;a.progress=0;a.accessProgress=.5;r.lat=(i.lat+n.lat)/2;r.lon=(i.lon+n.lon)/2;return [r.lat,r.lon];}''')
  p.evaluate("addFlood('HIGH',5,100);dispatchInc('HIGH')")
  self.assertEqual(p.evaluate('[sim.resources[0].lat,sim.resources[0].lon]'),point)
  self.assertGreater(p.evaluate('sim.assignments.at(-1).rejoin.distance'),0)

 def test_create_dispatch_form_higher_flood_gets_single_boat(self):
  p=self.page
  for title,severity in [('Low flood','1'),('High flood','5')]:
   p.locator('#tab-manual').click();p.locator('#intakeType').select_option('flood')
   p.locator('#intakePlace').fill(title);p.locator('#intakeDescription').fill('Flood report')
   p.locator('#intakeSeverity').fill(severity)
   p.get_by_role('button',name='Create & dispatch',exact=True).click();p.wait_for_function('!uiBusy')
  self.assertEqual(p.evaluate('sim.incidents[0].status'),'unassigned')
  self.assertEqual(p.evaluate('sim.incidents[1].assignedResource'),p.evaluate('sim.resources[0].id'))
  self.assertIn('Waiting in priority queue',p.locator('#sec-incidents').inner_text())
  self.assertEqual(p.evaluate('unitTimers.size'),1)

 def test_land_rescue_team_does_not_count_as_second_boat(self):
  p=self.page;p.evaluate("addFlood('LOW',1);dispatchInc('LOW');sim.resources.push(structuredClone(BASE_RESOURCES.find(r=>r.id==='RES-R02')));addFlood('HIGH',5,100);dispatchInc('HIGH')")
  self.assertEqual(p.evaluate('sim.assignments[0].status'),'redirected')
  self.assertEqual(p.evaluate('sim.resources[1].status'),'available')
  self.assertEqual(p.evaluate('sim.incidents[1].assignedResource'),p.evaluate('sim.resources[0].id'))

 def test_available_second_boat_used_before_interrupting_first(self):
  p=self.page;p.evaluate("addFlood('LOW',1);dispatchInc('LOW');const spare=structuredClone(sim.resources[0]);spare.id='SPARE';spare.status='available';sim.resources.push(spare);addFlood('HIGH',5,100);dispatchInc('HIGH')")
  self.assertEqual(p.evaluate('sim.assignments[0].status'),'dispatched')
  self.assertEqual(p.evaluate('sim.incidents[1].assignedResource'),'SPARE')
  self.assertEqual(p.evaluate('unitTimers.size'),2)

 def test_unverified_report_does_not_take_boat(self):
  p=self.page;p.evaluate("addFlood('LOW',1);dispatchInc('LOW');addFlood('HIGH',5,100).verified=false;dispatchInc('HIGH')")
  self.assertEqual(p.evaluate('sim.assignments.length'),1)
  self.assertEqual(p.evaluate('sim.incidents[0].status'),'assigned')
