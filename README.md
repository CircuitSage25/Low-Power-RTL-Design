# Operand isolation in a registered multiplier

[![Regression](https://github.com/CircuitSage25/Low-Power-RTL-Design/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/CircuitSage25/Low-Power-RTL-Design/actions/workflows/verify.yml) · [RTL](rtl/multiply.v) · [Testbench](tb/bench.sv) · [Synthesis](results/synthesis.txt) · [Run summary](results/summary.txt)

Compare two unsigned 8 × 8 multipliers with the same output enable. One gates its operands to zero during idle cycles. At 25% enable duty, **sampled product transitions fell by 69.8%** in this workload.

## Simulation Results (Required)

Both outputs must register the product while enabled, hold during idle and clear on synchronous reset. The isolated combinational product must remain zero throughout idle.

![Annotated simulation reference](results/simulation.png)

The annotated reference uses the clean Verilator trace. Buses are hexadecimal.

## Simulation Results (Observed)

At **48 ns**, the operands are `11` and `17` in hexadecimal. The baseline product is `0187` and the isolated product is `0000`. Both output registers still hold `006C`.

![Native GTKWave capture of Operand isolation in a registered multiplier](results/gtkwave.png)

<sub>Native GTKWave 3.3.121 · [Recorded results](results/summary.txt)</sub>

## Architecture and checks

```mermaid
flowchart LR
 I[8-bit operands] --> M[Baseline multiplier]
 I --> G[Zero when disabled] --> N[Isolated multiplier]
 E[Enable] --> G
 M --> A[Enabled register]
 N --> B[Enabled register]
 A --> C[Shift and add scoreboard]
 B --> C
```

The compile-time parameter `ISOLATE` selects the datapath. A clock enable prevents the output register from updating. Operand isolation also limits activity before that register. No logic is inserted into the clock path.

The reference sums shifted partial products. The bench checks all 65,536 byte pairs, directed reset and hold cases, then repeats one deterministic stream of 4,096 pairs across six patterns. Five group the active cycles at the start of a 16-cycle block. The sixth alternates on and off. A [separate Python model](scripts/verify.py) rebuilds the stream and checks both transition counts for every pattern. A negative control flips the isolated output in the comparison path during idle.

| Enabled cycles | Baseline flips | Isolated flips | Reduction |
|---:|---:|---:|---:|
| 0 / 16 | 30,623 | 0 | 100% |
| 4 / 16 | 30,623 | 9,252 | 69.8% |
| 8 / 16, grouped | 30,623 | 16,764 | 45.3% |
| 8 / 16, alternating | 30,623 | 27,262 | 11.0% |
| 12 / 16 | 30,623 | 24,392 | 20.3% |
| 16 / 16 | 30,623 | 30,623 | 0% |

**Why the pattern matters.** At the same 50% duty cycle, grouping active cycles cuts sampled transitions by 45.3%, while alternating cuts them by 11.0%. Each return to idle forces the isolated product back to zero.

Each count sums `popcount(current_product XOR previous_product)` once per cycle, starting at zero. Yosys 0.52 produced 370 generic cells for the baseline and 386 for the isolated variant. Isolation adds logic and can increase activity when enable alternates frequently.

## Verification results

```text
ACTIVITY 0/16 enabled | baseline=30623 isolated=0
ACTIVITY 4/16 enabled | baseline=30623 isolated=9252
ACTIVITY 8/16 enabled | baseline=30623 isolated=16764
ACTIVITY 12/16 enabled | baseline=30623 isolated=24392
ACTIVITY 16/16 enabled | baseline=30623 isolated=30623
ACTIVITY alternating 8/16 | baseline=30623 isolated=27262
PASS multiply | 65536 byte pairs | 90124 checked cycles | 6 activity profiles
MATCH independent transition counts for 6 profiles
MATCH Icarus and Verilator summaries
DETECTED product mismatch
```

The recorded run used Icarus 12.0, Verilator 5.054 and Yosys 0.52. The [runner](scripts/verify.py) requires a passing clean run and the intended failure in a separate fault run. The [synthesis script](scripts/synth.py) runs Yosys on the RTL alone. Generic cell counts depend on the Yosys version.

## Reproduce the run

Use Ubuntu 24.04 and Python 3.12. Run these commands from the repository root.

```sh
sudo apt-get update
sudo apt-get install -y g++ perl make git yosys iverilog python3-venv
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make verify
python3 scripts/check.py
```

The [Makefile](Makefile) writes generated files to `build/`. The [workflow](.github/workflows/verify.yml) reruns the checks on every push. Open the simulation on a Linux desktop with the following commands.

```sh
sudo apt-get install -y gtkwave
gtkwave -6 -r results/gtkwave.rc build/trace.vcd results/gtkwave.gtkw
```

To regenerate the annotated reference, install Matplotlib in a Python environment and run `python3 scripts/plot.py` after verification. This leaves the native screenshots unchanged.

## Limits and next experiment

These counts cover sampled product bits only. They exclude internal glitches, clock power and physical capacitance. Next, compare mapped netlists with the same timing constraints and activity annotations.

## Interview questions

**Why compare the always-enabled case?**

With isolation inactive, both product buses must have identical transitions. This checks that the input streams align.

**Why can the savings differ at the same duty cycle?**

Entering and leaving idle forces extra transitions. Short idle bursts can offset the reduction inside each burst.

## References and license

[Verilator guide](https://verilator.org/guide/latest/) · [Yosys](https://yosyshq.readthedocs.io/) · [MIT license](LICENSE) · [Engineering portfolio](https://github.com/CircuitSage25/ECE-Engineering-Portfolio)
