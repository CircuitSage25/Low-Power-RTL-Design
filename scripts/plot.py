from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

navy, cyan, green, gold = "#101b2c", "#66d5fc", "#66e5b4", "#ffd479"
plt.rcParams.update({"font.family":"DejaVu Sans","text.color":"#e6edf6",
    "axes.labelcolor":"#b6c9e0","xtick.color":"#b6c9e0","ytick.color":"#d1deed",
    "axes.facecolor":navy,"figure.facecolor":navy,"axes.edgecolor":"#354960"})

def heading(fig):
    fig.text(.043,.937,"SIMULATION RESULTS   /   REQUIRED",color=green,weight="bold",size=12)
    fig.text(.043,.857,title,weight="bold",size=23)
    fig.text(.043,.791,note,color="#c8dcf2",size=14)
    row=next(s for s in Path("build/summary.txt").read_text().splitlines() if s.startswith("PASS "))
    fig.text(.043,.045,row,color=green,family="monospace",size=12)

title = 'Operand isolation   /   Holding the last product'
note = 'Both registers must hold 006C while disabled. The isolated product should stay zero as the inputs change.'
path = 'top'
marker, span = 48, 90
inputs = 'clk reset enable a b'
outputs = 'raw_product gated_product baseline isolated'

def trace():
    signals = {}
    changes = {k: [] for k in keys}
    scope = []
    t = 0
    for line in Path("build/trace.vcd").open():
        l = line.strip()
        if l.startswith("$scope "):
            scope.append(l.split()[2])
        elif l.startswith("$upscope"):
            scope.pop()
        elif l.startswith("$var ") and ".".join(scope) == path:
            _,_,width,code,key,*_ = l.split()
            if key in changes:
                signals[code] = key,int(width)
        elif l.startswith("#"):
            t = int(l[1:])/1000
            if t > span:
                break
        elif l and l[0] in "01bxz":
            val,code = l[1:].split() if l.startswith("b") else (l[0],l[1:])
            if code in signals:
                key,width = signals[code]
                v = f"{int(val,2):0{(width+3)//4}X}"
                if not changes[key] or changes[key][-1][1] != v:
                    changes[key].append((t,v))
    return changes,dict(signals.values())

keys = inputs.split() + outputs.split()
data,widths = trace()
fig = plt.figure(figsize=(14,7.2))
heading(fig)
ax = fig.add_axes([.174,.181,.78,.554])
ax.set_xlim(0,span)
ax.set_ylim(-.65,len(keys)-.35)
ax.set_yticks(range(len(keys)),keys[::-1],family="monospace",size=12)
ax.tick_params(axis="both",length=0,pad=10)
ax.set_xlabel("Time (ns)    /    buses in hexadecimal",size=12,labelpad=6)
ax.set_xticks(range(0,span+1,10 if span<120 else 20))
ax.grid(axis="x",color="#263950")
ax.axvline(marker,color=gold,lw=1.4,ls="--",alpha=.9)
ax.text(marker,len(keys)-.31,f"  {marker} ns",color=gold,size=11,va="bottom")
for y,k in enumerate(keys[::-1]):
    color = cyan if k in inputs.split() else green
    samples = data[k] + [(span,None)]
    assert samples[0][0]==0
    if widths[k]==1:
        ax.step([t for t,_ in samples],[y-.26+.52*int(v or samples[-2][1]) for _,v in samples],
                where="post",color=color,lw=1.8)
    else:
        for (t,v),(end,_) in zip(samples,samples[1:]):
            dx = min(span*.003,(end-t)/4)
            for side in (-1,1):
                ax.plot([t,t+dx,end-dx,end],[y,y+side*.34,y+side*.34,y],color=color,lw=1.25)
            if end-t>span*.010*(len(v)+.7):
                ax.text((t+end)/2,y,v,ha="center",va="center",family="monospace",size=11)
fig.savefig("results/simulation.png",dpi=135)
