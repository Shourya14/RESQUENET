'use strict';
let uiBusy=false,feedbackVersion=0;
const GUIDE_ACTIONS=['Add first incident','Add remaining reports','Dispatch ranked incidents','Inspect routes','Close a road & reroute','Resume unit movement','Confirm arrivals','Complete responses'];
const GUIDE_HINTS=['Adds one fictional fire report. Your own reports are separate.','Adds three more fictional reports and recalculates priorities.','Uses the C engine to select units and calculate routes. Movement pauses for inspection.','Opens Reroute so you can see the routes before anything moves.','Closes an unused road ahead and calculates an alternative. Units remain paused.','Starts movement along the updated road paths.','Available after the walkthrough units arrive. Their positions advance automatically.','Resolves arrived walkthrough incidents and releases their units.'];
function setAction(state,message){feedbackVersion++;el('actionFeedback').dataset.state=state;el('actionState').textContent={running:'WORKING',success:'DONE',warning:'ACTION NEEDED',error:'FAILED',info:'READY'}[state]||state;el('actionMessage').textContent=message;}
notify=function(message){setAction('warning',message);};
function showPanel(name){const tab=el('tab-'+name);if(tab)tab.click();}
function guidedAssignments(){return sim.assignments.filter(a=>(sim.guideAssignments||[]).includes(a.id));}
function nextGate(){if(sim.stage>=8)return 'Walkthrough complete. Add your own reports or reset to start again.';if(sim.stage===6){const active=guidedAssignments().filter(a=>!['on_scene','completed'].includes(a.status));if(active.some(a=>a.status==='held'))return 'A unit is held. Restore the blocked roads in Reroute to continue.';if(active.length)return (sim.paused||sim.guidePaused)?'Movement is paused. Resume movement to reach the incident.':`Waiting for ${active.length} unit(s) to arrive. No extra clicks are needed while they travel.`;}return '';}
function renderGuide(){if(!el('guideCount'))return;const gate=nextGate();el('guideCount').textContent=`${sim.stage} of 8 steps completed`;el('guideProgress').value=sim.stage;el('guideNext').textContent=sim.stage<8?`Next: ${GUIDE_ACTIONS[sim.stage]}`:'Walkthrough complete';el('guideHint').textContent=gate||GUIDE_HINTS[sim.stage]||'';el('btnNext').textContent=uiBusy?'Working…':sim.stage>=8?'Walkthrough complete':sim.stage===6&&gate?'Waiting for arrival…':`${sim.stage+1}. ${GUIDE_ACTIONS[sim.stage]}`;el('btnNext').disabled=uiBusy||!!gate;el('btnNext').title=gate||GUIDE_HINTS[sim.stage];el('stageLabel').textContent=sim.stage===0?'Start here for the guided demo.':`Step ${sim.stage} completed: ${GUIDE_ACTIONS[sim.stage-1]}`;el('guideResume').hidden=!(sim.paused||sim.guidePaused);el('guideRestore').hidden=!guidedAssignments().some(a=>a.status==='held');el('guideSteps').innerHTML=GUIDE_ACTIONS.map((s,k)=>`<li ${k===sim.stage?'aria-current="step"':''}>${k<sim.stage?'✓':k+1+'.'} ${escapeText(s)}${k<sim.stage?' — done':''}</li>`).join('');el('movementLabel').textContent=sim.paused?'Movement paused':sim.guidePaused?'Demo paused':`${sim.assignments.filter(a=>a.status==='dispatched'&&!movementPaused(a)).length} unit(s) moving`;
}
async function runControl(label,action){if(uiBusy)return false;uiBusy=true;document.body.classList.add('ui-busy');setAction('running',label+'…');const version=feedbackVersion;renderGuide();await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));try{const result=await action();if(feedbackVersion===version)setAction(result===false?'warning':'success',result===false?label+' did not complete. Check the required conditions.':label+' completed.');return result;}catch(error){setAction('error',label+': '+error.message);return false;}finally{uiBusy=false;document.body.classList.remove('ui-busy');renderGuide();}}
function toggleMovement(){if(sim.guidePaused){sim.guidePaused=false;sim.paused=false;}else sim.paused=!sim.paused;renderReroute();renderGuide();setAction('success',sim.paused?'Movement paused. Unit positions are held.':'Movement resumed. Units will arrive automatically when their road route ends.');}
function restoreAllRoads(){const count=sim.blockedSegs.length;sim.blockedSegs=[];recalculate();dispatchPending();refresh();setAction('success',`${count} road closure(s) removed. Held units with a route can continue.`);}
function remainingKm(a){if(!a.route)return 0;const path=a.route.path;let total=(a.accessKm||0)*(1-(a.accessProgress||0))+(a.rejoin?a.rejoin.distance*(1-a.rejoin.progress):0);for(let k=a.edgeIndex||0;k<path.length-1;k++)total+=roadEdge(path[k],path[k+1]).len*(k===(a.edgeIndex||0)?1-(a.progress||0):1);return total;}
function updateJourneyReadouts(){for(const a of sim.assignments){if(!activeAssignment(a))continue;const nodes=[el('journey-'+a.id),el('incident-journey-'+a.incidentId)].filter(Boolean);if(!nodes.length)continue;const left=remainingKm(a),total=a.route?.path.length?routeEdges(a.route.path).reduce((s,e)=>s+e.len,0)+(a.accessKm||0)+(a.rejoin?.distance||0):0;const percent=['on_scene','completed'].includes(a.status)?100:total?Math.round(100*(1-left/total)):0;for(const node of nodes)node.textContent=`${a.status==='held'?'HELD':a.status==='on_scene'?'ARRIVED':a.status==='completed'?'COMPLETED':movementPaused(a)?'PAUSED':a.rejoin&&a.rejoin.progress<1?'ROAD ACCESS':a.edgeIndex>=a.route.path.length-1?'FINAL APPROACH':'MOVING'} · ${percent}% · ${left.toFixed(2)} km remaining`;}}
function performNextStage(){
 const gate=nextGate();if(gate){notify(gate);return false;}
 // Verify the C connection before advancing or adding data. A failed step stays retryable.
 rankIncidents();const next=sim.stage+1;let result='';
 if(next<=2){const items=next===1?BASE_INCIDENTS.slice(0,1):BASE_INCIDENTS.slice(1);let added=0;for(const source of items){if(sim.incidents.some(i=>i.id===source.id))continue;const i=structuredClone(source);i.verified=true;i.evidence=i.evidence.filter(e=>!e.text.includes('92%')).map(e=>({...e,label:'FICTIONAL '+e.label}));sim.incidents.push(i);added++;}sim.selectedInc=items[0].id;result=`${added} fictional incident(s) added. Total: ${sim.incidents.length}.`;}
 if(next===3){sim.guidePaused=true;rankIncidents();const ids=new Set(BASE_INCIDENTS.map(i=>i.id));for(const id of rankedIds.filter(id=>ids.has(id)))if(sim.incidents.find(i=>i.id===id).status==='unassigned')dispatchInc(id,{guided:true});sim.guideAssignments=sim.assignments.filter(a=>ids.has(a.incidentId)).map(a=>a.id);if(!sim.guideAssignments.length){notify('No walkthrough unit could be dispatched. Check available resources and road closures, then retry this step.');return false;}result=`${sim.guideAssignments.length} walkthrough unit(s) assigned. Movement paused so you can inspect the routes.`;}
 if(next===4){sim.guidePaused=true;showPanel('reroute');const points=guidedAssignments().flatMap(a=>a.route?.path.map(latLng)||[]);if(points.length)map.fitBounds(L.latLngBounds(points).pad(.2));result='Routes displayed in green. Movement stays paused; the next step will close a road.';}
 if(next===5){if(!guidedAssignments().some(a=>a.status==='dispatched')){notify('The walkthrough units are no longer travelling. Reset to replay the road-closure step, or complete arrived responses in Incidents.');return false;}if(!blockAhead(guidedAssignments()))return false;result=`Road ${selectedRoad} closed. Active routes recalculated in purple; units remain paused.`;}
 if(next===6){sim.guidePaused=false;sim.paused=false;result='Movement resumed. Watch the live progress in Reroute; the next step unlocks after arrival.';showPanel('reroute');}
 if(next===7){result='Walkthrough units have reached their incident locations. Ready to complete their responses.';showPanel('incidents');}
 if(next===8){let completed=0;for(const a of guidedAssignments()){const i=sim.incidents.find(i=>i.id===a.incidentId);if(i.status==='on_scene'){completeIncident(i.id);completed++;}}result=`${completed} response(s) completed and resources released. Walkthrough finished.`;}
 sim.stage=next;sim.clock=STAGES[next].clock;addLog('route',sim.clock,`Step ${next}/8 completed: ${escapeText(result)}`);refresh();setAction('success',`Step ${next}/8 completed. ${result}`);return true;
}
function nextStage(){return runControl('Execute step '+(sim.stage+1),performNextStage);}
const coreRefresh=refresh;refresh=function(){coreRefresh();renderGuide();updateJourneyReadouts();};
const coreReset=resetSim;resetSim=function(){coreReset();sim.guideAssignments=[];sim.guideDemoId=null;el('speedSlider').max=4;el('speedSlider').value=2;el('speedLabel').textContent='2×';renderGuide();setAction('info','Demo reset. Start step 1, or use Manual Reports / Satellite Model independently.');};
const coreRenderAll=renderAll;renderAll=function(){coreRenderAll();renderGuide();updateJourneyReadouts();};
const coreVerify=verifyIncident;verifyIncident=function(id){coreVerify(id);setAction('success','Evidence marked as reviewed. Use Recommend & Dispatch Resource to send an available unit.');};
const coreComplete=completeIncident;completeIncident=function(id){const i=sim.incidents.find(i=>i.id===id);if(i?.status!=='on_scene'){notify('The unit must arrive before this response can be completed.');return false;}coreComplete(id);setAction('success','Response completed. Released resources are automatically sent to the highest-priority queued incident, if reachable.');return true;};
window.addEventListener('error',event=>setAction('error','Action failed: '+event.message+'. Keep the server terminal open, then retry.'));
window.addEventListener('unhandledrejection',event=>setAction('error','Action failed: '+(event.reason?.message||event.reason)));
setInterval(()=>{renderGuide();updateJourneyReadouts();},500);
renderGuide();setAction('info','Choose a workflow: start the guided demo, or add your own reports and satellite images.');
const submitManual=el('intakeForm').onsubmit;
el('intakeForm').onsubmit=function(event){
 event.preventDefault();const sendNow=event.submitter?.id==='createDispatch';
 return runControl(sendNow?'Create & dispatch':'Create incident',()=>{
  rankIncidents();const before=sim.incidents.length;submitManual(event);
  if(sim.incidents.length===before){notify(el('intakeStatus').textContent||'Complete the required report fields.');return false;}
  const i=sim.incidents.at(-1);
  if(!sendNow){setAction('info','Incident saved — no resource sent. Open Incidents to verify and dispatch, or use Create & dispatch for your next report.');return true;}
  i.verified=true;addLog('pri',sim.clock,`${i.id}: operator confirmed report with Create & dispatch`);
  const sent=dispatchInc(i.id);
  el('intakeStatus').textContent=sent?'Incident created and resource dispatched. Follow progress in Incidents.':'Incident saved, but no resource sent. '+(i.dispatchIssue||'Check dispatch status in Incidents.');
  showPanel('incidents');refresh();
  if(sent){const a=sim.assignments.find(a=>a.incidentId===i.id);map.fitBounds(L.latLngBounds([...a.route.path.map(latLng),[i.lat,i.lon]]).pad(.2));}
  return sent;
 });
};
const originalAnalyseSatellite=analyseSatellite;
analyseSatellite=async function(sample,dataset=null){setAction('running','Analysing satellite images. Please wait for the result below.');await originalAnalyseSatellite(sample,dataset);const message=el('satelliteStatus').textContent;if(message)setAction(message.startsWith('Analysis failed')?'error':'success',message);};
const addHistorical=addHistoricalReport;addHistoricalReport=function(id){addHistorical(id);setAction('info',el('historicalStatus').textContent||'Open Historical Events to select a report.');};

const downloadRecords=exportRecords;exportRecords=function(){downloadRecords();setAction('success','Record download started. Check your browser downloads.');};
try{rankIncidents();}catch(error){setAction('error','C engine is unavailable: '+error.message);}
