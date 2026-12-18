'use strict';
const el=id=>document.getElementById(id);
const escapeText=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let rankedIds=[], analysis=null, selectedRoad=null;
const imported=new Set(), unitTimers=new Map();
let layerDetections, analysisGeneration=0;
function addLog(type,time,msg){sim.log.push({type,time,msg});}
function notify(message){el('notice').textContent=message;el('notice').hidden=false;clearTimeout(notify.timer);notify.timer=setTimeout(()=>el('notice').hidden=true,6500);}
function engine(data){const req=new XMLHttpRequest();req.open('POST','/engine',false);req.setRequestHeader('Content-Type','application/json');req.send(JSON.stringify(data));let result;try{result=JSON.parse(req.responseText);}catch{throw Error('Start the app with python server.py, then open http://127.0.0.1:8000.');}if(req.status!==200)throw Error(result.error||'C engine failed');return result;}
function rankIncidents(){const result=engine({op:'rank',incidents:sim.incidents});rankedIds=result.ranked.map(r=>sim.incidents[r.index].id);for(const r of result.ranked){const i=sim.incidents[r.index];i.score=r.score;i.factors=Object.fromEntries(['severity','people','corroboration','verification','imageEvidence'].map((k,j)=>[k,r.factors[j]]));i.priority=i.score>=75?'CRITICAL':i.score>=50?'HIGH':i.score>=25?'MODERATE':'LOW';}}
dijkstra=function(nodes,edges,start,end,blocked=[]){return engine({op:'route',nodes:nodes.length,edges,start,end,blocked});};
const edgeLookup=new Map(EDGES.map(e=>[[e.u,e.v].sort((a,b)=>a-b).join(':'),e]));
function roadEdge(u,v){return edgeLookup.get([u,v].sort((a,b)=>a-b).join(':'));}
function routeEdges(path){return path.slice(1).map((v,k)=>roadEdge(path[k],v));}
function snap(lat,lon){const node=nearestNode(lat,lon);return {node,distance:map.distance([lat,lon],latLng(node))/1000};}
function refresh(){rankIncidents();renderAll();drawActiveRoutes();el('alertBadge').style.display=sim.blockedSegs.length?'':'none';el('mapNotice').textContent=sim.blockedSegs.length?`${sim.blockedSegs.length} road segment(s) closed · routes updated`:'OpenStreetMap road network · select a road to close or restore it';el('btnNext').disabled=sim.stage>=8;}
drawRoads=function(){layerRoads.clearLayers();EDGES.forEach(e=>{const blocked=sim.blockedSegs.includes(e.seg);L.polyline([latLng(e.u),latLng(e.v)],{color:blocked?'#f85149':'#6490aa',pane:blocked?'closures':'overlayPane',weight:blocked?7:2,opacity:blocked?1:.45,dashArray:blocked?'6,5':null}).bindTooltip(`${e.seg} · ${(e.len*1000).toFixed(0)} m${blocked?' · CLOSED':''}`).on('click',()=>{selectedRoad=e.seg;switchPanel('reroute',document.querySelectorAll('.nav-item')[2]);}).addTo(layerRoads);});};
function drawActiveRoutes(){layerRoutes.clearLayers();for(const a of sim.assignments){if(!activeAssignment(a))continue;if(a.previousPath)drawRoute(a.previousPath,'#88929e',2,'5,7');if(a.route)drawRoute(a.route.path.slice(a.edgeIndex||0),a.status==='held'?'#f0a832':a.reroutes?'#a371f7':'#3fb950',5);
 if(a.rejoin){L.polyline([[a.rejoin.lat,a.rejoin.lon],latLng(a.rejoin.node)],{color:'#f0a832',weight:3,dashArray:'3,7'}).bindTooltip('Simulated return to road access').addTo(layerRoutes);}
 if(a.route&&a.accessKm>0.001){const i=sim.incidents.find(i=>i.id===a.incidentId);L.polyline([latLng(a.route.path.at(-1)),[i.lat,i.lon]],{color:'#f0a832',weight:3,dashArray:'3,7'}).bindTooltip('Simulated final approach · not a verified road').addTo(layerRoutes);}
 }}
function verifyIncident(id){const i=sim.incidents.find(i=>i.id===id);if(!i)return;i.verified=true;addLog('pri',sim.clock,`${id}: operator verified evidence`);refresh();}
function completeIncident(id){const i=sim.incidents.find(i=>i.id===id);if(!i||i.status!=='on_scene')return;i.status='resolved';for(const a of sim.assignments.filter(a=>a.incidentId===id&&activeAssignment(a))){stopUnit(a.id);a.status='completed';sim.resources.find(r=>r.id===a.resourceId).status='available';}addLog('dis',sim.clock,`${id}: response completed; unit released`);dispatchPending();refresh();}
function stopUnit(id){clearInterval(unitTimers.get(id));unitTimers.delete(id);}
function movementPaused(a){return sim.paused || (a.guided && sim.guidePaused);}
function holdUnit(a,reason){
 stopUnit(a.id);a.status='held';a.holdReason=reason;
 sim.resources.find(r=>r.id===a.resourceId).status='held';
 sim.incidents.find(i=>i.id===a.incidentId).status='held';
}
function startUnit(a,defer=false){
 stopUnit(a.id);if(!a.route||['completed','redirected','on_scene'].includes(a.status))return;
 a.status='dispatched';a.edgeIndex=a.edgeIndex||0;a.progress=a.progress||0;
 const r=sim.resources.find(r=>r.id===a.resourceId),i=sim.incidents.find(i=>i.id===a.incidentId);r.status='dispatched';i.status='assigned';
 function tick(){
  if(movementPaused(a))return;
  if(a.rejoin&&a.rejoin.progress<1){
   const back=a.rejoin,n=NODES[back.node];
   back.progress=Math.min(1,back.progress+0.0014*10*Number(el('speedSlider').value)*0.1/back.distance);
   r.lat=back.lat+(n.lat-back.lat)*back.progress;r.lon=back.lon+(n.lon-back.lon)*back.progress;
   drawResources();return;
  }
  if(a.edgeIndex>=a.route.path.length-1){
   const n=NODES[a.route.path.at(-1)];a.currentNode=n.id;
   // Separate, explicitly simulated final approach: never claim a road exists here.
   a.accessProgress=Math.min(1,(a.accessProgress||0)+(a.accessKm?0.0014*10*Number(el('speedSlider').value)*0.1/a.accessKm:1));
   r.lat=n.lat+(i.lat-n.lat)*a.accessProgress;r.lon=n.lon+(i.lon-n.lon)*a.accessProgress;
   drawResources();
   if(a.accessProgress<1)return;
   a.status='on_scene';r.status='on_scene';i.status='on_scene';stopUnit(a.id);
   addLog('dis',sim.clock,`${r.name} arrived at ${i.id} (simulated response)`);refresh();return;
  }
  // 10x demonstration time, scaled by the speed slider; retain every road vertex.
  let travel=0.01111*10*Number(el('speedSlider').value)*0.1;
  while(travel>0&&a.edgeIndex<a.route.path.length-1){
   const edge=roadEdge(a.route.path[a.edgeIndex],a.route.path[a.edgeIndex+1]);
   if(!edge||sim.blockedSegs.includes(edge.seg)){
    holdUnit(a,'Road closed; unit stopped before entering the blocked segment. Restore roads or recalculate to continue.');
    break;
   }
   const remaining=edge.len*(1-a.progress);
   if(travel<remaining){a.progress+=travel/edge.len;travel=0;}else{travel-=remaining;a.edgeIndex++;a.progress=0;a.currentNode=a.route.path[a.edgeIndex];}
  }
  const n=NODES[a.route.path[a.edgeIndex]],next=NODES[a.route.path[Math.min(a.edgeIndex+1,a.route.path.length-1)]];r.lat=n.lat+(next.lat-n.lat)*a.progress;r.lon=n.lon+(next.lon-n.lon)*a.progress;
  drawResources();if(a.status==='held')refresh();else if(a.edgeIndex>=a.route.path.length-1)tick();
 }
 if(!defer)tick();if(a.status==='dispatched')unitTimers.set(a.id,setInterval(tick,100));
}
function dispatchFailure(i,message){
 i.dispatchIssue=message;renderIncidents();notify(message);return false;
}
function dispatchGuided(id,{guided=false}={}){
 const i=sim.incidents.find(i=>i.id===id);if(!i||i.status!=='unassigned')return false;
 if(!i.verified)return dispatchFailure(i,'Review and verify this incident before dispatch.');
 const dest=snap(i.lat,i.lon);if(dest.distance>0.75)return dispatchFailure(i,'Outside demo road coverage (over 750 m from a road node). Choose a location near the displayed road network.');
 const candidates=sim.resources.filter(r=>resourceCompatible(i,r)&&r.status==='available');
 if(!candidates.length)return dispatchFailure(i,'All compatible units are busy. Complete an arrived response to release a unit, then retry Dispatch.');
 const selected=engine({op:'select',nodes:NODES.length,edges:EDGES,blocked:sim.blockedSegs,end:dest.node,resources:candidates.map(r=>({node:nearestNode(r.lat,r.lon)}))});
 if(selected.index<0)return dispatchFailure(i,'No accessible road route. Restore blocked roads and retry Dispatch.');
 i.dispatchIssue=null;
 const r=candidates[selected.index],a={id:'ASN-'+crypto.randomUUID(),incidentId:i.id,resourceId:r.id,status:'dispatched',guided,route:selected.route,edgeIndex:0,progress:0,currentNode:selected.route.path[0],accessKm:dest.distance,reroutes:0};
 sim.assignments.push(a);r.status='dispatched';i.status='assigned';i.assignedResource=r.id;addLog('dis',sim.clock,`${r.name} → ${i.id}: ${a.route.distKm.toFixed(2)} km on OSM roads`);startUnit(a);refresh();setAction('success',`${r.name} dispatched. ${movementPaused(a)?'Movement is paused — use Resume movement.':'Watch its journey in Reroute; arrival is automatic.'}`);return true;
}
function recalculate(){
 for(const a of sim.assignments.filter(a=>['dispatched','held'].includes(a.status))){
  if(a.edgeIndex>=a.route.path.length-1)continue; // Already on the simulated final approach.
  stopUnit(a.id);const r=sim.resources.find(r=>r.id===a.resourceId),i=sim.incidents.find(i=>i.id===a.incidentId);
  const old=a.route,idx=a.edgeIndex||0,u=old?.path[idx]??a.currentNode,v=old?.path[idx+1],onEdge=(a.progress||0)>0&&v!==undefined;
  if(onEdge&&sim.blockedSegs.includes(roadEdge(u,v).seg)){holdUnit(a,'Current road closed; unit holds its exact position until restored.');continue;}
  const from=onEdge?v:u,route=dijkstra(NODES,EDGES,from,nearestNode(i.lat,i.lon),sim.blockedSegs);
  if(!route){a.status='held';r.status='held';i.status='held';a.holdReason='No accessible route; restore a road to resume.';addLog('block',sim.clock,`${a.id}: no route; holding position`);continue;}
  a.previousPath=old?.path.slice(idx);a.route=onEdge?{path:[u,...route.path],distKm:roadEdge(u,v).len*(1-a.progress)+route.distKm}:route;a.edgeIndex=0;if(!onEdge)a.progress=0;a.reroutes++;a.holdReason=null;
  addLog('reroute',sim.clock,`${r.name}: recalculated from current position, ${a.route.distKm.toFixed(2)} km remaining`);startUnit(a);
 }
 refresh();
}
function toggleRoad(id){if(!EDGES.some(e=>e.seg===id))return;const closed=sim.blockedSegs.includes(id);sim.blockedSegs=closed?sim.blockedSegs.filter(x=>x!==id):[...sim.blockedSegs,id];selectedRoad=id;addLog('block',sim.clock,`${id} ${closed?'restored':'closed'}; recalculating active units`);recalculate();dispatchPending();refresh();setAction('success',`${id} ${closed?'restored':'closed'}. Routes updated; held units are shown below.`);}
function blockAhead(assignments=sim.assignments){
 const a=assignments.find(a=>a.status==='dispatched'&&a.route?.path.length>2);if(!a){notify('Start the rerouting demo or dispatch a verified incident first.');return false;}
 const path=a.route.path,start=(a.edgeIndex||0)+(a.progress>0?1:0),end=path.at(-1);
 // Prefer a closure with a genuine alternate route; never close the occupied segment.
 for(let k=start;k<path.length-1;k++){const edge=roadEdge(path[k],path[k+1]);if(!sim.blockedSegs.includes(edge.seg)&&dijkstra(NODES,EDGES,path[start],end,[...sim.blockedSegs,edge.seg])){toggleRoad(edge.seg);return true;}}
 notify('No alternate road ahead. Select a road on the map to demonstrate a held unit.');return false;
}
function renderReroute(){const moving=sim.assignments.filter(activeAssignment);el('sec-reroute').innerHTML=`<div class="workspace"><div class="section-kicker">ROAD NETWORK</div><h2>Dynamic rerouting</h2><p>Routes follow the bundled OpenStreetMap road geometry. Close a road to recalculate every travelling unit from its current position.</p><button class="btn primary" onclick="runControl('Start rerouting demo',startRerouteDemo)">Start rerouting demo</button><button class="btn danger" onclick="runControl('Block road ahead',()=>blockAhead())">Block road ahead</button><button class="btn" onclick="toggleMovement()">${sim.paused||sim.guidePaused?'Resume':'Pause'} movement</button><p>Click a road on the map, or choose a segment:</p><select class="road-select" id="roadChoice" onchange="selectedRoad=this.value">${EDGES.map(e=>`<option value="${e.seg}" ${e.seg===selectedRoad?'selected':''}>${e.seg}${sim.blockedSegs.includes(e.seg)?' — CLOSED':''}</option>`).join('')}</select><button class="btn" onclick="runControl('Change road closure',()=>toggleRoad(el('roadChoice').value))">Close / restore selected road</button>${sim.blockedSegs.length?`<button class="btn" onclick="runControl('Restore all roads',restoreAllRoads)">Restore all roads</button>`:''}<p>${sim.blockedSegs.length} closed segments · ${moving.length} active assignments</p>${moving.map(a=>`<div class="route-card"><strong>${escapeText(sim.resources.find(r=>r.id===a.resourceId).name)}</strong> → ${a.incidentId}<br><span id="journey-${a.id}"></span><br>Status: <strong>${a.status.replace('_',' ').toUpperCase()}</strong> · Reroutes: ${a.reroutes}<br>${a.holdReason||`Road route: ${a.route?.distKm.toFixed(2)} km at last calculation · ${a.route?.path.length||0} vertices`}<br>Simulated final approach: ${(a.accessKm*1000).toFixed(0)} m · dashed amber line (not a verified road)</div>`).join('')}<p>Grey dashed: previous path. Purple: recalculated path. Red: closure. The offline demo treats roads as bidirectional; it does not include live traffic or turn restrictions.</p></div>`;}
function startRerouteDemo(){
 const existing=sim.incidents.find(i=>i.id===sim.guideDemoId&&i.status!=='resolved');if(existing){notify('The rerouting demo is already running. Use Block road ahead, or wait for arrival and complete the response.');return false;}
 // Add one reproducible scenario without clearing the user's reports.
 const start=NODES[0],destination=NODES[nearestNode(-2.2039,113.9290)],id='DEMO-'+crypto.randomUUID(),rid='UNIT-'+crypto.randomUUID();
 sim.guideDemoId=id;sim.resources.push({id:rid,type:'fire_brigade',name:'Reroute demo unit',lat:start.lat,lon:start.lon,status:'available',capabilities:['firefighting'],capacity:4,icon:'🚒'});
 sim.incidents.push({id,type:'wildfire',title:'Rerouting exercise · fictional fire',lat:destination.lat,lon:destination.lon,severity:4,people:20,sources:1,verified:true,imageEvidence:false,evidence:[{type:'field',label:'SIMULATION',text:'Fictional exercise. Close a road ahead to test automatic rerouting.'}],status:'unassigned',assignedResource:null});
 // Temporarily reserve other fire units so the demonstration starts at the documented station.
 const others=sim.resources.filter(r=>r.id!==rid&&r.type==='fire_brigade'&&r.status==='available');others.forEach(r=>r.status='reserved');try{dispatchInc(id);}finally{others.forEach(r=>r.status='available');}refresh();map.fitBounds(L.latLngBounds([latLng(start.id),latLng(destination.id)]).pad(.3));
}
function resetSim(){for(const id of unitTimers.keys())stopUnit(id);analysisGeneration++;analysis=null;imported.clear();selectedRoad=null;layerDetections.clearLayers();sim={stage:0,clock:'08:00',incidents:[],resources:structuredClone(BASE_RESOURCES),assignments:[],log:[],blockedSegs:[],selectedInc:null,paused:false};el('satelliteResult').innerHTML='';el('satelliteStatus').textContent='';el('intakeStatus').textContent='';if(el('historicalStatus'))el('historicalStatus').textContent='';el('analyseSample').disabled=false;el('analyseUpload').disabled=false;el('analysisBusy').hidden=true;layerVehicle.clearLayers();map.setView([-2.202,113.922],14);refresh();}

// Dispatch requests remain queued until a compatible resource can serve them.
// C supplies priority scores and road routes; equal scores retain creation order.
function activeAssignment(a){return ['dispatched','held','on_scene'].includes(a.status);}
// Every incident type uses the same priority queue and reassignment rules.
const INCIDENT_REQUIREMENTS={
 wildfire:{type:'fire_brigade',capability:'firefighting'},
 burn_scar:{type:'fire_brigade',capability:'firefighting'},
 medical:{type:'ambulance',capability:'medical'},
 flood:{type:'rescue_team',capability:'water_rescue'},
 rescue:{type:'rescue_team',capability:'rescue'},
};
function resourceCompatible(i,r){
 const requirement=INCIDENT_REQUIREMENTS[i.type];
 return !!requirement&&r.type===requirement.type&&r.capabilities?.includes(requirement.capability);
}
function redirectPlan(a,i){
 const r=sim.resources.find(r=>r.id===a.resourceId),path=a.route.path,idx=a.edgeIndex||0;
 const u=path[idx],v=path[idx+1],onEdge=(a.progress||0)>0&&v!==undefined;
 const edge=onEdge?roadEdge(u,v):null;
 // A unit on a closed road must hold; a new priority must not bypass that closure.
 if(onEdge&&(!edge||sim.blockedSegs.includes(edge.seg)))return null;
 const from=onEdge?v:u,route=dijkstra(NODES,EDGES,from,nearestNode(i.lat,i.lon),sim.blockedSegs);
 if(!route)return null;
 let rejoin=null;
 if(!onEdge){
  const distance=map.distance([r.lat,r.lon],latLng(from))/1000;
  if(distance>0.000001)rejoin={lat:r.lat,lon:r.lon,node:from,distance,progress:0};
 }
 return {route:onEdge?{path:[u,...route.path],distKm:edge.len*(1-a.progress)+route.distKm}:route,
  progress:onEdge?a.progress:0,rejoin};
}
function assignPriorityUnit(i,r,plan,previous=null){
 if(!plan.rejoin&&!(plan.progress>0)){
  const node=plan.route.path[0],distance=map.distance([r.lat,r.lon],latLng(node))/1000;
  if(distance>0.000001)plan={...plan,rejoin:{lat:r.lat,lon:r.lon,node,distance,progress:0}};
 }
 if(previous){
  const old=sim.incidents.find(i=>i.id===previous.incidentId);
  stopUnit(previous.id);previous.status='redirected';previous.redirectedTo=i.id;
  old.status='unassigned';old.assignedResource=null;old.dispatchRequested=true;
  old.dispatchIssue=`Queued: ${r.name} redirected to higher-priority ${i.id} (score ${i.score} vs ${old.score}). It will be reconsidered automatically.`;
  addLog('pri',sim.clock,`${r.name}: ${old.id} (${old.score}) → ${i.id} (${i.score}); lower-priority incident queued`);
 }
 const a={id:'ASN-'+crypto.randomUUID(),incidentId:i.id,resourceId:r.id,status:'dispatched',guided:false,
  route:plan.route,edgeIndex:0,progress:plan.progress||0,rejoin:plan.rejoin||null,
  currentNode:plan.route.path[0],accessKm:snap(i.lat,i.lon).distance,reroutes:previous?1:0};
 sim.assignments.push(a);i.status='assigned';i.assignedResource=r.id;i.dispatchIssue=null;
 r.status='dispatched';addLog('dis',sim.clock,`${r.name} → ${i.id}: priority ${i.score}, ${a.route.distKm.toFixed(2)} km on roads`);
 startUnit(a,true);
}
function dispatchPending(){
 rankIncidents();
 for(const id of rankedIds){
  const i=sim.incidents.find(i=>i.id===id);
  if(i.status!=='unassigned'||!i.verified||!i.dispatchRequested)continue;
  const dest=snap(i.lat,i.lon);
  if(dest.distance>0.75){i.dispatchIssue='Outside demo road coverage (over 750 m from a road node). Choose a location near the displayed road network.';continue;}
  const available=sim.resources.filter(r=>resourceCompatible(i,r)&&r.status==='available');
  const selected=available.length?engine({op:'select',nodes:NODES.length,edges:EDGES,blocked:sim.blockedSegs,end:dest.node,resources:available.map(r=>({node:nearestNode(r.lat,r.lon)}))}):{index:-1};
  if(selected.index>=0){assignPriorityUnit(i,available[selected.index],{route:selected.route});continue;}
  // Never interrupt an on-scene response or the separate guided walkthrough.
  const moving=sim.assignments.filter(a=>!a.guided&&['dispatched','held'].includes(a.status)&&
   resourceCompatible(i,sim.resources.find(r=>r.id===a.resourceId))&&sim.incidents.find(j=>j.id===a.incidentId).score<i.score)
   .sort((a,b)=>sim.incidents.find(i=>i.id===a.incidentId).score-sim.incidents.find(i=>i.id===b.incidentId).score);
  let redirected=false;
  for(const a of moving){const plan=redirectPlan(a,i);if(!plan)continue;assignPriorityUnit(i,sim.resources.find(r=>r.id===a.resourceId),plan,a);redirected=true;break;}
  if(!redirected)i.dispatchIssue=available.length?'Queued: no accessible road route. Dispatch retries automatically when roads reopen.':'Queued: all compatible units are busy or cannot be redirected. Highest priority dispatches automatically when a unit becomes free.';
 }
}
function dispatchInc(id,{guided=false}={}){
 if(guided)return dispatchGuided(id,{guided:true});
 const i=sim.incidents.find(i=>i.id===id);if(!i||i.status!=='unassigned')return false;
 if(!i.verified)return dispatchFailure(i,'Review and verify this incident before dispatch.');
 i.dispatchRequested=true;dispatchPending();refresh();
 if(i.status==='unassigned'){notify(i.dispatchIssue);return false;}
 const a=sim.assignments.find(a=>a.incidentId===i.id&&activeAssignment(a));
 setAction('success',`${sim.resources.find(r=>r.id===i.assignedResource).name} dispatched to ${i.id} by priority. ${movementPaused(a)?'Movement is paused — use Resume movement.':'Arrival is automatic.'}`);
 return true;
}
