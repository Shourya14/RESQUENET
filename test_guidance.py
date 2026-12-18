from test_browser import BrowserTests
class GuidanceTests(BrowserTests):
 def test_busy_and_step_results(self):
  p=self.page
  p.locator('#btnNext').click();p.wait_for_function('!uiBusy')
  self.assertEqual(p.evaluate('sim.stage'),1);self.assertEqual(p.locator('#guideCount').inner_text(),'1 of 8 steps completed')
  self.assertIn('Step 1/8 completed',p.locator('#actionMessage').inner_text())
  self.assertIn('Add remaining reports',p.locator('#btnNext').inner_text())
 def test_unavailable_closure_does_not_advance(self):
  p=self.page
  for _ in range(4):p.locator('#btnNext').click()
  p.wait_for_function('!uiBusy')
  p.evaluate("guidedAssignments().forEach(a=>{stopUnit(a.id);a.status='on_scene'})")
  p.locator('#btnNext').click();p.wait_for_function('!uiBusy')
  self.assertEqual(p.evaluate('sim.stage'),4);self.assertEqual(p.locator('#actionState').inner_text(),'ACTION NEEDED')
 def test_engine_failure_step_is_retryable(self):
  p=self.page;p.route('**/engine',lambda route:route.fulfill(status=400,content_type='application/json',body='{"error":"C engine unavailable"}'))
  p.locator('#btnNext').click();p.wait_for_function('!uiBusy')
  self.assertEqual(p.evaluate('sim.stage'),0);self.assertEqual(p.locator('#statIncidents').inner_text(),'0')
  self.assertIn('C engine unavailable',p.locator('#actionMessage').inner_text());self.assertEqual(p.locator('#actionState').inner_text(),'FAILED')
  p.unroute('**/engine');p.locator('#btnNext').click();p.wait_for_function('!uiBusy');self.assertEqual(p.evaluate('sim.stage'),1)
 def test_duplicate_demo_is_explained(self):
  p=self.page;p.locator('#tab-reroute').click();button=p.get_by_role('button',name='Start rerouting demo',exact=True)
  button.click();p.wait_for_function('!uiBusy');button.click();p.wait_for_function('!uiBusy')
  self.assertEqual(p.evaluate('sim.incidents.length'),1);self.assertIn('already running',p.locator('#actionMessage').inner_text())
