import sys, sim, gen, art, packs
from rooms import Mem
from z80t import Z
B = 0x8500
d = bytearray(open('anubis_new.bin','rb').read())
syms = {}
for line in open('decor.sym'):
    p = line.split()
    if len(p) >= 3 and p[1] == 'EQU': syms[p[0]] = int(p[2].rstrip('H'), 16)
from build import apply_art, patch_margins
g = bytearray(open('game.bin','rb').read()); apply_art(g); patch_margins(g)
m = Mem(bytes(g))
mem = bytearray(65536); mem[B:B+len(d)] = d
def vram_initial(room):
    v = sim.compose(m, room, decor=False, objects=False)    # original charset+colours, original name table
    return v
bad = 0
rooms = [int(x) for x in sys.argv[1:]] or sorted(packs.PACK_ROOMS) + [0, 1, 50, 38]
prev = None
vram = None
for room in rooms:
    if vram is None:
        vram = sim.compose(m, 0, decor=False, objects=False)
    # fresh name table for this room, keep pattern/colour state across rooms (as the real game does)
    nt = sim.compose(m, room, decor=False, objects=False)[0x1800:0x1b00]
    vram[0x1800:0x1b00] = nt
    mem[0xF304] = room
    z = Z(mem, vram)
    z.run(syms["DECOR"], {syms["ROOMJP"]}); mem = z.m
    got = bytes(vram[0x1800:0x1b00])
    ents = gen.room_entries(m, room)
    exp = sim.compose(m, room, entries=ents, objdefs=gen.OBJDEFS_BY_ID, objects=False)
    ok_nt = got == bytes(exp[0x1800:0x1b00])
    # tiles that the room displays must match the expected charset/colours
    used = set(got)
    ok_pat = all(vram[c*8:c*8+8] == exp[c*8:c*8+8] for c in used) and all(vram[0x2000+(c>>3)] == exp[0x2000+(c>>3)] for c in used)
    dif=[hex(c) for c in sorted(used) if vram[c*8:c*8+8]!=exp[c*8:c*8+8] or vram[0x2000+(c>>3)]!=exp[0x2000+(c>>3)]]
    print(dif)
    print(room, 'nametable', 'OK' if ok_nt else 'DIFF', 'patterns', 'OK' if ok_pat else 'DIFF')
    bad += (not ok_nt) + (not ok_pat)
print('bad', bad)
