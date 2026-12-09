# Open-Sea Stage 10: a generative world model on real underwater camera and sonar recordings

*Outreach summary (deliverable 10). The full report is [`README.md`](README.md), the frozen protocol
[`PROTOCOL.md`](PROTOCOL.md), and the next steps [`ROADMAP.md`](ROADMAP.md).*

## In one paragraph

Open-Sea is a research project on world models for underwater robots. A world model, here, keeps an explicit belief
about the scene in front of the vehicle. It predicts what each sensor should register next, compares the prediction with
what arrives, and revises the belief. Stages 1–9 built and tested such a model in a simulator. Stage 10 is its first
contact with real recordings: a piloted ROV's video camera and forward-looking imaging sonar from the public SOVIS
dataset. The data have no hardware synchronization, no vertical calibration and no ground-truth geometry. We built the
model, froze an evaluation protocol before downloading the test dives, ran it once, and report everything, including the
results that came out null or negative.

## Why it is hard, and why it matters

The two sensors see complementary halves of the scene:
- **The camera** measures direction and height in the image, but not distance. Underwater, its range is often a few
  metres.
- **The sonar** measures direction and distance, but not height within its beam. Its images are noisy.

A model that could carry information between them could keep a coherent picture through a dropout, through murky water
or through a noisy ping. But a real vehicle moves, its clocks drift, and nobody measured where the camera's rows fall
inside the sonar's beam. Stage 10 asks how much of the simulator's behaviour survives those conditions.

## What was built

- **A cloud-only pipeline.** About 32 GB of recordings were read straight into cloud storage; nothing large was copied
  to a laptop. Both sensors sit on one clock, keyed on the sonar's real ping IDs, and each ping counts once.
- **Fixed measurements.** Each ping and frame is turned into "events" on a coarse grid by fixed functions with no
  fitted model: strong sonar returns by direction and distance, and textured image regions by direction and image band.
- **One generative engine.** It keeps several competing scene hypotheses (a seabed-like surface, compact objects, and
  regions marked unknown), weighs them on one shared record of evidence, and imagines what each sensor should register
  next. It revises by reweighting, editing, replacing or rebuilding hypotheses, and records which operation won. Every
  geometric quantity is labelled measured or inferred. Its predictions are **measurement events on a grid, not
  generated images**.
- **A password-protected demonstration** that replays three test sequences in five panels:
  - what the camera and the sonar recorded;
  - the internal world the belief holds, with measured and inferred structure in different colours;
  - its three leading hypotheses, each with its weight and what it predicts the next ping and frame will register;
  - how the belief revises as each observation arrives.

## What we found

One run on six sealed test dives from three sites (234 five-second clips). Gains are in bits per grid cell: how much
better one model predicts each cell's events, in units of information. We count effects from 0.002 upward.

- **Memory helps, on every test dive long enough to score** (five of six). After a 2-s blackout of either sensor, the
  engine predicts the first returning ping (+0.40) and frame (+0.068) better than the same engine without memory.
- **Revising beats rebuilding.** Revising one belief continuously forecasts both sensors 0–2 s ahead better than
  rebuilding it from the latest ping and frame (sonar +0.25, camera +0.043, on the three dives with measured clock
  offsets). There are two exceptions: one dive for the sonar, and calm stretches for the camera.
- **No transfer from camera to sonar was detected.** Feeding the engine the true camera stream predicted the withheld
  sonar no better than a carefully matched stream from elsewhere (+0.00003, interval −0.0018 to +0.0017). Effects up
  to about our 0.002 threshold cannot be excluded. Shifting the camera by up to a second never hurt the sonar
  prediction by more than that threshold.
- **Simple baselines win in places.** On the dive that supplies most of the measured-offset clips, repeating the last
  sonar ping forecasts 1–2 s ahead better than the engine (by 0.70). The engine had beaten that baseline on both
  development dives. A grid model with no scene structure forecasts the camera slightly better (by 0.020). The memory
  and revision gains above are measured against the engine's own ablations, not against these baselines.
- **The belief stays open where it should.** Its weighted hypotheses cover 73–88% of the withheld sonar events,
  depending on the horizon. It is more surprised by a swapped-in stream than by the true one in 83% (sonar) and 59%
  (camera) of clips.

These are results on six dives from three sites, with the measured-offset results resting mostly on one dive. They
describe these recordings, not the ocean at large.

**Where the transfer stops.** This was a follow-up diagnostic, run after the main test on the two development dives
only (see [`BOTTLENECK.md`](BOTTLENECK.md)). It compared the engine with flexible statistical predictors on the same
cells.
- **The largest shortfall is within each sensor.** Given only a sensor's own history, such a predictor predicts
  withheld sonar pings better than the engine by 0.073 bits per cell, and withheld camera frames by 0.038.
- **On one dive,** the camera carries some information about the sonar that the engine does not use. This was found
  with a predictor trained partly on another stretch of the same dive, so it does not show transfer across sites.
  Camera evidence reaches the engine's sonar prediction only through its structural hypotheses, and the sonar's own
  remembered evidence decides most cells.
- **On the other dive,** what the camera knows about the sonar is already in the sonar's own past.

That suggests the next step lies in the engine's observation models and in how the camera's evidence enters them. It
does not show that better models would find transfer at other sites.

## How it was kept honest

- **A frozen plan.** The protocol, code and models were frozen and hashed before any test file was downloaded. The
  test dives were evaluated in a single confirmatory run.
- **Fair comparisons.** Each mismatched control stream was matched on sonar settings, motion, depth, tilt and
  background. Belief revision was scored only on later evidence the model never saw.
- **Every result per dive,** next to the pooled estimate, and by clock-offset quality and by motion.
- **Checked by re-running.** Every job of the run was re-executed on fresh machines and its output compared exactly:
  118 of 133 matched bit for bit. The 15 that did not had run on a different processor instruction set. We record this
  as a failed verification, not a pass.
- **Negatives kept.** That includes the first sonar model, which failed its calibration check, and the camera's failed
  validity check against fish annotations.
- **A $50 cap.** The whole stage, including the follow-up diagnostic, cost about $8.15 of CPU time, with no GPU.

## Limits

- **The geometry is partial.** The vertical geometry is uncalibrated, so heights are coarse inferred bands and nothing
  is claimed in 3D. The representation is relative to the sonar: rotation is compensated, translation is not.
- **The camera evidence is a fixed texture measure.** At the grid's resolution it does not register the annotated fish.
- **The clocks are uncertain.** The clock offsets are the dataset's own, estimated from the vehicle's yaw or from the
  seabed, and half the test dives have offsets assumed from a neighbouring recording, which may be off by about 0.4 s.
- **It is not shown to run in real time.** One run of the engine with its evaluation probes takes 2.4–2.8 s of one
  CPU core per second of recording.

## What would move it forward

These are proposals; none is authorized yet (see [`ROADMAP.md`](ROADMAP.md)).
- **Adaptive memory:** an evidence decay that follows how fast the scene changes, aimed at the loss to the
  repeat-last-ping baseline.
- **Vertical calibration:** an in-water recording of a target at known range and depth, or self-calibration from the
  seabed at several sites. This is where collaboration with a lab that has a tank or field vehicle would help most.
- **Better camera evidence:** frozen visual features, validated on annotated objects before any test.
- **More paired recordings with measured synchronization,** so that the cross-modal question can be asked again with
  enough power.

## Data and credit

SOVIS v1.0.0 (Hugging Face `weitung1121/SOVIS`): data under CC BY-SA 4.0, tools under MIT. Its tools were not run;
their conventions were re-implemented and tested. Images shown in the demonstration are downsampled from SOVIS and
remain under CC BY-SA 4.0.

The demonstration is password-protected; access is available on request.
