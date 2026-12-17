# CLAUDE.md

Guidance for Claude Code (claude.ai/code) when working in this repository.

## What this project actually is

Project **LINKU** (PUCP / APSCO): a stereo vision system that **measures a thin
cable (tether) strung between two satellites**, in 3D, in the dark.

Hardware: **Raspberry Pi CM5** with two **Arducam HQ 477 (IMX477, 12 MP)**
cameras, currently fitted with the **Arducam C1508ZM04 8 mm f/1.6-f/16** lens.

The headline output is **not a dense point cloud**. It is a set of metric
scalars about the cable: arc length in metres, straightness, depth range,
diameter and curvature. A sparse point cloud of the cable is a by-product.

> Why this matters when reading the code: dense SGBM **fails** on a thin,
> textureless object, because there is nothing to correlate along the wire.
> The whole geometric pipeline exists to work around that. Treat "stereo
> photogrammetry" in old names and docstrings as a historical label.

## Running it

```bash
python3 main.py          # the application
python3 quick_start.py   # first-time setup guide
python3 tools/tablero_charuco_pdf.py   # the ChArUco board to print, A4, exact size
python3 generate_charuco.py   # the same board as a PNG, for screen and docs only
```

`main.py` does not require cameras. If `libcamera` or the sensors are missing it
starts in **"Processing Only Mode"**: you can process archived captures but not
take new ones. This is the normal path on a Windows dev machine.

```bash
# Camera checks (on the Pi)
libcamera-hello --list-cameras
libcamera-hello --camera 0 -t 2000

# Offline calibration diagnostics (no camera, no GUI, writes nothing)
python3 tools/analyze_calibration_sessions.py
python3 tools/replay_guided_session.py calibration_20260216_160735

# Logs
tail -f logs/stereo_photogrammetry.log
```

## Application structure

One PyQt5 window, a collapsible icon rail (56 px closed, 188 px open), a
`QStackedWidget` ([gui/main_window.py](gui/main_window.py)):

| # | Page | Class | File |
|---|------|-------|------|
| 0 | Dashboard | built inline | `gui/main_window.py` |
| 1 | Calibration | `CalibrationPage` | `gui/calibration_dialog.py` |
| 2 | Processing | `ProcessingPage` | `gui/processing_dialog.py` |
| 3 | AI | `AIPage` | `gui/ai_page.py` |
| 4 | Optics | `OpticsPage` | `gui/optics_page.py` |
| 5 | Simulation | `SimulationPage` | `gui/simulation_page.py` |

The Optics page embeds `calculate_cam/camera_dof_visualizer.py` by reparenting
that window's central widget, so the optics maths has one implementation.

**Pages 4 and 5 are readers and must stay that way.** The Simulation page
plots and tabulates what `tools/medir_esfera.py` and `tools/medir_cuarto.py`
already wrote into the experiment's CSV; it recomputes nothing. Three tabs,
one per CSV: the orbital sphere, the TV2 studio family, and the beam-tilt
sweep, which answers an operating question rather than a design one, since
the technician aims the fixtures by hand on the day. A figure on
screen that disagrees with a deliverable means the CSV is stale, and the fix
is to re-run the measuring script. It replaced a published HTML artifact,
which worked but lived in one account: `SIMULATION/experimentos/visor/` is
still the source of that artifact and is now the second implementation, so
prefer the page.

**The orbit diagram is drawn mirrored on X** (`ESPEJO_X` in
`gui/simulation_page.py`), so the box labelled L appears on the right and the
Sun of a given azimuth on the side opposite to the one it lights in the
frame. Jose chose that on 25 November 2026 as how he wants to read the
figure. It is **not** a correction and it must not be "fixed" back as a bug:
the measurement went the other way twice. The disparity `x_left - x_right` is
positive in 3 of 3 sampled rows, implying 13.1 m and 20.6 m on a 24.5 m cord,
and at azimuth 90 the left camera at x = -50 mm sees 27479 lit cord pixels
against the right camera's 2478, reversing exactly at 270. So the renders,
the CSVs and chapter 6 keep the measured orientation and only the diagram is
flipped; the widget says so on screen. One constant turns it off.

Its orbit diagram draws the scene, not just a disc of markers: the cord with
the wave it has in the render, the stereo pair at the near end with its image
frame, and a corner gizmo that names what each world axis is **in the
image**. Dragging turns the view and never the sun, which is said on the
widget, because the artifact's one control silently did both and that is what
made it unreadable. Four named views; three of them put the far end of the
cord to the right of the screen and the eye above the scene, since a positive
`pitch` puts the eye underneath and the plan view then comes out seen from
the floor.

**UI conventions.** Icons are SVG paths in `gui/icons.py`, never Unicode
glyphs: several of the glyphs this app used have no coverage in the fonts
shipped with Raspberry Pi OS and rendered as empty boxes on the target machine.
`gui/theme.py` holds the palette and a stylesheet applied to the QApplication in
`main.py` before any dialog can appear. The interface is in English.

## The cable measurement pipeline (the main path)

Processing page, mode **`Geometric (Wire Tracking)`**, which is the **default**
(`gui/processing_dialog.py:1061`). `Dense SGBM (Traditional)` is the fallback.

| # | Step | Entry point |
|---|------|-------------|
| 1 | Segment the cable into binary masks (L+R) | `open_cable_detection_tuner_with_switch()`, `edge_detection_tuner.py:1426` |
| 2 | Find the two endpoints (skeletonize, prune, geodesic-farthest pair) | `detect_wire_endpoints()`, `processing/endpoint_detector.py:771` |
| 3 | Trace the path: automatic **or** hand-drawn | `WireMethodChoiceDialog`, `gui/wire_method_choice.py:85` |
| 3a | Auto, **tried first**: resolve every crossing, then read the cable off the skeleton graph | `graph_tracer.track_wire()`, `processing/graph_tracer.py` |
| 3b | Auto, fallback when 3a does not reach the far endpoint | `SmartWireTracker.track_wire()`, `processing/smart_wire_tracker.py:88` |
| 3d | Not in the flow: globally optimal geodesic between the two ends | `geodesic_tracer.trace()`, `processing/geodesic_tracer.py` |
| 3b | Manual: user clicks points along the wire | `WirePathDrawerDialog`, `gui/wire_path_drawer.py:176` |
| 4 | Rectify both images | `StereoProcessor.rectify_images()`, `processing/stereo_processor.py:403` |
| 5 | Match left to right | `compute_disparity_from_wire_paths()`, `processing/stereo_processor.py:852` |
| 6 | Sparse 3D cloud of the cable | `generate_point_cloud_from_matches()`, `processing/stereo_processor.py:1441` |
| 7 | Metric scalars | `compute_wire_metrics()`, `processing/wire_metrics.py:56` |
| 8 | Export PLY/XYZ/PCD/OBJ | `PointCloudExporter.export_point_cloud()` |

### The one assumption to keep in mind

Step 5 matches **parametrically, not epipolarly**: the point at i% along the
left path is paired with the point at i% along the right path. This only holds
if both traced paths start and end at the **same physical points** on the cable
and traverse it at the same rate. When an endpoint is occluded or a path leaves
the frame, the error is systematic and silent. There is no epipolar check to
catch it.

The one failure this no longer allows is the two paths running in **opposite
directions**. Each path used to be flipped independently by its own endpoint
Y, so on a near-horizontal cable a few pixels of noise could invert one image
and not the other, silently pairing the start of one with the end of the
other. `orient_right_path_to_left` (`processing/stereo_processor.py`) now
orients the right path against the left over the whole resampled curve, logs
the margin, and warns below 1.15x; the decision lands in the result as
`right_path_flipped` and `orientation_margin`.

**The paths are traced on the raw photos and must be rectified before
step 5.** Mask, endpoints and trace all run on the image as the camera
wrote it; the matcher subtracts columns and the triangulation uses the Q of
`stereoRectify`, which only holds in rectified coordinates.
`StereoProcessor.rectify_path` does the conversion and the Processing worker
calls it on both paths. Until 15 December 2026 it did not, and nothing
showed it because with the Blender calibration (identity rotation, no
distortion) rectifying moves nothing. With a real calibration it moved the
columns 65 px one way in the left image and 61 px the other way in the
right: on a real TV2 pair the cable came out 7.0 m long, against 38.0 m
with rectified paths and 39.7 m by row matching. Any new caller of
`compute_disparity_from_wire_paths` owes it rectified paths.

Triangulation is written out by hand (`processing/wire_metrics.py:95`), not via
`cv2.triangulatePoints` or `cv2.reprojectImageTo3D`, neither of which is used
anywhere in the repo.

`compute_wire_metrics` drops points with `disp <= 0` or `Z` outside 0.05 to
50.0 m **before** computing arc length, so `total_length_m` under-reports if a
mid-wire segment gets filtered.

### The graph tracer, which is now tried first

`SmartWireTracker` decides **one crossing at a time**: it steps, picks a
branch from a weighted formula, and discovers a wrong turn much later, if
at all. `processing/graph_tracer.py` asks a different question. The
skeleton of the mask is a graph, nodes where strands meet and edges where
the cable runs alone, so a crossing is not "where do I step next" but
"**which two of these branches are the same strand passing through**".
Answer that at every node and the cable reads off the graph.

Two things had to be right before it worked at all, both worth knowing
before touching the file.

**Thinning does not turn a crossing into one node.** A cable with real
width crosses itself and the skeleton produces *two* T nodes a few pixels
apart, joined by a stub. On the mask that prompted this, 27 nodes of
degree 3 and only 3 of degree 4, with the shortest edges 3 to 6 px at a
wire radius of 4.4. A degree-3 node has no pair to make, so the walk dies
at the first crossing. Branch pixels are dilated before labelling, which
glues each split crossing back into the single node it physically is.

**The walk has to be a search.** Reduced to a few dozen edges instead of
tens of thousands of pixels, the tracer can afford depth-first search with
backtracking, and it keeps the path that reaches the far endpoint
**covering the most cable**, not the shortest one. Bounded by both an
expansion cap and a 3 s wall clock, because three real frames otherwise
ran 15 to 18 s.

Measured over 60 fresh synthetic scenes with `tools/audit_tracer_jumps.py`,
which scores agreement with the true centreline **and** audits how many
traced pixels fall off the mask:

| tracer | true-path F1 | knots | loops |
|--------|--------------|-------|-------|
| `SmartWireTracker` | 89.0 | 81.0 | 86.5 |
| graph, first version | 96.0 | 95.7 | 94.9 |
| **graph, half-edge model** | **98.9** | **99.8** | **99.3** |

Wins 20, loses 2, ties 38, and 0.09% of its pixels fall off the mask
against the DFS's 0.57%. On catenary, smooth and straight, which is what a
tensioned tether is, both tracers sit at 100.0 and always have.

**The route is a walk, not a simple path.** This is the correction that
took it from 96.0 to 98.9 and it is easy to get wrong again. Each skeleton
edge used at most once makes the right answer unreachable as soon as the
cord crosses itself: merging a crossing into one node means both strands
share the short edges reaching it. Measured against ground truth, one knot
scene walks three of its edges twice and one tangle walks a 710 px edge
twice, and thickness does not give them away (1.0 to 1.3 radii). What is
consumed once is a **half-edge**, leaving node n along edge e.

**And the objective must count each edge once however often it is walked.**
An intermediate version allowed a second traversal only of dead ends,
which fixed hairpins and dropped catenary and smooth from 100.0 to 89.0,
because maximising distance *walked* rewards a detour the moment a
repeated edge counts twice.

**Where the cord doubles back, the trace runs twice.** The skeleton of a
tight hairpin is one line up the middle of the fused blob, so the graph
says "one branch" about a place the cord passes through twice, and the
trace goes up the middle instead of round. Width identifies the fused
stretches and also says where the two strands lie, at plus and minus
(DT - r) from the shared skeleton, but **width cannot decide whether
there are two**: the cord's own thickness varies, so on a smooth curve
262 skeleton pixels read 1.86 times nominal and not one had a second
strand anywhere near. Splitting on width alone dropped the smooth family
from 100.0 to 94.9.

The signal that does decide comes from the walk. The search already
reports which edges it had to traverse **twice**, and it needs an edge
twice exactly when the cord goes up a stretch and back down it. So
`trace()` runs the search twice (`SPLIT_REPEATED_EDGES`): the first walk
says where the cord doubles back, those edges are split into their two
strands, and the second walk decides again on the graph that now has
them. On a smooth curve no edge repeats, so nothing is a candidate and
the simple families cannot be touched, which the measurement confirms to
the decimal.

Two guards on the replacement, both necessary. It must still reach the
far endpoint, and it must come back with **no more repeated edges than it
started with**. Without the second, the failure is not a near miss: on one
knot the first walk was already repeating eight edges, meaning the pairing
had failed and the route was wrong before anything was split, and
splitting handed that lost search more rope. It returned repeating
thirteen and the traced length went from 1.39 to 1.84 times the truth,
one scene accounting for almost the whole knot family's loss.

Over the 60 scenes, against the same tracer without the second pass:
traversal order 85.1 against 83.6, absolute arc-length error 10.9%
against 11.1%, coverage 97.6 against 97.7, 1.13x the runtime, 12 edges
split in all. Wins order on 4 scenes and loses on 1, that one being a loop
whose two legal traversal directions the split reshuffled, which is the
pre-existing loop-order gap and not new. The clearest win is a tangle that
went from 36.7 to 99.9 on order, which is the difference between a path
stage 5 can pair and one it cannot. `tools/check_fused_strands.py` tracks
the fused stretches walked on both sides, 8.2% to 14.2%; read it knowing
its denominator is width-based and therefore counts thick single cable
too.

**That 90.9 was never the ceiling it was quoted as.** It is what the DFS
reaches when handed perfect endpoints, which is a property of the DFS, not
of the problem. The graph tracer passes it with the endpoints the shipped
detector finds.

**The agreement metric densifies before scoring, and must keep doing so.**
It used to score only the vertices a tracer returned, and a tracer that
returns two points 113 px apart has both of them on the cable, so the
straight line between them was free: one coil scored a perfect 100.0 while
inventing 93 pixels. Three defects were invisible until the instrument
could see them. Audit any new tracer with `tools/audit_tracer_jumps.py`,
and read its "px inventados" column, not its jump count: the DFS returns a
polyline with 12 px steps along the cable, which that column flags as 46
false positives in 60.

**On real frames, measured as the pipeline actually runs** (graph first,
DFS whenever the graph result is rejected), against the hand-drawn masks
of the 20 real pairs:

| | cable covered | precision | seconds |
|---|---|---|---|
| DFS alone | 63.8% | 56.3% | 6.62 |
| **graph, DFS as fallback** | **69.8%** | **60.0%** | **1.23** |

The graph answer is used on 16 of the 20 frames and rejected on 4.

**Two guards decide that, and both are necessary.** Reaching the far
endpoint is the first, and it is not sufficient: one real frame reached
the end having covered 0.9% of the mask, because the pairing sent the
path down a shortcut that happened to arrive. So a result is also
rejected when it covers less than `MIN_MASK_COVERAGE` of the mask. On
synthetic scenes the pair of guards fires once in forty, so they are not
quietly throwing away good paths.

**Build the graph at 960 px, not at capture resolution.** This was worth
more than any other single change here: the three slowest real frames went
from 15 to 18 seconds down to 0.03, *and* their coverage rose (43% to 60%,
27% to 53%). Speed was expected; the accuracy was not, and the reason is
that a skeleton taken at full resolution carries edge-noise junctions that
simply are not there at half. Two of the 18 seconds were a separate bug
worth not repeating: `np.nonzero(lab == i)` once per node scans the whole
frame per node, 92 times.

### The geodesic tracer, and where each tracer belongs

`SmartWireTracker` is a greedy walk: it steps, picks a branch by a weighted
formula, and backtracks when stuck. `processing/geodesic_tracer.py` is the
textbook formulation of the same problem, the minimal geodesic path of
Cohen and Kimmel between two prescribed points, which is a global optimum
rather than a sequence of local choices. Measured over the same 60 scenes
with `tools/benchmark_geodesic_tracer.py`:

| shape | SmartWireTracker | geodesic | note |
|-------|------------------|----------|------|
| catenary, smooth, straight | 100.0 | **100.0** | 0.06 s against 1.93 s |
| coil, loop, knot | 80 to 90 | 43 to 60 | the geodesic shortcuts the crossing |

So the choice is not which is better, it is which shape is in front of the
camera. **A tensioned tether between two satellites is a catenary and does
not cross itself**, and on that class the geodesic matches the tracker
exactly, 32 times faster, with no parameters to tune and no branch
decisions to get wrong. On self-crossing shapes the isotropic minimal path
has a known failure, documented in Chen and Cohen's survey: the cheapest
curve jumps the crossing. The literature's fix is a curvature-penalised,
orientation-lifted metric; `trace_curvature()` implements one and **did not
recover the gap** in the settings swept so far, so it is not a drop-in.

The other reason to prefer the geodesic where it applies: its cost comes
from the segmenter's `predict_proba` directly. Thresholding into a binary
mask discards the model's uncertainty exactly where masks are weakest, and
the geodesic does not need the threshold at all.

## The AI page

Real trained model, but **classical ML, not deep learning**. There is no torch,
tensorflow, onnx or tflite anywhere in the repo.

- `RandomForestClassifier` from scikit-learn, per-pixel binary cable/background
  segmentation (`gui/ai_page.py:91`).
- Per-pixel features live in **`processing/mask_features.py`**, shared by
  the app trainer, the offline trainer and the inference path. They used to
  be copied into all three with nothing checking the copies agreed. The
  pickle records `feature_version`, and a model whose column count
  disagrees with it is refused rather than run on the wrong columns.
  - v1 is the original nine: B, G, R, H, S, V, 3x3 blur, 9x9 blur, local
    contrast. Every one describes the *colour* of a pixel.
  - v2 adds the *shape* of its neighbourhood: Hessian ridge response at
    three scales, which is the classical detector for vessels and cracks
    and therefore for a cable, plus differences of Gaussians, gradient
    magnitude, local deviation and the morphological hat transforms. 22
    columns, 13 ms at 256x192.
- Trains at 256x192, augments with flips and brightness, balances 1:4.
- Pickled to `data/models/mask_model.pkl`. **The shipped pickle is not a
  RandomForest and not trained by this page.** It is a
  `HistGradientBoostingClassifier` from `synthetic/train_mask.py --model hgb
  --features 2 --target 960x720 --mix-real`, and on the four real pairs it
  never saw it scores IoU 0.851 against the GUI model's 0.516, F1 0.920
  against 0.665, clDice 0.977 against 0.893, in 4 MB against 11. Retraining
  from the AI page overwrites it with a weaker model; compare first with
  `tools/compare_mask_models.py`.
- **The feature set and the working resolution are what won, not capacity.**
  An earlier round concluded the opposite, that only an unshippable 430 MB
  forest could beat the incumbent. It was measuring the wrong axis. At
  256x192 the cable is about three pixels wide and the mask is then
  multiplied back up by seven and a half, so most of the error was
  quantisation. Same model at 512 gives IoU 0.758, at 960 it gives 0.851.
  The cost is runtime: 0.09 s per 4056x3040 frame for the old model, 2.05 s
  at 512, 7.10 s at 960. The segmenter runs on the ground, so that is
  affordable, and `mask_model_r512.pkl`, the same recipe at `--target 512x384`, is the
  one to regenerate when it is not. Neither candidate is versioned: both
  come back from `synthetic/train_mask.py` in half an hour.
- Consumed as an **optional alternative segmenter at pipeline step 1**, in
  `_apply_ai_mask` (`edge_detection_tuner.py:1345`).

**How the two segmentation modes interact.** The tuner holds a `_ai_mode` flag.
Pressing "Aplicar modelo IA" turns it on; touching any classical parameter turns
it off (`_schedule_update`). Everything that needs the final mask must call
**`refresh_mask()`**, which dispatches on that flag. Calling `update_detection()`
directly forces the classical method and silently discards the AI mask, which was
a real bug: both exit paths did exactly that, so the trained model was a preview
only and never reached the pipeline. If you add a new exit path, use
`refresh_mask()`.

Saving to the dataset while in AI mode now asks for confirmation first, because
training the model on its own unverified output reinforces its errors.

Two caveats worth repeating to the user before they trust it:

1. **The reported F1/precision/recall are training-set scores**
   (`gui/ai_page.py:187` predicts on `X_tr`, the same array passed to `fit`
   five lines earlier). There is no held-out split, so
   the numbers are optimistic by construction.
2. **The second model does not exist.** `PATH_MODEL_PATH` is never written,
   `_train_path_model()` is a "Próximamente" placeholder, and the matching
   "Opción 3 - IA Wire Tracker" button is permanently disabled
   (`gui/wire_method_choice.py:212`).

## Datasets

`utils/dataset_manager.py` manages two independent on-disk sample stores with
the same class, with perceptual dedup (64x64 gray MD5):

```
data/ai_dataset/mask_dataset/   # images + masks, for the RandomForest
data/ai_dataset/path_dataset/   # images + masks + paths JSON, for the model that does not exist yet
  images/0001.jpg, 0001_right.jpg
  masks/0001.png,  0001_right.png
  paths/0001.json  {"left": [[x,y],...], "right": [[x,y],...]}
```

Browse either with `DatasetViewerDialog` (`gui/dataset_viewer.py:135`).

### Synthetic data (`synthetic/`)

Neither model has enough real data, so `synthetic/` generates both datasets.
See `synthetic/README.md`. Four things to know before using it:

- **The branch scorer has no domain gap.** `SmartWireTracker.__init__` takes
  `(mask, start, end)` and every feature comes from the distance transform of
  that mask, so a synthetic mask and a real one are the same kind of object.
  The segmenter *does* see pixels, so `train_mask.py` evaluates on real
  samples it never trained on and prints that number separately.
- **`synthetic/branches.py` is the harvester** the D5 report lists as the
  blocker for Model 2. It drives the real tracker along a known path, so the
  features are identical by construction to what the tracker computes at run
  time. Changing `FEATURE_NAMES` invalidates every stored shard, and the
  loader checks for it.
- **Constants in `config.py` were measured**, by
  `tools/measure_real_samples.py`, off the 26 real pairs. Re-run it with
  `--compare` after adding real samples, and with
  `--set mask --set path` to check what the shipped files actually contain:
  the path set once drifted to three times the archive's foreground
  fraction and nothing caught it, because only the generator was ever
  sampled, never the data on disk.
- **Cord thickness sets the topology of the mask**, so it is solved from the
  foreground target and never sampled freely. A fat cord fuses neighbouring
  strands into one blob, which erases the crossings the tracker exists to
  resolve and buries the ends `endpoint_model` is supposed to find. For the
  same reason the generator guarantees not only that the curve is open
  (`geometry.MIN_END_SEPARATION`) but that **both ends are visible as ends**
  in the painted mask (`geometry.ends_are_free`), which is a different and
  stricter condition.

Output lands in `data/synthetic/`, which **is** gitignored, unlike
`data/captures/`.

`SIMULATION/experimentos/*/vistas/` is the one derived image folder that **is**
versioned, 1.7 MB of 1000 px copies written by
`tools/armar_vistas_simulacion.py`. `data/captures/` is ignored, so a clean
clone and the Raspberry have the measurements and not one image, and a
measurement nobody can look at cannot be audited. They carry gamma 0.42
already applied, so the page that reads them must not apply it twice.

Three learned components sit beside the hand-written code. **One of them
is on by default, and it is the only one that ever won the end-to-end
measurement.**

- `processing/pair_model.py`, `LINKU_PAIR_MODEL=0` to disable. It decides,
  at each node of the skeleton graph, which two branches are the same
  strand passing through. True-path F1 **96.4 against the geometric
  rule's 95.2** over 60 fresh scenes, and **96.4 against 91.3 on knots**.
  0.4 MB. Trained by `synthetic/train_pairings.py` on labels that are
  exact, because the generator knows the true centreline and therefore the
  true pairing. It refuses to load a pickle that did not record
  `beats_geometric`, same guard as the other two.
  - **Why this one works where the branch scorer did not.** The branch
    scorer scored one step of a pixel walk, and at a crossing the two
    strands are locally identical, so the evidence was not in its input.
    Here the unit is a pair of whole branches and the features are their
    properties: the direction each leaves in, how far it runs, how thick
    it is. Those do differ between the right pairing and the wrong one.
  - Headroom, measured before fitting anything: a perfect pairing scores
    96.9 against the geometric rule's 94.6, and 97.2 against 83.4 on
    knots. The model collected most of it.

The other two are **off by default**, both measured to the end and both
found not to pay. The verdict
metric is `synthetic/evaluate.py`: F1 of the trace against the true
centreline on fresh scenes, never the tracker's own coverage, which counts
mask pixels visited and rewards wandering.

- `processing/branch_scorer.py`, `LINKU_BRANCH_SCORER=1`. Wins offline twice
  (0.838 against 0.714 per decision on the corrected dataset) and still
  loses end to end: true-path F1 89.1 against the formula's 90.0 over 40
  fresh scenes, at 4.5x the runtime. The formula already traces at 100%
  precision when the endpoints are right. `tools/benchmark_branch_scorer.py`.
- `processing/endpoint_model.py`, consulted from `detect_wire_endpoints`.
  The flag now takes three values, not two.
  - `full`: the model scores every skeleton pixel and answers alone. F1
    83.7 against the classical 88.1. It finds the ends better (83% against
    78% within 25 px) and traces worse, because a classical miss lands on a
    skeleton tip, which is a safe seed, while its own miss lands mid-cord
    on a crossing and the trace starts lost.
  - `1`: **rerank**. The classical detector runs and publishes its
    clustered candidates (`EndpointDetector.candidates`); the model picks
    the pair from that shortlist, ranked by its score plus the geodesic
    span the classical rule maximises. Every answer is therefore one of the
    candidates the classical detector was already choosing between, so the
    expensive failure cannot happen. F1 87.8 against 88.1, 5 wins to 4
    losses: a tie, not a loss, and it wins on loops (90.0 against 87.1).
  - Still **off by default**. The honest reason it cannot win more: the
    clustered shortlist has a median of **2** candidates, and with two
    points there is nothing to choose. Seeding with the TRUE ends gives
    90.9, so the whole stage is worth at most 2.8 points.
  `tools/benchmark_endpoint_model.py`, `tools/sweep_endpoint_gate.py`.

**The remaining trace losses are wrong turns at self-crossings, not mask
breaks,** on the synthetic benchmark. On real frames the masks do break,
and that is the graph tracer's open problem rather than the DFS's. This was stated the other way round here until it was measured:
over the 60 benchmark scenes, **1 mask in 60** has a break the centreline
actually spans, while **42 in 60** bring the cable within 2.5 radii of a
distant part of itself. The geodesic tracer below confirms it from the
other side: at its shipped cost steepness it never once leaves the cable,
so there was no gap to bridge, and it still loses on those same shapes by
taking the shortcut across the crossing.

That also explains the branch scorer's two failures to pay. At a crossing
the two strands are locally identical, so the information a per-decision
classifier would need is not in its input. What disambiguates a crossing
is global: the cable does not turn sharply. See
`Documentation/Investigacion/Trazado_IA/` and `processing/geodesic_tracer.py`.

All three trainers checkpoint and resume on CPU.

## Capture: one pair, or a burst

A single pair is `StereoCamera.capture_stereo_pair()`: one fresh
`libcamera-jpeg` per photo, two threads, `-t 2000` so the AE settles. That
process start is the cost, not the sensor, so it does not scale to a tanda.

**Burst mode** is `camera/burst_capture.py`, reached from the dashboard
button `Continuous Capture (Burst)` through `gui/burst_dialog.py`. It keeps
**one process per camera alive for the whole run**. Four facts decided its
shape, all from the official Raspberry Pi camera documentation:

- **`rpicam-still` has no burst mode and the docs say so**, proposing
  `rpicam-vid --codec mjpeg --segment 1` instead, which writes one JPEG per
  frame. That is what this uses. Do not "fix" it back to a still command.
- **The resolution does not drop.** `--mode` applies to "stored videos and
  stills", so `--mode 4056:3040:12:P` reads the full sensor on the video
  path too. What changes is the encoder.
- **Therefore `--quality` matters.** rpicam-vid defaults to **50**, which is
  a real and silent loss on a 1 px wire. The dialog defaults to 95.
- **`--sync server` / `--sync client`** aligns frame starts within tens of
  microseconds for two cameras of the same model on the same Pi. The client
  must start first. It costs a run-in of about 100 frames before the sync
  point, a number that lives in the tuning file, so the pairing takes the
  **last** `n_pares` of each camera rather than discarding a fixed count.
  At a low frame rate that run-in is long: 100 frames at 2 fps is 50 s, and
  the dialog says so before you press.
- **The 3A is not shared.** The docs are explicit that two processes cannot
  synchronise exposure and white balance. Left on auto, the two cameras
  re-decide mid-run and the pair stops being comparable, so the dialog warns
  and offers `--shutter`, `--gain` and `--awbgains`.

**A burst frame and a single photo do not share a geometry, and the
calibration is made of single photos.** Measured on 11 December 2026 by
matching background features between a still and burst frames from the same
camera, same tripod, 38 s apart: the burst is the still scaled by **0.7102**
about the image centre (0.7102 left, 0.7107 right, centre moves 0.3 px), so
one of the two paths is reading a centred 2880x2160 of the sensor despite
the identical `--mode`. Which one, and why, has to be read on the Pi from
the mode and crop each command reports. Until then a calibration applies
only to frames taken the way its board photos were taken: with the 10
December calibration as written, a burst puts the far wall of the studio
beyond infinity and the 18 m cord at 42 to 49 m; with the camera matrix
rescaled by 0.7102 the same pairs give 12 to 17 m, against 15.8 m from the
single photo taken a minute earlier.

A burst writes **one folder per pair**, `stereo_<ts>_0001/left.jpg`, which
is the same shape a single capture already has, so nothing downstream
changed.

**The achieved rate is never estimated, only measured.** `ResultadoRafaga`
reports pairs, seconds and ms between pairs for the run that just happened,
and `tools/probar_rafaga.py` sweeps requested rates on the Pi to find the
real ceiling. `--seco` prints the commands without a camera, which is the
only part of this reviewable off the Pi.

**`gui/capture_browser.py` is deliberately not part of the pipeline.** It
opens over all of `data/captures` whenever you want, so it stays enabled in
Processing Only Mode. Thumbnails decode at `cv2.IMREAD_REDUCED_COLOR_8`,
1/8 straight out of the JPEG decoder, never assembling the 12 Mpx frame:
480 sessions build in 0.8 s and all their thumbnails land within ~12 s.
Deleting removes the whole pair folder, after a confirmation naming the
count and the megabytes. Incomplete sessions get their own filter, because
they are what you clean first: of the 481 folders in the archive, 466 have
an image.

## Calibration

### How it works today

`CalibrationPage`: you press Start, a **countdown** runs, one pair is shot, it
waits, shoots again, and so on. All images are processed **at the end**. There
is no live feedback and no way to reject a bad frame as it happens.

Board: **ChArUco 5x7, 37 mm squares, 29.6 mm markers, DICT_6X6_250**
(`config/camera_config.py:56`).

**Print `charuco_5x7_37mm_A4.pdf`, from `tools/tablero_charuco_pdf.py`, not
the PNG.** `generate_charuco.py` draws 2480x3508 px for 300 dpi, which is a
38.608 mm square and a 193x270 mm board: in A4 that leaves 8.5 mm of margin,
less than a printer can reach, so the driver shrinks the page and the square
comes out smaller than the file says. That already happened here, which is
where the measured 37.0 comes from, 95.8% of 38.608. The PDF places the
board at its true physical size with 12.5 and 19 mm margins, reads the
parameters from `config/camera_config.py` instead of repeating them, and
prints on the sheet what the board has to measure once printed. The ruler is
the board itself rather than a separate bar, because 259 mm shows a 1% scale
error as 2.6 mm where 100 mm would show 1.0 mm.

**Sizing the PDF to fit does not stop a printer that always scales.** Two
prints on Jose's printer, at nominal 38.608 and 37.0 mm, both came back at
0.958 of nominal, agreeing to 0.10%. A factor independent of the content
size is "fit to printable area", which shrinks the sheet whether or not it
had to; the implied printable area is 201 x 284 mm. So the margin check in
`tablero_charuco_pdf.py` warns instead of aborting, because the way out is
to ask for a **bigger** board on purpose and let the shrink land it where
you want (`escala_tablero.py --objetivo`), which the old hard error made
impossible.

**Whatever comes out of the printer, the measurement governs.**
`tools/escala_tablero.py` turns the measured width and height into
`charuco_square_size_mm` by least squares, weighting each axis by its number
of squares, and `--aplicar` writes it to `config/camera_settings.json`.
Measure the whole board, never one square: the same +-0.5 mm of ruler is
0.20% of scale over 7 squares and 1.41% over one, which on an 18 m tether is
36 mm against 254 mm. It also flags a width/height disagreement above 0.3%,
because ChArUco assumes square squares and an anisotropic print is an error
no calibration parameter can absorb.

Calibration captures at **full resolution (4056x3040) with an explicit
`--mode`** (`config/camera_config.py`, `get_libcamera_cmd`). This matters:
`fx = f/pixel_size`, so calibrating at one resolution and capturing at another
invalidates the result, and two IMX477 modes **crop** as well as bin, so you
cannot simply rescale. This was fixed after the archived sessions were taken.

### State of the current calibration

`data/calibration/calibration_data.json` is flagged **`is_good_quality: False`**
by the system itself: error 1.53 px, shot at 1920x1440, and `cx = 694.8` on a
1920-wide image where it should sit near 960. That 265 px offset is the
signature of the `[tx,ty]` vs `[cx,cy]` degeneracy.

`calibration_data_blender_sim.json` has error 0.0 and `images_used: 0`. It is
**not a fit**, it is the ground truth of the Blender simulation written out
directly. Correct for simulation work, meaningless for hardware.

### Diagnosis of the 23 failed sessions

Measured over 424 archived frames: median board tilt **4.4°**, only 39% above
5°, and **not one frame above 45°**. With the board near-frontal the focal
length is mathematically unrecoverable, because a longer focal at a greater
distance produces an identical image. More frames of the same pose would never
have fixed it.

Reprojection RMS is **not** a quality metric. It is the training residual the
optimizer just minimised. Use the parameter covariance instead. OpenCV's
`stdDeviationsIntrinsics` gives only its diagonal, so
`calibration_guidance.intrinsics_covariance` rebuilds the full matrix from the
`projectPoints` Jacobian with the per-view poses marginalised out by a Schur
complement, and takes the scale from OpenCV.

### The guided flow, which is now the primary one

| File | What it holds |
|------|---------------|
| `camera/calibration_guidance.py` | Per-frame gates, degeneracy and novelty tests, parameter uncertainty, convergence, and Max ERE from the full covariance |
| `camera/guided_session.py` | Judges each photo and keeps the tally. A rejected photo does **not** consume a slot, so asking for 15 yields 15 in which the board reads in both cameras |
| `camera/pose_guidance.py` | Generates the pose to ask for next and projects it into both cameras |
| `gui/guided_calibration.py` | The worker thread and the status panel |
| `tools/analyze_calibration_sessions.py` | Retrospective diagnosis over the archive |
| `tools/replay_guided_session.py` | Replays archived sessions frame by frame, no hardware |

The three `camera/` modules import neither a camera nor PyQt, by design, so all
of them can be exercised offline.

**The clock fires, the outline only suggests.** A full-resolution pair is
taken every N seconds (`Seconds between photos`, default 10) whatever the
board is doing. Each photo is judged the moment it is taken, in the worker
thread, on a 960 px copy: kept when the board reads in **both** cameras,
otherwise deleted from the session folder, the reason shown, and the same
pose asked for again. A discarded photo does not consume a slot. The preview
is analysed only to guide: where the outline is, the current tilt, which way
to move.

It used to be the other way round: the session fired by itself when a preview
frame was sharp, still and on the drawn pose. On the Raspberry that gave
**2 photos in 10 minutes** on 10 December 2026, because the board had to match
the outline and be still in the same analysed frame at about two frames a
second, and Jose asked for the clock to rule. Do not bring the automatic
trigger back as the default.

The poses asked for come from `POSE_SCHEDULE` in `camera/pose_guidance.py`:
consecutive entries change tilt range, lean direction, in-plane spin,
position and size all at once, and every four rows visit the four tilt bins.
The previous generator filled one bin before the next with the same spin and
size, so the first three targets were 5, 2.5 and 7.5 degrees and looked like
the same photo requested three times.

The session refuses to report itself complete until the
accepted views cover four tilt bins (0-10°, 10-30°, 30-45°, 45-70°) with at
least 3 each, and `Finish with the views collected` is the deliberate way out
when a pose cannot be reached. **The bins must stay contiguous.** They were
(0-10, 15-30, ...) and a board at 12° fell in no bin at all, so the session
rejected it saying the tilt was outside the useful range, which it is not. A
hand-held board sweeps through every angle, so a gap discards good views.

The legacy countdown flow is still present behind `Legacy flow (countdown)`.

**Calibrating from a burst** is `tools/elegir_rafaga_calibracion.py`: it walks
a long burst taken with the board, drops every pair whose corners moved more
than 2 px against the pair before **and** the pair after (rolling shutter
skews a moving board, it does not only blur it), keeps the sharpest pair of
each stop, and spreads the final N by farthest-point sampling over tilt,
position, spin and distance. It writes a session folder and calibrates
nothing. The reason to prefer it over stills is the geometry mismatch
described under burst mode. Tested only on a fake burst built by repeating
the 10 December stills; no real board burst exists yet.

`Documentation/LINKU_Experiment_TV2/Registro_20261211/` is the field record
of the 11 December session: the notebook pages, their transcription as CSV
(lux every metre along the cord, fixture positions) and 29 reduced photos.
It also holds what was derived afterwards, `validacion_corrimientos.csv` and
`criterios_pipeline.csv`, and their figures: `tools/fig_resultados_tv2.py`
writes each one in Spanish to `Registro_20261211/figuras/` and in English to
the report's `Images/`. `tools/armar_presentacion_resultados_tv2.py` builds
`Documentation/presentacion_resultados_tv2.pptx` from the Spanish set, with
the helpers of `armar_presentacion_luis.py`.

`SIMULATION/experimentos/tv2_real_11dic/` is the studio rebuilt in Blender
from that record, to compare render against real frame: `tv2_real_modelo.py`
(geometry and photometry, no `bpy`), `render_tv2_real.py`, and
`tools/tv2_real_ajustar.py` / `tools/tv2_real_comparar.py`. Its
`RESULTADOS.md` separates what was measured from what was fitted. The
renders use a **150 mm baseline** while the calibration in use says 137.8 mm
and nobody has put a ruler on the prototype, so triangulate those renders
with 150 and do not compare their disparities with the real pairs.

**In that scene the fixtures point square at the cord and the five flags
are equal, and neither is fitted.** Jose corrected both on 16 December 2026
against the exterior render, and photo 153 of the record shows it. The
first version fitted an aim offset along the cord per fixture, which
rotated them up to 13 degrees in plan and bought a lux RMS of 362 lx with
a montage that never existed; with the aim square it is 852 lx, and the
dark last 2 m and the peaks sitting 1 m camera-side of each fixture are
not reproduced. Do not free the aim again to recover the fit.
`--modo fotos` renders the scene from where four record photos were taken,
into `como_las_fotos/`, which is how to check a change to the montage.

**The flag's upper edge is a switch, not a dial, and it is still
unmeasured.** The studio gave the size on 17 December 2026: two 48 by 48
inch panels per fixture, vertical and unfolded, 1.219 by 2.438 m, which
confirms the 1.2 m read from photos 145 and 168. At 1.7 m from the fixture
the lamp-to-cord ray passes at 2.742 m, so over 195 sampled rays an edge at
2.65 m blocks **none** of them and one at 2.80 m blocks 71, exactly those
facing each fixture, dropping the modelled profile from 2500 to 530 lx.
With a 2.438 m panel that threshold is the flag's foot at 0.31 m off the
floor. The same day Jose corrected the cord to 1.0 mm (the notebook said
1.5, neither from a caliper). The lux is linear in each fixture's candela,
so solve the five by NNLS and sweep the geometry instead of running
differential evolution: over a rigid shift of the lux marks the error is
803 lx at zero, 442 lx at 1.25 m one way and 592 lx at 1.00 m the other, so
about a metre of disagreement between the two tapes accounts for half the
error, and **which way is undetermined** because the sign depends on that
switch. A single fixture lit alone peaks exactly at its own station, 3.5 m
wide at half maximum, so no choice of intensities moves a peak off its
fixture.

**Stereo depth from that session is right at the frame centre and wrong
towards the edges** (far post 19.7 m at centre against 19.9 by tape, 15.5 m
at the left edge, 29.2 m at the right), because the calibration stills saw
only the central 71% of the burst field. Direction holds across the whole
frame: the three noted post displacements come back to 0.1%. So a length
from those bursts is not a measurement of the tracer or the matcher alone.

## Things that will trip you up

**`edge_detection_tuner.py` looks like a dev tool but is load-bearing.** It sits
at the repo root and has its own `main()`, yet
`gui/processing_dialog.py:1526` imports `open_cable_detection_tuner_with_switch`
from it. It is the **only** way the app produces cable masks. Do not move or
delete it. It also imports back into `utils/` and `gui/`, so running it
standalone needs the repo root on `sys.path`.

**Deliberately unused code, kept on purpose.** Do not "clean" these away:

- `processing/wire_matcher.py`: epipolar NCC matcher. Its only consumer is
  `StereoProcessor.compute_disparity_wire_guided()`, which the GUI never calls.
  Kept because it does **not** rely on the parametric assumption described
  above, and is the obvious fix if that assumption starts failing. Not yet
  validated on real data.
- `StereoProcessor.process_wire_masks()`: headless version of GUI steps 2-3,
  useful for batch scripts.

Both carry a `[SIN USO EN EL FLUJO ACTUAL]` banner in their docstring. If you
add more dead-but-intentional code, mark it the same way.

[`ARCHITECTURE.md`](ARCHITECTURE.md) is the same map written for a person
rather than for Claude: where each folder is, which four reading paths exist
depending on what you came for, and the five things that trip a newcomer. It
is in Spanish, like the rest of the internal notes, and it is not loaded into
a session, so put the long prose there rather than here.

**`data/captures/` and `data/calibration/` are versioned** (180 and 1073 files).
`.gitignore` tries to exclude `data/captures/`, but the rule was added after the
files were committed, so it has no effect on them. Decide deliberately before
adding more.

## Critical configuration

### Camera setup (on the Pi)

`/boot/firmware/config.txt`:
```
camera_auto_detect=0
dtoverlay=imx477,cam0
dtoverlay=imx477,cam1
gpu_mem=128
```
Reboot after changing.

### Resolution (`config/camera_config.py`)

```python
max_resolution     = (4056, 3040)   # full sensor
capture_resolution = (4056, 3040)   # photos AND calibration
preview_resolution = (1920, 1440)   # live view only
sensor_mode_bits   = 12
framerate          = 15
```

### The three sensors the prototype must accept

The IMX477 is what exists; the plate is built so two others drop in. The
B0308 (IMX708) used to be recorded in `config/camera_config.py` and
`camera/stereo_camera.py` as the chosen flight sensor and **is not**: it
cannot be obtained, so it can never be measured.

Measured against the official drawings, the HQ (IMX477) and the Global
Shutter (IMX296) are the **same mechanical part**: 38x38 board, four ø2.5
holes on a 30x30 grid, CS mount, optical axis at the centre of that grid.
Swapping between them needs no adapter. Only the Hawk-eye (OV64A40, 25x24
with an integrated lens) does. Full spec, and what is still missing from
Arducam, in `Documentation/interfaz_mecanica_camaras.md`.

The one optical constraint that decides a purchase: the IMX296 is 1456x1088,
so with the 6 mm lens a 1 mm cord is **0.59 px at 3 m**, under one pixel and
unsegmentable. With the 16 mm telephoto it is 1.57 px, the same regime as the
IMX477 at 1.72 px with its 8 mm. The telephoto is not an option, it is the
only configuration in which the global shutter works at all.

### Optical discipline

The focus and aperture rings must be **set and locked before calibrating** and
not touched afterwards. Moving focus changes the focal length, and `fx` is the
focal length in pixels: 1% of drift is 1% of scale error on every reconstructed
distance. Calibrate on the **integrated support** that will be used for the
experiment, never on a different mount.

Full derivation, with the illumination requirements, in
`Documentation/LINKU_Deliverable_DarkRoom_Illumination/`.

## Data layout

```
config/camera_settings.json               camera settings
data/calibration/calibration_data.json    active calibration (see caveat above)
data/calibration/calibration_YYYYMMDD_HHMMSS/   sessions
data/captures/stereo_YYYYMMDD_HHMMSS/     stereo pairs
data/ai_dataset/{mask,path}_dataset/      training samples
data/models/mask_model.pkl                the RandomForest
data/results/                             exported PLY/XYZ/PCD/OBJ
logs/stereo_photogrammetry.log            rotating, 10 MB
```

## Documentation

LaTeX deliverables under `Documentation/`, compiled with the repo-root script:

```powershell
.\compilar.ps1 "Documentation\LINKU_Deliverable_Calibration_Method"
```

Cited sources go in each deliverable's `Sources/` folder and into its
`bibs/sample.bib`. Papers still being read live in
`Documentation/Investigacion/`.

**`LINKU_Project_APSCO_Deliverable_D5_Report__submitted___v2_` was submitted to
APSCO and is not edited.** The one worked on is the near-identical
`LINKU_Project_SubDeliverable_D5_CameraSystem_Report__v2_`. Check for
`submitted` in the folder name before touching anything under `Documentation/`.

`LINKU_Experiment_TV2` is the operating record of the dark-studio experiment
(TV2 is a studio of the PUCP Faculty of Communications). Its chapter 2
registers the acceptance criteria **in advance**; they are not to be
re-derived at analysis time, and amending them means a dated revision of that
chapter. Its results chapter reports the session of 11 December 2026: verdict
**fail** under the registered definitions, on A1 (calibration) and A2
(illumination), with A3.7 met by one complete exported run.
Chapters 5 and 6 are the pre-session **simulation**, the studio rebuilt with
the fixtures it actually holds and the 82 sun directions it stands in for;
both say at the head that the session's own measurements supersede them.
Their figures come from `SIMULATION/experimentos/`, in the `_en` version that
`tools/fig_al_informe.py` copies into `Images/`: the figure scripts write
Spanish and `tools/idioma.py` translates, because the deliverable is in
English and the repo is not.

Two markdown documents sit beside the LaTeX ones:

- `LINKU_CameraPayload_Paper_Dossier.md` is the current consolidated source
  document, written for co-authors of a joint paper. Every claim carries a
  status tag (MEASURED, DERIVED, ASSUMED, PLANNED, DEFECT), and section 11
  lists the contradictions between our own deliverables.
- `INFORME_TECNICO_PROYECTO_LINKU.md` is a snapshot dated 16 February 2026,
  kept as a record of how the work evolved. Its header lists the claims later
  measurement contradicted. Do not cite it as current state.

## Technology stack

Python 3.9+, PyQt5 (install via apt on the Pi, not pip), OpenCV 4.5+, numpy,
scipy, scikit-image, scikit-learn, libcamera-apps, colorlog.
