import spectrum, splash
from zxsim import ZX
img, hs = spectrum.build()
blob = splash.zx_blob()
m = ZX(bytes(img), spectrum.IMGBASE, hs['INIT'])
m.m.set_memory_block(0x6000, blob)
m.run_frames(400)                       # ~8 s: the cover must still be up
m.screenshot('/home/claude/out/zx_portada.png', 2)
ref = splash.zx_screen()
mem = m.m.memory
print('screen identical to reference:', bytes(mem[0x4000:0x4000 + 6912]) == ref)
m.pressed = {' '}; m.run_frames(30); m.pressed = set(); m.run_frames(200)
m.screenshot('/home/claude/out/zx_menu.png', 2)
print('pc after key', hex(m.m.pc))
