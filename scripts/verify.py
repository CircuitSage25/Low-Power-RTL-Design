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
# Recount every sampled transition without the RTL testbench's flip counter.
counts = []
for active, alternating in [(0,False),(4,False),(8,False),(12,False),(16,False),(8,True)]:
    state = 0x13579bdf
    prev = [0,0]
    toggles = [0,0]
    for i in range(4096):
        state ^= (state << 13) & 0xffffffff
        state ^= state >> 17
        state ^= (state << 5) & 0xffffffff
        product = (state & 255) * ((state >> 8) & 255)
        enabled = i % 2 == 0 if alternating else i % 16 < active
        for j, value in enumerate((product,product if enabled else 0)):
            toggles[j] += (value ^ prev[j]).bit_count()
            prev[j] = value
    counts.append(toggles)
reported = [[int(a),int(b)] for a,b in re.findall(r"baseline=(\d+) isolated=(\d+)",clean)]
assert counts == reported, (counts,reported)
rows.append("MATCH independent transition counts for 6 profiles")
rows.append("MATCH Icarus and Verilator summaries")
rc, fault = run("fault","build/obj/Vtop","+FAULT")
assert "product mismatch" in fault and not any(line.startswith("PASS ") for line in results(fault)), fault
assert rc != 0, fault
rows.append("DETECTED product mismatch")
report = "\n".join(rows)+"\n"
(out / "summary.txt").write_text(report)
print(report,end="")
