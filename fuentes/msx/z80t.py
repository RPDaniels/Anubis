# tiny Z80 interpreter: just enough to run DECOR/PACKH headlessly against a VRAM model
class Z:
    def __init__(s, mem, vram):
        s.m = bytearray(mem); s.v = vram
        s.r = {'a':0,'b':0,'c':0,'d':0,'e':0,'h':0,'l':0}; s.f_z = 0; s.f_c = 0; s.sp = 0xF000; s.pc = 0
    def rd(s,a): return s.m[a & 0xFFFF]
    def wr(s,a,v): s.m[a & 0xFFFF] = v & 255
    def rr(s,n): return (s.r[n[0]] << 8) | s.r[n[1]]
    def sr(s,n,v): s.r[n[0]] = (v >> 8) & 255; s.r[n[1]] = v & 255
    def push(s,v): s.sp -= 2; s.wr(s.sp, v); s.wr(s.sp+1, v >> 8)
    def pop(s): v = s.rd(s.sp) | s.rd(s.sp+1) << 8; s.sp += 2; return v
    def fetch(s): v = s.rd(s.pc); s.pc += 1; return v
    def fetch16(s): lo = s.fetch(); return lo | s.fetch() << 8
    def getr(s,i):
        n = 'bcdehl a'[i]
        return s.rd(s.rr('hl')) if i == 6 else s.r[n]
    def setr(s,i,v):
        v &= 255
        if i == 6: s.wr(s.rr('hl'), v)
        else: s.r['bcdehl a'[i]] = v
    def alu(s,op,v):
        a = s.r['a']
        if op == 0: t = a + v; s.f_c = t > 255; s.r['a'] = t & 255; s.f_z = s.r['a'] == 0
        elif op in (2, 7):
            t = a - v; s.f_c = t < 0; s.f_z = (t & 255) == 0
            if op == 2: s.r['a'] = t & 255
        elif op == 4: s.r['a'] = a & v; s.f_z = s.r['a'] == 0; s.f_c = 0
        elif op == 5: s.r['a'] = a ^ v; s.f_z = s.r['a'] == 0; s.f_c = 0
        elif op == 6: s.r['a'] = a | v; s.f_z = s.r['a'] == 0; s.f_c = 0
        else: raise Exception('alu %d' % op)
    def cond(s,c): return [not s.f_z, s.f_z, not s.f_c, s.f_c][c]
    def bios(s,a):
        if a == 0x4D: s.v[s.rr('hl')] = s.r['a']
        elif a == 0x59:
            hl, de, bc = s.rr('hl'), s.rr('de'), s.rr('bc')
            for i in range(bc): s.m[de+i] = s.v[hl+i]
        elif a == 0x5C:
            hl, de, bc = s.rr('hl'), s.rr('de'), s.rr('bc')
            for i in range(bc): s.v[de+i] = s.m[hl+i]
        else: raise Exception('bios %04X' % a)
    def call(s,a):
        if a in (0x4D, 0x59, 0x5C): s.bios(a)
        else: s.push(s.pc); s.pc = a
    def run(s, start, stop_at):
        s.pc = start; s.push(0xFFFF)
        n = 0
        while True:
            if s.pc == 0xFFFF or s.pc in stop_at: return
            n += 1; assert n < 5_000_000
            pc0 = s.pc; s.last = pc0; o = s.fetch()
            if o == 0: pass
            elif o & 0xC7 == 0x06: s.setr(o >> 3 & 7, s.fetch())
            elif o & 0xC0 == 0x40:
                assert o != 0x76; s.setr(o >> 3 & 7, s.getr(o & 7))
            elif o & 0xC0 == 0x80: s.alu(o >> 3 & 7, s.getr(o & 7))
            elif o & 0xC7 == 0xC6: s.alu(o >> 3 & 7, s.fetch())
            elif o in (0x01, 0x11, 0x21): s.sr(['bc','de','hl'][o >> 4], s.fetch16())
            elif o == 0x31: s.sp = s.fetch16()
            elif o in (0x03,0x13,0x23): s.sr(['bc','de','hl'][o>>4], s.rr(['bc','de','hl'][o>>4]) + 1)
            elif o in (0x0B,0x1B,0x2B): s.sr(['bc','de','hl'][o>>4], s.rr(['bc','de','hl'][o>>4]) - 1)
            elif o in (0x09,0x19,0x29):
                t = s.rr('hl') + s.rr(['bc','de','hl'][o>>4]); s.f_c = t > 0xFFFF; s.sr('hl', t)
            elif o & 0xC7 == 0x04:
                i = o >> 3 & 7; v = (s.getr(i) + 1) & 255; s.setr(i, v); s.f_z = v == 0
            elif o & 0xC7 == 0x05:
                i = o >> 3 & 7; v = (s.getr(i) - 1) & 255; s.setr(i, v); s.f_z = v == 0
            elif o == 0x3A: s.r['a'] = s.rd(s.fetch16())
            elif o == 0x32: s.wr(s.fetch16(), s.r['a'])
            elif o == 0x22: a = s.fetch16(); s.wr(a, s.r['l']); s.wr(a+1, s.r['h'])
            elif o == 0x0A: s.r['a'] = s.rd(s.rr('bc'))
            elif o == 0x1A: s.r['a'] = s.rd(s.rr('de'))
            elif o == 0x12: s.wr(s.rr('de'), s.r['a'])
            elif o == 0xEB:
                d = s.rr('de'); s.sr('de', s.rr('hl')); s.sr('hl', d)
            elif o in (0xC5,0xD5,0xE5): s.push(s.rr(['bc','de','hl'][(o>>4)&3]))
            elif o in (0xC1,0xD1,0xE1): s.sr(['bc','de','hl'][(o>>4)&3], s.pop())
            elif o == 0xF5: s.push(s.r['a'] << 8)
            elif o == 0xF1: s.r['a'] = s.pop() >> 8
            elif o == 0x0F: a = s.r['a']; s.f_c = a & 1; s.r['a'] = (a >> 1) | (a & 1) << 7
            elif o == 0x07: a = s.r['a']; s.f_c = a >> 7; s.r['a'] = ((a << 1) | (a >> 7)) & 255
            elif o == 0x87-0x87+0x17: raise Exception('rla')
            elif o == 0x10:
                d = s.fetch(); d = d - 256 if d > 127 else d
                s.r['b'] = (s.r['b'] - 1) & 255
                if s.r['b']: s.pc += d
            elif o == 0x18: d = s.fetch(); s.pc += d - 256 if d > 127 else d
            elif o & 0xE7 == 0x20:
                d = s.fetch(); d = d - 256 if d > 127 else d
                if s.cond(o >> 3 & 3): s.pc += d
            elif o == 0xC3: s.pc = s.fetch16()
            elif o == 0xCD: a = s.fetch16(); s.call(a)
            elif o == 0xC9: s.pc = s.pop()
            elif o & 0xC7 == 0xC0:       # ret cc (only nz,z,nc,c)
                if o >> 3 & 7 < 4 and s.cond(o >> 3 & 7): s.pc = s.pop()
            elif o & 0xC7 == 0xC2:
                a = s.fetch16()
                if o >> 3 & 7 < 4 and s.cond(o >> 3 & 7): s.pc = a
            elif o == 0x2A:
                a = s.fetch16(); s.sr('hl', s.rd(a) | s.rd(a + 1) << 8)
            elif o == 0xE9: s.pc = s.rr('hl')
            elif o == 0x19:
                t = s.rr('hl') + s.rr('de'); s.f_c = t > 0xFFFF; s.sr('hl', t & 0xFFFF)
            elif o == 0xED:
                p = s.fetch()
                if p == 0x5B:
                    a = s.fetch16(); s.sr('de', s.rd(a) | s.rd(a + 1) << 8); continue
                if p == 0x52:
                    t = s.rr('hl') - s.rr('de') - (1 if s.f_c else 0); s.f_c = t < 0; s.f_z = (t & 0xFFFF) == 0; s.sr('hl', t & 0xFFFF); continue
                if p == 0xB0:
                    while s.rr('bc'):
                        s.wr(s.rr('de'), s.rd(s.rr('hl')))
                        s.sr('hl', (s.rr('hl') + 1) & 0xFFFF); s.sr('de', (s.rr('de') + 1) & 0xFFFF); s.sr('bc', s.rr('bc') - 1)
                else: raise Exception('ed %02X' % p)
            elif o == 0xCB:
                p = s.fetch()
                if p & 0xF8 == 0x38: v = s.getr(p & 7); s.f_c = v & 1; s.setr(p & 7, v >> 1)
                else: raise Exception('cb %02X' % p)
            else: raise Exception('opcode %02X at %04X' % (o, pc0))
