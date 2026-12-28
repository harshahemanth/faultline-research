# Faultline Research

Studies of robot policies in simulation, with the measurements and methods behind each finding.

**[Read the study · The robot scored 45 out of 50 twice. Six results changed.](https://harshahemanth.github.io/faultline-research/libero-object/)**

[Interactive report](https://harshahemanth.github.io/faultline-research/libero-object/report/) ·
[Study data](https://harshahemanth.github.io/faultline-research/libero-object/data/) ·
[Faultline on GitHub](https://github.com/harshahemanth/faultline-robotics)

**arXiv** · Submitted, link pending<br>
*Same Score, Different Failures: Simulator Version as a Hidden Variable in Robot Policy Evaluation*

## One placement apart, 33 different outcomes

We ran SmolVLA from 500 starting states on two versions of MuJoCo.
The robot placed the item in the basket on 464 starts on 3.3.7 and 463
on 3.3.0. **The same total can hide different failures.** On the ketchup
task, both versions scored 45 out of 50. They shared only 42 successes.

[Archived write-up](studies/libero-object-v1/README.md) ·
[Methods and exclusions](studies/libero-object-v1/methods.md) ·
[500 paired outcomes](studies/libero-object-v1/data/starts.csv) ·
[Study ZIP](studies/faultline-libero-object-v1-results.zip)

![Across the 500 matched starts, 447 placements succeeded on both versions, 17 only on 3.3.7 and 16 only on 3.3.0. Both timed out on 20 starts.](studies/libero-object-v1/outcomes.svg)

Our primary question was how often another object crossed a motion limit
during a successful placement. On 3.3.7 it happened **once in 464
successes**. Both versions' disturbances were visible in the 20 Hz history.

All 40 same-version repeats matched the original recordings. We chose
those starts after seeing the results. The sample covered two of the 33
placement differences. We cannot attribute every difference to a specific
cause or rank the simulators.

### Explore or verify

Download the ZIP, extract it and open `index.html`. The interactive
report runs offline. Select **See the six starts** under the grid to
inspect the ketchup tie. Try **Inspect the two starts** to see which
placement differences we repeated.

To recount the tables, run this command from the extracted folder with
Python 3.9 or newer.

```sh
python3 verify.py
```

The verifier uses the standard library. It checks consistency of the
summaries. Raw trajectories, demonstration files, model weights and scene
assets are outside the package. See [sources and credits](studies/libero-object-v1/methods.md#sources-and-credits)
for the study inputs and [the frozen protocol](https://github.com/harshahemanth/faultline-robotics/tree/ddd88248503ab37379f2a1e1a8e4765ca5918ca9/experiments/libero/study)
for the original design.

### About this repository

This repository contains the studies and their [static site](CONTRIBUTING.md).
The [Faultline software](https://github.com/harshahemanth/faultline-robotics)
has its own repository and release process. You can read the reports
and verify the tables without installing it.

### Reuse and attribution

Original code is licensed under [Apache 2.0](LICENSES/Apache-2.0.txt).
Original writing and charts are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
**Numerical data reuse terms are pending.** Both grants exclude the
underlying data, third-party materials, logos and trademarks.
See [license scope and suggested credit](LICENSE.md).
