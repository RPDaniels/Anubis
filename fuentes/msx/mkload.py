# Cassette with a loading screen: ANUBIS_EGIPTO_CARGA.cas = [loader + pntprs2 cover] + [the game].
# BLOAD"CAS:",R runs the first file, which draws the cover (SCREEN 2) and types BLOAD"CAS:",R into the
# keyboard buffer; on RET BASIC reads it and loads the game while the cover stays on screen.
import struct, subprocess
import splash
ORG = 0x8000
ASM = r'''
        org {ORG}
START:  call SPLASH
        call LOADER             ; reads the game from the tape itself (BIOS TAPION/TAPIN): BASIC never gets control back,
        ret                     ;   so it cannot switch the screen to text; only reached if the load fails
; ---- tape loader: must stay below 8500h, the game overwrites everything from there
LOADER: call 00E1h              ; TAPION: header block of the next file
        jr c,LFAIL
        ld b,16                 ; 10 x D0 + 6-character name
LH:     push bc
        call 00E4h              ; TAPIN
        pop bc
        jr c,LFAIL
        djnz LH
        call 00E7h              ; TAPIOF
        call 00E1h              ; TAPION: data block
        jr c,LFAIL
        ld hl,VS                ; start, end, run address
        ld b,6
LV:     push hl
        push bc
        call 00E4h
        pop bc
        pop hl
        jr c,LFAIL
        ld (hl),a
        inc hl
        djnz LV
        ld hl,(VS)
LD1:    push hl
        call 00E4h
        pop hl
        jr c,LFAIL
        ld (hl),a
        ld de,(VE)
        or a
        sbc hl,de
        jr z,LDONE
        add hl,de
        inc hl
        jr LD1
LDONE:  call 00E7h
        ld hl,(VX)
        jp (hl)
LFAIL:  call 00E7h
        ret
VS:     dw 0
VE:     dw 0
VX:     dw 0
LEND:
''' + splash.CODE + r'''
SPPAT:  incbin "sp_pat.bin"
SPCOL:  incbin "sp_col.bin"
SPNAM:  incbin "sp_nam.bin"
LOEND:
'''
NT, pats, cols, nam = splash.data()
open('sp_pat.bin', 'wb').write(pats); open('sp_col.bin', 'wb').write(cols); open('sp_nam.bin', 'wb').write(nam)
src = ASM.format(ORG='0%04Xh' % ORG, NT=NT, SPPAT='SPPAT', SPCOL='SPCOL', SPNAM='SPNAM', BUF='0B000h')
open('load.asm', 'w').write(src)
r = subprocess.run(['pasmo', '--bin', 'load.asm', 'load.bin', 'load.sym'], capture_output=True, text=True)
assert r.returncode == 0, r.stdout + r.stderr
syms = {l.split()[0]: int(l.split()[2].rstrip('H'), 16) for l in open('load.sym') if len(l.split()) >= 3 and l.split()[1] == 'EQU'}
assert syms['LEND'] < 0x8500, hex(syms['LEND'])
code = open('load.bin', 'rb').read()
orig = open('orig.cas', 'rb').read()
hdr = orig[:32]
game = open('ANUBIS_EGIPTO.cas', 'rb').read()
body1 = struct.pack('<HHH', ORG, ORG + len(code) - 1, ORG) + code
f1 = hdr + body1
f1 += bytes((-len(f1)) % 8)
open('ANUBIS_EGIPTO_CARGA.cas', 'wb').write(f1 + game)
print('loader file %d bytes (A000-%04X), game file %d bytes, total %d' % (len(body1), ORG + len(code) - 1, len(game), len(f1) + len(game)))
