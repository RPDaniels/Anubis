import sys; sys.path.insert(0,'.')
import zxsim, spectrum
img, hs = spectrum.build()
zx = zxsim.ZX(img, spectrum.IMGBASE, hs['INIT'])
zx.run_frames(850)
def key(k,n=6):
    zx.pressed.add(k); zx.run_frames(n); zx.pressed.discard(k); zx.run_frames(6)
for room in sys.argv[1:]:
    key('5')
    for ch in room: key(ch)
    key('ENTER')
    zx.run_frames(100)
    zx.screenshot('./zxr_%s.png'%room)
    print('room', room, '->', zx.peek(0xF304))
