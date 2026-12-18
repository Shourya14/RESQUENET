# How to use RESQNET

## Start on Windows

Extract this ZIP into a new folder. Stop any older RESQNET server with Ctrl+C in its terminal. Run RUN.bat in the new folder, keep that terminal open, and visit http://127.0.0.1:8000. If an older page remains open, press Ctrl+F5 to reload the updated scripts. Windows uses RUN.bat, not bash RUN.sh.

## First try the guided demo

The numbered button at the bottom left tells you exactly what the next click does. The top-right guide shows how many steps have completed. The banner across the top tells you whether an action is working, done, needs attention, or failed.

1. **Add first incident:** creates one fictional fire report.
2. **Add remaining reports:** creates three additional fictional reports and ranks all incidents.
3. **Dispatch ranked incidents:** C selects compatible available units and calculates road routes. Movement pauses automatically.
4. **Inspect routes:** opens Reroute and frames the routes on the map. Units stay paused so you have time to look.
5. **Close a road & reroute:** blocks a road ahead and recalculates routes. Purple is the new route; red is the closed road. A failed closure does not advance the step.
6. **Resume unit movement:** vehicles travel automatically. Reroute shows each unit's progress and remaining distance.
7. **Confirm arrivals:** this button is unavailable until the walkthrough units reach road access. The guide explains whether they are travelling, paused, or held. Resume movement or restore roads when indicated; otherwise simply wait.
8. **Complete responses:** resolves arrived walkthrough incidents and releases their resources.

The walkthrough only dispatches its fictional incidents. It does not automatically verify or dispatch your separately uploaded reports. Movement pause/resume is shared across all units and is always shown in the guide.

## Add your own incidents

You do not need Next Step for these workflows.

- **Manual Reports:** complete the form -> Create incident -> Incidents -> View evidence -> Verify evidence -> Recommend & Dispatch Resource.
- **Satellite Model:** analyse the sample or upload a supported scene-pair ZIP -> candidates enter Incidents -> review -> verify -> dispatch.
- **Historical Events:** Add documented incident, or Analyse satellite pair -> a labelled historical incident appears in Incidents -> review -> verify -> simulate dispatch.

Verification and dispatch are separate actions. A report with no verified evidence will not dispatch. Units must be compatible, available, and have a reachable road route. The app explains failed dispatches in the top banner. Once a unit arrives, use Complete response & release unit.

## Read status and colours

| Display | Meaning / next action |
| --- | --- |
| WORKING | An action is executing; repeat clicks are ignored. |
| DONE | The action completed; read its result beside the label. |
| ACTION NEEDED | The action could not proceed as requested; the message explains why. |
| FAILED | An error occurred. Read the error, keep the Python server running, and retry. |
| NEEDS REVIEW | Open the evidence, then verify it. |
| UNASSIGNED / Ready to dispatch | No resource is assigned yet. |
| MOVING | The unit advances automatically; progress is shown in Reroute. |
| PAUSED | Use Resume movement. |
| HELD | No usable route or an occupied road was closed. Restore roads in Reroute. |
| ARRIVED / ON_SCENE | Road access reached; you can complete the response. |
| RESOLVED | The response is finished and its resource has been released. |

The incident count is the total number of records, including resolved records. Completing a response does not delete its incident. Critical count excludes resolved incidents. Incident markers use priority colours; they are different from route colours. Green route = assigned route; purple = recalculated route; grey dashed = previous route; red road = closed.

## Which parts are in C?

The decision algorithms are in algorithms.c, compiled locally into resqnet_engine.exe on Windows (resqnet_engine on Linux/macOS). The dashboard does not use a JavaScript fallback for these decisions.

| Part | Implementation |
| --- | --- |
| Incident scoring and priority ordering | C; score calculation and quicksort |
| Shortest path and route distance | C; Dijkstra |
| Resource selection among eligible units | C; linked-list traversal with route comparisons |
| ID search/index structures | C; hash table, BST and binary search |
| History/station helper algorithms | C; stack and circular-list operations |
| JSON input validation, blocked-edge filtering, C-process invocation | Python, c_engine.py |
| Local HTTP server and image analysis | Python, server.py and imagery_model.py |
| Forms, tabs, simulation state, movement and walkthrough orchestration | JavaScript, index.html / demo.js / workflow.js / historical.js / guidance.js |

The whole application is not C. C owns the decision algorithms; Python and JavaScript provide the surrounding application. The satellite module is spectral change detection, not a trained neural network.

## Save your work

Resources -> Export incident & route records downloads a JSON file. Reports are session-only: reset or page reload clears them. Reset also clears closures and stops movement. Image analysis artifacts remain in the local runs folder.
