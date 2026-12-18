"""Regression coverage for closure safety and independent incident journeys."""
import test_browser

class RouteFixTests(test_browser.BrowserTests):
 def test_occupied_closure_holds_exact_position_and_restores(self):
  p=self.page
  p.evaluate('sim.paused=true;startRerouteDemo();sim.paused=false')
  p.wait_for_function('sim.assignments[0].progress>0')
  before=p.evaluate('''() => {sim.paused=true;const a=sim.assignments[0],r=sim.resources.find(r=>r.id===a.resourceId);const point=[r.lat,r.lon];toggleRoad(roadEdge(a.route.path[a.edgeIndex],a.route.path[a.edgeIndex+1]).seg);sim.paused=false;return point;}''')
  p.wait_for_timeout(350)
  self.assertEqual(p.evaluate('sim.assignments[0].status'),'held')
  self.assertEqual(p.evaluate('unitTimers.size'),0)
  self.assertEqual(p.evaluate('(()=>{const r=sim.resources.at(-1);return [r.lat,r.lon]})()'),before)
  p.evaluate('restoreAllRoads()')
  p.wait_for_function("sim.assignments[0].status==='dispatched'")
  self.assertEqual(p.evaluate('unitTimers.size'),1)

 def test_high_speed_cannot_skip_a_closed_edge(self):
  p=self.page
  p.evaluate('''sim.paused=true;startRerouteDemo();const a=sim.assignments[0];
   window.closedIndex=3;sim.blockedSegs=[roadEdge(a.route.path[3],a.route.path[4]).seg];
   el('speedSlider').max=100000;el('speedSlider').value=100000;sim.paused=false;''')
  p.wait_for_function("sim.assignments[0].status==='held'")
  self.assertEqual(p.evaluate('sim.assignments[0].edgeIndex'),3)
  self.assertEqual(p.evaluate('sim.assignments[0].progress'),0)
  self.assertEqual(p.evaluate('unitTimers.size'),0)

 def test_new_incident_moves_during_guided_pause_and_reaches_marker(self):
  p=self.page
  p.evaluate('performNextStage();performNextStage();performNextStage()')
  self.assertTrue(p.evaluate('sim.guidePaused'))
  p.evaluate('''sim.incidents.push({id:'NEW',type:'medical',title:'New report',lat:-2.2039,lon:113.9219,severity:3,people:2,sources:1,verified:true,evidence:[],status:'unassigned'});
   dispatchInc('NEW');el('speedSlider').max=100000;el('speedSlider').value=100000;''')
  p.wait_for_function("sim.incidents.find(i=>i.id==='NEW').status==='on_scene'")
  self.assertTrue(p.evaluate("guidedAssignments().every(a=>a.edgeIndex===0&&a.progress===0)"))
  self.assertTrue(p.evaluate("(()=>{const i=sim.incidents.find(i=>i.id==='NEW'),r=sim.resources.find(r=>r.id===i.assignedResource);return r.lat===i.lat&&r.lon===i.lon})()"))
  p.evaluate("completeIncident('NEW')")
  self.assertEqual(p.evaluate("sim.resources.find(r=>r.id===sim.incidents.find(i=>i.id==='NEW').assignedResource).status"),'available')

 def test_dispatch_excludes_preexisting_closures(self):
  p=self.page
  p.evaluate('sim.paused=true;startRerouteDemo();blockAhead();const closures=[...sim.blockedSegs];resetSim();sim.blockedSegs=closures;startRerouteDemo()')
  self.assertTrue(p.evaluate('sim.assignments.length===1'))
  self.assertFalse(p.evaluate('routeEdges(sim.assignments[0].route.path).some(e=>sim.blockedSegs.includes(e.seg))'))

 def test_satellite_basemap_and_switch(self):
  p=self.page
  self.assertTrue(p.evaluate("Object.values(map._layers).some(l=>l._url?.includes('World_Imagery'))"))
  p.locator('.leaflet-control-layers').hover()
  p.get_by_text('Street map',exact=True).click()
  self.assertIn('OPENSTREETMAP',p.locator('#imagerySource').inner_text())
