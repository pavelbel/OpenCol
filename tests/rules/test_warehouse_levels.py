"""The rule option more-warehouse-expansions (src/port/rules.h; colony_rules.cpp, colony.cpp,
ai/colony_plan.cpp).

The original allows one Warehouse Expansion: a third warehouse level, and 300 of each goods. At 1
the same project can be built twice more: the third level holds 400 and the fourth 500. The
third and fourth cost 120 hammers and 40 tools, then 160 hammers and 60 tools; their build list
names are Warehouse Expansion 2 and 3. A complete turn pays those costs.
"""
import ctypes

from game import C, Game

DEMO = dict(seed=0x0101, args='-D -D -C:N')
RULE = b'more-warehouse-expansions'


def game(rule):
    g = Game(**DEMO)
    assert g.lib.port_set_rule(RULE, rule) == 1, 'the rule is in the table'
    assert g.run_to(turn=40, kind=2)
    return g


def with_null(g, name, arg):
    """the game's name(arg, NULL), which Game.call cannot pass"""
    g.lib.port_memory_changed()
    fn = getattr(g.lib, name)
    fn.argtypes, fn.restype = [ctypes.c_int16, ctypes.c_void_p], ctypes.c_int16
    r = fn(arg, None)
    g.lib.port_memory_sync()
    return r


def production_cost(g, item):
    """the build item's hammers, and the tools get_production_cost reports through its pointer"""
    g.lib.port_memory_changed()
    tools = ctypes.c_int16()
    fn = g.lib.get_production_cost
    fn.argtypes = [ctypes.c_int16, ctypes.POINTER(ctypes.c_int16)]
    fn.restype = ctypes.c_int16
    hammers = fn(item, ctypes.byref(tools))
    g.lib.port_memory_sync()
    return hammers, tools.value


def production_name(g, item):
    g.lib.port_memory_changed()
    fn = g.lib.get_production_name
    fn.argtypes, fn.restype = [ctypes.c_int16], ctypes.c_char_p
    name = fn(item)
    g.lib.port_memory_sync()
    return name


def ai_colony(g, no_tools=False):
    """a computer player's colony, its current; with no_tools one that makes no tools a turn"""
    for i in range(g.game_record().colony_count):
        col = g.colony(i)
        if col.nation >= 4 or g.nation_text(col.nation).control == C.CONTROL_HUMAN:
            continue
        g.call('set_colony', i)
        if no_tools:
            g.call('compute_colony_parameters')
            if with_null(g, 'net_cargo_change', C.GOODS_TOOLS) != 0:
                continue
        return i
    raise AssertionError('the demo has a computer player\'s colony')


def set_levels(g, i, levels):
    """the colony's warehouse count (0 to 4) and its warehouse bit, its current"""
    g.call('set_colony', i)
    g.call('set_building', C.BUILDING_WAREHOUSE, 1)
    g.colony(i).warehouses = levels
    g.call('set_colony', i)


def test_the_original_still_stops_at_300():
    with game(0) as g:
        i = ai_colony(g)
        set_levels(g, i, 2)
        assert g.call('get_warehouse') == 300
        g.colony(i).item = C.BUILDING_WAREHOUSE_EXPANSIONS
        g.colony(i).hammers = 80
        g.call('produce_something')
        assert g.colony(i).warehouses == 2, 'the original builds no third level'
        g.colony(i).item = -1
        assert g.call('eligible_to_build', C.BUILDING_WAREHOUSE_EXPANSIONS) == 0


def test_the_option_allows_400_and_500():
    with game(1) as g:
        i = ai_colony(g)
        for levels, capacity in ((3, 400), (4, 500)):
            set_levels(g, i, levels)
            assert g.call('get_warehouse') == capacity


def test_the_option_offers_the_next_expansion_until_500():
    with game(1) as g:
        i = ai_colony(g)
        for levels, offered in ((2, 1), (3, 1), (4, 0)):
            set_levels(g, i, levels)
            g.colony(i).item = -1
            assert g.call('eligible_to_build', C.BUILDING_WAREHOUSE_EXPANSIONS) == offered


def test_the_costs_and_names_rise_with_the_level():
    with game(1) as g:
        i = ai_colony(g)
        for levels, cost, name in (
            (1, (80, 20), b'Warehouse Expansion'),
            (2, (120, 40), b'Warehouse Expansion 2'),
            (3, (160, 60), b'Warehouse Expansion 3'),
        ):
            set_levels(g, i, levels)
            assert production_cost(g, C.BUILDING_WAREHOUSE_EXPANSIONS) == cost
            assert production_name(g, C.BUILDING_WAREHOUSE_EXPANSIONS) == name


def test_the_original_costs_stay_the_same():
    with game(0) as g:
        i = ai_colony(g)
        set_levels(g, i, 2)
        assert production_cost(g, C.BUILDING_WAREHOUSE_EXPANSIONS) == (80, 20)
        assert production_name(g, C.BUILDING_WAREHOUSE_EXPANSIONS) == b'Warehouse Expansion'


def test_complete_turns_build_the_third_and_fourth_levels_and_charge_their_tools():
    with game(1) as g:
        i = ai_colony(g, no_tools=True)
        for levels, hammers, tools in ((2, 120, 40), (3, 160, 60)):
            set_levels(g, i, levels)
            col = g.colony(i)
            col.item = C.BUILDING_WAREHOUSE_EXPANSIONS
            col.hammers = hammers
            col.stock[C.GOODS_TOOLS] = tools
            g.call('new_turn_colony', i)
            col = g.colony(i)
            assert col.warehouses == levels + 1
            assert col.stock[C.GOODS_TOOLS] == 0, 'the turn paid the tools'


def test_a_game_with_the_option_plays_on():
    with game(1) as g:
        assert g.run_to(turn=80, kind=2), 'the computer players play 80 turns by it'
        for i in range(g.game_record().colony_count):
            assert 0 <= g.colony(i).warehouses <= 4
