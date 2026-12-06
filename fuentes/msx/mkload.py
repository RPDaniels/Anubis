# Cassette with a loading screen: ANUBIS_EGIPTO_CARGA.cas = [loader + pntprs2 cover] + [the game].
# BLOAD"CAS:",R runs the first file, which draws the cover (SCREEN 2) and types BLOAD"CAS:",R into the
# keyboard buffer; on RET BASIC reads it and loads the game while the cover stays on screen.
import struct, subprocess
import splash
ORG = 0xA000
ASM = r'''
        org {ORG}
START:  call SPLASH
        ld hl,CMD
        ld de,0FBF0h            ; KEYBUF
        ld bc,CMDEND-CMD
        ldir
        ld hl,0FBF0h
        ld (0F3FAh),hl          ; GETPNT
        ld hl,0FBF0h+CMDEND-CMD
        ld (0F3F8h),hl          ; PUTPNT
        ret
CMD:    db 'BLOAD"CAS:",R',13
CMDEND:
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
code = open('load.bin', 'rb').read()
orig = open('orig.cas', 'rb').read()
hdr = orig[:32]
game = open('ANUBIS_EGIPTO.cas', 'rb').read()
body1 = struct.pack('<HHH', ORG, ORG + len(code) - 1, ORG) + code
f1 = hdr + body1
f1 += bytes((-len(f1)) % 8)
open('ANUBIS_EGIPTO_CARGA.cas', 'wb').write(f1 + game)
print('loader file %d bytes (A000-%04X), game file %d bytes, total %d' % (len(body1), ORG + len(code) - 1, len(game), len(f1) + len(game)))
