"""The rule option colonies-work-5x5 (src/port/rules.h, colony_map_status).

The original lets a colony work the 8 cells around it. The engine already has the
next radius classes; at 1 every colony gets the largest one, the 5 x 5 field
without its four corners (20 cells), and keeps its workers in those cells across
a save and a load.
"""
import ctypes
import os

from game import C, Game
import ocf

DEMO = dict(seed=0x0101, args='-D -D -C:N')
RULE = 'colonies-work-5x5'

# The 20 cells of the largest ring in colony-screen coordinates: every cell of
# the 5 x 5 square except its centre and its four corners.
OUTER = [(col, row) for row in range(5) for col in range(5)
         if (col, row) != (2, 2) and (col, row) not in ((0, 0), (0, 4), (4, 0), (4, 4))]
INNER = [(col, row) for row in range(1, 4) for col in range(1, 4) if (col, row) != (2, 2)]
RING = [p for p in OUTER if p not in INNER]
CORNERS = [(0, 0), (0, 4), (4, 0), (4, 4)]


def set_rule(g, value):
    g.lib.port_set_rule.argtypes = [ctypes.c_char_p, ctypes.c_int]
    assert g.lib.port_set_rule(RULE.encode(), value) == 1, 'the rule is in the table'


def rule(g):
    g.lib.port_rule.argtypes = [ctypes.c_char_p]
    return g.lib.port_rule(RULE.encode())


def inside_colony(g):
    """a colony with room around it for every cell of the 5 x 5 field: its index and square"""
    w, h = g.dg.g_map_size.w, g.dg.g_map_size.h
    for i in range(g.game_record().colony_count):
        c = g.colony(i)
        if c.x >= 4 and c.x <= w - 5 and c.y >= 4 and c.y <= h - 5:
            return i, c.x, c.y
    raise AssertionError('no colony with room for a 5 x 5 field')


def test_the_original_radius_works_only_the_inner_ring():
    with Game(**DEMO) as g:
        set_rule(g, 0)
        assert g.run_to(turn=40, kind=2)
        i, x, y = inside_colony(g)
        g.call('set_colony', i)
        assert g.call('colony_map_status') == 2
        assert g.call('colony_max_size') == 8
        for col, row in INNER:
            assert g.call('colony_owns_tile', x + col - 2, y + row - 2) == 1
        for col, row in RING:
            assert g.call('colony_owns_tile', x + col - 2, y + row - 2) == 0


def test_the_option_works_all_twenty_outer_cells():
    with Game(**DEMO) as g:
        set_rule(g, 1)
        assert g.run_to(turn=40, kind=2)
        i, x, y = inside_colony(g)
        g.call('set_colony', i)
        assert g.call('colony_map_status') == 4
        assert g.call('colony_max_size') == 32
        for col, row in OUTER:
            assert g.call('colony_owns_tile', x + col - 2, y + row - 2) == 1
        for col, row in CORNERS:
            assert g.call('colony_owns_tile', x + col - 2, y + row - 2) == 0


def place_outer_worker(g):
    """put colonist 0 on a free outer cell of an AI colony: its colony, cell"""
    assert g.run_to(turn=40, kind=2)
    i, x, y = inside_colony(g)
    g.call('set_colony', i)
    g.call('colony_indian_table')
    for col, row in RING:
        if g.call('colony_field_status', col, row) != 0:
            continue
        g.call('pick_up_colonist', 0)
        tile = x + col - 2, y + row - 2
        g.call('set_job', 0, C.JOB_FISHERMAN if g.call('terrain_is_ocean', *tile) else C.JOB_FARMER)
        g.call('set_field', col, row, 0)
        g.call('compute_colony_parameters')
        assert g.call('get_field', col, row) == b'\x00', 'the outer cell keeps its colonist'
        return i, col, row
    raise AssertionError('no free outer cell for a worker')


def test_an_outer_worker_survives_a_save_and_load():
    with Game(**DEMO) as g:
        set_rule(g, 1)
        i, col, row = place_outer_worker(g)
        assert g.call('save_game', 'COLONY07.SAV') == 0
        svx = open(os.path.join(g.write, 'COLONY07.SVX'), 'rb').read()
        chunks = ocf.read(svx, b'OCSV')[2]
        rec = [c for c in chunks if c.id == b'RULE']
        assert len(rec) == 1 and rec[0].flags == ocf.REQUIRED, 'a simulation rule needs the option'
        assert any(name == RULE and value == 1 for _, value, _, name in ocf.rules_of(rec[0].data))

        set_rule(g, 0)
        assert g.call('load_game_file', 'COLONY07.SAV') == 0
        assert rule(g) == 1, 'the saved game brings its own rule back'
        g.call('set_colony', i)
        g.call('colony_indian_table')
        g.call('compute_colony_parameters')
        assert g.call('get_field', col, row) == b'\x00', 'the worker stays in the outer cell'
        assert g.call('colony_map_status') == 4
