"""Require a clean simulation and an independent negative control."""
from pathlib import Path
import subprocess
import re

out = Path("build")
def run(name, *args):
    job = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, timeout=180)
    (out / (name + ".log")).write_text(job.stdout)
    return job.returncode, job.stdout

def results(log):
    return [line for line in log.splitlines() if line.startswith(("PASS ", "ACTIVITY "))]

subprocess.run(["iverilog","-g2012","-s","top","-o","build/iv","rtl/multiply.v","tb/bench.sv"],check=True)
ivcode, ivlog = run("icarus","vvp","-N","build/iv")
assert ivcode == 0, ivlog
trace = out / "trace.vcd"
trace.unlink(missing_ok=True)
code, clean = run("verilator","build/obj/Vtop")
assert code == 0 and trace.stat().st_size > 500, clean
rows = results(clean)
assert sum(line.startswith("PASS ") for line in rows) == 1, clean
assert rows == results(ivlog), (rows, results(ivlog))
rows.append("MATCH Icarus and Verilator summaries")
rc, fault = run("fault","build/obj/Vtop","+FAULT")
assert "product mismatch" in fault and not any(line.startswith("PASS ") for line in results(fault)), fault
assert rc != 0, fault
rows.append("DETECTED product mismatch")
report = "\n".join(rows)+"\n"
(out / "summary.txt").write_text(report)
print(report,end="")
