"""Report generic logic counts without assuming a physical cell library."""
import subprocess
import json
from pathlib import Path

out = Path("build")
out.mkdir(exist_ok=True)
top = "multiply"
report = [subprocess.check_output(["yosys","-V"],text=True).strip()]
for variant in [0,1]:
    param = f"chparam -set ISOLATE {variant} {top}; " if variant is not None else ""
    label = "default" if variant is None else f"isolate{variant}"
    cmd = (f"read_verilog rtl/{top}.v; {param}synth -top {top}; check -assert; "
           f"tee -o build/{label}.json stat -json; write_verilog -noattr build/{label}.v")
    subprocess.run(["yosys","-q","-l",f"build/{label}.log","-p",cmd],check=True)
    stats = json.loads((out/f"{label}.json").read_text())["modules"]["\\"+top]
    assert stats["num_cells"] > 0 and stats["num_processes"] == 0
    report.append(f"{label} | {stats['num_cells']} generic cells")
    report.extend(f"  {k} {v}" for k,v in sorted(stats["num_cells_by_type"].items()))
text = "\n".join(report)+"\n"
(out/"synthesis.txt").write_text(text)
print(text,end="")
