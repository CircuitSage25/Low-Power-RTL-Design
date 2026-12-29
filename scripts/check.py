"""Verify the recorded summary, relative links and simulation image pairs."""
from pathlib import Path
import re

doc = Path("README.md").read_text()
for target in re.findall(r"\]\(([^)]+)\)",doc):
    if not target.startswith(("https://","#")):
        assert Path(target.split("#")[0]).is_file(), target
required, observed = doc.split("## Simulation Results (Observed)")
assert "## Simulation Results (Required)" in required and "(results/simulation.png)" in required
assert not re.search(r"(?i)days?[ _-]*[0-9]",doc)
summary = Path("results/summary.txt").read_text()
assert summary in doc and summary.count("PASS ") == 1
for f in ["simulation.png", "gtkwave.png"]:
    assert (Path("results")/f).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    if f != "simulation.png":
        assert "(results/"+f+")" in observed
assert "DETECTED " in summary
assert "[timestart]" in Path("results/gtkwave.gtkw").read_text()
assert Path("results/gtkwave.rc").stat().st_size > 0
assert "generic cells" in Path("results/synthesis.txt").read_text()
print("PASS documentation, summary and waveform images")
