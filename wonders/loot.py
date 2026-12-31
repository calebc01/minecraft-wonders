"""Chests, relics, books and spawners."""
import json
import numpy as np
from . import lore, nbt
from .blocks import AIR, B
from .voxel import Rng
from .world import Canvas

# Weighted vanilla loot tables per theme; vanilla rolls the contents when a player first opens the chest.
TABLES = {
    "home": {"village/village_plains_house": 4, "village/village_taiga_house": 3, "simple_dungeon": 3,
             "village/village_cartographer": 1, "village/village_temple": 1},
    "common": {"simple_dungeon": 5, "abandoned_mineshaft": 3, "stronghold_corridor": 2, "shipwreck_supply": 1},
    "mine": {"abandoned_mineshaft": 6, "simple_dungeon": 2},
    "smith": {"village/village_weaponsmith": 4, "village/village_toolsmith": 3, "village/village_armorer": 2,
              "stronghold_corridor": 1},
    # A stronghold_library chest holds about one enchanted book on average, so it stays the exception.
    "library": {"stronghold_library": 2, "village/village_cartographer": 3, "stronghold_corridor": 2},
    "crypt": {"desert_pyramid": 4, "jungle_temple": 2, "simple_dungeon": 3, "trial_chambers/corridor": 1},
    "barracks": {"pillager_outpost": 4, "stronghold_corridor": 3, "village/village_fletcher": 2},
    "rich": {"woodland_mansion": 4, "ancient_city": 1, "stronghold_crossing": 2, "buried_treasure": 2,
             "trial_chambers/reward": 1, "desert_pyramid": 2},
    "jungle": {"jungle_temple": 5, "desert_pyramid": 2, "simple_dungeon": 1},
    # What raiders have piled up, and what only the worst of them have.
    "spoils": {"woodland_mansion": 3, "pillager_outpost": 3, "stronghold_crossing": 2, "trial_chambers/reward": 1},
    "war": {"woodland_mansion": 3, "trial_chambers/reward_ominous": 2, "trial_chambers/reward": 2, "bastion_other": 2},
    # Cities that came through from the Nether.
    "ember": {"nether_bridge": 4, "ruined_portal": 4, "bastion_hoglin_stable": 1},
    "hell": {"nether_bridge": 4, "bastion_bridge": 3, "bastion_other": 1},
    "deep": {"ancient_city": 5, "nether_bridge": 2, "bastion_other": 2, "simple_dungeon": 1},
}
# Barrels hold everyday stores, never treasure: food, fuel, cloth and the odd tool.
BARRELS = {
    "larder": {"village/village_plains_house": 3, "village/village_taiga_house": 3, "village/village_snowy_house": 2,
               "village/village_butcher": 3, "village/village_fisher": 2},
    "stores": {"village/village_plains_house": 2, "village/village_butcher": 2, "village/village_shepherd": 2, "village/village_mason": 2,
               "village/village_fletcher": 2, "village/village_toolsmith": 1, "shipwreck_supply": 2},
    "mine": {"shipwreck_supply": 4, "village/village_mason": 2, "village/village_toolsmith": 2, "abandoned_mineshaft": 1},
}
BARREL_KIND = {"hut": "larder", "cave": "larder", "road": "larder", "lighthouse": "larder", "hold": "mine", "pit": "mine", "strip": "mine"}


def barrel_loot(seed, kind, x, y, z):
    """Loot for one barrel. It draws from its own random stream, so it never alters the rest of a build."""
    r = Rng([seed, x & 0xffffffff, y + 64, z & 0xffffffff])
    theme = "mine" if kind == "fortress" and y < 40 else BARREL_KIND.get(kind, "stores")
    return {"LootTable": nbt.s("minecraft:chests/" + r.wpick(BARRELS[theme])), "LootTableSeed": nbt.l(r.i(1, 2 ** 62))}


# About the most a place may hold, however many rooms it has: (chests, barrels). Finding one should still feel like something.
MOST = {"city": (22, 12), "carved": (22, 12), "sky": (15, 9), "castle": (14, 8), "fortress": (15, 8), "hold": (13, 8), "ruins": (10, 4), "pit": (10, 4), "nether": (18, 6), "pyramid": (8, 2), "strip": (12, 8),
        "tree": (6, 2), "lighthouse": (4, 1), "eyrie": (3, 2), "cave": (3, 5), "small": (2, 2), "monument": (1, 1), "marvel": (3, 2), "bones": (2, 1), "hut": (1, 2), "road": (1, 1)}
PRIZE = ("rich", "deep", "spoils", "war")
# How dangerous a place is decides what it is worth. 0: villagers live there. 1: ordinary. 2: traps, depths or a raider stronghold. 3: the worst of them.
SHARE = {0: .85, 1: 1, 2: 1, 3: 1.15}                      # of MOST
BOUNTY = {0: .7, 1: 1, 2: 1.25, 3: 1.7}                    # size of a hoard


def tier(site):
    folk = getattr(site, "folk", None)
    if folk == "villagers": return 0
    return max(1, getattr(site, "level", 1)) if folk else 2 if site.kind in ("pit", "pyramid", "hold", "nether") else 1


TAG = "wonders_loot"


def thin(world, seed, entries):
    """Take loot out of overfull places, always where two finds stand closest together, so what is left is spread about.

    Ordinary chests go first, then the better ones. Hoards, a hermit's larder and trapped chests always stay."""
    r, found = Rng([seed, 78]), {}
    for c in (world.chunks[k] for k in sorted(world.dirty)):
        for e in nbt.get(c, "block_entities", default=(0, []))[1]:
            if TAG in e:
                n, fine = divmod(e.pop(TAG)[1], 2)
                found.setdefault((n, e["id"][1] == "minecraft:barrel"), []).append((*(e[a][1] for a in "xyz"), fine))
    gone = {}
    for (n, barrel), at in sorted(found.items()):
        s, ctx = entries[n]
        name, spare = ("barrels", 0) if barrel else ("chests", ctx.prizes)
        most = round(MOST[s.kind][barrel] * SHARE[ctx.tier] * ctx.loot_scale * r.f(.8, 1.15)) - spare
        fine = np.array([q[3] for q in at], bool)
        P = np.array([q[:3] for q in at], float)
        D = np.sqrt(((P[:, None] - P[None]) ** 2 * (1, 2, 1)).sum(-1)) + np.diag(np.full(len(P), 1e9))      # another storey is a little farther off
        left = len(at)
        while left > max(0, most):
            plain = ~fine & (D.min(1) < 1.5e9)
            E = np.where(plain[:, None], D, 3e9) if plain.any() else D          # something must go, and an ordinary chest if there is one
            i, j = np.unravel_index(np.argmin(E), E.shape)
            k = int(i) if plain.any() and not plain[j] else int(r.pick([i, j]))
            D[k] = D[:, k] = 2e9
            x, y, z, _ = at[k]
            gone.setdefault((x >> 4, z >> 4), []).append((x, y, z, barrel)); left -= 1
        ctx.stats[name] = left + spare
    for (cx, cz), q in gone.items():
        c = Canvas(world, r, cx * 16, cz * 16, cx * 16 + 15, cz * 16 + 15)
        for x, y, z, barrel in q: c.set(x, y, z, r.pick(["hay_block", "spruce_planks", AIR]) if barrel and c.air(x, y + 1, z) else "spruce_planks" if barrel else AIR)
        c.commit()
    return sum(map(len, gone.values()))


RELIC_A = {"sword": ["Oathbreaker", "Emberfang", "Widow's Light", "Gravesong", "Dawnsplitter", "The Last Argument"],
           "axe": ["Kinslayer", "Rootcleaver", "Hearthguard", "Durin's Temper", "The Long Silence"],
           "pickaxe": ["Deepfinder", "Stonewhisper", "The Ninth Hammer", "Veinseeker"],
           "helmet": ["Crown of the Deep", "Helm of Quiet Hours", "The Watcher's Brow"],
           "chestplate": ["The Unbroken Wall", "Mantle of Kings", "Mithril Coat"],
           "boots": ["Pathfinders", "Boots of the Exile", "Ashwalkers"],
           "bow": ["Farsight", "The Whispering Yew", "Stormstring"]}
ENCH = {"sword": [("sharpness", 3, 5), ("looting", 2, 3), ("fire_aspect", 1, 2), ("unbreaking", 2, 3)],
        "axe": [("sharpness", 3, 5), ("efficiency", 3, 5), ("unbreaking", 2, 3)],
        "pickaxe": [("efficiency", 3, 5), ("fortune", 2, 3), ("unbreaking", 2, 3), ("mending", 1, 1)],
        "helmet": [("protection", 3, 4), ("respiration", 2, 3), ("aqua_affinity", 1, 1), ("unbreaking", 2, 3)],
        "chestplate": [("protection", 3, 4), ("unbreaking", 2, 3), ("mending", 1, 1)],
        "boots": [("feather_falling", 3, 4), ("protection", 2, 4), ("depth_strider", 2, 3), ("soul_speed", 1, 2)],
        "bow": [("power", 3, 5), ("punch", 1, 2), ("flame", 1, 1), ("unbreaking", 2, 3)]}
FOOD = {"bread": (2, 6), "baked_potato": (2, 7), "carrot": (2, 8), "apple": (1, 5), "cooked_cod": (1, 4), "cooked_chicken": (1, 3),
        "beetroot_soup": (1, 1), "mushroom_stew": (1, 1), "sweet_berries": (3, 9), "dried_kelp": (2, 8), "pumpkin_pie": (1, 2),
        "cookie": (3, 8), "honey_bottle": (1, 2), "melon_slice": (2, 7), "wheat_seeds": (2, 9), "wheat": (2, 8)}
GEAR = {"wooden_sword": 59, "stone_sword": 131, "wooden_axe": 59, "stone_axe": 131, "bow": 384, "stone_pickaxe": 131, "fishing_rod": 64,
        "leather_helmet": 55, "leather_chestplate": 80, "leather_leggings": 75, "leather_boots": 65, "iron_sword": 250,
        "chainmail_helmet": 165, "shield": 336}
MOBS = {"jungle": {"skeleton": 3, "spider": 3, "cave_spider": 3, "zombie": 1}, "crypt": {"skeleton": 4, "zombie": 3}, "mine": {"cave_spider": 3, "spider": 2, "zombie": 2},
        "hall": {"zombie": 3, "skeleton": 3, "spider": 1}, "deep": {"blaze": 2, "magma_cube": 3, "skeleton": 2}, "air": {"breeze": 1},
        "piglin": {"piglin": 3, "magma_cube": 2, "piglin_brute": .5}, "wither": {"wither_skeleton": 3, "blaze": 2, "magma_cube": 1.5}}


def held(dv, item, slot="mainhand"):
    it = nbt.c(id=nbt.s("minecraft:" + item), count=nbt.i(1))
    if dv >= 4325: return {slot: it}
    return it[1]


def beast(rng, kind, dv):
    """What a creature of the Nether needs to live out here: not to rot, not to start a private war, and something in its hand."""
    more, hand = {}, None
    if kind in ("piglin", "piglin_brute", "hoglin"): more["IsImmuneToZombification"] = nbt.b(1)
    if kind == "piglin": more["CannotHunt"] = nbt.b(1); hand = rng.pick(["crossbow", "golden_sword"])
    elif kind == "piglin_brute": hand = "golden_axe"
    elif kind == "hoglin": more["CannotBeHunted"] = nbt.b(1)
    elif kind == "wither_skeleton": hand = "stone_sword"
    elif kind == "magma_cube": more["Size"] = nbt.i(rng.i(1, 3))
    if hand: more.update(dict(equipment=nbt.c(**held(dv, hand))) if dv >= 4325 else dict(HandItems=nbt.lst(nbt.COMPOUND, [held(dv, hand), {}])))
    return more


class Ctx:
    """Everything a generator needs besides the canvas."""

    def __init__(self, rng, dv, site, sites, loot=1.0, spawners=True):
        self.rng, self.dv, self.site, self.sites, self.tier = rng, dv, site, sites, tier(site)
        self.loot_scale, self.spawn_on = loot, spawners
        self.stats = {"chests": 0, "relics": 0, "books": 0, "spawners": 0, "barrels": 0}
        self.secret, self.seed, self.no, self.prizes = None, 0, 0, 0

    # Text components are plain NBT from 1.21.5, JSON strings before.
    def text(self, t, color=None, italic=None):
        o = {"text": t}
        if color: o["color"] = color
        if italic is not None: o["italic"] = italic
        if self.dv >= 4325:
            return nbt.d({k: nbt.b(v) if isinstance(v, bool) else nbt.s(v) for k, v in o.items()})
        return nbt.s(json.dumps(o))

    def chest(self, v, x, y, z, facing="south", theme="common", p=1.0, block="chest"):
        if not self.rng.ch(p * self.loot_scale):
            return False
        if self.tier == 0 and theme == "rich" and self.rng.ch(.5): theme = "common"
        elif self.tier > 1 and theme not in PRIZE and self.rng.ch(.15 if self.tier == 2 else .4): theme = "spoils"
        elif self.tier > 2 and theme == "rich" and self.rng.ch(.6): theme = "war"
        if self.site.kind == "nether": theme, fine = ("hell" if theme in PRIZE else "ember"), theme in PRIZE
        else: fine = theme in PRIZE
        t = self.rng.wpick(TABLES[theme])
        be = {"LootTable": nbt.s("minecraft:chests/" + t), "LootTableSeed": nbt.l(self.rng.i(1, 2 ** 62))}
        if block == "chest": be[TAG] = nbt.i(self.no * 2 + fine)
        else: self.prizes += 1
        v.set(x, y, z, f"{block}[facing={facing if block != 'barrel' else 'up'}]", be)
        self.stats["chests"] += 1
        return True

    def barrel(self, x, y, z):
        """Called for each plain barrel as it is written to the world."""
        if Rng([self.seed, z & 0xffffffff, y + 64, x & 0xffffffff]).ch(1 - min(1, self.loot_scale)):
            return {}
        self.stats["barrels"] += 1
        return {**barrel_loot(self.seed, self.site.kind, x, y, z), TAG: nbt.i(self.no * 2)}

    def pot(self, v, x, y, z):
        be = {}
        if self.rng.ch(.5):
            be = {"LootTable": nbt.s("minecraft:pots/trial_chambers/corridor"), "LootTableSeed": nbt.l(self.rng.i(1, 2 ** 62))}
        v.set(x, y, z, f"decorated_pot[facing={self.rng.pick(['north', 'south', 'east', 'west'])}]", be)

    def spawner(self, v, x, y, z, theme="hall", p=1.0):
        if self.spawn_on and self.rng.ch(p):
            if self.site.kind == "nether": theme = self.site.power
            mob = self.rng.wpick(MOBS[theme])
            data = dict(entity=nbt.c(id=nbt.s("minecraft:" + mob), **beast(self.rng, mob, self.dv)))
            open_ = theme in ("air", "piglin", "wither")
            if open_:                             # these come in broad daylight
                any_ = lambda: nbt.c(min_inclusive=nbt.i(0), max_inclusive=nbt.i(15))
                data["custom_spawn_rules"] = nbt.c(block_light_limit=any_(), sky_light_limit=any_())
            v.set(x, y, z, "spawner", {
                "SpawnData": nbt.c(**data), "SpawnPotentials": nbt.lst(nbt.COMPOUND, []),
                "Delay": nbt.sh(20), "MinSpawnDelay": nbt.sh(200), "MaxSpawnDelay": nbt.sh(800), "SpawnCount": nbt.sh(3),
                "MaxNearbyEntities": nbt.sh(5), "RequiredPlayerRange": nbt.sh(24 if open_ else 14), "SpawnRange": nbt.sh(4)})
            self.stats["spawners"] += 1

    def suspicious(self, v, x, y, z, kind="gravel"):
        t = "trail_ruins_rare" if self.rng.ch(.3) else "trail_ruins_common"
        v.set(x, y, z, "suspicious_" + kind, {"LootTable": nbt.s("minecraft:archaeology/" + t),
                                              "LootTableSeed": nbt.l(self.rng.i(1, 2 ** 62))})

    def _item(self, slot, name, n=1, comps=None):
        o = {"Slot": nbt.b(slot), "id": nbt.s("minecraft:" + name), "count": nbt.i(n)}
        if comps:
            o["components"] = nbt.d(comps)
        return o

    def relic(self, slot):
        r = self.rng
        kind = r.pick(list(RELIC_A))
        mat = "bow" if kind == "bow" else r.wpick({"iron_" + kind: 3, "golden_" + kind: 1, "diamond_" + kind: 4})
        en = {}
        for e, lo, hi in r.shuffled(ENCH[kind])[:r.i(2, 3)]:
            en["minecraft:" + e] = nbt.i(r.i(lo, hi))
        ench = nbt.d(en) if self.dv >= 4325 else nbt.c(levels=nbt.d(en))
        by = lore.person(r, self.site.kind)
        lines = [self.text(r.pick([f"Carried by {by}", f"Forged for {by}", f"Taken from {by}"]), "gray", True),
                 self.text(f"Found in {self.site.name}", "dark_gray", True)]
        self.stats["relics"] += 1
        return self._item(slot, mat, 1, {
            "minecraft:custom_name": self.text(r.pick(RELIC_A[kind]), r.pick(["gold", "aqua", "light_purple"]), False),
            "minecraft:lore": nbt.lst(lines[0][0], [t[1] for t in lines]), "minecraft:enchantments": ench})

    def book_item(self):
        """A blank book. library.bind decides what it says, or removes it, once the whole world is built."""
        return {"id": nbt.s("minecraft:written_book"), "count": nbt.i(1), "wonders_book": nbt.i(self.no)}

    def larder(self, v, x, y, z, facing="south"):
        """A hermit's chest: plenty to eat, and worn-out gear hardly worth carrying."""
        r = self.rng
        slots = r.shuffled(range(27))
        items = [self._item(slots.pop(), k, r.i(*FOOD[k])) for k in r.shuffled(FOOD)[:r.i(4, 7)]]
        for k in r.shuffled(GEAR)[:r.i(1, 2)]:
            items.append(self._item(slots.pop(), k, 1, {"minecraft:damage": nbt.i(int(GEAR[k] * r.f(.35, .85)))}))
        for k, lo, hi, p in (("stick", 2, 8, .4), ("arrow", 3, 12, .4), ("torch", 2, 9, .5), ("string", 1, 4, .3), ("coal", 1, 5, .4), ("emerald", 1, 2, .15)):
            if r.ch(p): items.append(self._item(slots.pop(), k, r.i(lo, hi)))
        self._fixed(v, x, y, z, facing, items)

    def _fixed(self, v, x, y, z, facing, items):
        items.sort(key=lambda e: e["Slot"][1])
        v.set(x, y, z, f"chest[facing={facing}]", {"Items": nbt.lst(nbt.COMPOUND, items)})
        self.stats["chests"] += 1
        self.prizes += 1

    def darts(self, v, x, y, z, facing):
        """A dispenser loaded with poisoned arrows."""
        poison = {"minecraft:potion_contents": nbt.c(potion=nbt.s("minecraft:poison"))}
        v.set(x, y, z, f"dispenser[facing={facing}]", {"Items": nbt.lst(nbt.COMPOUND, [self._item(k, "tipped_arrow", self.rng.i(4, 9), poison) for k in range(3)])})

    def hoard(self, v, x, y, z, facing="south", wings=False):
        """The prize of a site: a relic plus treasure, with fixed contents."""
        r = self.rng
        slots = r.shuffled(range(27))
        items = [self.relic(slots.pop())]
        for name, lo, hi, p in (("diamond", 2, 6, .8), ("emerald", 4, 14, .7), ("gold_ingot", 6, 20, .9),
                                ("iron_ingot", 8, 24, .7), ("lapis_lazuli", 6, 20, .5), ("golden_apple", 1, 3, .6),
                                ("enchanted_golden_apple", 1, 1, .06), ("ender_pearl", 2, 6, .4),
                                ("experience_bottle", 6, 16, .6), ("netherite_scrap", 1, 1, .2 if self.tier > 2 else .05), ("totem_of_undying", 1, 1, .25 if self.tier > 2 else .1),
                                ("name_tag", 1, 2, .3), ("saddle", 1, 1, .3), ("amethyst_shard", 4, 12, .4)):
            if r.ch(p):
                items.append(self._item(slots.pop(), name, max(1, round(r.i(lo, hi) * (BOUNTY[self.tier] if hi > 1 else 1)))))
        if wings:
            items.append(self._item(slots.pop(), "elytra", 1, {"minecraft:damage": nbt.i(r.i(150, 330))}))
            items.append(self._item(slots.pop(), "firework_rocket", r.i(8, 20)))
        if r.ch({0: .15, 1: .35, 2: .55, 3: 1}[self.tier]):
            items.append(self.relic(slots.pop()))
        if r.ch(.5):
            items.append({"Slot": nbt.b(slots.pop()), **self.book_item()})
        self._fixed(v, x, y, z, facing, items)

    def lectern(self, v, x, y, z, facing="south"):
        v.set(x, y, z, f"lectern[facing={facing},has_book=true]", {"Book": nbt.d(self.book_item()), "Page": nbt.i(0)})
