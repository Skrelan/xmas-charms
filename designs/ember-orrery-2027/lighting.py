"""Local front camera, separation along the stacking axis and diffuse shading."""

from pathlib import Path
from tempfile import TemporaryDirectory

from cadkit.visualization import viewer

with TemporaryDirectory() as temp:
    target = Path(temp) / "viewer.html"
    viewer(Path("assembly.json"), target)
    page = target.read_text()
page = page.replace("moving.length?-.08:-.6", "-.30").replace("moving.length ? .09 : .5", ".13")
page = page.replace("(moving.length?-1:1)", "(-1)").replace(
    "cadkit assembly viewer", "Ember Orrery · 2027"
)
page = page.replace(
    "p.direction=dir.map(v=>v/norm);", "p.direction=[0,[.44,-.22,0,-.44,.22,0][i],i===5?-.23:0];"
)
start = page.index("  for(const f of p.faces)")
end = page.index("\n }", start)
page = (
    page[:start]
    + """
  const rgb=p.color.slice(1).match(/../g).map(h=>parseInt(h,16));
  for(const f of p.faces){
    const v=f.map(i=>vertices[i]);
    const [a,b,c]=v[1].map((q,i)=>q-v[0][i]);
    const [d,e,g]=v[2].map((q,i)=>q-v[0][i]);
    const x=b*g-c*e,y=c*d-a*g,z=a*e-b*d;
    if(z<=0)continue;
    const k=.49+.61*Math.max(0,(-.37*x+.48*y+.79*z)/Math.hypot(x,y,z));
    const color='rgb('+rgb.map(q=>Math.round(q*k)).join(',')+')';
    tri.push({v,depth:v.reduce((s,w)=>s+w[2],0)/3,color});
  }"""
    + page[end:]
)
page = page.replace(
    "ctx.fill();if", "ctx.fill();ctx.strokeStyle=t.color;ctx.lineWidth=.55;ctx.stroke();if"
)
Path("viewer.html").write_text(page)
