import test_browser

class IntakeDispatchTests(test_browser.BrowserTests):
 def create(self,lat=None):
  p=self.page;p.locator('#tab-manual').click()
  p.locator('#intakePlace').fill('New emergency')
  p.locator('#intakeDescription').fill('Operator confirmed manual report')
  if lat is not None:p.locator('#intakeLat').fill(str(lat))
  p.get_by_role('button',name='Create & dispatch',exact=True).click();p.wait_for_function('!uiBusy')

 def test_create_dispatch_reaches_exact_marker_at_normal_speed(self):
  self.create();p=self.page
  self.assertEqual(p.evaluate('sim.assignments.length'),1)
  self.assertTrue(p.evaluate('sim.incidents[0].verified'))
  self.assertTrue(p.locator('#sec-incidents').is_visible())
  self.assertRegex(p.locator('[id^="incident-journey-"]').inner_text(),r'^(MOVING|ROAD ACCESS)')
  p.wait_for_function("sim.incidents[0].status==='on_scene'",timeout=60000)
  self.assertTrue(p.evaluate('(()=>{const i=sim.incidents[0],r=sim.resources.find(r=>r.id===i.assignedResource);return i.lat===r.lat&&i.lon===r.lon})()'))
  self.assertEqual(p.evaluate('unitTimers.size'),0)

 def test_outside_coverage_saved_with_persistent_reason(self):
  self.create(lat=0);p=self.page
  self.assertEqual(p.evaluate('sim.incidents.length'),1)
  self.assertEqual(p.evaluate('sim.assignments.length'),0)
  self.assertIn('Outside demo road coverage',p.locator('#sec-incidents').inner_text())
  self.assertEqual(p.locator('#actionState').inner_text(),'ACTION NEEDED')

 def test_busy_units_saved_with_persistent_reason(self):
  p=self.page;p.evaluate("sim.resources.forEach(r=>r.status='on_scene')")
  self.create()
  self.assertEqual(p.evaluate('sim.assignments.length'),0)
  self.assertIn('all compatible units are busy',p.locator('#sec-incidents').inner_text())
