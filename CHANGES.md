# Guided dashboard update

- Numbered next-action labels, completed-step count, progress bar and in-app instructions.
- Persistent working/done/action-needed/failed feedback, including error recovery.
- Pause route inspection, gate arrival, and leave failed steps retryable.
- Visible incident review/dispatch/completion controls; live journey distance and progress.
- Prevent duplicate rerouting-demo creation; preserve resource availability on dispatch errors.
- Incident display order now uses the C priority result directly.
- Document the exact C versus Python/JavaScript responsibilities in HOW-TO-USE.md.
- 21 passing automated checks; see VALIDATION-GUIDED.txt.

# Changes in this repair

- Replaced conflicting drawer/intake implementations with first-class Satellite Model and Manual Reports tabs.
- New manual submissions create exactly one scored incident, update statistics and show a map marker. Added coordinate/field validation and visible Verify/Complete actions.
- Satellite analysis displays real before/after/labelled imagery and geographic detection polygons. Candidates enter the same incident list automatically, remain unverified, and retain scene provenance. Exact duplicate pairs are not imported twice. Failed uploads clear stale analysis state.
- Removed the obsolete 16-node graph and hardcoded E10/node-14 rerouting walkthrough. Routes and vehicle movement use the supplied 778-vertex OSM road geometry through the C Dijkstra engine.
- Unified road closure/restoration and dispatch. Movement follows road vertices with distance-based interpolation, reroutes preserve position, occupied closed segments and unreachable routes hold units, and restored roads resume them. All active assignments are considered; on-scene units do not restart.
- Arrival is based on finishing travel, and completion releases resources. Reset stops all movement timers and ignores stale in-flight analysis responses.
- Added three real satellite test packages with previews/expected outputs, a standalone model CLI, threaded local server, configurable port, Linux/macOS launcher and current documentation.

Validation: 14 passing automated checks (4 C engine tests, 4 imagery tests, 6 Chromium browser tests). C randomized routing test compares 30 graphs to an independent reference. Standalone CLI returns 5 regions on the full supplied satellite pair. See VALIDATION.txt for test output.

Remaining scope: the image module is a spectral threshold model, not a trained neural network; road graph is bidirectional and does not model turn restrictions/live traffic; browser session data is cleared on reload/reset; overlapping crops are distinct inputs, so use fresh sessions for expected-count comparisons. See README.md and MODEL_CARD.md.
