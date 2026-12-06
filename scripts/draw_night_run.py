"""Draw an original pixel-art loop; Pillow is only needed to regenerate it."""
from pathlib import Path
from math import cos, pi, sin
from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parents[1] / "assets" / "activity"
W, H, N = 370, 78, 84
BG, HILL, GROUND, INK = "#101B34", "#182947", "#61799A", "#F2DEAA"
DINO = [
    "........#######",
    ".......########",
    ".......##.#####",
    ".......########",
    ".......####....",
    "......######...",
    "#....######....",
    "##..#########..",
    ".#########.....",
    "..########.....",
    "...######......",
    "....####.......",
]
WALK=[
    ["....###.#......","....#...#......","....##........."],
    ["....###.#......","......#.#......","........##....."],
]
JUMP=["....#..##......","....##.........","..............."]
stars=[(23,21),(45,28),(76,13),(104,28),(124,18),(151,31),(174,12),
       (190,24),(213,16),(238,31),(267,18),(288,27),(307,12),(333,25),(349,15)]

def obstacle(draw,x,y):
    draw.rectangle((x+4,y-12,x+6,y),fill="#D0A364")
    draw.line([(x,y-8),(x,y-5),(x+4,y-5)],fill="#D0A364",width=2)
    draw.line([(x+9,y-10),(x+9,y-7),(x+6,y-7)],fill="#D0A364",width=2)

def scene(i):
    pic=Image.new("RGB",(W,H),BG)
    d=ImageDraw.Draw(pic)
    base=61
    d.polygon([(0,54),(29,45),(47,49),(61,42),(89,48),(109,47),(136,52),(160,51),(197,60),(215,55),(256,48),(282,53),(313,44),(338,47),(369,42),(369,77),(0,77)],fill=HILL)
    for idx,(x,y) in enumerate(stars):
        phase=(i//7+idx*3)%12
        d.point((x,y), fill="#E6C887" if phase<5 else "#526689")
        if idx in {2,6,10,13} and phase<7:
            d.line((x-2,y,x+2,y),fill="#BEA471")
            d.line((x,y-2,x,y+2),fill="#BEA471")
            d.point((x,y),fill="#FFF0BA")
    d.ellipse((319,8,333,22),fill="#CCB481")
    d.ellipse((324,5,336,19),fill=BG)
    d.line((0,base,W,base),fill=GROUND)
    for x in range(0,390,13):
        v=(x-i*2)%390-5
        d.point((v,base+4+(x//13%4)),fill=GROUND)
        if x%3==0: d.point((v+1,base+4+(x//13%4)),fill=GROUND)
    # The lead cactus reaches the runner halfway through the jump.
    for x0 in (115, 311, 507):
        x=(x0-i*196/N+196)%588-196
        if -10<x<W: obstacle(d,round(x),base)
    p=(i-16)/22
    height=round(25*sin(pi*p)) if 0<p<1 else 0
    pixels=DINO+(JUMP if height else WALK[(i//4)%2])
    for y,row in enumerate(pixels):
        for x,v in enumerate(row):
            if v=="#": d.point((48+x,base-14-height+y),fill=INK)
    return pic.resize((W*2,H*2),Image.Resampling.NEAREST)

ASSETS.mkdir(parents=True,exist_ok=True)
frames=[scene(i) for i in range(N)]
frames[0].save(ASSETS/"night-run.png",optimize=True)
frames[0].save(ASSETS/"night-run.gif",save_all=True,append_images=frames[1:],duration=70,loop=0,optimize=True)
with Image.open(ASSETS/"night-run.gif") as gif:
    assert gif.n_frames==N and gif.info["loop"]==0
    print(f"Night run: {gif.n_frames} frames; {gif.size}")
