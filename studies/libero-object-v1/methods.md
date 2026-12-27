# How we counted the 500 starts

[Findings](README.md) · [Study protocol](https://github.com/harshahemanth/faultline-robotics/tree/ddd88248503ab37379f2a1e1a8e4765ca5918ca9/experiments/libero/study) · [Data dictionary](#data-dictionary) · [Sources](#sources-and-credits)

## Design

We froze the [settings](https://github.com/harshahemanth/faultline-robotics/blob/ddd88248503ab37379f2a1e1a8e4765ca5918ca9/experiments/libero/study/design.json),
[task and object list](https://github.com/harshahemanth/faultline-robotics/blob/ddd88248503ab37379f2a1e1a8e4765ca5918ca9/experiments/libero/study/tasks.json)
and [starting states](https://github.com/harshahemanth/faultline-robotics/blob/ddd88248503ab37379f2a1e1a8e4765ca5918ca9/experiments/libero/study/starts.csv)
before evaluation. The primary measure was disturbance among successful
placements on MuJoCo 3.3.7. We planned the paired run on 3.3.0, the
sampling comparison, the follow-up, basket and tilt measures, threshold
sensitivity and demonstration replays at the same time.

We used all 50 saved starts on all ten tasks in LIBERO-Object, in task
order 0. We assigned seed `1000 + 50 × task_id + reset_index`. Each start
had a distinct initial-state hash. For every pair, the task, reset, seed,
initial state, model, processors and scene inputs matched. We ran SmolVLA
in closed loop on each build, so it could respond to new observations.

- We applied ten settling commands on each start. Over the last 25 physics
  steps, the target and five protected objects had to remain below
  0.001 m/s and 0.01 rad/s. We took the resulting poses as the baseline.
- The model received the task instruction, two 256 × 256 RGB views with
  the standard rotation and eight state values. It executed up to ten
  actions from each 50-action prediction. We recorded 25 physics steps
  per 50 ms control interval. Both builds used CPU inference in float32.
- We checked LIBERO's placement predicate every 50 ms. We stopped at first
  success or after 280 controls (14 simulated seconds). All 1,000 assigned
  episodes finished. There were no retries, missing task outcomes or gaps
  in the motion evidence for the 927 successes.
- The [two tables by version](data/versions.csv) cover each of ten tasks,
  all tasks together and all except the earlier pilot task. The pilot used
  alphabet soup. We generated fresh runs for every assignment here.

## Paired placement

Each row gives counts for 3.3.7 / 3.3.0 in that order. The **only** columns
show how often the named version alone placed the target. Their sum is
the number of changed outcomes. The final column counts placements still
true after the specified follow-up, among the original successes.

| Target | Starts | Placed | Only 3.3.7 | Only 3.3.0 | Changed | Disturbed | Placed at +1 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 00 Alphabet soup | 50 | 48 / 46 | 2 | 0 | 2 | 0 / 0 | 46 / 46 |
| 01 Cream cheese | 50 | 50 / 50 | 0 | 0 | 0 | 0 / 0 | 50 / 50 |
| 02 Salad dressing | 50 | 45 / 46 | 1 | 2 | 3 | 0 / 0 | 45 / 46 |
| 03 BBQ sauce | 50 | 48 / 49 | 1 | 2 | 3 | 1 / 0 | 48 / 48 |
| 04 Ketchup | 50 | 45 / 45 | 3 | 3 | 6 | 0 / 0 | 45 / 45 |
| 05 Tomato sauce | 50 | 44 / 43 | 2 | 1 | 3 | 0 / 1 | 42 / 42 |
| 06 Butter | 50 | 50 / 50 | 0 | 0 | 0 | 0 / 0 | 50 / 48 |
| 07 Milk | 50 | 44 / 46 | 2 | 4 | 6 | 0 / 0 | 44 / 45 |
| 08 Chocolate pudding | 50 | 46 / 45 | 1 | 0 | 1 | 0 / 0 | 46 / 45 |
| 09 Orange juice | 50 | 44 / 43 | 5 | 4 | 9 | 0 / 0 | 44 / 43 |
| **All tasks** | **500** | **464 / 463** | **17** | **16** | **33** | **1 / 1** | **460 / 458** |
| **Without task 00** | **450** | **416 / 417** | **15** | **16** | **31** | **1 / 1** | **414 / 412** |

All 500 pairs had known outcomes. Placement succeeded on both versions
for 447 starts and timed out on both for 20. Excluding task 00 leaves
401 shared successes, 18 shared timeouts and 31 differences. Disturbance
rates then become 1/416 and 1/417, both 0.24% rounded.

In every pair, the combined record of the seven settled poses differed
at the byte level between builds. The largest positional difference for
any tracked body was 0.00005542 mm. The initial observation fingerprints
also differed on all pairs. The comparison cannot separate the effects of
physics integration, observations and later model decisions. It cannot
identify which build is more accurate on hardware.

## Disturbance and missing evidence

We checked every recorded pose through first placement. For each protected
object, we measured straight-line 3D displacement from baseline and the
shortest rotation angle, treating opposite signs of the same quaternion
as equivalent. Any single sample strictly above 10 mm **or** 0.2 rad
counted. We did not smooth the trace. Rotation includes spinning in place.

| Episode status | 3.3.7 | 3.3.0 |
| --- | ---: | ---: |
| D · Disturbed success | 1 | 1 |
| C · Success within limits | 463 | 462 |
| K · Success with unresolved motion | 0 | 0 |
| F · Timeout | 36 | 37 |
| U · Unresolved task | 0 | 0 |
| Assigned, attempted and completed on each build | 500 | 500 |

The disturbance rate is `D / (D + C)`. We summed counts before division.
Known timeouts stay outside the denominator. With `M = D + C + K + U`,
the missing-evidence bounds are `D / M` and `(D + K + U) / M`. They
coincide on each build because K and U are both zero. These bounds only
measure the effect of missing data. We treat the starts as a fixed,
related set of cases and make no population confidence claim.

### What the sampling rates caught

We scored the same trajectories at placement, at control boundaries
(every 25th step) and at each 2 ms physics step. The control samples
are simulator poses. The comparison cannot show what the model could see
in its camera images.

| Exclusive category | 3.3.7 | 3.3.0 |
| --- | ---: | ---: |
| Still outside a limit at placement | 0/464 | 0/463 |
| Back within limits and seen at 20 Hz | 1/464 | 1/463 |
| Seen only at 500 Hz | 0/464 | 0/463 |
| Unclassified | 0/464 | 0/463 |

The protocol prioritized cases visible only at 500 Hz, then recovered
cases seen at 20 Hz, then cases still outside at placement. We took
the lowest primary case ID in the first nonempty category, `t03-r03`. The
salad dressing crossed 10 mm for 64 consecutive samples and reached
11.24 mm. Three control boundaries fell inside this interval.

| Version and case | First through last step above 10 mm | Duration | First 500 Hz sample | First 20 Hz sample inside |
| --- | --- | ---: | ---: | ---: |
| 3.3.7 · `t03-r03` | 1,346–1,409 | 128 ms | 2.692 s | 2.700 s |
| 3.3.0 · `t05-r16` | 3,609–3,618 | 20 ms | 7.218 s | None |
| 3.3.0 · `t05-r16` | 3,630–3,668 | 78 ms | 7.260 s | 7.300 s |

For each continuous interval on the affected object, duration equals
the number of above-limit samples times 2 ms. The orange juice crossed
twice in the same successful run. The first interval was entirely
between controls. The 82 ms difference in first detection includes the
gap between the intervals. This is a difference between sample times,
with no measured robot response latency.

### Threshold sensitivity

Each entry counts disturbed successes among the same 464 / 463 placements.
We fixed the middle cell before the study. [All 216 counts](data/thresholds.csv)
cover both versions, 12 task groupings and nine limit pairs.

| Displacement | 0.1 rad | 0.2 rad | 0.4 rad |
| --- | ---: | ---: | ---: |
| 5 mm | 2 / 3 | 2 / 3 | 2 / 3 |
| 10 mm | 1 / 2 | **1 / 1** | 1 / 1 |
| 20 mm | 1 / 2 | 0 / 0 | 0 / 0 |

### Basket and tilt

We excluded the receiving basket from the protected set and scored it
separately. To measure tilt we followed the direction initially pointing
up in each object's body frame and measured its angle to world up.
This removes a pure spin around the vertical. Both metrics covered all
464 / 463 successes. Each maximum below may come from a different start.

| Measure | 3.3.7 | 3.3.0 |
| --- | ---: | ---: |
| Basket crossed a limit by placement | 4/464 | 2/463 |
| Maximum basket displacement, peak / at placement | 35.35 / 14.06 mm | 37.09 / 23.75 mm |
| Maximum basket rotation, peak / at placement | 0.490 / 0.194 rad | 0.517 / 0.329 rad |
| Protected object tilted more than 0.2 rad | 0/464 | 0/463 |
| Maximum protected tilt, peak / at placement | 0.1500 / <0.000001 rad | 0.1204 / <0.000001 rad |

## One second after success

We saved the original result before continuing. No further policy actions
were requested. The simulator received zero arm deltas and the last
gripper command 20 times. We kept the original motion baseline and
rechecked placement every 50 ms. All 927 continuations completed.

| Measure | 3.3.7 | 3.3.0 |
| --- | ---: | ---: |
| Lost placement at any check | 4/464 | 5/463 |
| Still placed at +1 second | 460/464 | 458/463 |
| New disturbance among initially clean placements | 0/463 | 0/462 |
| Basket beyond either limit during follow-up | 4/464 | 5/463 |

Of the 447 shared successes, 439 held on both builds. Four lost placement
only on 3.3.7 and four only on 3.3.0. The ninth loss, `t03-r05`, followed
a 3.3.0 success paired with a 3.3.7 timeout. No loss recovered by the last
check. The 20 checks establish placement at those sampled times only.

## Human replays

All ten files were available and matched their frozen hashes. Each
contained 50 demonstrations. Before replay, the reader rejected their
metadata because the export omitted the embedded task definition and the
scene compiler included a redundant mesh directory. We amended only the
reader on 26 December UTC. We verified the task identity against the
pinned task files and bound scene references to locally verified assets.
The drift tolerances, assignments and scoring stayed fixed. No replay
had started before the amendment.

We began at each first retained pre-action state. We did not add settling
actions, align the human recordings with policy starts by row number or
reset to the next recorded state. At the first 50 ms boundary, all 500
replays exceeded the full-state L2 limit of 0.01. Errors ranged from
0.1408 to 0.4526, with a median of 0.2116. This state includes robot
coordinates and velocities. Its norm mixes units and cannot be read as
a distance.

At that same boundary all seven tracked poses met their tolerances of
1 mm and 0.01 rad, and the native success signal agreed. This does not
resolve the state mismatch. Every replay stopped at that check. Every
start was also flagged by the initial linear speed check. That flag
was for sensitivity analysis and did not cause the exclusions.

**Zero eligible replays.** The reference rate is unavailable for every
task, for the full set, without task 00 and with the speed flags excluded.
The [aggregate exclusions](data/human.csv) describe replay fidelity.
They give no evidence of human performance.

One possible follow-up, proposed after we saw these results, is to score
the saved demonstration states directly at 20 Hz. This would require
checking the recorded time boundaries and placement signal and comparing
policy poses over equivalent 20 Hz windows. It could miss motion between
samples. We have not performed this analysis.

## Same-version repeats

After seeing the results, we selected resets 03 and 16 for all ten tasks
to include both disturbances. We fixed this selection before the repeats.
We ran 20 fresh closed-loop episodes on each original build. All 40 sets
of recorded steps, poses, commands and success flags and all 36 applicable
continuations matched the respective originals bit for bit. This comparison
uses the arrays' shapes, data types and bytes. It does not cover rendered
images or the internal state of the model.

Two of the 33 changed starts were in that set, `t00-r16` and `t05-r03`.
Both differences repeated. In each case the robot placed the item on
3.3.7 and timed out on 3.3.0.
Neither the six ketchup differences nor the nine follow-up losses were
in this sample. We did not repeat the other 960 episodes. These targeted
checks stay outside the original counts. They cannot establish general
determinism or estimate variation across the other 31 changed starts.

## Execution record

| Item | Identity |
| --- | --- |
| Public protocol | [ddd88248503ab37379f2a1e1a8e4765ca5918ca9](https://github.com/harshahemanth/faultline-robotics/tree/ddd88248503ab37379f2a1e1a8e4765ca5918ca9/experiments/libero/study) |
| Policy execution, local | `9af5b9df28fcd31e4393545f7262085fe43f502b` |
| Human reader amendment, local | `7cd16c49fa6da2cd5be3e6a483dcc68ee9c18006` |
| Primary observation window | 26 December 2026, 00:57–18:02 UTC |
| Second simulator window | 26 December 2026, 18:10 to 27 December, 01:29 UTC |
| Runtime | Linux arm64, Python 3.12.16, PyTorch 2.11.0+cpu, OSMesa |
| Shared packages | robosuite 1.4.0, LeRobot 0.7.1, hf-libero 0.1.6, NumPy 2.2.6, Transformers 5.22.2, h5py 3.16.0, PyArrow 26.0.1 |
| Policy and processor identity | [SmolVLA LIBERO revision 1611e7b](https://huggingface.co/lerobot/smolvla_libero/tree/1611e7bf8e0769ca05e39c7604fdee32a96dd82d) |
| Primary samples including baselines | 1,833,975 on 3.3.7 and 1,841,825 on 3.3.0 |
| Continuation samples including baselines | 232,464 on 3.3.7 and 231,963 on 3.3.0 |

The frozen [design file](https://github.com/harshahemanth/faultline-robotics/blob/ddd88248503ab37379f2a1e1a8e4765ca5918ca9/experiments/libero/study/design.json)
lists input revisions, checksums and environment settings. The analysis
uses fresh simulation measurements. We separately checked the stored
poses, actions and control histories before preparing the tables. The
runner, raw traces, model weights, demonstration files and scene assets
are outside this package. The included files support a recount of summary
evidence. They do not reproduce model inference or independently establish
that the raw traces were recorded correctly.

## Data dictionary

All CSVs use UTF-8, a header and a comma delimiter. `337` denotes MuJoCo
3.3.7 and `330` denotes 3.3.0. The first is the reference when comparing
versions. `t04-r17` means task 04 and reset 17, both indexed from zero.
A grouped table has a pooled row, a row excluding task 00 and ten
individual task rows. Summing the whole table would double count runs.

| File | Unit | Fields and conventions |
| --- | --- | --- |
| [starts.csv](data/starts.csv) | 500 matched starts | `placed` is the original task result. `controls` counts commands through first success or timeout. `placement_changed` compares those results. `disturbed_on_success` and `placed_at_1s` apply only on success. `first_lost_ms` is blank without a loss. `repeat_matched` is 1 for a verified targeted repeat and blank for an untested case. Binary flags use 1 for yes and 0 for no. |
| [successes.csv](data/successes.csv) | 927 successful episodes | `max_` and `end_` give the largest peak and endpoint readings across the five protected objects. `move` is displacement, `turn` is rotation and `tilt` tracks the initial upward direction. `basket_` values apply only to the basket. `hold_basket_` gives maxima during the extra second. `followup_crossed` indicates an exceedance in that second. Every metric uses the original settled pose. |
| [intervals.csv](data/intervals.csv) | Three above-limit intervals in two successful episodes | The only crossings were translational. First and last steps are inclusive. `first_20hz_step` is blank if the interval missed all boundaries. Peak and placement readings describe that object over its entire episode and repeat for both orange juice intervals. |
| [versions.csv](data/versions.csv) | 24 groups, 12 per version | D, C, K, F, U and missing-data bounds follow the definitions above. Rates are fractions. Category counts are exclusive. `control` means recovered by placement but seen at 20 Hz. `physics` means only visible between control boundaries. `valid` gives the eligible measurements for each check. |
| [tasks.csv](data/tasks.csv) | 12 matched groups | `both_yes` and `both_no` count shared placements and timeouts. `lost` means only on 3.3.7. `gained` means only on 3.3.0. `changed` is their sum. |
| [thresholds.csv](data/thresholds.csv) | 216 limit combinations by version and group | `prespecified_primary` marks 10 mm and 0.2 rad. D and C are recomputed at each pair of limits. K and U were zero throughout. |
| [human.csv](data/human.csv) | 12 aggregate groups | The number of attempts, exclusions, initial-speed flags and qualifying cases. `NA` means the denominator is zero. |

Run `python3 verify.py` to validate the tables. It checks the 500 unique
assignments and placement flags, recomputes motion verdicts from peak
values at all nine limit pairs, checks the interval sampling and reconciles
the aggregate counts. It can check consistency of the human exclusions
and repeat flags only. Use [SHA256SUMS](SHA256SUMS) to check file integrity.

## Sources and credits

- Bo Liu, Yifeng Zhu, Chongkai Gao, Yihao Feng, Qiang Liu, Yuke Zhu and Peter
  Stone, [LIBERO](https://arxiv.org/abs/2306.03310), 2023. We evaluated new
  closed-loop episodes with [HF LIBERO](https://github.com/huggingface/LIBERO/tree/4b893521a57820af3b7aff524bd257db4eee6694)
  and added motion and follow-up measurements to its basket predicate.
- Mustafa Shukor and colleagues, [SmolVLA](https://arxiv.org/abs/2506.01844), 2025.
  We used the [LIBERO checkpoint](https://huggingface.co/lerobot/smolvla_libero)
  with the [LeRobot](https://github.com/huggingface/lerobot/tree/059f344f98de95cbe221819b7d62683f9a4a43c6)
  policy interface. The checkpoint uses the
  [SmolVLM2 backbone](https://huggingface.co/HuggingFaceTB/SmolVLM2-500M-Video-Instruct/tree/4cde9d208e19519c36917aa170fffc7e381aa0ad).
  [MuJoCo](https://github.com/google-deepmind/mujoco) and
  [robosuite](https://github.com/ARISE-Initiative/robosuite) provided simulation
  and control.
- We attempted replays from the [LIBERO demonstration archive](https://huggingface.co/datasets/yifengzhu-hf/LIBERO-datasets/tree/f13aa24a3da8c43c7225569f28c562979fa0e35a/libero_object).
  [LIBERO's dataset notice](https://github.com/Lifelong-Robot-Learning/LIBERO#license)
  points to [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  The [archive card](https://huggingface.co/datasets/yifengzhu-hf/LIBERO-datasets/blob/f13aa24a3da8c43c7225569f28c562979fa0e35a/README.md)
  lists Apache 2.0. We report only aggregate replay diagnostics.
- The [scene collection](https://huggingface.co/datasets/lerobot/libero-assets/tree/0b3ea86be5fe169d0fd036ae63d1070ec09e90f6)
  uses LIBERO's HOPE and scanned-object loaders. See the separate notices
  for [NVIDIA HOPE](https://github.com/swtyree/hope-dataset#license)
  and [Google Scanned Objects](https://research.google/blog/scanned-objects-by-google-research-a-dataset-of-3d-scanned-common-household-items/).
  The figures here are drawn from numerical results. No scene images, meshes
  or textures are included.
