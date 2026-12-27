# One placement apart, 33 different outcomes

**Faultline research · SmolVLA on LIBERO-Object · 27 December 2026**

Ask a simulated robot to put ketchup in a basket. Give it 50 starting
positions. It succeeds 45 times. Change the simulator version and run
the same robot policy from those same starts. It succeeds 45 times again.

**Did it solve the same 45 cases?** Only 42. Three placements disappeared
and three others took their place. On reset 17 the robot placed the
ketchup in 7.45 seconds on MuJoCo 3.3.7. On 3.3.0 it ran out of time at
14 seconds. On reset 11 the result went the other way.

Across ten tasks, [SmolVLA](https://huggingface.co/lerobot/smolvla_libero/tree/1611e7bf8e0769ca05e39c7604fdee32a96dd82d)
succeeded **464 times (92.8%) on 3.3.7** and **463 times (92.6%) on 3.3.0**.
The outcome differed on **33 of 500 matched starts (6.6%)**. The robot
succeeded only on 3.3.7 in 17 cases and only on 3.3.0 in 16. That split
gives us no reason to favor either version.

**Our primary question was how often the robot disturbed a nearby object
while completing the task.** On MuJoCo 3.3.7, it happened in **1 of 464
successful placements (0.22%)**. Recording at 500 Hz found no additional
disturbed episodes beyond those visible at 20 Hz. The simulator comparison
was a planned secondary check.

![One mark per start. Both versions placed the item on 447 starts. Only MuJoCo 3.3.7 succeeded on 17 and only 3.3.0 on 16. Both timed out on 20. The highlighted ketchup row has six changes despite identical scores.](outcomes.svg)

**Would the same version give the same result twice?** All 40
[same-version reruns](methods.md#same-version-repeats) matched their own
originals bit for bit on recorded steps, poses, commands and success
flags. All 36 applicable one-second follow-ups matched too.

After seeing the results, we chose resets 03 and 16 on every task to
include both disturbances. That gave us 20 starts to repeat once on
each version. Only **2 of the 33** starts with different placement
outcomes were in that set. Both differences repeated. None of the six
ketchup differences were in the sample. We cannot tell how much
run-to-run variation contributed to the other 31 differences.

[Interactive report](index.html) · [500 paired outcomes](data/starts.csv) · [Methods and tables](methods.md) · [Frozen protocol](https://github.com/harshahemanth/faultline-robotics/tree/ddd88248503ab37379f2a1e1a8e4765ca5918ca9/experiments/libero/study)

Download `index.html` and open it locally. Choose **Inspect the two starts**
to see the repeated differences, or **See the six starts** to explore the
ketchup tie. The report works offline without installing anything.

## What happened to nearby objects?

We counted a disturbance if any of the five other loose objects moved
more than 10 mm or rotated more than 0.2 rad from its settled pose before
or at placement. We counted each success once and tracked the basket
separately. **Zero runs were inconclusive.** All 1,000 policy runs had a
known task outcome, and all 927 successes had complete motion records.

| MuJoCo | Successful placements | Disturbed successes | Still over a limit at placement | Seen in the 20 Hz history | Additional episodes found at 500 Hz |
| --- | ---: | ---: | ---: | ---: | ---: |
| 3.3.7, primary | 464/500 | **1/464 (0.22%)** | 0 | 1 | 0 |
| 3.3.0, comparison | 463/500 | **1/463 (0.22%)** | 0 | 1 | 0 |

On 3.3.7 (`t03-r03`), the robot was placing BBQ sauce when nearby salad dressing
moved **11.24 mm**. By placement it was only **1.02 mm** from its start.
On 3.3.0 a different start (`t05-r16`) produced a similar result. The robot was
placing tomato sauce when orange juice moved **10.40 mm** and ended
**4.08 mm** from its start.

**A final-frame check missed both disturbances.** Saving object poses
every 50 ms caught both episodes. Recording every 2 ms also caught a
brief first movement of the orange juice between samples. The first
detected crossings came 8 ms earlier for the salad dressing and 82 ms
earlier for the orange juice. [See all three motion intervals.](data/intervals.csv)

We could compare motion on the 447 starts where both versions placed the
item. Of those, 445 stayed within limits on both builds. Each of the other
two crossed on just one. We excluded 53 starts from this comparison because
at least one version timed out.

## Did the placements last?

We stopped running the model at first success, commanded zero arm movement
and kept the final gripper command for one second. We checked placement
every 50 ms. **Four of 464** placements on 3.3.7 and **five of 463** on
3.3.0 lost the condition. All nine were still outside it at one second.
One first failed on the very last check. A controller that continued
acting could have produced different results.

## What to keep in a regression test

Save the simulator version, checkpoint, seed and starting state for each
run. Compare the same start on each version and count each direction
separately. A new success can hide a newly failing case in the total.
Keep a history for any motion rule and decide in advance whether a
placement has to last.

These results cover one checkpoint on a fixed set of related basket tasks.
They cannot establish hardware safety or isolate why the outcomes differed.

**We have no human baseline.** All 500 [demonstration replays](methods.md#human-replays)
exceeded the preset state tolerance at the first 50 ms check. One idea
for future work is to score the saved demonstration states directly at
20 Hz and compare them with policy runs sampled at the same rate. We
proposed this after seeing the results and have not run that analysis.

## Check the numbers

From this folder, use Python 3.9 or newer. The recount runs independently
of the Faultline package.

```sh
python3 verify.py
```

The [verifier](verify.py) uses the standard library. It recounts the
[task results](data/tasks.csv), checks the [motion limits](data/thresholds.csv)
against the recorded peaks and reconciles the follow-up counts. The
[methods](methods.md) explain which measurements the tables can verify,
what we excluded and how the counts change without the pilot task.
[Sources and credits](methods.md#sources-and-credits) identify the study inputs.
