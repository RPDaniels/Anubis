"""Loading / splash screen from pntprs2.gif: colourised, packed as 8x8 tiles for SCREEN 2 (one colour per tile, black background)"""
import numpy as np
from collections import Counter
P = np.load('splash_mono.npy').copy()    # 192 x 256 bool, aligned to the 8x8 grid
import canopic_art
JAR = 10
JAR_Y0, JAR_X0 = 144, (60, 100, 140, 180)  # four canopic jars below the figure, 16x16
for _n, _x0 in zip(canopic_art.NAMES, JAR_X0):
    for _y, _row in enumerate(canopic_art.sprite(_n)):
        for _x, _ch in enumerate(_row):
            if _ch == '#': P[JAR_Y0 + _y, _x0 + _x] = True
PAL = {1:(0,0,0),2:(33,200,66),3:(94,220,120),4:(84,85,237),5:(125,118,252),6:(212,82,77),7:(66,235,245),8:(252,85,84),
       9:(255,121,120),10:(212,193,84),11:(230,206,128),12:(33,176,59),13:(201,91,186),14:(204,204,204),15:(255,255,255)}
RED, ORANGE, CELESTE, ANYIL, MAGENTA = 8, 11, 7, 4, 13
SNAKE, WHITE, CROWN, LOGO1, LOGO2, FLAME, FRIEZE, SIGN = 2, 15, 11, 4, 7, 7, 8, 14
def klass(x, y):
    if y < 34 and 78 <= x < 190:
        return FLAME if y < 16 else LOGO1 if y < 24 else LOGO2
    if JAR_Y0 <= y < JAR_Y0 + 16 and 56 <= x < 200: return JAR
    if 52 <= y < 130 and 56 <= x < 200: return WHITE
    if y >= 184 and 32 <= x < 224: return FRIEZE
    return SNAKE
# tile-level colours for the figure, mirrored about the centre line (x=128) so the colouring is symmetric
OVR = {}
def _sym(r, cols, col):
    for c in cols: OVR[(r, c)] = col; OVR[(r, 31 - c)] = col
_sym(7, (14, 13), CROWN)             # raised arms around the skull, yellow
_sym(8, (14, 13), CROWN)
_sym(9, (15,), WHITE)               # head/jaw white
_sym(9, (14,), CROWN)                # shoulders between skull and wings, yellow
_sym(10, (14,), CROWN)
_sym(10, (15,), WHITE)               # jaw/teeth stay white
_sym(11, (15,), CROWN)               # suit, upper half yellow
_sym(12, (15,), CROWN)               # suit, lower half yellow
_sym(11, (14,), ORANGE)              # lowered arms down to the hands
_sym(12, (14,), ORANGE + 0)          # hands (light red)
_sym(13, (15,), ORANGE)              # legs
_sym(14, (14, 15), CROWN)            # ball, yellow
_sym(15, (15,), CROWN)
OVR = {}                             # figure is plain white
def build():
    cells = {}
    for r in range(24):
        for c in range(32):
            blk = P[r*8:r*8+8, c*8:c*8+8]
            if not blk.any(): continue
            cnt = Counter()
            for y in range(8):
                for x in range(8):
                    if blk[y, x]: cnt[klass(c*8 + x, r*8 + y)] += 1
            col = OVR.get((r, c), cnt.most_common(1)[0][0])
            pat = bytes(int(''.join('1' if v else '0' for v in blk[y]), 2) for y in range(8))
            cells[(r, c)] = (pat, col)
    tiles = [(bytes(8), 1)]
    idx = {}
    names = bytearray(768)
    for (r, c), key in sorted(cells.items()):
        if key not in idx:
            idx[key] = len(tiles); tiles.append(key)
        names[r*32 + c] = idx[key]
    assert len(tiles) <= 256
    return tiles, bytes(names)
def render(tiles, names, scale=3):
    from PIL import Image
    im = Image.new('RGB', (256, 192))
    px = im.load()
    for i in range(768):
        t, col = tiles[names[i]]
        r, c = divmod(i, 32)
        for y in range(8):
            for x in range(8):
                px[c*8+x, r*8+y] = PAL[col] if t[y] & (0x80 >> x) else (0, 0, 0)
    return im.resize((256*scale, 192*scale), Image.NEAREST)
if __name__ == '__main__':
    tiles, names = build()
    print('unique tiles', len(tiles), 'bytes: patterns', len(tiles)*8, 'colours', len(tiles), 'names', len(names))
    render(tiles, names).save('/home/claude/splash_col.png')


def rle(names):
    out = bytearray(); i = 0
    while i < len(names):
        j = i
        while j < len(names) and names[j] == names[i] and j - i < 255: j += 1
        out += bytes([j - i, names[i]]); i = j
    return bytes(out) + b'\0'

def data():
    tiles, names = build()
    pats = b''.join(t for t, _ in tiles); cols = bytes(c for _, c in tiles)
    return len(tiles), pats, cols, rle(names)

CODE = r"""
SPLASH: ld a,1                  ; black border and background
        ld (0F3EBh),a
        ld (0F3EAh),a
        ld a,15
        ld (0F3E9h),a
        call 0072h              ; INIGRP: SCREEN 2
        ld hl,{SPPAT}           ; the same tile patterns in the three thirds
        ld de,0000h
        ld bc,{NT}*8
        call 005Ch
        ld hl,{SPPAT}
        ld de,0800h
        ld bc,{NT}*8
        call 005Ch
        ld hl,{SPPAT}
        ld de,1000h
        ld bc,{NT}*8
        call 005Ch
        ld hl,{SPCOL}           ; one colour per tile (ink) -> 8 identical rows, black paper
        ld de,{BUF}
        ld b,{NT}
SC1:    ld a,(hl)
        inc hl
        rlca
        rlca
        rlca
        rlca
        or 1
        ld c,8
SC2:    ld (de),a
        inc de
        dec c
        jr nz,SC2
        djnz SC1
        ld hl,{BUF}
        ld de,2000h
        ld bc,{NT}*8
        call 005Ch
        ld hl,{BUF}
        ld de,2800h
        ld bc,{NT}*8
        call 005Ch
        ld hl,{BUF}
        ld de,3000h
        ld bc,{NT}*8
        call 005Ch
        ld hl,{SPNAM}           ; name table, run-length coded (count,value ... 0)
        ld de,{BUF}
SN1:    ld a,(hl)
        or a
        jr z,SN9
        ld b,a
        inc hl
        ld a,(hl)
        inc hl
SN2:    ld (de),a
        inc de
        djnz SN2
        jr SN1
SN9:    ld hl,{BUF}
        ld de,1800h
        ld bc,768
        call 005Ch
        ret
"""
WAITKEY = r"""
SPWAIT: ld de,3000              ; first let go of any key already down (bounded)
SW0:    call ANYKEY
        jr z,SW1
        dec de
        ld a,d
        or e
        jr nz,SW0
SW1:    call ANYKEY             ; wait for a key press, no timeout
        jr z,SW1
SW2:    call ANYKEY             ; and for it to be released
        jr nz,SW2
        ret
ANYKEY: ld b,9
AK1:    ld a,b
        dec a
        push bc
        call 0141h              ; SNSMAT
        pop bc
        inc a
        ret nz
        djnz AK1
        xor a
        ret
"""

# ---------------------------------------------------------------- ZX Spectrum version
# MSX colour -> (ink, bright) on black paper
ZXINK = {2: (4, 0), 4: (1, 0), 7: (5, 1), 8: (2, 1), 10: (6, 0), 11: (6, 1), 14: (7, 0), 15: (7, 1), 1: (0, 0)}
ZX_TC, ZX_SPN, ZX_TP, ZX_CODE, ZX_NB = 0x6000, 0x6100, 0x6400, 0x6840, 0x7000

ZXASM = r"""
        org {CODE}h
ZSPLASH: ld hl,4000h            ; clear the bitmap
        ld de,4001h
        ld bc,17FFh
        ld (hl),0
        ldir
        ld hl,{SPN}h            ; name table, run-length coded (count,value ... 0)
        ld de,{NB}h
ZD1:    ld a,(hl)
        or a
        jr z,ZD9
        ld b,a
        inc hl
        ld a,(hl)
        inc hl
ZD2:    ld (de),a
        inc de
        djnz ZD2
        jr ZD1
ZD9:    ld hl,{NB}h             ; bitmap: 768 cells of 8 lines
        ld de,4000h
        ld c,24
ZR:     push de
        ld b,32
ZC:     push bc
        push de
        push hl
        ld l,(hl)
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld bc,{TP}h
        add hl,bc
        ld b,8
ZL:     ld a,(hl)
        ld (de),a
        inc hl
        inc d
        djnz ZL
        pop hl
        inc hl
        pop de
        inc e
        pop bc
        djnz ZC
        pop de
        ld a,e
        add a,32
        ld e,a
        jr nc,ZN
        ld a,d
        add a,8
        ld d,a
ZN:     dec c
        jr nz,ZR
        ld hl,{NB}h             ; attributes: one per tile, from the colour table (page-aligned)
        ld de,5800h
        ld c,3
ZA0:    ld b,0
ZA1:    ld a,(hl)
        inc hl
        push hl
        ld h,{TCH}h
        ld l,a
        ld a,(hl)
        pop hl
        ld (de),a
        inc de
        djnz ZA1
        dec c
        jr nz,ZA0
        ld de,3000              ; let go of any key already down (bounded), wait for a key, release
ZW0:    call ZKEY
        jr z,ZW1
        dec de
        ld a,d
        or e
        jr nz,ZW0
ZW1:    call ZKEY
        jr z,ZW1
ZW2:    call ZKEY
        jr nz,ZW2
        ret
ZKEY:   xor a
        in a,(0FEh)
        cpl
        and 1Fh
        ret
"""

def zx_blob():
    """bytes for 6000h..: colour table (256), names (768), tile patterns, then the splash code at ZX_CODE"""
    import subprocess
    n, pats, cols, nam = data()
    tc = bytes((ZXINK[c][1] << 6) | ZXINK[c][0] for c in cols)
    assert len(nam) <= 0x300 and len(tc) <= 256
    ZXLEN = ZX_CODE - ZX_TC
    blob = bytearray(ZXLEN)
    blob[0:len(tc)] = tc
    blob[ZX_SPN - ZX_TC:ZX_SPN - ZX_TC + len(nam)] = nam
    blob[ZX_TP - ZX_TC:ZX_TP - ZX_TC + len(pats)] = pats
    assert ZX_TP - ZX_TC + len(pats) <= ZXLEN
    src = ZXASM.format(CODE='%X' % ZX_CODE, SPN='%X' % ZX_SPN, NB='%X' % ZX_NB, TP='%X' % ZX_TP, TCH='%X' % (ZX_TC >> 8))
    open('zsplash.asm', 'w').write(src)
    r = subprocess.run(['pasmo', '--bin', 'zsplash.asm', 'zsplash.bin'], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    code = open('zsplash.bin', 'rb').read()
    assert ZX_CODE + len(code) <= 0x6F00
    return bytes(blob) + code

def zx_screen():
    """6912 bytes SCREEN$ for the tape loading screen"""
    n, pats, cols, nam = data()
    tiles, names = build()
    scr = bytearray(6912)
    for i in range(768):
        t, col = tiles[names[i]]
        r, c = divmod(i, 32)
        for y in range(8):
            scr[((r >> 3) << 11) | (y << 8) | ((r & 7) << 5) | c] = t[y]
        scr[6144 + i] = (ZXINK[col][1] << 6) | ZXINK[col][0]
    return bytes(scr)
