"""Soft Shadows (Display; src/game/gfx/icons.cpp): the shadow colour is mixed with the palette
pixel under the shadow, and turning the setting off gives the original's solid shadow back."""
import ctypes
import os

from game import Game

DEMO = dict(seed=0x0101, args='-D -D -C:N')
SETTINGS_ENABLE = '_Z15settings_enablePKcbbb'
SETTINGS_SAVE = '_Z13settings_savev'
SETTINGS_SOFT_SHADOWS = '_Z21settings_soft_shadowsv'


def set_soft_shadows(g, on):
    path = os.path.join(g.write, 'OPENCOL.INI')
    with open(path, 'w') as f:
        f.write('[Display]\nsoft-shadows = %s\n' % ('on' if on else 'off'))
    enable = getattr(g.lib, SETTINGS_ENABLE)
    enable.argtypes = [ctypes.c_char_p, ctypes.c_bool, ctypes.c_bool, ctypes.c_bool]
    enable(path.encode(), True, True, True)
    getattr(g.lib, SETTINGS_SAVE)()
    getter = getattr(g.lib, SETTINGS_SOFT_SHADOWS)
    getter.restype = ctypes.c_bool
    assert getter() == on


def main_screen(g):
    g.call('main_screen_draw')
    return bytes(g.mem[0xa0000:0xa0000 + 64000])


def test_soft_shadows_mix_with_the_palette_and_can_be_turned_off():
    with Game(**DEMO) as g:
        assert g.run_to(turn=30, kind=2)
        set_soft_shadows(g, False)
        original = main_screen(g)
        set_soft_shadows(g, True)
        soft = main_screen(g)
        changed = [i for i, (a, b) in enumerate(zip(original, soft)) if a != b]
        assert changed, 'the map has unit shadows to soften'
        assert all(original[i] in (0, 95) for i in changed), \
            'only pixels the solid shadow painted change'
        assert all(soft[i] != original[i] for i in changed), \
            'the shadow keeps a mixed colour instead of its solid one'
        set_soft_shadows(g, False)
        assert main_screen(g) == original, 'off is the original picture, pixel for pixel'
