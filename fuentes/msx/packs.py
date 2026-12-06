"""Per-room tile packs: big monochrome images loaded into char groups when the room is entered."""
from packs_data import IMAGES_HEX
IMAGES = {k: [[bytes.fromhex(t) for t in row] for row in g] for k, g in IMAGES_HEX.items()}

# ---------------------------------------------------------------- allocation
GL = [0x18, 0x68, 0x78, 0x98, 0xA8, 0xB0, 0x58, 0xA0, 0xC8, 0xD0, 0xE0, 0xE8]   # char groups rewritten per pack room
FORBIDDEN = {c for g in GL for c in range(g, g + 8)}      # every char the packs can touch
PACKS = {      # a pack = the char groups loaded together; several rooms can share one pack
    'esf': [('esfinge', (10, 1))],
    'anu': [('anubis', (11, 1)), ('arquero', (15, 1)), ('pocion', (6, 1))],
    'mis': [('m10', (5, 1)), ('m11', (10, 1))],
}
ROOM_PACK = {42: 'esf', 69: 'mis', 86: 'mis', 105: 'anu', 119: 'anu', 142: 'anu', 164: 'esf', 181: 'mis', 185: 'anu', 222: 'anu', 225: 'esf', 229: 'anu', 231: 'anu', 239: 'anu'}   # room -> pack name
POS = {42: [('esfinge', 7, 18)], 69: [('m10', 12, 11), ('m11', 12, 19)], 86: [('m11', 12, 6), ('m10', 12, 9)], 105: [('arquero', 10, 14), ('pocion', 12, 11)], 119: [('arquero', 10, 21), ('arquero', 10, 9), ('arquero', 10, 14), ('pocion', 12, 19)], 142: [('anubis', 7, 21)], 164: [('esfinge', 7, 18)], 181: [('m10', 12, 6), ('m11', 12, 9)], 185: [('arquero', 10, 7), ('arquero', 10, 20), ('arquero', 10, 24)], 222: [('anubis', 7, 14)], 225: [('esfinge', 7, 17)], 229: [('anubis', 7, 6)], 231: [('arquero', 10, 22), ('anubis', 7, 9), ('arquero', 10, 15)], 239: [('anubis', 7, 6)]}   # room -> [(image, row, col)]
PACK_ROOMS = ROOM_PACK
IMAGE_PACK = {img: p for p, lst in PACKS.items() for img, _c in lst}

def alloc(pack):
    """-> (records, defs): records [(gcode, colour, [tiles])], defs {image: (w,h,[codes])}"""
    recs, defs, gi = [], {}, 0
    for name, col in PACKS[pack]:
        g = IMAGES[name]
        uniq = []
        for row in g:
            for t in row:
                if any(t) and t not in uniq: uniq.append(t)
        codes = {}
        for gstart in range(0, len(uniq), 8):
            chunk = uniq[gstart:gstart + 8]
            recs.append((GL[gi], col, chunk))
            for j, t in enumerate(chunk): codes[t] = GL[gi] + j
            gi += 1
        assert gi <= len(GL), (pack, name)
        flat = [codes[t] if any(t) else 0xFF for row in g for t in row]
        defs[name] = (len(g[0]), len(g), flat)
    return recs, defs

def all_defs():
    out = {}
    for p in PACKS:
        out.update({'pk_' + k: v for k, v in alloc(p)[1].items()})
    return out

def apply_to_vram(vram, room):
    p = ROOM_PACK.get(room)
    if p is None: return
    for g, col, tiles_ in alloc(p)[0]:
        for j, t in enumerate(tiles_):
            vram[(g + j) * 8:(g + j) * 8 + 8] = t
        vram[0x2000 + (g >> 3)] = (col[0] << 4) | col[1]

def room_forbidden(room):
    """chars the pack of this room rewrites (nothing else in the room may use them)"""
    p = ROOM_PACK.get(room)
    if p is None: return set()
    return {c for g, _col, _t in alloc(p)[0] for c in range(g, g + 8)}
