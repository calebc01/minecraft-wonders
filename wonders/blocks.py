"""Block state registry: string <-> small integer ids, with strict validation."""
import json
import os
import re
import numpy as np

with open(os.path.join(os.path.dirname(__file__), "blockstates.json")) as _f:
    REG = json.load(_f)

KEEP = 0            # "leave whatever is there" marker used in pieces
STATES = [("__keep__", ())]
_ids = {STATES[0]: 0}
_cache = {}


def intern(name, props=()):
    k = (name, props)
    n = _ids.get(k)
    if n is None:
        n = _ids[k] = len(STATES)
        STATES.append(k)
    return n


AIR = intern("air")


def intern_loaded(name, props):
    """Id of a state read from disk. 26.x omits properties of default states, so fill them back in."""
    if name in REG and len(props) < len(REG[name][1]):
        props = {**REG[name][1], **props}
    return intern(name, tuple(sorted(props.items())))


def B(s):
    """Id for e.g. ``"oak_stairs[facing=east]"``; unspecified properties get their defaults."""
    if not isinstance(s, str):
        return s
    n = _cache.get(s)
    if n is None:
        name, _, rest = s.partition("[")
        if name.endswith(("crimson_log", "warped_log")): name = name[:-3] + "stem"      # the Nether's trees have stems
        if name not in REG or len(REG[name]) > 2:       # a third field marks blocks newer than 1.21
            raise KeyError(f"unknown block {name}")
        allowed, props = REG[name][0], dict(REG[name][1])
        for kv in filter(None, rest.rstrip("]").split(",")):
            k, v = kv.split("=")
            if v not in allowed.get(k, ()):
                raise KeyError(f"bad state {s}: {k}={v}")
            props[k] = v
        n = _cache[s] = intern(name, tuple(sorted(props.items())))
    return n


def with_props(i, **kw):
    name, props = STATES[i]
    p = dict(props)
    p.update(kw)
    return intern(name, tuple(sorted(p.items())))


class Table:
    """Per-id lookup array that grows with the registry."""

    def __init__(self, fn, dtype=bool):
        self.fn, self.a = fn, np.zeros(0, dtype)

    def __getitem__(self, ids):
        n = len(self.a)
        if n < len(STATES):
            ext = np.array([self.fn(i) for i in range(n, len(STATES))], self.a.dtype)
            self.a = np.concatenate([self.a, ext])
        return self.a[ids]


def by_name(rx):
    r = re.compile(rf"^(?:{rx})$")
    return Table(lambda i: bool(r.match(STATES[i][0])))


is_air = by_name("air|cave_air|void_air")
is_fluid = Table(lambda i: STATES[i][0] in ("water", "lava", "bubble_column", "kelp", "kelp_plant",
                                            "seagrass", "tall_seagrass")
                 or ("waterlogged", "true") in STATES[i][1])
is_log = by_name(r".*_(log|wood)|mushroom_stem|mangrove_roots|bamboo|cactus|bee_nest")
is_leaf = by_name(r".*_leaves|(red|brown)_mushroom_block")
is_plant = by_name(
    r"(short|tall|short_dry|tall_dry)_grass|(large_)?fern|dead_bush|bush|firefly_bush|leaf_litter|snow|vine|"
    r".*_(sapling|tulip|petals|roots|sprouts|carpet|propagule|fungus|bluet|orchid|daisy)|dandelion|poppy|allium|"
    r"cornflower|lily_of_the_valley|wildflowers|sunflower|lilac|rose_bush|peony|sugar_cane|sweet_berry_bush|"
    r"(red|brown)_mushroom|pumpkin|melon|cocoa|pink_petals|(big|small)_dripleaf(_stem)?|azalea|flowering_azalea|"
    r"spore_blossom|glow_lichen|cave_vines(_plant)?|pointed_dripstone|lily_pad|red_shrub|shelf_mushroom|golden_dandelion|cactus_flower|cherry_.*petals")
is_ground = by_name(
    r"stone|deepslate|dirt|grass_block|podzol|mycelium|coarse_dirt|rooted_dirt|mud|packed_mud|muddy_mangrove_roots|"
    r"sand|red_sand|gravel|clay|(.*_)?terracotta|snow_block|powder_snow|packed_ice|blue_ice|(red_)?sandstone|"
    r"andesite|diorite|granite|tuff|calcite|moss_block|pale_moss_block|.*_ore|bedrock|suspicious_.*|dripstone_block|"
    r"smooth_basalt|magma_block|obsidian|sulfur|potent_sulfur|cinnabar")
is_falling = by_name(r"(suspicious_)?(sand|gravel)|red_sand|.*concrete_powder|.*anvil|dragon_egg|pointed_dripstone")

_PARTIAL = re.compile(
    r".*_(stairs|slab|wall|fence|fence_gate|pane|door|trapdoor|bars|carpet|torch|lantern|candle|bed|sign|banner|skull|"
    r"head|button|pressure_plate|rail|chain|leaves|pot|coral|fan|roots|sapling|campfire|cauldron|shelf|chest|bud|"
    r"cluster|rod|egg|vines|plant|bush|flower)|torch|lantern|lever|ladder|vine|rail|chain|water|lava|cobweb|"
    r"chest|barrier|lectern|bell|grindstone|stonecutter|brewing_stand|enchanting_table|anvil|chipped_anvil|"
    r"damaged_anvil|snow|cauldron|composter|hopper|campfire|flower_pot|cactus|bamboo|conduit|scaffolding|"
    r"decorated_pot|farmland|dirt_path|glow_lichen|air|cave_air|void_air|__keep__|daylight_detector|light")
is_full = Table(lambda i: (not _PARTIAL.match(STATES[i][0]) and not is_plant.fn(i))
                or ("type", "double") in STATES[i][1])

_CW = {"north": "east", "east": "south", "south": "west", "west": "north"}
_CORNER = {"north_south": "east_west", "east_west": "north_south", "ascending_north": "ascending_east",
           "ascending_east": "ascending_south", "ascending_south": "ascending_west",
           "ascending_west": "ascending_north", "south_east": "south_west", "south_west": "north_west",
           "north_west": "north_east", "north_east": "south_east"}


def _rot(i):
    name, props = STATES[i]
    if not props:
        return i
    p = {}
    for k, v in props:
        if k in _CW:
            k = _CW[k]
        elif k == "facing":
            v = _CW.get(v, v)
        elif k == "axis":
            v = {"x": "z", "z": "x"}.get(v, v)
        elif k == "shape":
            v = _CORNER.get(v, v)
        elif k == "rotation":
            v = str((int(v) + 4) % 16)
        p[k] = v
    return intern(name, tuple(sorted(p.items())))


def rotate_ids(arr):
    """Rotate every state in *arr* 90 degrees clockwise (seen from above)."""
    u, inv = np.unique(arr, return_inverse=True)
    return np.array([_rot(int(i)) for i in u], np.uint16)[inv].reshape(arr.shape)
