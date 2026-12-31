"""Architectural styles: coherent block palettes plus a few proportions."""
from .voxel import Mix


class Style:
    def __init__(self, wall, trim, pillar, accent, floor, road, roof, stair, slab, fence, wood, light, glass,
                 rubble=None, dark=False, vines=.05, moss=.1):
        self.wall, self.floor, self.road = Mix(wall), Mix(floor), Mix(road)
        self.trim, self.pillar, self.accent = trim, pillar, accent
        self.roof, self.stair, self.slab, self.fence, self.wood = roof, stair, slab, fence, wood
        self.light, self.glass, self.dark = light, glass, dark
        self.rubble = Mix(rubble or wall)
        self.vines, self.moss = vines, moss


# roof / stair / slab / wood are block-family prefixes: "<prefix>_stairs", "<prefix>_slab".
STONE = lambda: Style("stone_bricks*7 cracked_stone_bricks*2 mossy_stone_bricks*2 stone*.7 andesite*.6",
                      "chiseled_stone_bricks", "polished_andesite", "smooth_stone",
                      "stone_bricks*3 cracked_stone_bricks smooth_stone", "cobblestone*3 mossy_cobblestone*2 gravel andesite*2 stone_bricks*2",
                      "deepslate_tile", "stone_brick", "stone_brick", "stone_brick_wall", "spruce", "lantern", "light_gray_stained_glass_pane",
                      "cobblestone*3 mossy_cobblestone*2 stone_bricks*2 gravel")
SAND = lambda: Style("sandstone*4 cut_sandstone*4 smooth_sandstone*3 end_stone_bricks*.5", "chiseled_sandstone",
                     "cut_sandstone", "orange_terracotta", "smooth_sandstone*3 cut_sandstone terracotta*.5",
                     "sandstone*3 smooth_sandstone*2 sand*.5 packed_mud", "cut_copper", "sandstone", "smooth_sandstone", "sandstone_wall",
                     "acacia", "lantern", "orange_stained_glass_pane", "sandstone*3 cut_sandstone sand", vines=.0, moss=0)
TUFF = lambda: Style("tuff_bricks*6 polished_tuff*2 tuff*2 mossy_cobblestone*.7", "chiseled_tuff_bricks", "polished_tuff",
                     "oxidized_cut_copper", "polished_tuff*2 tuff_bricks*2", "tuff*2 tuff_bricks*2 gravel moss_block*.4",
                     "oxidized_cut_copper", "tuff_brick", "tuff_brick", "tuff_brick_wall", "dark_oak", "lantern", "green_stained_glass_pane")
WHITE = lambda: Style("calcite*3 smooth_quartz*2 quartz_bricks*5 diorite*1", "chiseled_quartz_block", "quartz_pillar",
                      "prismarine_bricks", "polished_diorite*2 quartz_bricks calcite", "polished_diorite*2 calcite diorite stone_bricks",
                      "dark_prismarine", "quartz", "smooth_quartz", "diorite_wall", "birch", "lantern", "light_blue_stained_glass_pane",
                      vines=.08, moss=.12)
BRICK = lambda: Style("bricks*6 granite*1.5 terracotta*.8 mud_bricks*2", "polished_granite", "polished_granite", "stone_bricks",
                      "polished_granite packed_mud*2 bricks", "packed_mud*2 cobblestone*2 gravel granite", "deepslate_tile", "brick",
                      "mud_brick", "brick_wall", "dark_oak", "lantern", "yellow_stained_glass_pane")
DEEP = lambda: Style("deepslate_bricks*6 cracked_deepslate_bricks*2 deepslate_tiles*2 cobbled_deepslate", "chiseled_deepslate",
                     "polished_deepslate", "polished_blackstone", "polished_deepslate*3 deepslate_tiles*2 cracked_deepslate_tiles*.5",
                     "deepslate_tiles*2 cobbled_deepslate*2 polished_deepslate", "polished_blackstone_brick", "deepslate_brick",
                     "deepslate_tile", "deepslate_brick_wall", "dark_oak", "soul_lantern", "cyan_stained_glass_pane",
                     "cobbled_deepslate*4 deepslate_bricks tuff", dark=True, vines=0, moss=0)
BLACK = lambda: Style("polished_blackstone_bricks*6 cracked_polished_blackstone_bricks*2 blackstone*2", "chiseled_polished_blackstone",
                      "polished_basalt", "gilded_blackstone", "polished_blackstone*2 polished_blackstone_bricks",
                      "blackstone*2 polished_blackstone gravel*.4 basalt*.6", "deepslate_tile", "polished_blackstone_brick",
                      "polished_blackstone", "polished_blackstone_brick_wall", "dark_oak", "lantern", "red_stained_glass_pane",
                      "blackstone*3 cobbled_deepslate", dark=True, vines=.02, moss=0)


def surface_style(rng, biome):
    if any(k in biome for k in ("desert", "badlands", "beach")):
        return rng.pick([SAND, SAND, BRICK])()
    if any(k in biome for k in ("jungle", "swamp", "mangrove")):
        return rng.pick([STONE, TUFF, TUFF])()
    if any(k in biome for k in ("snowy", "frozen", "ice", "cherry", "grove")):
        return rng.pick([STONE, WHITE, WHITE])()
    if "savanna" in biome:
        return rng.pick([BRICK, SAND, STONE])()
    return rng.pick([STONE, STONE, WHITE, TUFF, BRICK])()
