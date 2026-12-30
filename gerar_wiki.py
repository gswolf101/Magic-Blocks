"""
Gera a wiki do Magic & Blocks (paginas HTML + icones) a partir das texturas e receitas do proprio mod.
Rode de novo depois de mudar receitas ou texturas:  python gerar_wiki.py
Precisa do Pillow e do jar do Minecraft que o ForgeGradle baixa (texturas vanilla dos ingredientes).
"""
import html
import io
import json
import os
import re
import zipfile

from PIL import Image

from icones_modelos import Models, render as render_model
import armadura_stand

SITE = os.path.dirname(os.path.abspath(__file__))


def _first(paths):
    for p in paths:
        if p and os.path.exists(p):
            return p
    return paths[-1]


# Recursos do mod: o site pode ficar dentro do repositório do mod (pasta site/) ou ao lado dele
# (Projeto M&B/Magic&Blocks site + Projeto M&B/Magic&Blocks descompilado). MB_MOD força outro caminho.
_PARENT = os.path.dirname(SITE)
MOD = _first([os.environ.get('MB_MOD'),
              os.path.join(_PARENT, 'src', 'main', 'resources'),
              os.path.join(_PARENT, 'Magic&Blocks descompilado', 'src', 'main', 'resources')])
MOD_TEX = os.path.join(MOD, 'assets', 'magicblocks', 'textures')
RECIPES = os.path.join(MOD, 'data', 'magicblocks', 'recipes')
# Texturas vanilla (só para os ícones que não vieram do jogo): o jar do ForgeGradle, o do launcher ou MB_MC_JAR.
_HOME = os.path.expanduser('~')
_FG = os.path.join(_HOME, '.gradle', 'caches', 'forge_gradle', 'minecraft_repo', 'versions')
JAR = _first([os.environ.get('MB_MC_JAR'),
              os.path.join(_HOME, '.cache', 'mb-wiki', 'client.jar'),
              os.path.join(_FG, '1.20.1', 'client-extra.jar'),
              os.path.join(os.environ.get('APPDATA', ''), '.minecraft', 'versions', '1.20.1', '1.20.1.jar'),
              os.path.join(_HOME, '.minecraft', 'versions', '1.20.1', '1.20.1.jar'),
              os.path.join(_FG, '1.21.1', 'client-extra.jar')])
ICONS = os.path.join(SITE, 'img', 'icons')
GAME_ICONS = os.path.join(SITE, 'img', 'game_icons')
os.makedirs(ICONS, exist_ok=True)
jar = zipfile.ZipFile(JAR) if os.path.exists(JAR) else None
if jar is None:
    print('AVISO: jar do Minecraft 1.20.1 não encontrado (defina MB_MC_JAR); ícones vanilla que não estão em img/game_icons vão falhar.')
LANG = json.load(open(os.path.join(MOD, 'assets', 'magicblocks', 'lang', 'pt_br.json'), encoding='utf-8'))

# ===================================================================== icones


def vtex(path):
    return Image.open(io.BytesIO(jar.read('assets/minecraft/textures/' + path + '.png'))).convert('RGBA').crop((0, 0, 16, 16))


def mtex(path):
    im = Image.open(os.path.join(MOD_TEX, path + '.png')).convert('RGBA')
    if im.width == im.height and im.width > 16:      # textura em alta resolução: reduz em vez de cortar o canto
        return im.resize((16, 16), Image.NEAREST if im.width % 16 == 0 else Image.LANCZOS)
    return im.crop((0, 0, 16, 16))


def tint(img, rgb):
    out = img.copy()
    p = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = p[x, y]
            p[x, y] = (r * rgb[0] // 255, g * rgb[1] // 255, b * rgb[2] // 255, a)
    return out


def layered(base, overlay, rgb):
    out = base.copy()
    out.alpha_composite(tint(overlay, rgb))
    return out


def shade(c, f):
    return (int(c[0] * f), int(c[1] * f), int(c[2] * f), c[3])


def iso(top, left, right=None):
    """Cubo isometrico 32x32 (como o icone de bloco no inventario)."""
    right = right or left
    out = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    o = out.load()
    faces = [  # (origem, eixo u, eixo v, textura, brilho)
        ((0, 8), (16, -8), (16, 8), top, 1.0),
        ((0, 8), (16, 8), (0, 16), left, 0.8),
        ((16, 16), (16, -8), (0, 16), right, 0.62),
    ]
    for (ox, oy), (ax, ay), (bx, by), tex, light in faces:
        t = tex.load()
        det = ax * by - ay * bx
        for py in range(32):
            for px in range(32):
                dx, dy = px + 0.5 - ox, py + 0.5 - oy
                u = (dx * by - dy * bx) / det
                v = (ax * dy - ay * dx) / det
                if 0 <= u < 1 and 0 <= v < 1:
                    c = t[int(u * 16), int(v * 16)]
                    if c[3] > 0:
                        o[px, py] = shade(c, light)
    return out


def chest_icon(entity_tex):
    t = Image.open(io.BytesIO(jar.read('assets/minecraft/textures/entity/chest/%s.png' % entity_tex))).convert('RGBA')
    top = t.crop((14, 0, 28, 14)).resize((16, 16), Image.NEAREST)
    side = Image.new('RGBA', (14, 15))
    side.paste(t.crop((14, 14, 28, 19)), (0, 0))
    side.paste(t.crop((14, 33, 28, 43)), (0, 5))
    side = side.resize((16, 16), Image.NEAREST)
    return iso(top, side)


def flat(img):
    return img.resize((32, 32), Image.NEAREST)


LEAF = (72, 181, 24)
CYAN = (127, 230, 255)

ICON_BUILDERS = {
    # --- 1.0.201 a 1.0.210 ---
    'magicblocks:slime_bracelet': lambda: flat(layered(mtex('item/slime_bracelet_band'), mtex('item/slime_bracelet_gel'), (74, 168, 255))),
    'magicblocks:blue_slime_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (90, 180, 255)), vtex('item/spawn_egg_overlay'), (30, 90, 180))),
    'magicblocks:slime_king_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (60, 140, 240)), vtex('item/spawn_egg_overlay'), (232, 176, 64))),
    'magicblocks:dense_blue_slime': lambda: iso(mtex('block/dense_blue_slime'), mtex('block/dense_blue_slime')),
    'magicblocks:emerald_prince_heart': lambda: iso(vtex('block/emerald_block'), vtex('block/emerald_block')),
    'magicblocks:blazesteel_sword': lambda: flat(mtex('item/blazesteel_sword_icon')),
    'magicblocks:apocalypse_blade_raw': lambda: flat(mtex('item/apocalypse_sword')),
    'magicblocks:apocalypse_blade': lambda: flat(mtex('item/apocalypse_sword')),    # --- Forja Divina, Metal Solar e Coracao de Herfestus (blocos novos sem icone exportado) ---
    'magicblocks:divine_forge': lambda: iso(mtex('block/divine_forge_top'), mtex('block/divine_forge_side')),
    'magicblocks:sunsteel_block': lambda: iso(mtex('block/sunsteel_block'), mtex('block/sunsteel_block')),
    'magicblocks:herfestus_heart': lambda: iso(vtex('block/magma'), vtex('block/magma')),    # --- blocos magicos (o bloco que flutua na mao) ---
    'magicblocks:fire_block': lambda: iso(vtex('block/magma'), vtex('block/magma')),
    'magicblocks:soul_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (58, 26, 85)), vtex('item/spawn_egg_overlay'), (127, 230, 255))),
    'magicblocks:sculk_block': lambda: iso(vtex('block/sculk'), vtex('block/sculk')),
    'magicblocks:leaf_block': lambda: iso(tint(vtex('block/oak_leaves'), LEAF), tint(vtex('block/oak_leaves'), LEAF)),
    'magicblocks:gilded_block': lambda: iso(vtex('block/gilded_blackstone'), vtex('block/gilded_blackstone')),
    'magicblocks:spawner_block': lambda: iso(vtex('block/spawner'), vtex('block/spawner')),
    'magicblocks:chest_block': lambda: chest_icon('normal'),
    'magicblocks:void_block': lambda: iso(mtex('block/void_core'), mtex('block/void_core')),
    'magicblocks:water_block': lambda: iso(mtex('block/water_core'), mtex('block/water_core')),
    'magicblocks:ice_block': lambda: iso(vtex('block/blue_ice'), vtex('block/blue_ice')),
    # --- blocos colocaveis do mod ---
    'magicblocks:mana_ore': lambda: iso(mtex('block/mana_ore'), mtex('block/mana_ore')),
    'magicblocks:nature_workbench': lambda: iso(mtex('block/nature_workbench_top'), mtex('block/nature_workbench_side')),
    'magicblocks:pedestal': lambda: iso(vtex('block/smooth_stone'), vtex('block/smooth_stone')),
    'minecraft:beacon': lambda: iso(vtex('block/beacon'), vtex('block/beacon')),
    'magicblocks:ancestral_sapling': lambda: flat(mtex('block/ancestral_sapling')),
    'magicblocks:stripped_ancestral_log': lambda: iso(mtex('block/stripped_ancestral_log_top'), mtex('block/stripped_ancestral_log')),
    'minecraft:smooth_stone': lambda: iso(vtex('block/smooth_stone'), vtex('block/smooth_stone_slab_side')),
    'minecraft:zombie_head': lambda: Image.open(io.BytesIO(jar.read('assets/minecraft/textures/entity/zombie/zombie.png'))).convert('RGBA').crop((8, 8, 16, 16)).resize((16, 16), Image.NEAREST),
    'magicblocks:arcane_pedestal': lambda: iso(mtex('block/arcane_pedestal_top'), mtex('block/arcane_pedestal_rune')),
    'magicblocks:manilium_spawner': lambda: iso(mtex('block/manilium_spawner'), mtex('block/manilium_spawner')),
    # --- manilium pintavel (cor padrao) ---
    'magicblocks:manilium_sword': lambda: flat(layered(mtex('item/manilium_sword'), mtex('item/manilium_sword_overlay'), CYAN)),
    # --- vanilla ---
    'minecraft:chest': lambda: chest_icon('normal'),
    'minecraft:ender_chest': lambda: chest_icon('ender'),
    'minecraft:barrel': lambda: iso(vtex('block/barrel_top'), vtex('block/barrel_side')),
    'minecraft:shulker_box': lambda: iso(vtex('block/shulker_box'), vtex('block/shulker_box')),
    'minecraft:cactus': lambda: iso(vtex('block/cactus_top'), vtex('block/cactus_side')),
    'minecraft:lily_pad': lambda: flat(tint(vtex('block/lily_pad'), (32, 128, 48))),
    'minecraft:iron_bars': lambda: flat(vtex('block/iron_bars')),
    'minecraft:smooth_stone_slab': lambda: iso(vtex('block/smooth_stone'), vtex('block/smooth_stone_slab_side')),
    '#minecraft:leaves': lambda: iso(tint(vtex('block/oak_leaves'), LEAF), tint(vtex('block/oak_leaves'), LEAF)),
    '#minecraft:flowers': lambda: flat(vtex('block/poppy')),
    'magicblocks:nature_harvester': lambda: iso(mtex('block/nature_harvester_top'), mtex('block/nature_harvester_side')),
    'magicblocks:nature_breeder': lambda: iso(mtex('block/nature_breeder_top'), mtex('block/nature_breeder_side')),
    'magicblocks:mana_distiller': lambda: iso(mtex('block/mana_distiller_top'), mtex('block/mana_distiller_side')),
    'magicblocks:nature_shield': lambda: iso(mtex('block/nature_shield_top'), mtex('block/nature_shield_side')),
    'magicblocks:soul_generator': lambda: iso(mtex('block/soul_generator_top'), mtex('block/soul_generator_side')),
    'magicblocks:lunar_pillar': lambda: iso(mtex('block/lunar_pillar_top'), mtex('block/lunar_pillar_side')),
    'magicblocks:lightning_catcher': lambda: iso(mtex('block/lightning_catcher_top'), mtex('block/lightning_catcher_side')),
    'magicblocks:nature_furnace': lambda: iso(mtex('block/nature_furnace_top'), mtex('block/nature_furnace_front_on'), mtex('block/nature_furnace_side')),
    'minecraft:iron_hoe': lambda: flat(vtex('item/iron_hoe')),
    'minecraft:lead': lambda: flat(vtex('item/lead')),
    'minecraft:furnace': lambda: iso(vtex('block/furnace_top'), vtex('block/furnace_front'), vtex('block/furnace_side')),
    'minecraft:brewing_stand': lambda: flat(vtex('item/brewing_stand')),
    'minecraft:soul_lantern': lambda: flat(vtex('item/soul_lantern')),
    'minecraft:soul_soil': lambda: iso(vtex('block/soul_soil'), vtex('block/soul_soil')),
    'minecraft:amethyst_block': lambda: iso(vtex('block/amethyst_block'), vtex('block/amethyst_block')),
    'minecraft:copper_block': lambda: iso(vtex('block/copper_block'), vtex('block/copper_block')),
    'minecraft:lantern': lambda: flat(vtex('item/lantern')),
    'minecraft:clock': lambda: flat(vtex('item/clock_00')),
    'minecraft:shield': lambda: flat(Image.open(io.BytesIO(jar.read('assets/minecraft/textures/entity/shield_base_nopattern.png'))).convert('RGBA').crop((1, 1, 13, 23)).resize((16, 16))),
    'minecraft:glass': lambda: iso(vtex('block/glass'), vtex('block/glass')),
    'minecraft:lapis_block': lambda: iso(vtex('block/lapis_block'), vtex('block/lapis_block')),
    'minecraft:torch': lambda: flat(vtex('block/torch')),
    'magicblocks:quarry_marker': lambda: flat(mtex('block/quarry_marker')),
    'magicblocks:nature_battery': lambda: iso(mtex('block/nature_battery_fluid'), mtex('block/nature_battery')),
    'magicblocks:mastery_table': lambda: iso(mtex('block/mastery_table_top'), mtex('block/mastery_table_side')),
    'minecraft:polished_deepslate': lambda: iso(vtex('block/polished_deepslate'), vtex('block/polished_deepslate')),
    'magicblocks:elemental_helmet': lambda: flat(mtex('item/elemental_helmet_fire')),
    'magicblocks:elemental_chestplate': lambda: flat(mtex('item/elemental_chestplate_none')),
    'magicblocks:elemental_leggings': lambda: flat(mtex('item/elemental_leggings_ice')),
    'magicblocks:elemental_boots': lambda: flat(mtex('item/elemental_boots_thunder')),
    '#minecraft:planks': lambda: iso(vtex('block/oak_planks'), vtex('block/oak_planks')),
    '#minecraft:wool': lambda: iso(vtex('block/white_wool'), vtex('block/white_wool')),
    '#minecraft:logs': lambda: iso(vtex('block/oak_log_top'), vtex('block/oak_log')),
    'minecraft:tnt': lambda: iso(vtex('block/tnt_top'), vtex('block/tnt_side')),
    'magicblocks:tnt_block': lambda: iso(vtex('block/tnt_top'), vtex('block/tnt_side')),
    'magicblocks:nature_charger': lambda: iso(mtex('block/nature_charger_top'), mtex('block/nature_charger_side')),
    'magicblocks:slime_block': lambda: iso(tint(vtex('block/slime_block'), (124, 203, 99)), tint(vtex('block/slime_block'), (124, 203, 99))),
    'minecraft:enchanting_table': lambda: iso(vtex('block/enchanting_table_top'), vtex('block/enchanting_table_side')),
    'minecraft:crying_obsidian': lambda: iso(vtex('block/crying_obsidian'), vtex('block/crying_obsidian')),
    'minecraft:anvil': lambda: iso(vtex('block/anvil_top'), vtex('block/anvil')),
    'magicblocks:nature_mana_well': lambda: iso(mtex('block/nature_mana_well_top'), mtex('block/nature_mana_well_side')),
    'minecraft:emerald_block': lambda: iso(vtex('block/emerald_block'), vtex('block/emerald_block')),
    'minecraft:stone_bricks': lambda: iso(vtex('block/stone_bricks'), vtex('block/stone_bricks')),
    'minecraft:sticky_piston': lambda: iso(vtex('block/piston_top_sticky'), vtex('block/piston_side')),
    'magicblocks:enchant_upgrader': lambda: iso(mtex('block/enchant_upgrader_top'), mtex('block/enchant_upgrader_side')),
    'magicblocks:redstone_block': lambda: iso(vtex('block/redstone_block'), vtex('block/redstone_block')),
    'magicblocks:nature_restorer': lambda: iso(mtex('block/nature_restorer_top'), mtex('block/nature_restorer_side')),
    'magicblocks:ruin_pedestal': lambda: iso(mtex('block/ruin_pedestal_top_fire'), mtex('block/ruin_pedestal_side')),
    'magicblocks:nature_grower': lambda: iso(mtex('block/nature_grower_top'), mtex('block/nature_grower_side')),
    'magicblocks:nature_cable': lambda: iso(mtex('block/nature_cable_core'), mtex('block/nature_cable')),
    'minecraft:diamond_block': lambda: iso(vtex('block/diamond_block'), vtex('block/diamond_block')),
    'minecraft:bone_block': lambda: iso(vtex('block/bone_block_top'), vtex('block/bone_block_side')),
    'magicblocks:vision_potion': lambda: flat(layered(vtex('item/potion'), vtex('item/potion_overlay'), (63, 169, 255))),
    'minecraft:potion': lambda: flat(layered(vtex('item/potion'), vtex('item/potion_overlay'), (56, 93, 198))),
    'minecraft:enchanted_golden_apple': lambda: flat(vtex('item/golden_apple')),
    'magicblocks:fire_spirit_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (138, 42, 10)), vtex('item/spawn_egg_overlay'), (255, 176, 46))),
    'magicblocks:arcane_sentinel_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (43, 36, 56)), vtex('item/spawn_egg_overlay'), (180, 92, 255))),
    'magicblocks:fractured_colossus_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (36, 32, 44)), vtex('item/spawn_egg_overlay'), (180, 106, 240))),
    'magicblocks:solar_empress_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (244, 238, 220)), vtex('item/spawn_egg_overlay'), (255, 210, 74))),
    'magicblocks:star_slug_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (42, 74, 140)), vtex('item/spawn_egg_overlay'), (159, 240, 255))),
    'magicblocks:ember_boar_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (42, 34, 32)), vtex('item/spawn_egg_overlay'), (255, 106, 30))),
    'magicblocks:mana_log': lambda: iso(mtex('block/mana_log_top'), mtex('block/mana_log')),
    'magicblocks:mana_planks': lambda: iso(mtex('block/mana_planks'), mtex('block/mana_planks')),
    'magicblocks:mana_leaves': lambda: iso(mtex('block/mana_leaves'), mtex('block/mana_leaves')),
    'magicblocks:mana_sapling': lambda: flat(mtex('block/mana_sapling')),
    'magicblocks:ritual_altar': lambda: iso(mtex('block/ritual_altar_top'), mtex('block/ritual_altar_side')),
    'magicblocks:nature_quarry': lambda: iso(mtex('block/nature_quarry_top'), mtex('block/nature_quarry_side')),
    'minecraft:sunflower': lambda: flat(vtex('block/sunflower_front')),
    'minecraft:oak_sapling': lambda: flat(vtex('block/oak_sapling')),
    'minecraft:lightning_rod': lambda: flat(vtex('block/lightning_rod')),
    'minecraft:polished_blackstone_bricks': lambda: iso(vtex('block/polished_blackstone_bricks'), vtex('block/polished_blackstone_bricks')),
    'minecraft:hopper': lambda: flat(vtex('item/hopper')),
    'minecraft:zombie_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (0, 175, 175)), vtex('item/spawn_egg_overlay'), (121, 156, 101))),
}
for piece in ['helmet', 'chestplate', 'leggings', 'boots']:
    ICON_BUILDERS['magicblocks:manilium_' + piece] = (lambda p: lambda: flat(layered(
        mtex('item/manilium_' + p), mtex('item/manilium_%s_overlay' % p), CYAN)))(piece)
for block in ['iron_block', 'obsidian', 'ice', 'sponge', 'moss_block', 'gold_block', 'smooth_stone', 'gilded_blackstone',
              'blue_ice', 'grass_block', 'spawner', 'beehive', 'redstone_block', 'slime_block']:
    if block == 'grass_block':
        ICON_BUILDERS['minecraft:grass_block'] = lambda: iso(tint(vtex('block/grass_block_top'), (124, 189, 107)),
                                                             vtex('block/grass_block_side'))
    elif block == 'beehive':
        ICON_BUILDERS['minecraft:beehive'] = lambda: iso(vtex('block/beehive_end'), vtex('block/beehive_front'), vtex('block/beehive_side'))
    else:
        ICON_BUILDERS['minecraft:' + block] = (lambda b: lambda: iso(vtex('block/' + b), vtex('block/' + b)))(block)
# blocos da Forja (1.0.152): cubos com as texturas do mod
for _blk in ['mithril_ore', 'refined_forgestone', 'refined_forgestone_bricks', 'chiseled_refined_forgestone_bricks']:
    ICON_BUILDERS['magicblocks:' + _blk] = (lambda b: lambda: iso(mtex('block/' + b), mtex('block/' + b)))(_blk)
for _f in ['forge_furnace', 'herfestus_furnace']:
    ICON_BUILDERS['magicblocks:' + _f] = (lambda f: lambda: iso(mtex('block/%s_top' % f), mtex('block/%s_front_on' % f), mtex('block/%s_side' % f)))(_f)
for _base, _pre in [('refined_forgestone', 'refined_forgestone'), ('refined_forgestone_bricks', 'refined_forgestone_brick')]:
    for _suf in ['_stairs', '_slab', '_wall']:
        ICON_BUILDERS['magicblocks:' + _pre + _suf] = (lambda b: lambda: iso(mtex('block/' + b), mtex('block/' + b)))(_base)
ICON_BUILDERS['magicblocks:forge_pedestal'] = lambda: iso(mtex('block/forge_pedestal_top'), mtex('block/forge_pedestal_rune'))
for _b in ['fire', 'leaf', 'gilded', 'spawner', 'water', 'ice', 'tnt']:
    if 'magicblocks:%s_block' % _b in ICON_BUILDERS:
        def _corrupt(base=ICON_BUILDERS['magicblocks:%s_block' % _b]):
            img = base().convert('RGBA')
            px = img.load()
            for yy in range(img.height):
                for xx in range(img.width):
                    r, g, b, a = px[xx, yy]
                    px[xx, yy] = (min(255, int(r * 0.55 + 40)), int(g * 0.35), int(b * 0.45), a)
            return img
        ICON_BUILDERS['magicblocks:corrupted_%s_block' % _b] = _corrupt

# Itens de Manilium: a borda (camada cosmica no jogo) volta para o icone em roxo-cosmico
def _with_border(name, base):
    def build():
        img = base().convert('RGBA')
        border = tint(mtex('item/%s_border' % name), (150, 90, 255)).convert('RGBA')
        if border.size != img.size:
            border = border.resize(img.size, Image.NEAREST)
        img.alpha_composite(border)
        return img
    return build


for _n in ['manilium_sword', 'manilium_helmet', 'manilium_chestplate', 'manilium_leggings', 'manilium_boots', 'manilium_ingot']:
    _base = ICON_BUILDERS.get('magicblocks:' + _n, (lambda n: lambda: flat(mtex('item/' + n)))(_n))
    ICON_BUILDERS['magicblocks:' + _n] = _with_border(_n, _base)



MODELS = Models(os.path.join(MOD, 'assets'), jar)


def layer0(p):
    """Textura plana do item (a layer0 do modelo, que às vezes aponta para block/)."""
    m = MODELS.model('magicblocks:item/' + p) or {}
    tex = (m.get('textures') or {}).get('layer0', '')
    if tex.startswith('magicblocks:'):
        return tex.split(':', 1)[1]
    return 'item/' + p


def model_icon(p):
    """Ícone desenhado do modelo 3D do item (armas com elementos, blocos), ou None se o item for plano."""
    ref = 'magicblocks:item/' + p
    m = MODELS.model(ref)
    if m is None:
        return None
    par = m.get('parent', '') or ''
    if par.endswith('builtin/entity'):
        parts = [r for r in ('magicblocks:item/%s_body' % p, 'magicblocks:item/%s_cylinder' % p, 'magicblocks:item/%s_base' % p)
                 if MODELS.model(r)]
        return render_model(MODELS, ref, parts=parts) if parts else None
    if par.startswith('magicblocks:block/'):
        return render_model(MODELS, par)
    if m.get('elements'):
        return render_model(MODELS, ref)
    return None


def icon(item_id):
    """Caminho (relativo ao site) do icone do item; gera o arquivo na primeira vez."""
    if item_id.endswith('_shulker_box'):
        item_id = 'minecraft:shulker_box'
    if item_id.startswith('#magicblocks:'):   # tag do mod: icone do primeiro item da tag
        tag_file = os.path.join(MOD, 'data', 'magicblocks', 'tags', 'items', item_id.split(':', 1)[1] + '.json')
        if os.path.exists(tag_file):
            return icon(json.load(open(tag_file, encoding='utf-8'))['values'][0])
    name = item_id.replace('#', 'tag_').replace(':', '_')
    path = os.path.join(ICONS, name + '.png')
    # icone tirado do proprio jogo (DevIconExport: modelos 3D, cores, tudo igual ao inventario); sempre atualizado
    game = os.path.join(GAME_ICONS, name + '.png')
    if not item_id.startswith('#') and os.path.exists(game):
        Image.open(game).convert('RGBA').save(path)
        return 'img/icons/%s.png' % name
    if True:
        if item_id in ICON_BUILDERS:
            img = ICON_BUILDERS[item_id]()
        else:
            ns, p = item_id.split(':')
            img = model_icon(p) if ns == 'magicblocks' else None
            if img is None:
                img = flat(mtex(layer0(p)) if ns == 'magicblocks' else vtex('item/' + p))
        img.save(path)
    return 'img/icons/%s.png' % name


VANILLA_PT = {
    'minecraft:barrel': 'Barril', 'minecraft:shulker_box': 'Caixa de Shulker (qualquer cor)', 'minecraft:bone': 'Osso',
    'minecraft:bow': 'Arco', 'minecraft:cactus': 'Cacto', 'minecraft:chest': 'Baú', 'minecraft:comparator': 'Comparador',
    'minecraft:diamond': 'Diamante', 'minecraft:diamond_sword': 'Espada de Diamante', 'minecraft:echo_shard': 'Fragmento de Eco',
    'minecraft:enchanted_golden_apple': 'Maçã Dourada Encantada', 'minecraft:ender_chest': 'Baú do Ender',
    'minecraft:ender_eye': 'Olho do Ender', 'minecraft:experience_bottle': 'Frasco de Experiência',
    'minecraft:gilded_blackstone': 'Blackstone Dourada', 'minecraft:gold_block': 'Bloco de Ouro', 'minecraft:ice': 'Gelo',
    'minecraft:iron_bars': 'Grade de Ferro', 'minecraft:iron_block': 'Bloco de Ferro', 'minecraft:iron_ingot': 'Barra de Ferro',
    'minecraft:lily_pad': 'Vitória-régia', 'minecraft:moss_block': 'Bloco de Musgo', 'minecraft:nether_star': 'Estrela do Nether',
    'minecraft:netherite_ingot': 'Barra de Netherita', 'minecraft:obsidian': 'Obsidiana', 'minecraft:rotten_flesh': 'Carne Podre',
    'minecraft:smooth_stone': 'Pedra Lisa', 'minecraft:smooth_stone_slab': 'Laje de Pedra Lisa', 'minecraft:sponge': 'Esponja',
    'minecraft:water_bucket': 'Balde de Água', 'minecraft:blaze_powder': 'Pó de Blaze', 'minecraft:book': 'Livro',
    'minecraft:heart_of_the_sea': 'Coração do Mar', 'minecraft:gunpowder': 'Pólvora', 'minecraft:tnt': 'TNT',
    'minecraft:diamond_block': 'Bloco de Diamante', 'minecraft:potion': 'Garrafa de Água', '#minecraft:logs': 'Tronco (qualquer)', '#minecraft:wool': 'Lã (qualquer)',
    'magicblocks:vision_potion': 'Poções de Visão de Minério',
    'minecraft:slime_block': 'Bloco de Slime (vanilla)', 'minecraft:diamond_axe': 'Machado de Diamante', 'minecraft:diamond_shovel': 'Pá de Diamante',
    'minecraft:diamond_pickaxe': 'Picareta de Diamante', 'minecraft:diamond_hoe': 'Enxada de Diamante', 'minecraft:shield': 'Escudo', 'minecraft:slime_ball': 'Bola de Slime',
    'minecraft:golden_apple': 'Maçã Dourada', 'minecraft:emerald_block': 'Bloco de Esmeralda', 'minecraft:stone_bricks': 'Tijolos de Pedra', 'minecraft:anvil': 'Bigorna', 'minecraft:iron_block': 'Bloco de Ferro', 'minecraft:emerald': 'Esmeralda', 'minecraft:enchanting_table': 'Mesa de Encantamento', 'minecraft:crying_obsidian': 'Obsidiana Chorona', 'minecraft:comparator': 'Comparador', 'minecraft:sticky_piston': 'Pistão Grudento', 'minecraft:redstone_block': 'Bloco de Redstone',
    'minecraft:bone_block': 'Bloco de Osso', 'minecraft:emerald': 'Esmeralda', 'minecraft:wheat_seeds': 'Sementes de Trigo',
    'minecraft:egg': 'Ovo','minecraft:leather': 'Couro','minecraft:blue_ice': 'Gelo Azul', 'minecraft:netherite_sword': 'Espada de Netherita',
    'minecraft:netherite_helmet': 'Capacete de Netherita', 'minecraft:netherite_chestplate': 'Peitoral de Netherita',
    'minecraft:netherite_leggings': 'Calças de Netherita', 'minecraft:netherite_boots': 'Botas de Netherita',
    'minecraft:netherite_upgrade_smithing_template': 'Molde de Melhoria de Netherita', 'minecraft:spawner': 'Spawner',
    'minecraft:grass_block': 'Bloco de Grama', 'minecraft:redstone_block': 'Bloco de Redstone', 'minecraft:beehive': 'Colmeia', '#minecraft:leaves': 'Folhas (qualquer)',
    '#minecraft:flowers': 'Flor (qualquer)', '#minecraft:planks': 'Tábuas (qualquer)', 'minecraft:stick': 'Graveto', 'minecraft:iron_hoe': 'Enxada de Ferro', 'minecraft:lead': 'Laço', 'minecraft:furnace': 'Fornalha', 'minecraft:brewing_stand': 'Suporte de Poções', 'minecraft:soul_lantern': 'Lanterna das Almas', 'minecraft:soul_soil': 'Terra das Almas', 'minecraft:amethyst_block': 'Bloco de Ametista', 'minecraft:copper_block': 'Bloco de Cobre', 'minecraft:lantern': 'Lanterna', 'minecraft:clock': 'Relógio', 'minecraft:paper': 'Papel', 'minecraft:gold_nugget': 'Pepita de Ouro', 'minecraft:string': 'Linha', 'minecraft:copper_ingot': 'Barra de Cobre', 'minecraft:wheat': 'Trigo', 'minecraft:iron_ingot': 'Barra de Ferro', 'minecraft:oak_sapling': 'Muda (qualquer)', 'minecraft:sunflower': 'Girassol', 'minecraft:lightning_rod': 'Para-raios', 'minecraft:gunpowder': 'Pólvora', 'minecraft:prismarine_crystals': 'Cristais de Prismarinho', 'minecraft:glowstone_dust': 'Pó de Pedra Luminosa', 'minecraft:amethyst_shard': 'Fragmento de Ametista', 'minecraft:ender_pearl': 'Pérola do Ender', 'minecraft:hopper': 'Funil', 'minecraft:polished_blackstone_bricks': 'Tijolos de Blackstone Polida',
}


def strip_codes(text):
    out, skip = [], False
    for ch in text:
        if skip:
            skip = False
        elif ch == '§':
            skip = True
        else:
            out.append(ch)
    return ''.join(out)


def name(item_id):
    if item_id.endswith('_shulker_box'):
        item_id = 'minecraft:shulker_box'
    if item_id in VANILLA_PT:
        return VANILLA_PT[item_id]
    ns, p = item_id.split(':')
    for kind in ('item', 'block'):
        key = '%s.magicblocks.%s' % (kind, p)
        if key in LANG:
            return strip_codes(LANG[key])
    return p


# ===================================================================== receitas


def slot(item_id, big=False):
    if not item_id:
        return '<span class="slot%s"></span>' % (' big' if big else '')
    n = html.escape(name(item_id))
    return '<span class="slot%s" title="%s"><img src="%s" alt="%s"></span>' % (' big' if big else '', n, icon(item_id), n)


MISSING_RECIPES = []


def crafting(recipe_file):
    path = os.path.join(RECIPES, recipe_file + '.json')
    if not os.path.exists(path):
        MISSING_RECIPES.append(recipe_file)   # receita tirada do mod: a wiki so nao mostra
        return ''
    d = json.load(open(path, encoding='utf-8'))
    key = {}
    for k, v in d.get('key', {}).items():
        first = v[0] if isinstance(v, list) else v
        key[k] = first.get('item') or '#' + first['tag']
    if 'pattern' not in d:   # sem forma (inclusive tipos próprios do mod com 'ingredients')
        items = [(i.get('item') or '#' + i['tag']) for i in d['ingredients']]
        rows = [items[i:i + 3] for i in range(0, 9, 3)]
    else:
        rows = [[key.get(ch) if ch != ' ' else None for ch in row.ljust(3)] for row in d['pattern']]
    while len(rows) < 3:
        rows.append([])
    grid = ''.join(slot(rows[r][c] if c < len(rows[r]) else None) for r in range(3) for c in range(3))
    result = d['result']['item']
    count = d['result'].get('count', 1)
    return ('<div class="recipe"><div class="label">Bancada de trabalho</div><div class="craft"><div class="grid3">%s</div>'
            '<span class="arrow">&#10140;</span>%s%s</div></div>') % (grid, slot(result, True),
                                                                     '<span class="count">x%d</span>' % count if count > 1 else '')


def infuser(inp, catalyst, out):
    return ('<div class="recipe"><div class="label">Nature Infuser</div><div class="craft infuse">'
            '<div class="col">%s<span class="plus">+</span>%s</div>'
            '<img class="machine" src="%s" title="Nature Infuser" alt="">'
            '<span class="arrow">&#10140;</span>%s</div>'
            '<div class="hint">em cima: entrada &middot; embaixo: alimentação</div></div>') % (
        slot(inp), slot(catalyst), icon('magicblocks:nature_workbench'), slot(out, True))


def smithing(base, out):
    return ('<div class="recipe"><div class="label">Mesa de ferraria</div><div class="craft">%s%s%s'
            '<span class="arrow">&#10140;</span>%s</div></div>') % (
        slot('magicblocks:manilium_upgrade_smithing_template'), slot(base), slot('magicblocks:manilium_ingot'), slot(out, True))


def smithing3(template, base, addition, out):
    return ('<div class="recipe"><div class="label">Mesa de ferraria</div><div class="craft">%s%s%s'
            '<span class="arrow">&#10140;</span>%s</div></div>') % (slot(template), slot(base), slot(addition), slot(out, True))


def note(text):
    return '<div class="recipe"><div class="label">Como obter</div><p class="obtain">%s</p></div>' % text


def table(rows, head=('Ação', 'Efeito', 'Mana')):
    body = ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % c for c in row) for row in rows)
    return '<table class="abil"><tr>%s</tr>%s</table>' % (''.join('<th>%s</th>' % h for h in head), body)


# ===================================================================== conteudo

# Cada entrada: (id do item, texto de introducao, [blocos de html extras])
RECURSOS = [
    ('magicblocks:mana_orb', 'O coração de todas as receitas mágicas. Também serve de alimentação no Nature Infuser para fortalecer a armadura e a espada de Manilium.',
     [note('Minere o Minério de Mana com picareta de diamante ou melhor (Fortuna aumenta).')]),
    ('magicblocks:mana_essence', 'Energia de mana pura, usada para criar Orbes de Mana, o Coletor da Alma e o molde de Manilium.',
     [note('Todo mago (zumbis magos, Zumbi Necromante e Mago Midas) tem <b>10%</b> de chance de soltar uma.')]),
    ('magicblocks:void_essence', 'Um pedaço do nada. Ingrediente do Bloco de Void.',
     [note('Jogue uma <b>Orbe de Mana</b> no void (abaixo do fundo do mundo ou fora da ilha do End). Quem jogou recebe uma essência por orbe.')]),
    ('magicblocks:elemental_diamond', 'O Cristal Instável: um diamante carregado pela natureza. Aparece em quase todas as receitas do mod.',
     [infuser('minecraft:diamond', 'minecraft:moss_block', 'magicblocks:elemental_diamond').replace(
         slot('minecraft:moss_block'), '<span class="slot" title="Combustível vegetal (folhas, flores, plantações...)"><img src="%s" alt=""></span>' % icon('#minecraft:leaves'))]),
    ('magicblocks:unstable_shard', 'Um pedaço de Diamante Instável. Junte 4 na bancada para formar um Diamante Instável inteiro: um jeito de conseguir diamantes instáveis lutando, sem precisar do Nature Infuser.',
     [note('Cai dos <b>Espíritos Elementais</b> (8%, mais com Pilhagem), da <b>Sentinela Arcana</b> (2 a 4) e do baú da <b>Torre Arcana</b>.'), crafting('elemental_diamond_from_shards')]),
    ('magicblocks:mana_fruit', 'Cai das folhas da Árvore de Mana (6%, mais com Fortuna). Comer devolve <b>2 de mana</b> na hora (e mata a fome como uma maçã).',
     [note('Quebre as Folhas de Mana.')]),
    ('magicblocks:teleport_crystal', '<b>Shift + direito</b> marca o lugar onde você está. Depois, <b>segure direito</b> por 1,5s para voltar até lá, gastando mana: 1 + 1 a cada 250 blocos (no máximo 8). Só funciona na mesma dimensão; recarga de 5s. Num <b>Pedestal Arcano</b>, um cristal marcado abre um <b>mini portal</b> em cima do pedestal: entre nele para ir ao lugar marcado, <b>sem gastar mana</b> (o Estabilizado também atravessa dimensões).',
     [crafting('teleport_crystal'), '<h4>Cristal de Teleporte Estabilizado</h4><p>Também viaja <b>entre dimensões</b> (Nether, End...), por +2 de mana.</p>', crafting('stable_teleport_crystal')]),
    ('magicblocks:lunar_fragment', 'Um pedaço da Lua Roxa. Faz o Cristal de Teleporte Estabilizado e o Ritual do Conhecimento.',
     [note('Monstros da <b>Lua Roxa</b> soltam (35%); o Arauto da Lua Roxa solta 4 a 6.')]),
    ('magicblocks:apprentice_wand', 'A primeira arma mágica (modelo 3D com cristal que brilha): lança um <b>Míssil Arcano</b>, uma esfera de energia roxa com cauda de luz, de 4 de dano mágico por 1 de mana. Ele <b>curva de leve até o monstro mais perto</b> na frente (recarga 0,6s, 250 usos). Feita com graveto, ametista e lápis.',
     [crafting('apprentice_wand')]),
    ('magicblocks:mana_lantern', 'Lanterna 3D de vidro com moldura dourada e um cristal de mana brilhando dentro; na mão fica <b>pendurada pela alça</b>, na principal ou na secundária. Na mão (qualquer uma) ou <b>no cinto do Curios</b> (fica pendurada na cintura, balançando) <b>ilumina em volta de você</b> por onde anda e faz os <b>Minérios de Mana</b> a até 10 blocos brilharem (só você vê).',
     [crafting('mana_lantern')]),
    ('magicblocks:return_scroll', 'Segure o botão direito por <b>5 segundos parado</b> para voltar à sua <b>cama</b> (ou ao spawn do mundo). Se você se mexer, cancela. Uso único; a receita faz 2.',
     [crafting('return_scroll')]),
    ('magicblocks:lightning_hook', 'Gancho 3D de cobre com bobina que brilha. Direito: um raio sai da mão e <b>puxa você até onde a mira acertar</b> (até 32 blocos). Custa 1 de mana + 1 a cada 16 blocos, e você não leva dano de queda logo depois. Recarga 1,5s.',
     [crafting('lightning_hook')]),
    ('magicblocks:arcane_crown', 'Coroa 3D de ouro com pontas e joias (vestida aparece na cabeça). Capacete de fim de jogo (3 de armadura, igual ao de netherita, e 3 de resistência): todas as <b>recargas de itens passam 20% mais rápido</b> e, no <b>canto de cima da tela</b> (longe da mira), aparecem o <b>nome, a vida e o elemento</b> da criatura que você olha (até 32 blocos).',
     [crafting('arcane_crown')]),
    ('magicblocks:temporal_orb', 'Estilo "Time in a Bottle", mas com mana: clique num bloco que trabalha (fornalha, máquina, muda, plantação, spawner...) para <b>acelerar o tempo dele por 30s</b>. Clicar de novo no <b>mesmo</b> bloco enquanto está acelerado sobe a velocidade e renova os 30s. Só acelera um bloco por vez; para acelerar <b>outro</b> bloco, espere 2 minutos. <b>Não acelera fontes de energia</b> (geradores, Chargers e baterias). O bloco acelerado ganha <b>anéis girando</b> em volta (verde 2x, ciano 4x, azul 16x, roxo 64x, dourado 128x; giram mais rápido quanto maior a velocidade), um anel branco que diminui conforme o tempo acaba e o texto <b>x16</b> com os segundos que faltam em cima.',
     [crafting('temporal_orb'), table([('2x', '1'), ('4x', '+1'), ('16x', '+2'), ('64x', '+3'), ('128x', '+5')], head=('Velocidade', 'Mana'))]),
    ('magicblocks:manilium_ingot', 'Netherita reforçada com mana. Mais escura, com veios azul-claros. Base de todo o equipamento de Manilium.',
     [crafting('manilium_ingot')]),
    ('magicblocks:manilium_block', 'Guarda 9 Barras de Manilium. Feito como o bloco de slime: uma <b>casca translúcida de galáxia</b> que se mexe e brilha no escuro, com um <b>núcleo grande de Manilium negro</b> no meio. Serve de base de <b>sinalizador</b> (e a barra pode pagar o sinalizador). Precisa de picareta de diamante.',
     [crafting('manilium_block'), crafting('manilium_ingot_from_block')]),
    ('magicblocks:emerald_heart', 'O coração da <b>Esmeralda Colossal</b>: cai quando você derrota o chefe da Caverna de Esmeralda (1 por vitória). Serve para fazer a Picareta de Esmeralda.',
     [note('Derrote a Esmeralda Colossal (só picaretas ferem ela).')]),
    ('magicblocks:emerald_pickaxe', '<b>Inquebrável</b> (nunca gasta) e com <b>12 de dano</b>. Minera como netherita e mais rápido e <b>aceita encantamentos</b> na mesa de encantamentos (menos Inquebrável e Remendo). <b>Shift + segurar o botão direito</b> carrega um ataque de mineração (1s); ao soltar gasta <b>6 de mana</b> e abre um <b>túnel 8x8 de 100 blocos</b> para onde você olha (ou para baixo, olhando o chão): só pedra, terra e parecidos somem, os <b>minérios ficam no lugar, expostos</b> (estilo Miner\'s Dream), e a <b>lava</b> dentro e nas paredes do túnel <b>vira pedra</b>. Blocos <b>colocados por jogadores</b> (construções) nunca são apagados. Como é uma picareta, também serve para enfrentar a Esmeralda Colossal de novo.',
     [crafting('emerald_pickaxe')]),
    ('magicblocks:ancestral_staff', 'Cajado de madeira ancestral com um Cristal Instável preso em garras douradas. Receita: 3 Troncos Ancestrais Descascados, 1 Cristal Instável e a Varinha do Aprendiz. No <b>Nature Infuser</b>, coloque um Bloco Mágico para equipar (tira igual à espada: sozinho ou com um Cristal Instável na bancada). O cajado usa as habilidades do bloco e ganha um <b>poder segurando o botão esquerdo</b>. <b>Baú e Slime não encaixam.</b>',
     [crafting('ancestral_staff'),
      table([('Fogo', 'Passivo', 'Os ataques de fogo chegam 60% mais longe'),
             ('Água', 'Shift + segurar esquerdo', 'Redemoinho em volta: gira e fere os monstros (1 de mana/s)'),
             ('Gelo', 'Shift + segurar esquerdo', 'Espinho de Gelo carregável: até 10s e 50 de dano (1 de mana até 4s, 3 até 8s, 6 até 10s)'),
             ('Redstone', 'Segurar esquerdo', 'Explosão Carmesim posicionável: círculos mágicos onde você mira; solte para explodir (raio 15, 10 de mana, carrega 2s; não quebra blocos)'),
             ('TNT', 'Segurar esquerdo', 'TNT sem pavio que explode no impacto, bem forte (3 de mana)'),
             ('Void', 'Segurar esquerdo 6s', 'Buraco negro 4x maior (8 de mana)'),
             ('Folha', 'Segurar esquerdo', 'Abraço da Floresta: vinhas prendem os monstros em volta (lentidão, veneno, dano) e você regenera (1 de mana/s)'),
             ('Sculk', 'Segurar esquerdo', 'Eco: os monstros à frente brilham; ao soltar, ondas sônicas acertam até 6 deles (4 de mana)')],
            head=('Bloco', 'Como', 'Poder'))]),
    ('magicblocks:small_colossus', 'Um bloquinho de esmeralda que cai da <b>Esmeralda Colossal (5%)</b> e do <b>Príncipe das Esmeraldas (20%)</b>. Coloque no chão: vira o <b>Mini Colosso</b>, a Colossal em miniatura (45% de um bloco). Dê <b>Esmeraldas</b> para domar (1 chance em 3 por esmeralda). Ele cresce em <b>150 dias</b> (75 por estágio), ou mais rápido com <b>Blocos de Esmeralda</b> (cada um = 10 dias); um <b>Minério de Esmeralda de Ardósia</b> trava/destrava o crescimento. <b>Estágio 1</b>: só segue você. <b>Estágio 2</b>: atira estilhaços de esmeralda nos monstros que lutam com você (1 a cada 7s). <b>Estágio 3</b> (2x2x2): monte com a mão vazia — você fica <b>de pé</b> em cima dele, como num tronco rolando; a <b>barra de pulo</b> carrega uma investida (a faixa verde no chão mostra o caminho), quem estiver no caminho leva dano, e no fim ele fica parado 1,5s. Sobe degraus de 2 blocos. Em todos os estágios: <b>Shift + clique direito</b> faz ele repousar (dorme com Zzz, no centro do bloco) ou acordar; clique com a mão vazia mostra o crescimento; esmeraldas o curam.',
     [note('Esmeralda Colossal (5%) ou Príncipe das Esmeraldas (20%).')]),
    ('magicblocks:awakened_mana_star', 'A Estrela de Mana levada ao limite. Feita no <b>Altar de Rituais</b>: a Estrela de Mana no altar e, nos pedestais, um <b>Fragmento Lunar</b>, um <b>Bloco Mágico</b> qualquer (30% de chance de sumir), uma <b>Essência do Void</b> e uma <b>Estrela do Nether</b> (25.000 de energia). A Estrela de Mana comum para em <b>+5 de armadura</b> e <b>+50 de dano</b> na espada; daí em diante só a Despertada: no Nature Infuser, <b>+1 de armadura</b> por estrela (até +10) e <b>+1 de dano</b> por estrela na Espada de Manilium (até +120). Depois vem a <a href="o-vazio.html#void-star">Estrela do Vazio</a>.',
     [note('Altar de Rituais: Estrela de Mana + Fragmento Lunar, Bloco Mágico, Essência do Void e Estrela do Nether.')]),
    ('magicblocks:miner_essence', 'Cai do <b>Príncipe das Esmeraldas</b> (1 por vitória). Serve para fazer a Picareta de Esmeralda Real.',
     [note('Derrote o Príncipe das Esmeraldas: desperte uma Caverna de Esmeralda tendo a Picareta de Esmeralda no inventário.')]),
    ('magicblocks:royal_emerald_template', 'Molde para a mesa de ferraria. Feito no <b>Nature Infuser</b>: Molde de Melhoria de Netherita na entrada e o <b>Coração de Esmeralda</b> na alimentação.',
     [infuser('minecraft:netherite_upgrade_smithing_template', 'magicblocks:emerald_heart', 'magicblocks:royal_emerald_template')]),
    ('magicblocks:royal_emerald_pickaxe', 'A Picareta de Esmeralda melhorada (mesa de ferraria: <b>Molde de Esmeralda Real + Picareta de Esmeralda + Essência do Minerador</b>; mantém os encantamentos). Faz tudo o que a de esmeralda faz e mais: <b>Shift + bater num bloco</b> gasta <b>12 de mana</b> e deixa o bloco <b>energizado</b> (faíscas verdes); depois de <b>30s</b> ele quebra sozinho e solta o item — funciona até na <b>bedrock</b>. Respeita áreas protegidas.',
     [note('Mesa de ferraria: Molde de Esmeralda Real + Picareta de Esmeralda + Essência do Minerador.')]),
    ('magicblocks:manilium_upgrade_smithing_template', 'Molde da mesa de ferraria que transforma equipamento de netherita em Manilium.',
     [infuser('minecraft:netherite_upgrade_smithing_template', 'magicblocks:mana_essence', 'magicblocks:manilium_upgrade_smithing_template')]),
    ('magicblocks:soul_converter', 'Quando falta mana, paga a diferença com o seu XP: <b>120 pontos de XP = 1 de mana</b>. Funciona no inventário, no slot de amuleto do <b>Curios</b> (aparece no peito, estilo reator) ou embutido em qualquer peitoral.',
     [crafting('soul_converter'), infuser('minecraft:netherite_chestplate', 'magicblocks:soul_converter', 'minecraft:netherite_chestplate').replace(
         '<div class="hint">', '<div class="hint">qualquer peitoral recebe o conversor embutido &middot; ')]),
    ('magicblocks:unstable_condensed_mana_orb', 'Item de combate que guarda <b>10 de mana extra</b>. Não precisa segurar: basta estar no inventário, e ela é gasta sozinha quando a sua mana acaba (antes do XP do Conversor de Almas). Quando esvazia, <b>se desfaz</b>.',
     [crafting('unstable_condensed_mana_orb')]),
    ('magicblocks:stable_condensed_mana_orb', 'A versão estabilizada: também guarda <b>10 de mana</b> usada direto do inventário (as instáveis são gastas primeiro), mas <b>não quebra</b>. Jogue-a no chão em cima de um <a href="#nature-mana-well">Poço de Mana</a> com energia para recarregar: +1 de mana por segundo, 3.000 de energia cada.',
     [crafting('stable_condensed_mana_orb')]),
    ('magicblocks:mana_totem', 'O <b>Totem da Imortalidade de Mana</b> sai do <a href="fabricacao.html">ritual do Altar</a> (8 pedestais) com um Totem da Imortalidade no altar. Ele <b>não se gasta</b>: se você for morrer com ele no inventário (ou no slot de <b>amuleto/charm do Curios</b>) e tiver pelo menos <b>10 de mana</b> (contando orbes e o Conversor de Almas), ele gasta os 10 e te salva igual a um totem comum (volta com vida, Regeneração, Absorção e Resistência ao Fogo). Recarga de <b>1 minuto</b>. Não salva do /kill.',
     [table([('Salvar da morte', 'Precisa de 10 de mana; recarga de 1 minuto; funciona no inventário ou no Curios'),
             ('Vincular à Alma', 'No <b>Nature Infuser</b>: uma ferramenta, arma, armadura ou bloco + o Totem de Mana (o totem é gasto). O item ganha <b>✦ Vinculado à Alma</b> e não cai quando você morre: volta com você'),
             ('Curios', 'O Totem de Mana e também o <b>Totem da Imortalidade comum</b> vão no slot de amuleto (charm) e funcionam de lá')], head=('', 'Como funciona'))]),
    ('magicblocks:mana_battery', 'A <b>Bateria de Mana</b> guarda até <b>20 de mana</b>. Ela carrega em cima de um <b>Poço de Mana</b> com energia, ou ligada a ele por <b>Cabos de Mana</b> (até 64 cabos): +1 de mana por segundo (3.000 de energia do poço). Clique nela com uma <b>Orbe de Mana Estabilizada</b> ou com a <b>Bolsa de Orbes</b> para encher as orbes <b>na hora</b>; com a mão vazia, mostra quanto tem. O vidro sobe conforme a carga.',
     [crafting('mana_battery'), crafting('mana_cable')]),
    ('magicblocks:mana_pouch', 'Uma bolsa de Tecido de Mago com <b>3 espaços</b> para Orbes de Mana Condensada (instáveis e estabilizadas). A mana das orbes dentro dela é gasta sozinha, igual a das orbes soltas no inventário, com a bolsa no <b>inventário</b> ou no slot de <b>cinto do Curios</b>. Botão direito com ela na mão para abrir e colocar/tirar orbes.',
     [crafting('mana_pouch'), '<p class="tip">O <b>ferreiro goblin</b> transforma a bolsa na <b>Bolsa Mágica Melhorada</b>, com <b>5 espaços</b> (5 Tecidos de Mago + a bolsa + 2 linhas + 1 ouro).</p>']),
    ('magicblocks:soul_collector', 'Clique com o botão direito em <b>qualquer criatura</b> (do jogo, deste mod ou de outros mods) para guardar o DNA dela. Cada coletor guarda <b>um só</b> DNA. Depois junte o coletor com um ovo e um frasco de XP em qualquer bancada para criar o ovo gerador daquela criatura. Se ela não tiver ovo próprio, sai um <b>Ovo de Alma</b>, que funciona igual. O coletor volta para você.',
     [crafting('soul_collector'), '<div class="recipe"><div class="label">Ovo gerador</div><div class="craft">%s<span class="plus">+</span>%s<span class="plus">+</span>%s<span class="arrow">&#10140;</span><span class="slot big" title="Ovo gerador da criatura"><img src="%s" alt=""></span></div></div>' % (
         slot('magicblocks:soul_collector'), slot('minecraft:egg'), slot('minecraft:experience_bottle'), icon('minecraft:zombie_spawn_egg'))]),
    ('magicblocks:soul_egg', 'Ovo gerador feito pelo Coletor da Alma para criaturas que não têm ovo próprio. Funciona como um ovo gerador comum, inclusive para escolher a criatura do Spawner de Manilium.',
     [note('Coletor da Alma com o DNA de uma criatura sem ovo + ovo + frasco de XP.')]),
    ('magicblocks:broken_spawner', 'O que sobra de um spawner quebrado. Pode ser consertado.',
     [note('Quebre um <b>spawner</b> comum (fora do criativo).'), crafting('lifeless_spawner')]),
    ('magicblocks:lifeless_spawner', 'Um spawner consertado, mas ainda sem vida. Precisa de Manilium para despertar.',
     [infuser('magicblocks:lifeless_spawner', 'magicblocks:manilium_ingot', 'magicblocks:manilium_spawner')]),
    ('magicblocks:vision_potion', 'Na barra de fermentação, uma <b>garrafa de água</b> com o ingrediente vira uma poção de <b>3 minutos</b>: todos os blocos daquele minério a até 50 blocos ficam contornados e visíveis através das paredes. <b>Redstone</b> prolonga para 8 minutos, <b>pólvora</b> deixa arremessável e <b>bafo do dragão</b>, persistente. Todas aparecem na aba criativa do mod.',
     [table([('<img class="mini" src="%s">Orbe de Mana' % icon('magicblocks:mana_orb'), 'Minério de Mana (e o Minério de Mana do Vazio)', '3 min'),
             ('<img class="mini" src="%s">Bloco de Diamante' % icon('minecraft:diamond_block'), 'Diamante', '3 min'),
             ('<img class="mini" src="%s">Bloco de Ferro' % icon('minecraft:iron_block'), 'Ferro', '3 min'),
             ('<img class="mini" src="%s">Bloco de Ouro' % icon('minecraft:gold_block'), 'Ouro', '3 min'),
             ('<img class="mini" src="%s">Barra de Netherita' % icon('minecraft:netherite_ingot'), 'Detritos Ancestrais', '3 min'),
             ('<img class="mini" src="%s">Barra do Vazio' % icon('magicblocks:void_bar'), 'Minério do Vazio e do Vazio Profundo', '3 min'),
             ('<img class="mini" src="%s">Cristal Abissal' % icon('magicblocks:abyssal_crystal'), 'Minério de Cristal Abissal', '3 min'),
             ('<img class="mini" src="%s">Barra de Metal Solar' % icon('magicblocks:sunsteel_ingot'), 'Minério de Metal Solar', '3 min')],
            head=('Ingrediente', 'Minério visível', 'Duração'))]),
    ('magicblocks:mage_cloth', 'Couro reforçado com ferro e mana. Material do Talismã dos Blocos.',
     [crafting('mage_cloth')]),
    ('magicblocks:guide_book', 'O livro com as receitas e explicações de tudo. Você ganha um ao entrar no mundo pela primeira vez.',
     [crafting('guide_book')]),
]

BLOCOS = [
    ('magicblocks:mana_ore', 'Minério raro que aparece sozinho nas profundezas (camada -64 a -50). Precisa de picareta de ferro; com picareta de diamante solta Orbes de Mana (Fortuna aumenta). Com Toque Suave, solta o próprio bloco.',
     [note('Encontrado nas profundezas do mundo.')]),
    ('magicblocks:nature_workbench', 'Transforma itens usando <b>energia de natureza</b>: ligue com <b>Cabos de Natureza</b> num <b>Nature Charger</b> ou numa bateria. <b>Sem energia não funciona</b> (a tela mostra "Sem energia!"). Gasta 60 de energia por tick de trabalho (guarda 30.000). Entrada em cima, alimentação embaixo (o catalisador da infusão) e saída à direita. Funis: entrada por cima, alimentação pelos lados, saída por baixo.',
     [crafting('nature_workbench'),
      '<h4>Bônus da natureza</h4><p>Com energia, a força base é <b>1x</b>. A natureza num raio de 5 blocos (inclusive acima e abaixo) <b>acelera</b>: cada tipo soma até um limite; terra comum não conta.</p>' +
      table([('<img class="mini" src="%s">Grama' % icon('minecraft:grass_block'), '25', '+1x'),
             ('<img class="mini" src="%s">Flores' % icon('#minecraft:flowers'), '5', '+0,25x'),
             ('<img class="mini" src="%s">Folhas de árvore' % icon('#minecraft:leaves'), '15', '+0,25x'),
             ('<img class="mini" src="%s">Pedestal com folhas' % icon('magicblocks:pedestal'), '1', '+0,5x'),
             ('<img class="mini" src="%s">Colmeia' % icon('minecraft:beehive'), '1', '+0,25x')],
            head=('Bloco', 'Limite', 'Força máxima')),
      '<h4>Todas as infusões</h4>' +
      table([('Diamante', 'combustível vegetal', 'Cristal Instável'),
             ('Molde de melhoria de netherita', 'Essência de Mana', 'Molde de Manilium'),
             ('Peça de Manilium', 'Orbe de Mana', '+1 de defesa (até +5)'),
             ('Espada de Manilium', 'Orbe de Mana', '+1 de dano (sem limite)'),
             ('Espada de Manilium (vazia)', 'Bloco Mágico', 'bloco na guarda da espada'),
             ('Qualquer peitoral', 'Conversor de Almas', 'peitoral com conversor'),
             ('Spawner sem Vida', 'Barra de Manilium', 'Spawner de Manilium'),
             ('Bloco de Água', 'Gelo Azul', 'Bloco de Gelo'),
             ('Bloco de Fogo', 'Bloco de Redstone', 'Bloco de Fogo Vermelho'),
             ('Bloco de TNT', 'TNT', 'Bloco de TNT Ativo'),
             ('Bloco de Redstone', 'Bloco de TNT Ativo', 'Bloco de Redstone Instável')], head=('Entrada', 'Alimentação', 'Resultado')),
      '<h4>Energia</h4><p>A barra à direita guarda energia de natureza vinda de um <a href="#nature-charger">Nature Charger</a>. O infusor <b>só trabalha com energia</b>; a natureza em volta deixa mais rápido. Sem energia ele pausa (não perde o progresso).</p>']),
    ('magicblocks:nature_charger', 'Um ninho de raízes e troncos com um <b>grande cristal verde</b> que pulsa no meio e uma copa de folhas em cima. Gera <b>energia de natureza</b> só de estar no ambiente: <b>não precisa de itens</b>, basta ter natureza (grama, flores, folhas, colmeias...) <b>2 blocos para cada lado</b> (um cubo de 5x5x5 com ele no meio; 25 blocos de grama já dão o máximo da grama). As áreas de dois carregadores <b>não podem se sobrepor</b>, mas podem <b>encostar</b>: 5 blocos de centro a centro (X X C X X X X C X X). Segurando um Charger, as áreas dos que estão por perto aparecem em verde e a do novo, onde você vai colocar, em amarelo (vermelho se invadiria outra). Olhar para um Charger, Infuser, Grower, Poço de Mana, Minerador ou máquina nova também mostra a área dele. Quanto mais natureza, mais rápido gera (o cristal no meio da tela acende enquanto gera). Guarda até 20.000. A energia vai pelos Cabos de Natureza (ou direto para um infusor encostado).',
     ['<div class="prints"><figure><img src="img/prints/maquinas.jpg" alt="Um jardim de máquinas de natureza ligadas pelos cabos" loading="lazy"><figcaption>Um jardim de máquinas de natureza ligadas pelos cabos</figcaption></figure></div>', crafting('nature_charger'),
      '<h4>Infusor com energia</h4><p>O Nature Infuser <b>precisa de energia</b> para funcionar: com energia trabalha a <b>1x</b>, mais o bônus da natureza em volta. Gasta <b>60</b> de energia por tick de trabalho e guarda até 30.000. Sem energia ele só pausa (não perde o progresso).</p>']),
    ('magicblocks:nature_cable', 'Leva a <b>energia de natureza</b> dos Chargers, geradores (Almas, Pilar Lunar, Captador de Raios) e Baterias até as máquinas: Infuser, Grower, Minerador, Altar de Rituais, Mesa de Maestria, Aprimorador de Encantamentos, Fornalha Natural e as máquinas de natureza. Conecta sozinho em qualquer direção (até 256 cabos por rede).',
     [crafting('nature_cable')]),
    ('magicblocks:nature_grower', 'Usa a <b>energia de natureza</b> (vinda do Nature Charger pelos cabos) para <b>acelerar as plantas</b> num raio de 4 blocos: plantações, mudas, cana, cacto, bambu, fungos, flores... A cada meio segundo cada planta tem 50% de chance de crescer um passo, e às vezes ganha farinha de osso de graça. Gasta 40 de energia por tick, só quando há plantas em volta. Clique nele para ver a energia.',
     [crafting('nature_grower')]),
    ('magicblocks:enchant_upgrader', 'Uma mesa de encantamento melhorada que <b>aumenta o nível dos encantamentos</b> com MUITA energia de natureza (pelos Cabos de Natureza). Coloque um item ou livro encantado, clique no encantamento na lista e espere: o livro abre e vira as páginas enquanto trabalha. Ele continua subindo o nível enquanto houver energia.',
     [crafting('enchant_upgrader'), table([
         ('Até o máximo do Minecraft', '4.000 × nível²', '—'),
         ('Acima do máximo (até 10)', '7.000 × nível²', '1 Orbe de Mana + 1 Essência do Void por nível')], head=('Nível', 'Energia', 'Extra')),
      '<p class="tip">Leva pelo menos 20s + 10s por nível; sem energia ele pausa. Exemplo: Afiação V → VI custa 252.000 de energia. Encantamentos de 1 nível só (Remendo, Toque Suave...) não sobem.</p>']),
    ('magicblocks:nature_restorer', 'Conserta sozinho as ferramentas, armas e armaduras colocadas nos seus <b>9 espaços</b> usando energia de natureza (pelos cabos): 20 de energia por ponto de durabilidade, <b>um item por vez</b> (na ordem dos espaços). Shift + clique mostra a energia guardada.',
     [crafting('nature_restorer')]),
    ('magicblocks:nature_mana_well', 'Com energia de natureza (pelos cabos), a cada 6 segundos devolve <b>1 de mana</b> aos jogadores a até 6 blocos que não estão cheios. Custa 4.000 de energia por ponto. Também <b>recarrega as Orbes de Mana Condensada Estabilizadas</b> jogadas em cima dele: +1 de mana por segundo, 3.000 de energia cada. Clique para ver a energia.',
     [crafting('nature_mana_well')]),
    ('magicblocks:ritual_altar', 'O centro dos <b>rituais</b>. Monte 4 <b>Pedestais</b> a 3 blocos do altar (norte, sul, leste e oeste, na mesma altura) e ligue o altar à energia de natureza pelos cabos (guarda 40.000). Clique no altar com o <b>catalisador</b>, coloque os 4 itens nos pedestais (em qualquer ordem) e clique no altar de <b>mão vazia</b>. Por 5 segundos, raios de luz saem dos pedestais até o altar; no fim, os itens são gastos e um raio (sem dano) cai no altar. Shift + direito de mão vazia tira o catalisador. Um <b>funil ou baú embaixo do altar</b> recebe o resultado do ritual (senão ele pula em cima do altar), e um funil pode colocar o catalisador.',
     [crafting('ritual_altar'), '<p class="tip">Todos os rituais vistos de cima, com cada item no seu pedestal, estão na aba <a href="fabricacao.html"><b>Fabricação</b></a>.</p><h4>Como montar</h4><ol class="steps"><li>Coloque o <b>Altar</b> e ligue-o à energia (cabos de um Charger, gerador ou bateria).</li><li>Coloque <b>4 Pedestais</b> (comuns ou Arcanos) a <b>3 blocos</b> do altar: norte, sul, leste e oeste, <b>na mesma altura</b> do altar (2 blocos vazios entre o altar e cada pedestal).</li><li>Clique no altar segurando o <b>catalisador</b> (ele fica flutuando em cima).</li><li>Clique em cada pedestal segurando um dos 4 itens do ritual (qualquer ordem).</li><li>Clique no altar de <b>mão vazia</b>. Se aparecer "nenhum ritual usa esses itens", confira os itens; "faltam pedestais" = algum pedestal fora do lugar.</li></ol><div class="prints"><figure><img src="img/prints/altar_angulo.jpg" alt="Altar com os 4 pedestais" loading="lazy"><figcaption>Altar com os 4 pedestais</figcaption></figure><figure><img src="img/prints/altar_cima.jpg" alt="Visto de cima: pedestais a 3 blocos, em cruz" loading="lazy"><figcaption>Visto de cima: pedestais a 3 blocos, em cruz</figcaption></figure><figure><img src="img/prints/altar_ritual.jpg" alt="Ritual em andamento" loading="lazy"><figcaption>Ritual em andamento</figcaption></figure></div>', table([
         ('Chuva', 'Orbe de Mana', '2 Baldes de Água + 2 Cristais de Prismarinho', '5.000', 'Chove por 10 minutos (os baldes voltam vazios)'),
         ('Céu Limpo', 'Orbe de Mana', '2 Girassóis + 2 Pó de Pedra Luminosa', '5.000', 'Para a chuva e, se for noite, pula para a manhã'),
         ('Tempestade', 'Orbe de Mana', '2 Para-raios + 2 Pólvoras', '8.000', 'Tempestade com raios por 5 minutos'),
         ('Lua Roxa', 'Olho do Ender', '2 Fragmentos de Ametista + 2 Essências de Mana', '15.000', 'Chama a Lua Roxa agora (se for noite) ou na próxima noite'),
         ('Eclipse Solar', 'Fragmento Lunar', '2 Girassóis + 2 Obsidianas', '15.000', 'Chama o Eclipse Solar agora (se for dia) ou no próximo meio-dia'),
         ('Transmutação', 'Diamante', '2 Essências de Mana + 2 Esmeraldas', '6.000', '2 Diamantes Instáveis'),
         ('Bênção', 'Maçã Dourada', 'Essência de Mana + Pó de Blaze + Pena + Açúcar', '8.000', 'Força II, Velocidade II, Regeneração e Resistência por 5 min para todos a até 12 blocos'),
         ('Conhecimento', 'Livro', '2 Fragmentos Lunares + 2 Orbes de Mana', '20.000', '<b>+1 ponto de habilidade</b> para quem começou o ritual'),
         ('Estrela Despertada', 'Estrela de Mana', 'Fragmento Lunar + um Bloco Mágico + Essência do Void + Estrela do Nether', '25.000', 'Estrela de Mana Despertada (o bloco tem 30% de chance de sumir; senão fica no pedestal)'),
         ('Armadura Elemental', 'Peça de Armadura Elemental', 'O Bloco Mágico do elemento (para o Void: <b>Essência do Void</b>, o Bloco de Void não serve) + Cristal Instável + 2 Essências de Mana', '8.000', 'A peça ganha o elemento do bloco (o bloco tem 30% de chance de ser gasto; senão fica no pedestal)'),
         ('Bússola de Estruturas', 'Bússola', '4 Essências de Mana + 4 Teias (usa os 8 pedestais, incluindo as diagonais)', '8.000', 'Bússola Encantada: direito abre uma lista com busca de <b>todas as estruturas</b> (vanilla e de mods); escolha e ela aponta para a mais perto'),
         ('Bússola de Biomas', 'Bússola', '4 Essências de Mana + 4 Folhas quaisquer (8 pedestais)', '8.000', 'Bússola Encantada: lista com busca de <b>todos os biomas</b>; escolha e ela aponta para o mais perto'),
         ('Invocação do Golem', 'Um Bloco Mágico (não é gasto)', '2 Orbes de Mana + 2 Diamantes Instáveis', '20.000', 'Cria o <b>Invocador</b> do golem daquele elemento: coloque onde quiser para lutar com ele')],
         head=('Ritual', 'Catalisador (no altar)', 'Pedestais', 'Energia', 'Efeito'))]),
    ('magicblocks:nature_quarry', 'Uma máquina movida a <b>energia de natureza</b> (pelos cabos, guarda 40.000) que minera uma área de <b>9x9</b> embaixo dela, ou o <b>retângulo formado pelos Marcadores de Área</b> (até <b>64x64</b>), camada por camada, até o fundo do mundo: um bloco a cada 0,2s, 250 de energia por bloco, como uma picareta de diamante. Pula líquidos, blocos inquebráveis e blocos com inventário (baús, spawners...). Os itens vão para um <b>baú encostado</b> em qualquer lado; sem baú, ela guarda até 27 pilhas e pausa. Só trabalha com <b>sinal de redstone</b> (alavanca, tocha de redstone, botão... encostado). A <b>área que vai ser minerada aparece sempre</b>: uma caixa 9x9 do Minerador até a camada atual, com a camada sendo minerada destacada (verde = minerando, laranja = parado sem sinal ou sem energia, cinza = terminou). Não mina dentro da arena de um golem vivo.',
     [crafting('nature_quarry'), '<div class="prints"><figure><img src="img/prints/minerador.jpg" alt="Minerador ligado na redstone: a área aparece no chão" loading="lazy"><figcaption>Minerador ligado na redstone: a área aparece no chão</figcaption></figure></div>', table([('Direito', 'Mostra o estado, a camada e a energia; entrega os itens guardados'), ('Sinal de redstone', 'Liga (sem sinal fica parado)'), ('Shift + direito (mão vazia)', 'Recalcula a área pelos marcadores e recomeça do topo')], head=('Ação', 'Efeito'))]),
    ('magicblocks:quarry_marker', 'Uma tocha com cristal verde que <b>marca a área do Minerador da Natureza</b>. Coloque nos <b>cantos</b> da área (até 64 blocos do Minerador e na mesma altura, até 2 acima ou abaixo): o Minerador usa o <b>retângulo formado pelos marcadores</b>, até 64x64 (com um só marcador, o retângulo entre ele e o Minerador). A área é escolhida quando ele começa a minerar e aparece sempre no mundo; os marcadores não são minerados. Se passar de 64x64, ele avisa e usa a área padrão 9x9. A área começa na altura do Minerador e desce. Só o que fica <b>dentro</b> das tochas é minerado: a linha dos marcadores fica de pé.',
     [crafting('quarry_marker')]),
    ('magicblocks:mana_sapling', 'Infunda <b>qualquer muda</b> com <b>Essência de Mana</b> no Nature Infuser. Plante e use farinha de osso: cresce uma árvore grande de <b>madeira azul</b> e folhas que brilham e soltam faíscas de mana. As folhas dão mudas e <b>Frutas de Mana</b>; o tronco vira Tábuas de Mana (valem como tábuas em qualquer receita).',
     [infuser('minecraft:oak_sapling', 'magicblocks:mana_essence', 'magicblocks:mana_sapling'), crafting('mana_planks')]),
    ('magicblocks:nature_harvester', 'Colhe e <b>replanta</b> sozinho tudo o que estiver maduro num raio de 5 (de 2 abaixo até 2 acima): plantações, verrugas do Nether, cacau, frutas vermelhas, melancias, abóboras, cana, cacto e bambu (a base fica). A semente do replantio sai da própria colheita. Os itens vão para um baú encostado. 150 de energia por colheita.',
     [crafting('nature_harvester')]),
    ('magicblocks:nature_breeder', 'Alimenta os animais adultos num raio de 5 com a comida de um <b>baú encostado</b> (trigo, cenoura, sementes... o que cada animal come) para eles cruzarem sozinhos. Para quando houver 24 animais na área. 250 de energia por animal.',
     [crafting('nature_breeder')]),
    ('magicblocks:nature_furnace', 'Uma fornalha com a <b>mesma tela</b> da comum. Com energia de natureza pelos cabos ela fica acesa <b>sem combustível</b> e cozinha <b>2x mais rápido</b> (12 de energia por tick = 1.200 por item, só quando tem algo para cozinhar). Sem energia funciona com combustível normal.',
     [crafting('nature_furnace')]),
    ('magicblocks:mana_distiller', 'Transforma energia de natureza em <b>Essência de Mana</b>: 20.000 de energia (40 segundos) por essência. Manda para um baú encostado ou guarda até você clicar.',
     [crafting('mana_distiller')]),
    ('magicblocks:nature_shield', 'Protege uma <b>área quadrada</b> de 25x25 (12 blocos para cada lado), de <b>12 blocos abaixo até 20 acima</b> do escudo. A borda aparece no chão como uma faixa de luz, acompanhando o terreno, igual aos anéis de fogo do golem. Escudos com áreas que se encostam ou se cruzam <b>se fundem</b>: aparece só o contorno de fora e os monstros são empurrados para fora do conjunto inteiro. Clique no bloco com um <b>corante</b> para mudar a cor do emblema e da área. O escudo <b>destrói projéteis</b> que não são de jogadores (flechas de esqueleto, bolas de fogo, disparos dos espíritos...) e <b>empurra os monstros</b> para fora. Não afeta chefes. 150 de energia por projétil e 20 por empurrão.',
     [crafting('nature_shield')]),
    ('magicblocks:soul_generator', '<b>Fonte de energia</b>: cada criatura que morre a até 10 blocos gera 40 de energia por ponto de vida máxima (até 3.000 por morte; um zumbi dá 800). Ótimo embaixo de uma fazenda de monstros. Manda a energia pelos cabos (até 800 por tick) para máquinas e baterias.',
     [crafting('soul_generator')]),
    ('magicblocks:lunar_pillar', '<b>Fonte de energia</b> noturna: com céu aberto, gera 20 por tick à noite e <b>60 na Lua Roxa</b>. De dia não gera.',
     [crafting('lunar_pillar')]),
    ('magicblocks:lightning_catcher', '<b>Fonte de energia</b> de tempestade: guarda <b>60.000</b> de energia cada vez que um <b>raio natural</b> de tempestade cai a até 4 blocos (raios do Bloco do Trovão e de tridentes com Canalização não contam). Coloque um para-raios em cima para atrair os raios (o Ritual da Tempestade ajuda). Guarda até 200.000.',
     [crafting('lightning_catcher')]),
    ('magicblocks:crystal_tower', 'Uma <b>defesa movida a natureza</b>: base de pedra escura com ouro, coluna de obsidiana e garras douradas segurando um <b>cristal que flutua e gira</b>. A cada segundo dispara um <b>Míssil Arcano</b> no monstro mais perto que ela enxerga (até 16 blocos): 5 de dano mágico. 300 de energia por tiro (guarda 30.000). Os mísseis da torre <b>nunca acertam jogadores, animais nem aldeões</b>. <b>Indicador de energia:</b> 4 runas no degrau da base ficam <b>verdes pulsando</b> com energia e <b>vermelhas piscando</b> sem energia (o cristal também fica avermelhado e fraco).',
     [crafting('crystal_tower')]),
    ('magicblocks:mana_elevator', 'Bloco de madeira de mana com setas que brilham e um círculo de runas em cima. Coloque <b>vários na mesma coluna</b> (até 32 blocos entre eles). Em cima de um, <b>pule para subir</b> até o próximo acima ou <b>agache para descer</b> até o próximo abaixo, num rastro de luz. Precisa de 2 blocos livres em cima do destino. Cada viagem gasta <b>150 de energia de natureza</b> do elevador de onde você sai (ligue nos cabos; guarda 20.000). Clique de mão vazia para ver a energia.',
     [crafting('mana_elevator')]),
    ('magicblocks:nature_battery', 'Um bloco de vidro que <b>guarda energia de natureza</b> (até 250.000). Ligue nos cabos: ele recebe do Nature Charger e <b>devolve para as máquinas</b> ligadas nos mesmos cabos (até 600 por tick, dividido entre elas; nunca para outras baterias). O vidro <b>enche de líquido verde</b> brilhante conforme carrega. Clique para ver a energia; um comparador ao lado dá sinal de 0 a 15 conforme o nível. <b>Quebrada, guarda a energia</b>: o item mostra o líquido na altura do nível, uma barra verde embaixo e a energia na dica; colocada de novo, volta com tudo.',
     [crafting('nature_battery')]),
    ('magicblocks:ancestral_sapling', 'A <b>Árvore Ancestral</b> é uma árvore gigante (~30 blocos) de folhas vermelhas, rara em <b>qualquer floresta</b>. Na base dela fica a <b>Raiz Ancestral</b> (tronco com runas douradas): clique para ganhar <b>1 Muda Ancestral</b> (uma por jogador em cada árvore). A muda cresce uma árvore do tamanho de um carvalho, mas <b>Maçãs Douradas</b> brotam embaixo das folhas e amadurecem em 4 estágios (madura, clique para colher ou quebre); as folhas <b>não soltam mudas</b>. Num <b>vaso</b> perto do Nature Charger ou do Nature Infuser, cada muda soma <b>+0,5x de natureza</b> (até 4 = +2x). A madeira tem todas as peças: tronco, madeira, descascados, tábuas, escada, laje, cerca, portão, porta, alçapão, botão, placa de pressão, placa e placa pendurada.',
     [note('Raiz Ancestral, na base da árvore gigante das florestas.')]),
    ('magicblocks:mastery_codex', 'A Mesa de Maestria <b>de bolso</b>. Segurando e clicando <b>usar</b>, abre a tela de maestria de qualquer lugar para <b>ligar/desligar as habilidades</b> de cada Bloco Mágico e os <b>Efeitos</b> (tipo shader) dos Blocos Verdadeiros e do Void. As melhorias (rituais) continuam só na mesa. Feito com a Mesa de Maestria no meio, 7 Altares de Ritual em volta e uma Barra de Manilium embaixo.',
     [crafting('mastery_codex')]),
    ('magicblocks:mastery_table', 'A <b>Árvore de Habilidades de cada Bloco Mágico</b>, estilo RPG. Clique na mesa <b>segurando um Bloco Mágico</b>: abre a árvore daquele bloco. <b>Usar o bloco sobe o nível dele</b> (cada mana gasta com ele na mão = 1 de XP da árvore, cada criatura morta = 3,3; subir é 3x mais lento desde a 1.0.167) e <b>cada nível dá 1 ponto</b> da árvore. Cada nó custa <b>pontos</b> (1; finais dos ramos 2; Maestria Suprema 3) <b>e níveis de XP</b> e só abre depois dos anteriores (linhas douradas = desbloqueado, ciano piscando = pode comprar). Sem bloco na mão, a mesa abre a tela de <b>ações</b> para ligar/desligar o que você não quer usar (ex.: o Shift + Bater do Bloco de Fogo) e os Efeitos dos Verdadeiros e do Void.',
     [crafting('mastery_table'),
      '<h4>A árvore</h4><pre class="ring">                 Despertar (1)\n        /             |             \\\nDano I (2)       Alcance I (2)      Economia I (2)\n | \\ Vampirismo (5) | \\ Agilidade (5) | \\ Fonte de Mana (5)\nDano II (4)      Alcance II (4)     Economia II (4)\nDano III (8)     Alcance III (8)    Economia III (8)\nGolpe Crítico (12) Recarga Rápida (12) Conjuração Livre (12)\n        \\             |             /\n            Maestria Suprema (20)</pre>',
      table([('Despertar', '1', 'Abre os 3 ramos'),
             ('Dano I / II / III', '2 / 4 / 8', '+15% de dano por nível em tudo que você causa segurando o bloco'),
             ('Vampirismo', '5', 'Cura 10% do dano causado com o bloco'),
             ('Golpe Crítico', '12', '20% de chance de 1,75x de dano'),
             ('Alcance I / II / III', '2 / 4 / 8', '+15% de alcance / raio por nível (jatos, raios, feixes, explosões...)'),
             ('Agilidade', '5', 'Velocidade I segurando o bloco'),
             ('Recarga Rápida', '12', 'Recargas 33% mais rápidas segurando o bloco'),
             ('Economia I / II / III', '2 / 4 / 8', '-20% de mana gasta por nível (a parte quebrada vira chance)'),
             ('Fonte de Mana', '5', '+1 de mana a cada 10s segurando o bloco'),
             ('Conjuração Livre', '12', '15% de chance de uma habilidade não gastar mana'),
             ('Maestria Suprema', '20', '+10% de dano e +10% de alcance; precisa dos 3 finais')], head=('Nó', 'Níveis de XP', 'Efeito')),
      '<p class="tip">O Blackstone Dourado só tem o ramo da Economia, o Spawner só Alcance e Economia, e o Bloco de Baú não tem árvore (só as ações). Cada bloco tem a sua árvore. Quem já tinha melhorias do ritual antigo continua com elas na árvore. O <b>Códice de Maestria</b> liga/desliga as ações de qualquer lugar.</p>']),
    ('magicblocks:pedestal', 'Expõe um item: clique com o item para colocar e com a mão vazia para pegar. Espadas ficam cravadas. É a peça dos <b>rituais</b>: 4 em volta do Altar de Rituais (veja a montagem com fotos no altar). Com folhas (ou o Bloco de Folha) em cima, fortalece o Nature Infuser. <b>Funis</b> colocam itens no pedestal vazio (1 por vez) e recolhem por baixo só as <b>sobras dos rituais</b> (baldes vazios...), nunca os ingredientes.',
     [crafting('pedestal')]),
    ('magicblocks:arcane_pedestal', 'A melhoria do pedestal, mais alto e com cristal: <b>funciona igual ao Pedestal</b> (guarda um item e conta nos rituais do Altar e no Nature Infuser) e solta partículas encantadas. Dá para misturar pedestais comuns e arcanos no mesmo ritual.',
     [crafting('arcane_pedestal')]),
    ('magicblocks:mana_controller', 'O <b>Armazenamento de Mana</b> guarda milhares de itens numa rede (no estilo do AE2 e do Refined Storage), movida a <b>energia de natureza</b>.',
     [table([('Controlador de Mana', 'O coração da rede. Recebe a energia do <b>Nature Charger</b> pelos Cabos de Natureza ou pelos Cabos de Rede e gasta 1 por tick + 1 por Leitor. Clique nele: abre a <b>telinha</b> com tudo o que está guardado (busca, quantidade de cada item, uso e energia). Clique com um <b>corante</b>: pinta a rede inteira dessa cor'),
             ('Controlador com Mesa', 'Feito no <b>Altar de Rituais</b> (o controlador no altar + 2 mesas de trabalho e 2 Essências de Mana). A tela ganha uma <b>grade 3x3 de criação</b> que usa os itens da rede: com o <b>JEI</b>, o "+" de uma receita puxa os itens da rede direto para a grade (com Shift, várias de uma vez). Depois de criar, a grade se enche de novo sozinha'),
             ('Leitor de Mana', 'Guarda até <b>4 Orbes de Condensação</b>; a frente mostra quantos estão encaixados. Quebrado, os orbes caem com tudo dentro'),
             ('Orbes de Condensação', 'Guardam uma <b>quantidade de itens</b> (não espaços), de quantos tipos quiser: <b>1k</b>, <b>4k</b>, <b>16k</b> e <b>64k</b> itens. Cada tamanho junta 4 do anterior'),
             ('Cabo de Rede', 'Liga o Controlador, os Leitores e outros cabos, e também leva a energia de natureza')], head=('Peça', 'Como funciona')),
      '<p class="tip">Na tela: clique esquerdo pega uma pilha (com um item na mão, guarda), direito pega metade (com um item, guarda 1), Shift + clique manda para o inventário e Shift + clique no inventário guarda na rede. Sem energia a rede desliga, mas nada se perde.</p>']),
    ('magicblocks:manilium_spawner', 'Um spawner melhorado: cria as criaturas <b>mesmo com luz</b>, mas só enquanto recebe <b>sinal de redstone</b>. Clique nele com um ovo gerador para escolher a criatura. Quebra com qualquer picareta e guarda a criatura escolhida. <b>Melhorias</b>: faça a melhoria no Nature Infuser (Pedra Lisa + o item) e clique no spawner com a <b>Chave de Spawner</b> (15% de chance ao quebrar um spawner; ela não é gasta). Abre uma tela com 4 espaços: coloque a melhoria para instalar e tire para remover. O spawner guarda as melhorias ao quebrar. <b>Açúcar</b> = Velocidade (até 10, no máximo 3x mais rápido); <b>Sinalizador</b> = Carregador de Chunk (até 1: mantém o chunk carregado e funciona sem jogador perto); <b>Cabeça de criatura</b> = Quantidade (até 5: +2 criaturas por vez); <b>Areia das Almas</b> = Dormente (até 1: as criaturas nascem <b>sem IA e sem som</b>).',
     [infuser('magicblocks:lifeless_spawner', 'magicblocks:manilium_ingot', 'magicblocks:manilium_spawner'),
      infuser('minecraft:smooth_stone', 'minecraft:sugar', 'magicblocks:spawner_upgrade_speed'),
      infuser('minecraft:smooth_stone', 'minecraft:beacon', 'magicblocks:spawner_upgrade_chunk'),
      infuser('minecraft:smooth_stone', 'minecraft:zombie_head', 'magicblocks:spawner_upgrade_count'),
      infuser('minecraft:smooth_stone', 'minecraft:soul_sand', 'magicblocks:spawner_upgrade_dormant')]),
]

MAGICOS = [
    ('magicblocks:fire_block', 'Um bloco de magma que gira sobre a mão. Dá resistência ao fogo enquanto está na mão.',
     [crafting('fire_block'), '<h4>Variante vermelha</h4><p>Coloque o bloco no Nature Infuser com um <b>Bloco de Redstone</b> na alimentação: o bloco vira magma vermelho e todos os ataques (chamas, bola de fogo, cogubrilho) ficam vermelhos.</p>',
      infuser('magicblocks:fire_block', 'minecraft:redstone_block', 'magicblocks:fire_block'), table([
         ('Segurar direito', 'Lança-chamas em cone (12 blocos, abre até 3x3)', '1 a cada 5s'),
         ('Bater', 'Bola de fogo explosiva que não quebra blocos', '1'),
         ('Shift + bater', 'Explosão de chamas em volta que empurra forte', '1'),
         ('Shift + segurar direito', 'Carrega um cogubrilho gigante; solte para lançar', '3')])]),
    ('magicblocks:sculk_block', 'O poder do Warden na sua mão.',
     [crafting('sculk_block'), table([
         ('Bater', 'Estrondo sônico: 12 de dano que ignora armadura', '1'),
         ('Segurar direito', 'Mostra o contorno das criaturas (só para você)', '—'),
         ('Shift + segurar direito', 'Invoca um Warden aliado (some se o bloco sair do inventário)', '5'),
         ('Shift + bater', 'Escuridão nos outros, você fica invisível e o sculk se espalha', '3'),
         ('Na segunda mão', 'Matar uma criatura espalha sculk onde ela morreu', '—')])]),
    ('magicblocks:leaf_block', 'Cura e proteção. Combine com qualquer folha, verruga do Nether ou cogumelo para mudar a aparência (o muro de troncos muda junto).',
     [crafting('leaf_block'), table([
         ('Segurar direito', 'Cura quem você olha (ou você)', '1 a cada 5s'),
         ('Shift + segurar direito', 'Área de cura 5x5 cercada por um muro de troncos', '2 a cada 5s'),
         ('Bater', 'Folha que causa Lentidão III (e age como farinha de osso)', '—')])]),
    ('magicblocks:gilded_block', 'O Bloco de Blackstone Dourado.',
     [crafting('gilded_block'), table([
         ('Segurar direito', 'Restaura a fome com muita saturação', '1 por uso'),
         ('Shift + segurar direito', 'Forma dourada: Resistência II, +5 corações, Regeneração e Resistência ao Fogo', '1 a cada 10s'),
         ('No inventário', 'Ferramentas e armaduras viram de ouro; espada de ouro dá 15 de dano', '—'),
         ('Na segunda mão', 'Machado de ouro 10, armadura de ouro = netherita +1, dobro de durabilidade', '—')])]),
    ('magicblocks:spawner_block', 'Invoca aliados. Combine com uma tinta para mudar a cor do concreto que gira dentro dele.',
     [crafting('spawner_block'), table([
         ('Bater olhando uma criatura', 'Marca o alvo das invocações', '—'),
         ('Direito', 'Cabeça de esqueleto que invoca um esqueleto', '1'),
         ('Shift + bater', 'Cabeça de zumbi que invoca um zumbi', '1'),
         ('Shift + direito', 'Esqueleto campeão com cópia da sua armadura e da arma mais à esquerda da hotbar. Sabe usar <b>qualquer arco ou besta</b> (até de outros mods) e <b>Blocos Mágicos</b> (lança a magia do elemento de longe); com o <b>Bloco de Folha</b> ele não luta e fica <b>curando você</b>', '3')]),
      '<p class="tip">Máximo de 8 invocações, que duram 90 segundos.</p>']),
    ('magicblocks:chest_block', 'Um armazenamento mágico de 54 espaços. Não gasta mana. Funciona em baús, baús com armadilha, barris, caixas de shulker e ejetores. Combine com um recipiente para mudar a aparência (shulkers mantêm a cor).',
     [crafting('chest_block'), table([
         ('Bater num recipiente', 'Guarda tudo o que tem nele', '—'),
         ('Shift + bater num recipiente', 'Despeja tudo o que está guardado', '—'),
         ('Shift + direito num recipiente', 'Despeja só os itens que ele já tem', '—'),
         ('Direito (fora de recipiente)', 'Abre o armazenamento', '—')])]),
    ('magicblocks:void_block', 'O poder do nada. Em qualquer mão dá um voo instável (nunca fica parado no ar).',
     [crafting('void_block'), table([
         ('Segurar direito', 'Buraco negro sobre a cabeça que puxa tudo e explode ao soltar', '—'),
         ('Shift + segurar direito', 'Lança o buraco negro, arrastando criaturas e corrompendo blocos', '—'),
         ('Bater', 'Projétil que corrompe os blocos atingidos', '—'),
         ('Shift + bater', 'Agarra uma criatura; ela segue a sua mira. Bata de novo para arremessar', '—')]),
      '<p class="tip">Blocos corrompidos ficam intangíveis por 15 segundos e depois voltam ao normal.</p>',
      '<p><b>Buraco Negro Solar</b>: o Bloco de Void + o <b>Coração da Luz</b> no <b>Nature Infuser</b> vira o buraco negro da arena da Guardiã da Luz: o mesmo poder, mas com o disco dourado e laranja, raios de luz, e as explosões e projéteis <b>põem fogo</b> nos atingidos.</p>']),
    ('magicblocks:water_block', 'Domínio da água. Na mão: Respiração Aquática e voo igual ao do criativo enquanto estiver embaixo da água.',
     [crafting('water_block'), table([
         ('Bater', 'Bola de água: a cabeça do atingido fica num bloco de água por 20s', '1'),
         ('Segurar direito', 'Jato de água (17 blocos) que empurra e apaga fogo', '1 a cada 10s')])]),
    ('magicblocks:ice_block', 'Domínio do gelo. Em qualquer mão: desliza em todos os blocos como no gelo e anda sobre água e lava.',
     [infuser('magicblocks:water_block', 'minecraft:blue_ice', 'magicblocks:ice_block'), table([
         ('Segurar direito', 'Jato congelante que deixa lento', '1 a cada 5s'),
         ('Shift + direito', 'Tempestade de neve (10s): atrapalha a visão dos outros, deixa lento e congela', '3')])]),
    ('magicblocks:tnt_block', 'Explosões controladas. Em qualquer mão você fica <b>imune a explosões</b> (sem dano e sem ser arremessado).',
     [crafting('tnt_block'), table([
         ('Bater', 'Explosão onde a mira acerta; não te fere e nunca quebra blocos', '—'),
         ('Segurar direito', 'Acende uma TNT na mão; a barra acima da fome mostra o tempo até explodir. Solte para arremessar', '3'),
         ('Shift + segurar direito', '10s de carga com sirene (a TNT sobe girando sobre a cabeça); ao soltar, explosão nuclear com alcance de 30 blocos e um cogumelo de fumaça de 30 blocos de altura que fica no céu', '5')]),
      '<h4>TNT Ativa</h4><p>Coloque o Bloco de TNT no Nature Infuser com uma <b>TNT</b> comum na alimentação: a versão ativa é igual ao bloco normal, só que a TNT arremessada e a explosão nuclear quebram blocos (bater continua sem quebrar). A nuclear abre uma <b>cratera de 30 blocos de raio e 18 de profundidade</b>, limpando tudo até 28 blocos acima, com a borda chamuscada (pedra-negra, basalto, magma) e fogo. Baús atingidos soltam os itens.</p>',
      infuser('magicblocks:tnt_block', 'minecraft:tnt', 'magicblocks:tnt_block')]),
    ('magicblocks:slime_block', 'Um cubo de slime translúcido que <b>flutua girando sobre a mão</b> e vira a <b>ferramenta que você precisa</b>, todas de slime translúcido e com a força do diamante (ao se transformar ele vira uma gota que chacoalha, com partículas e som de slime). Depois de uns 3 segundos sem uso volta ao formato padrão.',
     [crafting('slime_block'), table([
         ('Bater numa criatura', 'Vira espada (7 de dano, como a de diamante)', '—'),
         ('Quebrar pedra / madeira / terra / folhas', 'Vira picareta / machado / pá / enxada', '—'),
         ('Direito numa terra ou grama', 'Ara (enxada)', '—'),
         ('Direito num tronco ou cobre', 'Descasca, raspa ou tira a cera (machado)', '—'),
         ('Shift + direito na grama', 'Faz caminho (pá)', '—'),
         ('Segurar direito (olhando para uma criatura ou para o nada)', 'Escudo levantado: bloqueia como um escudo', '—')], head=('Ação', 'Forma', 'Mana')),
      '<h4>Formato padrão</h4><p>Na bancada, junte o Bloco de Slime com uma <b>ferramenta de diamante</b> (espada, picareta, machado, pá ou enxada) ou um <b>escudo</b>: esse vira o formato padrão, e a ferramenta volta para você. Uma <b>bola de slime</b> volta o padrão para o bloco. Ele continua mudando conforme a necessidade.</p>'
      '<p class="tip">Aceita os encantamentos de espada, ferramentas e escudo (Afiação, Eficiência, Fortuna, Toque Suave, Saque, Inquebrável, Remendo...). Pode ser tingido como a armadura de couro e é consertado com bolas de slime. Não tem versão corrompida.</p>']),
    ('magicblocks:redstone_block', 'Circuitos acesos que pulsam como um relógio de redstone.',
     [crafting('redstone_block'), table([
         ('Bater', 'Faísca de redstone em linha reta (16 blocos): 5 de dano e Lentidão II', '1'),
         ('Direito', '<b>Corrente Carmesim</b>: um raio de redstone acerta a criatura na mira (até 20 blocos) e salta em ziguezague para até 4 monstros perto (8 blocos entre eles): 6 de dano em cada e Lentidão II por 2s. Recarga 4s. Sem alvo não gasta mana. No Verdadeiro: 6 saltos e 9 de dano', '3'),
         ('Shift + segurar direito', '<b>Kamehameha</b>: carrega uma esfera de energia 3D nas mãos por 4 segundos (barra de carga acima da fome) e, ao soltar, dispara um feixe 3D brilhante que segue a mira. Disparar custa de 1 (carga fraca) a 4 de mana (carga cheia), e o feixe gasta mais 1 por segundo. Quanto mais carga, mais largo, longo e forte (até 10 de dano a cada meio segundo); cada acerto cura 1 coração', '1 a cada 3s')]),
      '<h4>Bloco de Redstone Instável</h4><p>No <b>Infusor da Natureza</b>, um Bloco de Redstone com um <b>Bloco de TNT ativo</b> vira o <b>Bloco de Redstone Instável</b> (nome em vermelho). Ele faz tudo o que o normal faz, mas os lasers <b>quebram blocos</b>: a faísca quebra o bloco que acerta e o Kamehameha abre um túnel por onde passa (com o que cair). Nunca quebra bedrock, blocos duros como obsidiana ou mais, nem baús/fornalhas, e respeita proteções de terreno.</p>'
      '<p><b>No Cajado Ancestral</b>, o laser do céu vira o <b>Laser Instável</b>: demora <b>5 segundos a mais</b> para carregar, gasta <b>15 de mana a mais</b> e cai com a grossura de toda a área do ataque (12 blocos de raio), <b>vaporizando tudo</b> que puder ser quebrado, de cima até bem abaixo do chão, com 18 de dano e fogo. Na carga o chão treme e solta faíscas; quem estiver por perto (até 160 blocos) vê o <b>céu escurecer</b> puxando para o vermelho, a luz pulsar e, no fim, uma <b>coroa de raios</b> em volta do laser. Ao carregar, o jogador ergue o cajado com as duas mãos (tremendo cada vez mais) e, ao soltar, desce o cajado num golpe apontando para o alvo.</p>']),
    ('magicblocks:ruin_pedestal', 'Pelo mundo existem <b>Ruínas</b> de seis elementos, cada uma com um <b>Pedestal</b> no meio. Clique no pedestal segurando o Bloco Mágico do elemento (ele não é gasto): o chão treme, o golem <b>sobe da terra</b> e ruge com uma onda de choque; uma <b>arena</b> de 20 blocos de raio é erguida e o <b>Golem</b> do elemento desperta, com barra de vida, padrões de ataque e <b>música de luta própria</b>. Todo ataque tem um <b>aviso</b> antes: áreas vermelhas no chão (círculos, faixas com setas, quadrados) e linhas de mira brilhantes; a área VERDE é segura.' + ' <h4>Fase 2</h4><p>Com metade da vida o golem se <b>transforma</b> (fica invulnerável por 3 segundos, com ondas de choque e uma explosão que empurra todos): fica maior, ganha cristais brilhando e uma aura de energia, a música muda para a versão da fase 2, ele ataca mais rápido, machuca quem fica colado e ganha um <b>ataque supremo</b> que junta dois ataques ao mesmo tempo.</p>',
     ['<div class="prints"><figure><img src="img/prints/golem.jpg" alt="O Golem de Fogo na arena dele" loading="lazy"><figcaption>O Golem de Fogo na arena dele</figcaption></figure></div>', table([
         ('Fogo (deserto, savana)', 'Bloco de Fogo', '<b>Anéis de Chamas</b>: paredes baixas de fogo que se espalham devagar pelo chão, PULE por cima; Chuva de Meteoros; Sopro de Fogo; Cruz de Magma'),
         ('Água (praia, pântano)', 'Bloco de Água', 'Tsunami numa faixa marcada; Gêiseres sob você; Redemoinho que puxa; Bolha Prisão (saia do círculo!)'),
         ('Trovão (planícies, colinas)', 'Bloco de Trovão', '<b>Laser Elétrico</b>: esconda-se atrás dos pilares da arena; Raios Marcados; Investida Elétrica; Laser Giratório de 360°'),
         ('Ouro (badlands)', 'Bloco de Blackstone Dourado', 'Espinhos de Ouro em xadrez (duas ondas); Chuva de Moedas; Investida; Zona de Midas (fique no círculo VERDE)'),
         ('Gelo (neve)', 'Bloco de Gelo', 'Linhas de Estacas de gelo; Sopro Congelante; Granizo; Prisão de Gelo'),
         ('Redstone (florestas, taiga)', 'Bloco de Redstone', '<b>Laser Vermelho</b>: os pilares de cobertura SOBEM do chão (lâmpadas acesas) na hora; Minas; Circuito; Torretas (3 torretas de verdade sobem do chão e giram a cabeça para você; linha de mira antes de cada tiro; cada torreta <b>quebra com 3 golpes</b> ou flechadas)'),
         ('TNT (selvas)', 'Bloco de TNT', 'Bombardeio em fileira marcada; TNTs arremessadas em círculos marcados; <b>Mega Bomba</b> com bipe cada vez mais rápido: saia do disco; Chuva de TNT')],
         head=('Golem (onde fica a ruína)', 'Desperta com', 'Ataques')),
      '<h4>Blocos Verdadeiros</h4><p>O Bloco Mágico colocado no pedestal <b>fica guardado</b>. Quando o golem cai, ele volta como <b>Verdadeiro</b> (nome dourado e brilho de encantado), com habilidades melhores e um <b>ATAQUE NOVO</b>:</p>' + table([('Verdadeiro Bloco de Fogo', '<b>Bater: Meteoro</b> que cai do céu onde você mira (40 blocos). Lança-chamas de 16 blocos com o dobro de dano; explosão de chamas de 7 blocos'),('Verdadeiro Bloco de Água', '<b>Shift + direito: Tsunami</b>, uma parede de água que avança 24 blocos. Jato de 26 blocos que empurra mais e fere'),('Verdadeiro Bloco de Trovão', '<b>Shift + bater: Tempestade</b>, raios caem sozinhos nos monstros perto por 8s. Cadeia em 8 alvos; 3 raios; salto de 15 blocos'),('Verdadeiro Blackstone Dourado', '<b>Bater: Toque de Midas</b>, o alvo fica lento e fraco, leva +50% de dano e solta pepitas. Forma dourada com Resistência III, Regeneração II e Força'),('Verdadeiro Bloco de Gelo', '<b>Bater: Linha de Estacas</b> de cristais de gelo pontudos que brotam para a frente (16 blocos) e terminam num leque de cristais. Jato de 26 blocos que fere; nevasca de raio 14'),('Verdadeiro Bloco de Redstone', '<b>Shift + bater: Torreta</b> de redstone (sobe do chão, gira mirando e atira lasers nos monstros por 10s). Kamehameha carrega em 3s, mais grosso, mais longo, +50% de dano e cura 1,5 coração; faísca de 8; Sobrecarga um nível acima por 15s'),('Verdadeiro Bloco de TNT', 'A explosão nuclear cai <b>onde você mira, até 75 blocos</b>; a TNT arremessada vira <b>bomba de fragmentação</b> (4 explosões extras)')], head=('Bloco', 'Melhorias')),
      '<p class="tip">A arena <b>não pode ser quebrada</b> enquanto o golem estiver vivo: nem na mão, nem por explosões, nem pela cratera da nuclear do Bloco de TNT, pela corrupção do Void ou pelo Minerador da Natureza. Na aba criativa há os <b>Invocadores</b> (um pedestal de cada golem) para colocar onde quiser. Todos também dão um <b>Esmagar</b> quando você está colado (disco vermelho em volta dele). Cada golem tem 175 corações, armadura, e deixa 75 de experiência, Essência de Mana, diamantes e itens do elemento (Coração do Mar, Maçã Dourada Encantada, sucata de Netherita...).</p>']),
    ('magicblocks:corrupted_fire_block', 'Os Blocos de Fogo, Folha, Blackstone Dourado, Spawner, Água, Gelo e TNT têm uma <b>versão corrompida</b> (escurecida e avermelhada), achada em baús de estruturas que combinam com ele. Funciona como o bloco normal, mas é <b>mais fraca</b> (quem segura causa 40% menos dano e se cura 40% menos) e aguenta só <b>2 usos</b>: cada habilidade usada gasta 1. Não pode ser consertada, encantada (nada de Remendo) nem colocada na Espada de Manilium.',
     [table([
         ('Bloco de Fogo Corrompido', 'Fortaleza do Nether', '30%'),
         ('Bloco de Folha Corrompido', 'Templo da Selva / Mansão da Floresta', '35% / 30%'),
         ('Bloco de Blackstone Dourado Corrompido', 'Bastião (tesouro / outros baús)', '50% / 15%'),
         ('Bloco de Spawner Corrompido', 'Masmorra', '25%'),
         ('Bloco de Água Corrompido', 'Ruínas Submersas (grande / pequena)', '30% / 15%'),
         ('Bloco de Gelo Corrompido', 'Iglu', '50%'),
         ('Bloco de TNT Corrompido', 'Pirâmide do Deserto', '30%')], head=('Bloco', 'Onde achar', 'Chance por baú'))]),
    ('magicblocks:sun_block', 'Um <b>pequeno sol</b> que flutua sobre a mão. Na mão (ou num <b>pedestal</b>) ilumina em volta e faz as <b>plantações crescerem 20% mais rápido</b> num raio de 8 blocos. <b>De dia</b> tudo fica uns <b>15% mais forte</b>.',
     [table([('Bater', 'Dispara um <b>laser</b> de 96 blocos que <b>atravessa</b> todas as criaturas na linha (14 de dano e fogo)', '1'),
             ('Shift + bater', '<b>Explosão solar</b> em volta (9 blocos): queima, cega e empurra os monstros', '3'),
             ('Segurar o direito', '<b>Feixe de luz contínuo</b> de 64 blocos que atravessa tudo e <b>esquenta</b>: fica mais grosso e mais forte quanto mais tempo você segura', '2 a cada 2s'),
             ('Shift + segurar o direito', 'Carrega <b>3 segundos</b> uma <b>bola de sol</b> sobre a cabeça; ao soltar ela voa <b>3x mais rápido</b> que a do Bloco de Fogo e explode num raio <b>5 blocos maior</b>, sem fogo no chão (e sem acertar você)', '4')]),
      note('<b>Altar de Rituais</b>: o <b>Coração da Luz</b> (o núcleo do sol, troféu da Guardiã do Sol) no altar, <b>4 Blocos de Fogo Verdadeiros</b> e <b>4 Orbes de Mana</b> (pedestais também nas diagonais).')]),
]

ARMAS = [
    ('magicblocks:manilium_chestplate', 'A armadura de Manilium tem a proteção da netherita e pode ficar ainda mais forte. Vestida, ela tem um <b>modelo 3D de cavaleiro</b>: viseira, bochechas e guarda de nuca no capacete; placa peitoral, cinto largo, saiote de placas, ombreiras de duas camadas, manoplas e uma capa vermelho-escura no peitoral; joelheiras nas calças; cano reforçado e biqueiras nas botas (as molduras pintam junto com a tinta). Todos os itens de Manilium têm <b>bordas cósmicas</b>: um céu de estrelas que se mexe conforme você move a câmera ou o item.',
     ['<div class="pieces">%s</div>' % ''.join(slot('magicblocks:manilium_' + p) for p in ['helmet', 'chestplate', 'leggings', 'boots']),
      smithing('minecraft:netherite_chestplate', 'magicblocks:manilium_chestplate'),
      '<h4>Fortalecer</h4><p>No Nature Infuser, coloque a peça na entrada e uma <b>Orbe de Mana</b> na alimentação: +1 de defesa por orbe, até <b>+5</b> em cada peça.</p>',
      infuser('magicblocks:manilium_chestplate', 'magicblocks:mana_orb', 'magicblocks:manilium_chestplate'),
      '<p class="tip">Os itens de Manilium <b>não podem mais ser pintados</b> (os que já tinham cor continuam com ela).</p>',
      '<h4>Enfeite de Manilium</h4><p>A Barra de Manilium também é um <b>material de enfeite</b>: na mesa de ferraria, junte <b>qualquer molde de enfeite</b> + <b>qualquer armadura</b> (de ferro, diamante, Elemental, de Mago...) + Barra de Manilium. Cada peça ganha <b>+1 de armadura</b> (+4 com as 4 peças) e o desenho do enfeite fica com o <b>céu cósmico</b> se mexendo, igual às bordas do Manilium.</p>',
      '<h4>Conversor de Almas</h4><p>Qualquer peitoral pode receber um Conversor de Almas embutido no Nature Infuser.</p>']),
    ('magicblocks:manilium_sword', 'Uma espada que cresce com você e carrega um Bloco Mágico na guarda.',
     [smithing('minecraft:netherite_sword', 'magicblocks:manilium_sword'),
      '<h4>Dano sem limite</h4><p>Cada <b>Orbe de Mana</b> infundida no Nature Infuser dá <b>+1 de dano</b>, sem limite.</p>',
      infuser('magicblocks:manilium_sword', 'magicblocks:mana_orb', 'magicblocks:manilium_sword'),
      '<h4>Bloco na guarda</h4><p>Coloque a espada vazia na entrada e um <b>Bloco Mágico</b> na alimentação: o bloco aparece na guarda e a espada passa a usar todas as habilidades dele, além de cortar normalmente. Para tirar o bloco, coloque a espada sozinha na bancada.</p>',
      infuser('magicblocks:manilium_sword', 'magicblocks:fire_block', 'magicblocks:manilium_sword')]),
    ('magicblocks:mage_robe', 'Uma armadura de pano mágico no estilo de mago: <b>chapéu pontudo</b> de aba larga com faixa dourada e a ponta dobrada para trás, <b>manto longo</b> azul até os pés com gola, abertura e barra douradas, faixa na cintura, mangas largas, calças escuras e sapatos de bico virado. Protege como <b>ferro</b> e é ótima para encantar.',
     ['<div class="pieces">%s</div>' % ''.join(slot('magicblocks:mage_' + p) for p in ['hat', 'robe', 'pants', 'boots']),
      crafting('mage_robe'),
      table([('0 peças', '1 de mana a cada 120s'), ('1 peça', 'a cada ~96s'), ('2 peças', 'a cada ~72s'), ('3 peças', 'a cada ~49s'),
             ('4 peças', '<b>1 de mana a cada 25s</b>')], head=('Vestindo', 'A mana volta')),
      '<p class="tip">Feita com Tecido Mágico (as receitas seguem o formato das armaduras normais; o manto leva um Bloco de Lápis no meio). A Sabedoria dos Atributos acelera ainda mais.</p>']),
]

ARMAS.extend([
    ('magicblocks:mage_cloth', 'Os conjuntos de armadura do mod lado a lado.', ['<div class="prints"><figure><img src="img/prints/armaduras.jpg" alt="Mago, Elementais (fogo, água, gelo, trovão) e Manilium" loading="lazy"><figcaption>Mago, Elementais (fogo, água, gelo, trovão) e Manilium</figcaption></figure></div>']),
    ('magicblocks:elemental_chestplate', 'A <b>Armadura de Mago melhorada</b>: o mesmo modelo (chapéu, manto, calças e sapatos), com as cores do elemento. Receita: a peça de mago no meio com <b>Diamantes Elementais</b> em volta (chapéu 3, manto 7, calças 6, sapatos 2). Defesa de diamante, durabilidade quase de netherita, 2,5 de resistência e <b>conta como peça de mago</b> para a volta da mana. O <b>elemento</b> vem do <b>Altar de Rituais</b>: a peça no altar e, nos 4 pedestais, o <b>Bloco Mágico</b> do elemento, 1 Cristal Instável e 2 Essências de Mana (8.000 de energia). O bloco tem <b>30% de chance de ser gasto</b> (senão fica no pedestal). Dá para trocar de elemento depois. <b>Cada peça</b> vestida dá o efeito no nível 1; com as <b>4 peças</b> do mesmo elemento, nível 2.',
     ['<div class="pieces">%s</div>' % ''.join(slot('magicblocks:elemental_' + p) for p in ['helmet', 'chestplate', 'leggings', 'boots']),
      crafting('elemental_chestplate'),
      table([('Fogo', 'Bloco de Fogo', 'Resistência ao Fogo', 'Quem te bate pega fogo'),
             ('Água', 'Bloco de Água', 'Poder do Conduto', '+ Graça do Golfinho'),
             ('Gelo', 'Bloco de Gelo', 'Anda sobre a água; não congela nem fica lento', 'Anda sobre a lava também (vira obsidiana por um tempo)'),
             ('Trovão', 'Bloco de Trovão', 'Velocidade I', 'Velocidade II'),
             ('Redstone', 'Bloco de Redstone', 'Pressa I', 'Pressa II'),
             ('Folha', 'Bloco de Folha', 'Regeneração I', 'Regeneração II'),
             ('Sculk', 'Bloco de Sculk', 'Imune à Escuridão e Resistência I', 'Resistência II'),
             ('Void', 'Bloco de Void', 'Projéteis não acertam', 'O voo instável do Bloco de Void'),
             ('Dourado', 'Blackstone Dourado', 'Piglins não atacam e Sorte I', 'Sorte II'),
             ('TNT', 'Bloco de TNT', '-50% de dano de explosão', 'Imune a explosões'),
             ('Slime', 'Bloco de Slime', 'Super Pulo I', 'Super Pulo II e sem dano de queda'),
             ('Spawner', 'Bloco de Spawner', 'Força I', 'Força II'),
             ('Baú', 'Bloco de Baú', 'Visão Noturna', 'Herói da Vila')],
            head=('Elemento', 'Bloco no ritual', 'Cada peça', '4 peças')),
      '<p class="tip">Peças com elemento também aparecem nos baús da <a href="criaturas.html#spawner">Masmorra Elemental</a>.</p>']),
    ('magicblocks:unstable_pickaxe', 'O degrau entre o diamante e o Manilium, feito com <b>Diamante Instável</b> e gravetos (receitas iguais às de diamante). Minera o mesmo que o diamante, mas tem <b>2.000 de durabilidade</b>, é mais rápido e cada ferramenta tem uma habilidade. Conserta na bigorna com Diamante Instável.',
     ['<div class="pieces">%s</div>' % ''.join(slot('magicblocks:unstable_' + p) for p in ['sword', 'pickaxe', 'axe', 'shovel', 'hoe']),
      table([
         ('Espada Instável', '7 de dano. <b>25%</b> de chance de um golpe elemental: fogo (queima 4s), gelo (Lentidão II e congela), água (empurra e Fraqueza) ou raio (+3 de dano)'),
         ('Picareta Instável', '<b>Agachado</b>: quebra 3x3 na face que você está minerando'),
         ('Machado Instável', 'Derruba a <b>árvore inteira</b> de uma vez (só árvores com folhas naturais). Agachado corta um tronco só'),
         ('Pá Instável', '<b>Agachado</b>: cava 3x3'),
         ('Enxada Instável', 'Ara <b>3x3</b> de uma vez. Agachado ara um bloco só')], head=('Ferramenta', 'Habilidade')),
      crafting('unstable_pickaxe'), crafting('unstable_sword')]),
    ('magicblocks:block_talisman', 'Um cinto mágico que guarda até <b>9 Blocos Mágicos</b>. Os blocos guardados giram num círculo atrás de você e o talismã aparece nas costas.',
     [crafting('block_talisman'), table([
         ('Direito com o talismã na mão', 'Abre o armazenamento (só aceita Blocos Mágicos)', '—'),
         ('Equipar', 'Slot de <b>cinto</b> do Curios (sem o Curios, funciona no inventário)', '—'),
         ('Tecla G (mão livre)', 'Abre a roda de blocos: aponte e clique (ou solte a tecla) para pegar o bloco', '—'),
         ('Tirar o bloco da mão', 'Trocar de slot ou jogar no chão devolve o bloco ao talismã', '—')]),
      '<p class="tip">A tecla pode ser trocada em Opções &rarr; Controles &rarr; Magic &amp; Blocks.</p>',
      '<h4>Rolar para desviar (tecla R)</h4><p>Com qualquer item (ou mão vazia), aperte <b>R</b> no chão para dar uma cambalhota na direção em que está andando (para frente se estiver parado). Durante a rolagem você fica <b>invulnerável por 0,4s</b> e desvia de qualquer ataque, inclusive dos golens. Recarga de <b>2 segundos</b>: um ícone ao lado direito da hotbar mostra quando dá para rolar de novo (apagado enquanto recarrega, pisca quando fica pronto). Gasta um pouco de fome. Não funciona na água, voando ou montado.</p>',
      '<h4>Câmera de ombro (TAB)</h4><p>Na terceira pessoa de costas (F5), aperte <b>TAB</b>: a câmera chega mais perto e vai para o ombro direito, e a <b>mira aparece no meio da tela</b>. O personagem vira para o ponto exato da mira, então golpes, magias e flechas vão onde você está mirando. TAB de novo desliga. A tecla pode ser trocada nos controles. <b>Vantagem de quem luta assim:</b> com a câmera de ombro ligada, seus golpes <b>não têm tempo de recarga</b>. O alvo continua com a invencibilidade normal do jogo depois de tomar dano (meio segundo); com uma arma de mão dupla em cada mão, ela cai pela metade.</p>'])])

CRIATURAS = [
    ('magicblocks:fire_spirit_spawn_egg', 'Espíritos que flutuam como blazes e aparecem (não muito comuns) <b>à noite</b> nos biomas do seu elemento. Cada elemento tem seu próprio corpo: o de Fogo tem coroa de chamas e punhos grandes, o de Água um rabo ondulante e um anel de água girando, o de Gelo espinhos de cristal translúcido e o de Trovão chifres em zigue-zague e um corpo de nuvem com um raio pendurado. Carregam por um instante (brilhando) e atiram <b>dois disparos</b> do elemento; colados em você, batem. Têm 13 corações.',
     [table([
         ('Espírito do Fogo', 'Deserto, savana, badlands e Nether', 'Queima por 4s', 'Pó de Blaze'),
         ('Espírito da Água', 'Praias, rios, pântanos e ilhas no oceano', 'Empurra forte e apaga o fogo', 'Cristais de Prismarinho'),
         ('Espírito do Gelo', 'Biomas de neve e picos gelados', 'Lentidão II e congela', 'Bolas de neve e Gelo Compactado'),
         ('Espírito do Trovão', 'Montanhas, ou <b>qualquer lugar durante tempestades</b>', 'Choque com dano extra', 'Pó de Pedra Luminosa e Cobre')],
         head=('Espírito', 'Onde aparece', 'Disparo', 'Solta')),
      '<div class="prints"><figure><img src="img/prints/criaturas_1.jpg" alt="Zumbi de Fogo e Zumbi Contaminado" loading="lazy"><figcaption>Zumbi de Fogo e Zumbi Contaminado</figcaption></figure><figure><img src="img/prints/criaturas_2.jpg" alt="Mago Midas, Espírito do Fogo e da Água" loading="lazy"><figcaption>Mago Midas, Espírito do Fogo e da Água</figcaption></figure><figure><img src="img/prints/criaturas_3.jpg" alt="Espíritos do Gelo e do Trovão e a Sombra" loading="lazy"><figcaption>Espíritos do Gelo e do Trovão e a Sombra</figcaption></figure><figure><img src="img/prints/criaturas_4.jpg" alt="Sentinela Arcana e a Torre Arcana ao fundo" loading="lazy"><figcaption>Sentinela Arcana e a Torre Arcana ao fundo</figcaption></figure></div>',
      '<p class="tip">Todos podem soltar <b>Essência de Mana</b> (15%) e, se você matar, o <b>Estilhaço Instável</b> (8%, mais com Pilhagem). O de fogo se machuca na água; o de água respira debaixo dela.</p>']),
    ('magicblocks:arcane_sentinel_spawn_egg', 'Uma <b>torre arcana</b> de três andares aparece (rara) em <b>florestas e planícies</b>. Entre pela porta ao sul e suba pela escada de mão da parede norte: há zumbis e esqueletos no térreo, esqueletos e um Mago da Folha no segundo andar e um Espírito Elemental no terceiro. No topo aberto, a <b>Sentinela Arcana</b> guarda um baú com loot de meio de jogo.',
     [table([
         ('Rajada Arcana', 'Antes, <b>linhas roxas de mira</b> ligam ela até você por 1 segundo; depois, 3 disparos roxos que <b>perseguem</b> você de leve (6 de dano mágico e Fraqueza). Com o escudo, 5 disparos'),
         ('Nova Arcana', 'Se você chega perto, ela marca um <b>disco roxo</b> no chão e, 1 segundo depois, explode em volta (9 de dano e empurrão). Saia do círculo ou role (R)!'),
         ('Escudo', 'Abaixo de 75% da vida, a cada 20s fica 5s com um escudo de cristais: <b>corta 80% do dano</b>'),
         ('Reforços', 'Na metade da vida marca <b>2 anéis roxos</b> no chão e, 1 segundo depois, surgem neles <b>2 Espíritos Elementais</b> (uma vez só)')], head=('Ataque', 'Como funciona')),
      '<div class="prints"><figure><img src="img/prints/torre_arcana.jpg" alt="A Torre Arcana vista de cima" loading="lazy"><figcaption>A Torre Arcana vista de cima</figcaption></figure></div>',
      '<p class="tip">A Sentinela tem 100 corações, armadura e barra de chefe roxa, não leva dano de queda e não some. Derrotada, solta <b>1 Diamante Instável</b>, 2 a 4 Estilhaços, Essência de Mana e uma Orbe de Mana. O baú pode ter Estilhaços, Diamante Instável, diamantes, livros encantados, Orbe de Mana e até uma Orbe de Mana Condensada ou uma ferramenta instável.</p>']),
    ('minecraft:iron_sword', 'Nas <b>planícies</b> (e planícies de girassol) às vezes aparece um <b>Acampamento</b>: uma clareira de terra batida com uma <b>fogueira acesa</b>, troncos de banco, duas barracas de lã, um poste com lanterna, baú de suprimentos, barril, bancada e feno. É raro (no mínimo uns 640 blocos um do outro, e só em chão plano). Na fogueira fica o <b>Mestre Andarilho</b>, um viajante de capuz verde que não morre e não sai dali.',
     [table([('Conversar', 'Clique nele: ele oferece ensinar a <b>Trava de Mira</b> em troca de um <b>Bloco Verdadeiro</b>'),
             ('A troca', 'Clique nele <b>segurando um Bloco Verdadeiro</b> (qualquer um): ele fica com o bloco e você aprende a técnica para sempre (vale depois de morrer)'),
             ('Trava de Mira (tecla Z)', 'Olhe para uma criatura (até 32 blocos) e aperte <b>Z</b>: a câmera gira até ela e <b>fica presa</b>, com colchetes vermelhos na mira, o nome e a vida do alvo, e um anel vermelho girando em cima dele. Solta com Z de novo, quando o alvo morre ou passa de 40 blocos')],
            head=('', 'Como funciona')),
      '<p class="tip">A tecla Z pode ser trocada em Opções &gt; Controles &gt; Magic Blocks (Trava de Mira).</p>']),
    ('magicblocks:werewolf_spawn_egg', 'À noite, em qualquer bioma da Superfície (ao ar livre), às vezes aparece um <b>Lobisomem</b> (nas <b>noites de lua cheia</b> eles aparecem bem mais): preto com franjas cinza, olhos vermelhos, garras enormes. Anda curvado em pé e <b>corre de quatro</b>. Todo golpe <b>marca a área em vermelho no chão</b> antes de acertar. Solta <b>Pele de Lobo</b> e às vezes <b>Garras</b>.',
     [table([('Garrada', 'Disco vermelho na frente dele: ergue o braço e rasga'),
             ('Investida', 'Faixa vermelha até você: agacha, dispara de quatro e fere quem estiver no caminho'),
             ('Batida no chão', 'Disco grande em você: pula e esmaga com os dois punhos (empurra e deixa lento)')], head=('Ataque', 'Como funciona'))]),
    ('magicblocks:alpha_werewolf_spawn_egg', 'O <b>Lobisomem Alfa</b> (chefe, 420 de vida) vive no <b>Covil</b> ou, nas <b>savanas</b>, numa <b>arena ao ar livre</b> (um círculo de terra pisoteada com pedras em pé, crânios e um ninho de feno no meio). Ele nunca vai longe dela e, se ficar <b>3 minutos sem alvo</b> longe do centro, volta para lá num salto de sombra. O Covil é um buraco pequeno com pedregulho musgoso e ossos no chão das <b>taigas de pinheiros e abetos gigantes</b>, difícil de achar. Um túnel desce até uma caverna escura com ossos, teias, um ninho de feno e um baú. Ele é maior, mais bombado e tem crina prateada; faz os mesmos golpes, mais fortes e rápidos, e na metade da vida <b>uiva</b> (fica mais forte e rápido e deixa você lento). Solta peles, garras e o amuleto: o <b>Amuleto Alfa</b> só em <b>10%</b> das vezes; nas outras, o <b>Amuleto Quebrado</b> (também transforma, mas gasta <b>3 de mana</b> por período, não tem árvore e não embute em peitoral; conserte na bancada com uma <b>Pedra de Mana</b>).',
     [table([('Amuleto Alfa', '<b>Vinculado</b> a quem o veste primeiro: só funciona com essa pessoa e <b>não se perde ao morrer</b>. No colar do Curios, <b>sozinho no slot do peitoral</b> (4 de armadura) ou embutido num peitoral (Nature Infuser); aparece pendurado no peito. Na bancada, o amuleto (ou o peitoral com ele) + <b>qualquer corante</b> muda a <b>cor dos olhos</b> do lobisomem (e da pedra do colar). Com a mão vazia, segure <b>Shift + direito por 2s</b> para virar lobisomem (e de novo para voltar): o corpo se contorce, cresce e termina uivando'),
             ('Transformado', '<b>-50% de dano recebido</b>, <b>+25% de dano</b>, Velocidade I, <b>visão noturna</b>, sobe 1 bloco sem pular, <b>2,4 blocos de altura</b> (agachado passa por buracos de 2), corre de quatro, segura os itens nas garras e tem <b>+1 bloco de alcance</b>, bate com as <b>duas mãos</b> (os golpes alternam; na vez da esquerda vale a arma da segunda mão; mão vazia = garrada de 15) e tem esquiva própria no R. Gasta <b>1 de mana a cada 15s</b>'),
             ('Árvore do Amuleto', 'Clique na <b>Mesa de Maestria</b> com o amuleto na mão (a árvore só abre lá). Sangue Lupino abre 3 ramos: Fúria (Garras Afiadas, Sede de Sangue, Frenesi), Resistência (Pele Grossa, Regeneração Lunar, Pelagem de Ferro) e Caça (Faro: os monstros a 20 blocos brilham através das paredes; Salto do Predador, Fôlego). O <b>Bote</b> (depois das Garras Afiadas) libera a <b>investida</b>: segure o esquerdo com a mão vazia e solte (15 a 40 de dano). Ataques novos: <b>Esmagar</b> (depois do Bote: Shift + esquerdo com a mão vazia, salta bem alto e cai com os punhos, 14 de dano em 4 blocos; corpo a corpo, não gasta mana), <b>Dilacerar</b> (depois da Sede de Sangue: a 3ª garrada seguida sangra, +4 e Murchar II) e <b>Uivo</b> (depois do Faro: direito com a mão vazia, a única habilidade do lobisomem que gasta mana, Força II e Resistência por 20s e os monstros a 14 blocos ficam fracos, lentos e recuam; recarga 45s), que levam à forma <b>Alfa</b> (maior, crina prateada, +15% de dano, +10% de redução, Velocidade II). Usar transformado sobe o nível do amuleto e dá pontos; os nós custam pontos e níveis de XP. Com a forma Alfa, um botão na tela da árvore troca entre a forma <b>Alfa</b> e a <b>normal</b>'),
             ('Recargas na tela', 'Transformado (sobrevivência), ao lado do ícone da rolagem aparecem os ícones do <b>Bote</b>, <b>Esmagar</b> e <b>Uivo</b> com os segundos que faltam'),
             ('Aura de fúria', 'Com adagas em fúria nas mãos ou com o Uivo ativo, o lobisomem fica envolto numa aura de fúria')],
            head=('', 'Como funciona')),
      '<p class="tip">O Lobisomem Alfa agora luta com <b>duas adagas de ferro</b>.</p>']),
    ('magicblocks:iron_spear', 'As <b>Lanças</b> vêm nos mesmos materiais das adagas: <b>madeira</b>, <b>pedra</b>, <b>cobre</b>, <b>ferro</b>, <b>ouro</b>, <b>diamante</b> e <b>netherite</b> (esta na mesa de ferraria, a partir da de diamante). Batem um pouco mais forte e mais devagar que a espada e <b>alcançam 1,5 bloco mais longe</b>. <b>Segurando o direito</b> você recolhe a lança (até 1s) e, ao soltar, dá uma <b>Estocada</b>: avança e fura tudo numa linha de 5 blocos à frente, com até <b>150% do dano</b> (recarga de 2s). Receita: o material no canto de cima à direita e dois gravetos na diagonal.', []),
    ('magicblocks:iron_dagger', 'Existem adagas dos materiais das ferramentas vanilla: <b>madeira</b>, <b>pedra</b>, <b>cobre</b>, <b>ferro</b>, <b>ouro</b>, <b>diamante</b> e <b>netherite</b>. São rápidas e vão nas <b>duas mãos</b> (como as adagas do Leviatã), mas <b>não entram em fúria</b>.',
     [table([('Receita', 'Na bancada, o material na ponta e um graveto no cabo, na diagonal'),
             ('Netherite', 'Mesa de ferraria: adaga de diamante + lingote de netherite + molde de melhoria')], head=('', 'Como fazer'))]),
    ('magicblocks:goblin_spawn_egg', 'Nas <b>savanas</b> e <b>taigas</b> aparecem <b>Aldeias Goblin</b> (geradas como as vilas). Os <b>Goblins</b> têm 1,5 bloco de altura, uma <b>cabeça enorme</b>, olhões vermelhos, orelhas compridas, nariz comprido, presas e avental de couro, e andam em bando. Eles <b>abrem portas</b>, <b>não caem em armadilhas de alçapão</b> e quebram blocos simples no caminho (terra, madeira, tábuas e o que é feito delas, folhas). Podem usar <b>armadura</b> (menos capacete), não ferem os aliados e brigam com os outros <b>monstros</b> (que também atacam goblins, menos os creepers). Soltam moedas de madeira, às vezes uma <b>Orelha de Goblin</b> e uma Sopa de Mana.',
     [table([('Guerreiro', 'Espada; vai na frente e luta corpo a corpo'),
             ('Arqueiro', 'Arco, ou uma <b>zarabatana</b> com dardos de <b>veneno</b>; fica longe'),
             ('Mago', 'Fica longe e ataca (devagar) com um <b>Cajado Ancestral</b> com o bloco de <b>fogo</b>, <b>água</b>, <b>folha</b> ou <b>sculk</b>'),
             ('Ladino', 'Capuz preto e <b>duas adagas</b>: chega perto e <b>gira</b> como a Imperatriz Solar, cortando tudo em volta'),
             ('Ferreiro', 'Mora na <b>casa do ferreiro</b> (toda aldeia tem uma: bigorna, alto-forno, lava e chaminé) e vende armaduras e armas'),
             ('Xamã', 'Mora na <b>casa do xamã</b> (toda aldeia tem uma: telhado de azaleia, caldeirão, poções e ametista). Vende <b>orbes de mana condensadas</b> e os <b>Orbes de Condensação</b> do armazenamento; subindo de nível passa a vender orbes que guardam mais mana e compartimentos maiores (até o 64k e a Estrela de Mana)')], head=('Classe', 'Como luta')),
      '<p>A aldeia tem de <b>5 a 12 casinhas</b> (3 modelos, com <b>tapete no lugar da cama</b>; cada uma com 1 a 3 goblins), caminhos de terra, <b>Árvores de Mana</b> e <b>Árvores Ancestrais</b> (as da muda, que dão maçãs douradas) e <b>plantações de Cogumelo de Mana</b>: canteiros quadrados de grama. O cogumelo <b>brilha</b>, só fica na grama e com o tempo <b>se espalha</b> para um dos 8 lados. <b>3 cogumelos + tigela</b> = <b>Sopa de Mana</b>: devolve <b>6 de mana</b> e <b>4 pernis de fome</b>, se toma rápido e empilha até 16.</p>',
      '<p><b>Bandos goblins</b>: nas savanas e taigas (com ou sem aldeia por perto), <b>de dia e de noite</b>, grupos de <b>3 a 5 goblins</b> aparecem de vez em quando a 24-40 blocos de você, como saqueadores, mas com mais frequência (sempre com um guerreiro, um arqueiro e um mago, e o resto sorteado). Não aparecem perto do Rei Goblin.</p>']),
    ('magicblocks:goblin_king_spawn_egg', 'Toda aldeia tem o <b>Salão do Rei</b>, a casa grande do meio, com trono de ouro e baús. Lá mora o <b>Rei Goblin</b> (chefe, 320 de vida): enorme e bombado, de coroa de ouro, ombreiras e capa, com uma <b>espada pesada</b>. Ele passeia pela aldeia. Cada golpe é <b>marcado em verde no chão</b> antes.',
     [table([('Corte', 'Disco na frente dele: ergue a espada e desce'),
             ('Giro', 'Anel em volta: gira com a espada'),
             ('Salto', 'Disco em você: pula e cai em cima'),
             ('Investida', 'Faixa até você: corre e atropela'),
             ('Combo', 'Três talhos seguidos andando para a frente; o último, de cima, é o mais forte'),
             ('Fenda', 'Faixa até você: crava a espada e uma rachadura corre pelo chão jogando para cima'),
             ('Grito de Guerra', 'Anel em volta (abaixo de 60% da vida): berra, empurra quem está perto e fica mais forte e mais rápido')], head=('Ataque', 'Como funciona')),
      '<p>Transformado em goblin ou com o respeito dos goblins, clique no Rei para abrir a tela de <b>desafio</b>: um duelo só com ele. Vencer o Rei (no desafio ou numa briga normal) dá o <b>respeito dos goblins</b>, e nenhum goblin continua brigando com você.</p>',
      '<p>A briga com o Rei é <b>só dele</b>: enquanto ele luta, os goblins saem de perto e não atacam quem está enfrentando o Rei. Ele não tem barra de vida.</p>',
      '<p class="tip">O Rei <b>não morre</b>: derrotado, ele volta para casa, <b>deita no tapete por 5 minutos</b> e levanta curado. Quando levanta, os goblins que morreram na aldeia <b>voltam</b> (saem do salão), inclusive o ferreiro e o xamã. Na primeira derrota sempre solta a <b>Espada Pesada Goblin</b> (depois, 15%): lenta, muito forte, empurra longe e <b>ocupa as duas mãos</b>: ao empunhar, o item da segunda mão vai para o inventário (sem espaço, a hotbar volta para o slot anterior e aparece "Eu preciso das duas mãos para usar isto"). As habilidades da Árvore da Espada só funcionam com ela <b>transformado em lobisomem</b>. Também espalha moedas de madeira.</p>']),
    ('magicblocks:ork_spawn_egg', 'Nas <b>florestas</b>, <b>planícies</b>, savanas e taigas, <b>de dia e de noite</b>, às vezes aparece um <b>Ork</b> (raro, nunca dois perto): um gigante verde de <b>5 blocos</b> e <b>330 de vida</b>, com presas, calça preta, cinto, botas com tachas e faixas nos pulsos. Ele <b>atravessa as copas quebrando as folhas</b>. Cada golpe é <b>marcado em vermelho</b> antes.',
     [table([('Rugido', 'Disco grande em volta: urra, <b>empurra para longe</b> e deixa lento'),
             ('Pisão', 'Bate o pé e solta uma <b>onda no chão</b> que se espalha: <b>pule</b> por cima dela'),
             ('Esmagada', 'Disco na frente: ergue os braços e esmaga'),
             ('Salto', 'Disco em você: pula e cai em cima')], head=('Ataque', 'Como funciona')),
      '<p>Também tem a <b>Investida</b> (faixa vermelha: dispara de cabeça baixa), a <b>Varrida</b> (leque na frente: gira o machado de lado) e o <b>Pedregulho</b> (disco em você: arranca um pedaço do chão, ergue sobre a cabeça e arremessa em arco).</p>',
      '<p class="tip">Metade deles carrega o <b>Machado do Ork</b>, que solta em <b>5%</b> das vezes: <b>40 de dano</b>, bate 2x mais devagar que um machado de pedra e <b>derruba a árvore inteira</b>. Todo Ork solta de <b>1 a 6 Ossos de Ork</b> (para o ferreiro goblin), couro e ferro.</p>']),
    ('magicblocks:goblin_crown', 'Depois de vencer o Rei, clicar nele abre a tela dele (verde e dourada) com a <b>missão dos Ossos de Ork</b>: ele quer <b>20 Ossos de Ork</b>, que podem ser entregues aos poucos (o botão Desafiar continua lá). Cumprida a missão: os <b>guerreiros</b> passam a lutar com a Espada de Osso de Ork, os <b>ladinos</b> com duas Adagas de Osso de Ork e o <b>ferreiro</b> com o Machado de Ork; você ganha a <b>Coroa do Príncipe Goblin</b> (inquebrável, +2 de armadura); e o <b>Construtor Goblin</b> levanta a casa dele perto do salão, bloco a bloco, com o <b>baú grande</b> que é o depósito da aldeia.',
     [table([('Lenhador', 'Machado na mão: acha árvores de verdade perto da aldeia, derruba tora por tora (de cima para baixo) e replanta a muda'),
             ('Patrulha', 'Faz a ronda em volta da aldeia e caça os monstros que chegam (menos creepers)'),
             ('Mineiro', 'Picareta: desce na <b>Mina</b> e tira pedra e minérios das paredes (carvão, ferro, cobre, ouro, redstone, lápis e, raramente, esmeralda e diamante). Precisa da Mina'),
             ('Colheita', 'Enxada: colhe o que está maduro no <b>Pomar</b>, replanta e apanha maçãs (às vezes uma dourada). Precisa do Pomar'),
             ('Descansar', 'Volta à vida normal, com a arma dele')], head=('Tarefa (com a coroa, clique no goblin)', 'O que faz')),
      '<p>O que os goblins juntam vai para o <b>baú grande do Construtor</b> quando a bolsa enche (16 itens). Morrendo, soltam o que estavam carregando.</p>',
      table([('Mina', '48 pedregulhos, 24 tábuas, 12 tochas, 8 trilhos', 'Buraco de 8x8 com 4 de fundo, borda de tábuas cercada, degraus, escoras, trilhos, tochas e um guindaste com lanterna'),
             ('Pomar', '4 mudas, 16 sementes de trigo, 6 cenouras, 6 batatas, 32 tábuas', '11x11 cercado com porteira: 4 árvores frutíferas floridas, trigo, cenoura, batata e beterraba, trilha em cruz com água no meio, espantalho')],
            head=('Construção', 'Materiais', 'Como é')),
      '<p>O <b>Construtor</b> vende as plantas: na tela dele aparecem os materiais (quanto você tem / quanto pede) e o botão <b>Encomendar</b>. Com a <b>Planta de Construção</b> na mão, a área da obra aparece onde você olha, <b>verde</b> se dá para construir ali e <b>vermelha</b> se não (com o motivo): tem que ser na aldeia, sem água e sem construções no caminho (só terra, pedra e plantas são limpas). Clique direito e o Construtor vai até lá e levanta a obra aos poucos. Cada aldeia tem uma de cada.</p>'
      '<p>As trilhas da aldeia que passam por água viram <b>pontes de tábuas</b> na altura da água.</p>']),
    ('magicblocks:ork_bone_sword', 'Depois de ganhar a <b>confiança do Rei Goblin</b> (vencendo ele), falar com o <b>ferreiro goblin</b> abre a <b>Forja do Ferreiro</b>: abas <b>Armas</b>, <b>Armaduras</b>, <b>Ferramentas</b> e <b>Magia</b>, a peça grande sobre a bigorna (setas ou rodinha do mouse para trocar), a fileira com todas as peças da aba e, à direita, os materiais com quantos você tem. <b>Forjar</b> gasta os materiais do inventário; <b>Trocas</b> abre a loja normal dele.',
     [table([('Adaga de Osso de Ork', '1 couro + 4 Ossos de Ork', '<b>35 de dano</b>. Uma em cada mão entra na <b>Fúria</b> como as adagas da besta, mas <b>sem o dash vermelho</b> no R e gastando <b>1 de mana a mais</b>'),
             ('Espada de Osso de Ork', '1 couro + 5 Ossos de Ork', '<b>45 de dano</b>'),
             ('Katana do Ronin', '3 Metal Solar + 2 Tecidos de Mago + 2 Barras do Vazio + 2 Cristais Abissais + 2 Garras de Leviatã', 'A lâmina dos deuses, a mesma do Ronin: <b>100 de dano</b> e <b>3 encaixes de pedra</b>. Só para quem passou por <b>todas as provações do Ronin</b>'),
             ('Peças de malha', 'Correntes', 'A cota de malha que só os goblins fazem'),
             ('Ferro', 'Lingotes e gravetos', 'Armas, armaduras e ferramentas de ferro, escudo, besta, tesoura e correntes'),
             ('Espelho da Alma Inativo', '8 Fragmentos de Espelho + 1 slime', '<b>Só sai daqui</b> (não tem mais receita na bancada)'),
             ('Bolsa Mágica Melhorada', '5 Tecidos de Mago + 1 Bolsa de Orbes + 2 linhas + 1 ouro', 'Guarda <b>5 orbes</b> (as da bolsa velha passam para a nova)')], head=('Peça', 'Materiais', 'O que é')),
      '<p class="tip">O ferreiro mora na casa do ferreiro de toda aldeia goblin.</p>']),
    ('minecraft:iron_sword', 'A <b>Árvore da Espada</b> vale para <b>qualquer espada</b> (vanilla, do mod ou de outros mods; adagas, luvas, lança e martelo não contam). Clique na <b>Mesa de Maestria</b> segurando uma espada (com a Espada de Manilium com bloco, <b>Shift</b> + clique abre a árvore do bloco). Os pontos vêm de <b>bater</b> e <b>derrotar</b> criaturas com espadas; cada nó custa pontos e níveis de XP. São <b>3 ramos de 4 nós</b> que se juntam no Mestre da Espada.',
     [table([('Fio Afiado', '+5% de dano com espadas (a raiz)'),
             ('Estocada Carregada', '<b>Ativa (carregada)</b>: segure o botão em que ela está equipada: a barra enche embaixo da mira e a lâmina solta faíscas quando está cheia. <b>Solte</b> e você dispara numa estocada que rasga o caminho (1,5x a 3x o dano da espada). Recarga de 3s'),
             ('Saque Rápido', 'A estocada carrega 35% mais rápido'),
             ('Estocada Perfurante', 'A estocada vai mais longe, <b>atravessa todos</b> no caminho, bate 25% mais forte e faz sangrar. Precisa da <b>1ª provação do Ronin</b>'),
             ('Estocada do Vento', 'No fim da estocada sai um <b>corte de vento</b> que segue em frente. Precisa de <b>todas as provações do Ronin</b>'),
             ('Pulo Duplo', 'Passiva: no ar, aperte pular de novo para um segundo pulo (uma vez até tocar o chão). Vale aprendido em qualquer das duas árvores'),
             ('Lâmina Afiada', '+10% de dano com espadas'),
             ('Golpe Crítico', '20% de chance de um golpe causar 1,6x o dano'),
             ('Corte Profundo', 'Os críticos fazem sangrar (Wither II por 3s)'),
             ('Redemoinho', '<b>Ativa (carregada)</b>: segure e solte para girar com a espada esticada, cortando tudo em volta várias vezes (mais carga = mais tempo girando). Recarga de 3,5s'),
             ('Guarda', '-10% de dano recebido segurando uma espada'),
             ('Vampirismo', 'Os golpes de espada curam 8% do dano'),
             ('Firmeza', '60% menos empurrão e mais 5% de redução de dano'),
             ('Contra-Ataque', '<b>Ativa (no clique)</b>: por 0,6s o próximo golpe corpo a corpo de frente é bloqueado e devolvido com 1,5x o dano. Recarga de 2,5s'),
             ('Mestre da Espada', 'Precisa dos 3 finais e de <b>todas as provações do Ronin</b>: +10% de dano e as habilidades recarregam 2x mais rápido'),
             ('Imbuir Mana', '<b>Técnica do Ronin (segurar)</b>: enquanto o botão fica apertado a mana corre pela lâmina (chamas azuis) e os golpes, inclusive a Estocada e o Redemoinho, batem <b>50% mais forte</b>. Gasta 1 de mana ao começar e mais 1 a cada 3s segurando'),
             ('Aparar', '<b>Técnica do Ronin (clique)</b>: como o aparar do Escudo Solar, mas em vez de devolver ele <b>anula</b>: por 1s o próximo golpe, magia ou projétil de frente não causa dano e quem atacou fica <b>atordoado 2s</b> (não consegue atacar nem se mover; estrelas girando sobre a cabeça). Recarga de 3s')], head=('Nó', 'O que faz')),
      '<h4>Habilidades nos botões do mouse</h4><p>Na tela da árvore, à direita, ficam os <b>dois botões do mouse</b> (o desenho do mouse com o botão aceso). Clique no espaço de um botão para trocar a habilidade ativa dele entre as que você já comprou e <b>Sem habilidade</b> (clique esquerdo avança, direito volta). A mesma habilidade não fica nos dois botões. A Estocada começa no botão esquerdo. As habilidades <b>carregadas</b> (Estocada, Redemoinho) disparam ao soltar; as de <b>clique</b> (Contra-Ataque, Aparar) na hora; a de <b>segurar</b> (Imbuir Mana) fica ligada enquanto o botão está apertado. Habilidades corpo a corpo <b>não gastam mana</b>, só o Imbuir. Em sobrevivência, as habilidades equipadas aparecem <b>ao lado do ícone da rolagem</b> com a recarga. Carregando no botão direito, a segunda mão não bate.</p>',
      '<p class="tip">Em terceira pessoa toda espada tem <b>animação de corte</b> cinematográfica, e cada habilidade tem a sua: a estocada (carga e avanço com o corpo inteiro), o Redemoinho (o corpo todo gira com a espada esticada) e o Aparar (lâmina de pé na frente do corpo).</p>']),
    ('magicblocks:iron_dagger', 'A <b>Árvore das Adagas</b> vale para <b>qualquer adaga</b> (de minério, de cristal instável, as da besta, a solar, a de osso de ork e adagas de outros mods). Clique na <b>Mesa de Maestria</b> segurando uma adaga. Os pontos vêm de <b>bater</b> e <b>derrotar</b> criaturas com adagas. São <b>3 ramos de 4 nós</b> que se juntam no Mestre das Lâminas.',
     [table([('Lâminas Ligeiras', '+5% de dano com adagas (a raiz)'),
             ('Giro das Lâminas', '<b>Ativa (carregada)</b>, com <b>uma adaga em cada mão</b>: segure para enrolar o corpo e solte para girar cortando tudo em volta. Recarga de 4s'),
             ('Giro Ligeiro', 'O giro carrega 35% mais rápido'),
             ('Ciclone', 'O giro dura mais, alcança mais longe, bate 15% mais forte e <b>puxa os inimigos</b>'),
             ('Dança das Lâminas', '<b>Ativa (carregada)</b>, uma adaga em cada mão: dispara de 4 a 8 blocos para a frente, <b>intocável</b>, cortando cada inimigo no caminho. Recarga de 4s'),
             ('Fúria da Besta', '<b>Ativa (carregada)</b>, uma das primeiras: com uma <b>adaga de fúria em cada mão</b> (da besta, Celestial, do Caos, Solar ou de Osso de Ork), segure o botão em que ela está equipada por <b>3s</b> e solte para entrar em fúria (Força, Regeneração, aura vermelha e o dash vermelho no R; gasta mana a cada 20s). O atalho antigo (Shift + direito 3s) também só funciona com ela comprada'),
             ('Lâminas Envenenadas', '25% de chance de envenenar (Veneno II por 3s)'),
             ('Apunhalar', '+50% de dano acertando <b>pelas costas</b>'),
             ('Execução', '+60% de dano em alvos com menos de 30% de vida'),
             ('Passo Sombrio', '<b>Ativa (no clique)</b>: aparece nas costas do inimigo na mira (até 14 blocos); o próximo golpe em 3s bate 50% mais forte. Recarga de 6s'),
             ('Pulo Duplo', 'Passiva: no ar, aperte pular de novo para um segundo pulo'),
             ('Esquiva', '10% de chance de desviar de um golpe corpo a corpo segurando uma adaga'),
             ('Passo Cortante', 'Passiva (depois da Esquiva): com uma adaga na mão, a esquiva (R) <b>para a frente</b> vira um passo rápido de 4,5 blocos que corta quem estiver no caminho; para os lados e para trás continua a rolagem'),
             ('Combo', '<b>Técnica do Pantan0 (clique)</b>: a outra habilidade equipada é usada <b>3 vezes seguidas</b>, com 1s entre elas (as carregadas saem cheias); depois 10s de recarga'),
             ('Embalo', 'Cada golpe com adaga dá Velocidade II por 2s'),
             ('Acrobata', 'Quedas contam 6 blocos a menos e tiram metade do dano'),
             ('Fantasma', 'Ao se esquivar, fica invisível por 2s e o próximo golpe bate 50% mais forte'),
             ('Mestre das Lâminas', 'Precisa dos 3 finais: +10% de dano e as habilidades recarregam 2x mais rápido')], head=('Nó', 'O que faz')),
      '<p>As habilidades ativas vão nos <b>botões do mouse</b> do mesmo jeito que na Árvore da Espada (o Giro começa no esquerdo).</p>',
      '<p class="tip">Em terceira pessoa as adagas têm <b>golpes rápidos</b> alternando as mãos (os cortes formam um X), o giro com os braços abertos, a Dança (corpo baixo com as adagas para trás e passadas rápidas) e o Passo Sombrio (as duas adagas cravam juntas de cima).</p>']),
    ('magicblocks:ronin_spawn_egg', 'Nos <b>bosques de cerejeira</b> fica o <b>Dojo do Ronin</b>: um salão japonês aberto sobre um tablado de madeira escura com tatame de bambu, pilares vermelhos, grade baixa em volta (a arena), telhado de telhas escuras em camadas e lanternas. No meio está o <b>Ronin</b>, um chefe maior que o jogador: chapéu de palha, máscara de samurai, ombreiras laqueadas, capa carmesim e a <b>Katana do Ronin</b>, que ele segura com as duas mãos. Durante o desafio os olhos dele brilham em vermelho. Ele <b>não tem barra de vida</b> e, fora de um desafio, <b>nada o machuca</b>. Fale com ele para abrir a tela da <b>provação</b>: os itens pedidos (dá para <b>entregar aos poucos</b>) e o botão <b>Desafiar</b>, que acende quando tudo foi entregue.',
     [table([('1ª provação', 'Não pede nada. <b>1000 de vida</b>: <b>Corte</b> (disco na frente), <b>Sequência</b> (três cortes avançando) e <b>Estocada</b> (faixa até você e dispara em linha reta). Vencer libera a <b>Estocada Perfurante</b>'),
             ('2ª provação', 'Pede <b>10 Orelhas de Goblin</b>. <b>1500 de vida</b> e os mesmos golpes, mas <b>metade deles com mana na espada</b>: marcados em <b>azul</b>, com chamas azuis na lâmina, e batem <b>50% mais forte</b>. Vencer: você escolhe entre dois ícones, <b>Imbuir Mana</b> ou <b>Aparar</b>'),
             ('Última provação', 'Pede <b>5 Ossos de Ork</b>, <b>2 Garras de Leviatã</b>, <b>1 Estrela do Vazio</b> e <b>5 Metal Solar</b>. <b>2000 de vida</b>, <b>todos os golpes com mana</b> e três novos: <b>Corte Relâmpago</b> (um X no chão em volta de você; ele atravessa as duas diagonais num piscar de olhos), <b>Lua Crescente</b> (gira com um anel marcado em volta e solta uma onda de corte pela faixa) e <b>Queda do Céu</b> (salta, paira sobre você com o disco marcado e cai com a katana). Vencer ensina a <b>outra técnica</b>, libera a Estocada do Vento e o Mestre da Espada, dá o <b>Chapéu de Palha do Ronin</b> e manda você atrás de um ferreiro'),
             ('Chapéu de Palha do Ronin', 'O troféu das provações: <b>inquebrável</b>, <b>+5% de dano com espadas</b> (não adagas); como capacete dá <b>+4 de armadura</b>; no slot de cabeça do Curios só o dano')], head=('', 'Como funciona')),
      table([('Teto de dano', 'Ele não recebe mais de <b>20 de dano por golpe</b>, nem refletido'),
             ('Projéteis e magias', 'Em qualquer fase, a espada imbuída de mana <b>devolve</b> para quem lançou'),
             ('Adagas', 'Não ferem o Ronin ("É sério? Você trouxe facas para uma briga de espada?")'),
             ('Escudo', 'Bloquear a <b>Estocada</b> com escudo <b>desativa o escudo</b>'),
             ('Intrometidos', 'Se outro jogador bater nele no meio de um duelo, ele <b>recupera toda a vida</b> e passa a ter <b>3x a vida e o dano</b>, gastando <b>4x</b> as armaduras e escudos'),
             ('Ritmo', 'Ele ataca com calma: pausas longas entre os golpes')], head=('Regra do dojo', '')),
      '<p class="tip">Só quem desafiou consegue machucar o Ronin. Se você morrer, sair de perto (40 blocos) ou mudar de dimensão, o desafio acaba e ele volta ao centro curado (os itens entregues não se perdem). Vencido, ele não morre: volta para o centro do dojo.</p>']),
    ('magicblocks:pantano_spawn_egg', 'No <b>Pântano Abissal</b> (Vazio) às vezes aparece a <b>Arena do Pantan0</b>: um tablado redondo sem paredes, com froglight no centro, anel de ametista com velas roxas, tijolos de lama com musgo, borda de pedra-negra e mangue, postes com lanternas de alma, estandartes roxos e cristais. <b>Nenhum monstro nasce nela nem perto</b>. No meio está o <b>Pantan0</b>, mestre das adagas, com duas <b>Adagas Abissais</b>. Ele <b>só conversa com quem lhe entrega uma sopa de cogumelos</b> (a tela de provação, como a do Ronin). Os golpes dele são sempre <b>avisados em roxo</b>.',
     [table([('1ª provação', '<b>1500 de vida</b>: <b>Investida</b> (faixa), <b>Giro</b> com as adagas (anel em volta) e <b>Salto</b> em direção a você (disco). Vencer ensina o <b>Giro das Lâminas</b>'),
             ('2ª provação', 'Ele invoca <b>4 Golens Fragmentados</b> e fica observando. Eles não soltam nada; se você se afastar da arena eles somem e a provação falha. Derrotar os 4 dá a <b>Sopa Abissal</b>'),
             ('3ª provação', '<b>2000 de vida</b>: <b>Combo</b> (três golpes seguidos, 1s entre eles), Investida, Giro, Salto e, aos <b>50% da vida</b>, a <b>Fúria</b>: volta ao centro, entra em fúria roxa e volta mais rápido e forte. Vencer ensina o <b>Combo</b> e dá <b>6 Barras Abissais</b>'),
             ('Regras', 'Só <b>adagas</b> o ferem ("Eu só acho que 2 é melhor do que um, não?"); no máximo <b>20 de dano por golpe</b>; projéteis e magias voltam; um intrometido no duelo o deixa com 3x a vida e o dano')], head=('', 'Como funciona')),
      table([('Sopa Abissal', 'Parece a sopa de cogumelos: <b>5 usos</b>, cada gole (o tempo da Sopa de Mana) recupera <b>3 corações e 3 de fome</b> e lembra as lutas de HG. Vazia vira o <b>Pote Abissal</b>: na bancada com um <b>cacto</b>, <b>qualquer cogumelo</b> ou <b>semente de cacau</b> volta a ter 5 usos'),
             ('Adaga Abissal', 'A adaga do Pantan0, em 3D: lâmina de obsidiana com o sulco de ametista brilhando, guarda em crescente e gema. <b>80 de dano</b>; uma em cada mão entra na <b>Fúria roxa</b>. Só sai com <b>6 Barras Abissais</b> na diagonal'),
             ('Barra Abissal', 'Da 3ª provação do Pantan0 ou do <b>Minério Abissal</b>: um só, raríssimo, por região de Pântano Abissal, escondido na pedra do Vazio (picareta de diamante)')], head=('Item', 'O que é')),
      '<p class="tip">Com <b>shaders</b> (Oculus/Iris) a borda cósmica do Manilium vira uma galáxia pintada e os olhos brilhantes das criaturas não aparecem mais através das paredes.</p>']),
    ('magicblocks:soul_mirror', 'O <b>Espelho da Alma</b> guarda as almas das criaturas que você derrota e deixa você <b>virar</b> elas. Primeiro peça o <b>Espelho da Alma Inativo</b> ao <b>ferreiro goblin</b> (na forja dele, depois de ganhar a confiança do Rei Goblin): 8 <b>Fragmentos de Espelho das Almas</b> + 1 <b>slime</b>. Depois desperte-o no <b>Altar de Rituais</b> (o inativo no altar + <b>Orbe de Mana</b>, <b>Estrela do Nether</b>, <b>Essência de Mana</b> e um <b>Bloco Verdadeiro</b>). Funciona só de estar no <b>inventário</b> (ou no Curios) e <b>não cai ao morrer</b>.',
     [table([('Almas', 'Com o espelho no inventário, toda criatura que você derrota <b>pela primeira vez</b> tem a alma absorvida (a alma voa até você)'),
             ('Virar (tecla \')', 'Abre a tela de formas: cada alma aparece em miniatura com o custo. Clique para virar a criatura (tamanho, modelo e características); <b>Forma humana</b> volta ao normal'),
             ('Custo de mana', 'Comuns (monstros e animais normais, goblins): <b>1 a cada 25s</b>. Mais fortes (mais de 40 de vida, como o golem de ferro): <b>2 a cada 25s</b>. Chefes até 500 de vida: <b>3 a cada 20s</b>. Mais fortes que isso: <b>4 a cada 15s</b>. Sem mana, volta a ser humano'),
             ('Características', 'Sendo monstro, <b>os monstros não te atacam</b> (a menos que você bata neles; os chefes atacam). Zumbis e esqueletos <b>pegam fogo no sol</b>. Abelhas, morcegos, ghasts, blazes, fantasmas e afins <b>voam</b>. Quem não queima fica imune a fogo; aquáticos respiram na água; aranhas <b>sobem paredes</b>; galinhas caem devagar; cavalos, lobos e coelhos correm mais; coelhos e slimes pulam mais'),
             ('Poderes', 'Segure o <b>botão esquerdo com a mão vazia</b>: creeper <b>explode</b> (segurando 1,5s), enderman <b>teleporta</b>, blaze, ghast, wither e dragão <b>atiram</b>, esqueleto atira flecha, golem de ferro <b>esmaga o chão</b>, bruxa joga poção, evocador chama presas, warden solta a <b>rajada sônica</b>, golem de neve joga bolas de neve')],
            head=('', 'Como funciona')),
      '<p class="tip">A <b>Árvore do Espelho</b> abre clicando na <b>Mesa de Maestria</b> com o espelho na mão. Os pontos vêm das almas novas e do tempo transformado: Elo da Alma (cura e fica invisível ao trocar), Alma Leve e Alma Serena (a mana dura mais), Instinto e Eco (poderes recarregam mais rápido e ficam mais fortes), Vitalidade e Forma Ágil (+2 corações, mais velocidade e voo) e o Mestre das Formas (toda forma gasta 1 de mana a menos).</p>']),
    ('magicblocks:wooden_coin', 'Os goblins <b>negociam</b> em <b>Moedas de Madeira</b> (eles soltam as moedas e também compram coisas de você). Mas só negociam com quem é goblin ou com quem eles <b>respeitam</b>. O Rei Goblin não negocia.',
     [table([('Como goblin', 'Transformado em goblin pelo <b>Espelho da Alma</b>: clique num goblin para abrir a loja dele'),
             ('Duelo', 'Transformado em goblin, <b>Shift + clique</b> num goblin desafia ele para um duelo (os outros não entram). Deixe ele quase sem vida (ele se rende, não morre) e você ganha o <b>respeito dos goblins</b>'),
             ('Respeito', 'Para sempre (mesmo morrendo): os goblins negociam com você sem a forma e <b>só o goblin em que você bater revida</b>'),
             ('Níveis', 'Como os aldeões, <b>todo goblin sobe de nível</b> (1 a 4) conforme você negocia com ele (barra de progresso na loja) e passa a vender coisas melhores')], head=('', 'Como funciona')),
      table([('Guerreiro', 'Espada de ferro, escudo', 'Peças de malha', 'Espada com Afiação II, capacete de ferro', 'Espada de diamante, escudo com Inquebrável III'),
             ('Arqueiro', 'Flechas, arco', 'Flechas de veneno, zarabatana', 'Besta, flechas espectrais', 'Arco com Força III, flechas de dano'),
             ('Mago', 'Sopa e Cogumelos de Mana', 'Essência de Mana, poção de cura', 'Frascos de experiência, regeneração', 'Força II, maçã dourada'),
             ('Ladino', 'Adaga de ferro', 'Adaga de ouro, invisibilidade', 'Pérolas do fim, velocidade', 'Adagas de esmeralda e de diamante'),
             ('Ferreiro', 'Botas e machado de ferro', 'Peitoral e calças de ferro, escudo', 'Peitoral com Proteção II, bigorna', 'Peitoral e picareta de diamante')],
            head=('Classe', 'Nível 1', 'Nível 2', 'Nível 3', 'Nível 4')),
      '<p class="tip">No nível 1 eles também <b>compram</b>: o guerreiro ferro e couro, o arqueiro linha e penas, o mago glowstone e lápis, o ladino pepitas de ouro e olhos de aranha, o ferreiro ferro e carvão, o xamã ossos.</p>']),
    ('magicblocks:goblin_ear', 'No <b>Acampamento</b>, junto do Mestre Andarilho, agora fica o <b>Caçador</b> (chapéu de couro e aljava). Clique nele com <b>Orelhas de Goblin</b> na mão: ele paga <b>2 a 4 Moedas de Prata</b> por orelha. Sem orelhas, ele abre a loja dele (flechas, flechas espectrais, arco com Força, besta com Recarga Rápida, luneta, cenouras douradas e maçã dourada), paga em prata.',
     ['<p class="tip">As orelhas só caem de goblins derrotados por você (45%, mais com Pilhagem).</p>']),
    ('magicblocks:werewolf_glove', 'A <b>Luva de Lobisomem</b> é uma arma rápida que se <b>veste na mão</b>: aparece no braço do jogador (primeira e terceira pessoa), sem precisar do Curios. Vai nas <b>duas mãos</b>: com uma em cada, os golpes alternam como as adagas.',
     ['<p class="tip">Receita na bancada: Garras de Lobisomem na coluna da esquerda e Pele de Lobo nas outras duas, com o meio da direita vazio.</p>']),
    ('magicblocks:chosen_flower', 'A <b>Flor do Escolhido</b> é raríssima e nasce em <b>qualquer floresta</b> (2 blocos de altura, brilha). Quem a pega primeiro é <b>escolhido</b>: ela fica vinculada a você.',
     [table([('Mana de longe', 'Plante-a com um <b>Poço de Mana</b> dentro do quadrado <b>5x5</b> em volta dela (a flor no meio): o poço enche a <b>sua</b> mana de <b>qualquer distância</b>, gastando <b>6x mais energia</b>'),
             ('Carrega a região', 'A flor mantém carregados os chunks em volta (o poço, o Nature Charger e os cabos continuam funcionando sem ninguém perto)'),
             ('O preço', 'Os <b>monstros vêm atrás dela</b> (até 20 blocos) e arrancam as pétalas (20 de vida; se ninguém encostar por 10s, ela se recupera). Se ela <b>morrer</b>, não solta nada e <b>você morre junto</b> (mesmo fora do jogo: morre ao entrar)')],
            head=('', 'Como funciona'))]),
    ('magicblocks:wolf_helmet', 'A <b>Armadura de Lobo</b> é feita de <b>Pele de Lobo</b> (mesmas receitas da armadura de couro). Protege como <b>ferro</b>, o capacete é uma <b>cabeça de lobo</b> com a mandíbula de cima sobre o rosto, e o peitoral, as calças e as botas têm pelagem, patas e garras.',
     [table([('Esquiva', 'Cada peça recarrega a <b>rolagem 3 ticks mais rápido</b> (12 ticks com as 4)'),
             ('Cor', 'Pinte como a armadura de couro: na bancada junto com corantes')], head=('', 'Como funciona'))]),
    ('minecraft:spawner', 'Uma masmorra <b>subterrânea e rara</b> (entre as camadas -30 e 20, em qualquer bioma da Superfície). No centro, um salão com o <b>baú final</b> e um spawner de zumbi ou esqueleto; dele saem 4 corredores com <b>armadilhas de flechas</b> (placas de pressão atravessando o corredor) até 4 salas, uma por elemento. Cada sala tem o seu <b>Guardião</b>: um Espírito Elemental com 40 corações e mais dano, que não sai da sala, e um baú do elemento.',
     [table([('Fogo (norte)', 'Tijolos do Nether, blocos de magma e poços de lava', 'Varas de Blaze, Creme de Magma'),
             ('Água (sul)', 'Prismarinho, lanternas do mar e uma piscina', 'Fragmentos de Prismarinho, às vezes Coração do Mar'),
             ('Gelo (leste)', 'Gelo compactado e azul, buracos de neve fofa', 'Gelo Azul, Gelo Compactado'),
             ('Trovão (oeste)', 'Cobre e para-raios', 'Barras de Cobre, Para-raios')], head=('Sala', 'Como é', 'Baú do elemento')),
      '<p class="tip">Os baús das salas podem ter o <b>Bloco Corrompido</b> do elemento e peças da <b>Armadura Elemental</b> já com o elemento. O baú final tem estilhaços, Diamantes Instáveis, Orbes, diamantes, livros encantados e às vezes um Bloco Corrompido, uma ferramenta instável ou um Peitoral Elemental. Cada Guardião solta 2 ou mais Estilhaços Instáveis e Essência de Mana.</p>']),
    ('magicblocks:lunar_fragment', 'Em uma noite rara (<b>1 em 10</b>, a partir do 4º dia) ou chamada pelo <b>Ritual da Lua Roxa</b>, a lua fica roxa, o céu e a neblina ficam roxos e ninguém consegue dormir. Vêm <b>5 ondas</b> de monstros, uma por minuto, em volta de cada jogador na Superfície: zumbis, esqueletos, bruxas, magos e Espíritos Elementais (brilhando), cada onda maior. Depois da última chega o <b>Arauto da Lua Roxa</b>: uma Sentinela Arcana com 150 corações. Todos os monstros das ondas têm <b>contorno roxo brilhante</b> (dá para ver através das paredes) e não somem sozinhos. Se a meia-noite chegar antes de você vencer, <b>a lua para no meio do céu</b> até todos os monstros roxos e o Arauto caírem (a barra mostra quantos faltam); depois o tempo volta a correr.',
     ['<div class="prints"><figure><img src="img/prints/lua_roxa.jpg" alt="A lua roxa no alto do céu" loading="lazy"><figcaption>A lua roxa no alto do céu</figcaption></figure><figure><img src="img/prints/lua_roxa_monstros.jpg" alt="A noite da Lua Roxa" loading="lazy"><figcaption>A noite da Lua Roxa</figcaption></figure></div>',
      '<p class="tip">Os monstros da Lua Roxa soltam <b>Fragmentos Lunares</b> (35%). O Arauto solta 4 a 6 fragmentos, Diamante Instável e dá 1 ponto de habilidade. A Lua Roxa acaba quando amanhece.</p>']),
    ('minecraft:enchanted_book', 'Aperte <b>K</b> para abrir os <b>Atributos</b>, no estilo de D&amp;D. A cada <b>nível de XP</b> que você <b>alcança pela primeira vez</b> ganha 1 ponto (cada atributo vai até <b>100</b>; gastar níveis encantando não tira pontos). Chefes dão pontos bônus (golem: 2; Sentinela Arcana e Arauto da Lua Roxa: 1) e o Ritual do Conhecimento dá 1. Cada atributo vai de <b>0 a 100</b> e os <b>primeiros pontos rendem mais</b>: com 10 pontos você já tem cerca de 19% do máximo, com 25 quase metade, com 50 três quartos (passe o mouse num atributo para ver o bônus <b>atual</b>). Redistribuir tudo custa 10 níveis de XP. Os pontos não se perdem ao morrer.',
     [table([('Força', '+6 de dano corpo a corpo'), ('Destreza', '+20% de velocidade e +25% de velocidade de ataque; a rolagem recarrega de 2s até 0,75s e fica até 0,9s invencível'),
             ('Constituição', '+10 corações e 40% de resistência a empurrão'),
             ('Inteligência', '+10 de mana máxima e +40% de dano das habilidades dos Blocos Mágicos'),
             ('Sabedoria', 'A mana volta 1,8x mais rápido e -35% de dano mágico/elemental recebido'),
             ('Carisma', '+3 de sorte e 20% de chance de uma habilidade não gastar mana')], head=('Atributo', 'Com 100 pontos')),
      '<div class="prints"><figure><img src="img/prints/atributos.jpg" alt="A tela de Atributos (tecla K)" loading="lazy"><figcaption>A tela de Atributos (tecla K)</figcaption></figure></div>']),
    ('magicblocks:eclipse_shard', 'Em um dia raro (<b>1 em 12</b>, ao meio-dia, a partir do 5º dia) ou chamado pelo <b>Ritual do Eclipse</b>, a lua cobre o sol: o céu escurece, o horizonte fica alaranjado e um <b>disco negro com coroa de fogo</b> toma o lugar do sol por <b>2 minutos</b>. Enquanto dura, <b>Sombras</b> surgem da fumaça em volta de cada jogador na Superfície (2 a 3 a cada 10s, até 8 perto de você).',
     [table([('Sombra', 'Espectro encapuzado de olhos laranja que flutua com uma cauda de fumaça. 12 corações, golpe de 5 que <b>cega por 2s</b>.'),
             ('Só morre perto de luz', 'Sem luz, os golpes <b>atravessam</b> a Sombra. Ela só toma dano com luz de bloco 7+ onde está, se alguém a até 6 blocos segura uma <b>tocha, lanterna ou a Lanterna de Mana</b> (na mão ou no cinto), ou com <b>fogo</b>.'),
             ('Fragmento do Eclipse', 'As Sombras soltam (40%, mais com Pilhagem). Faz a <b>Torre de Cristal</b>.'),
             ('Fim', 'Quando o eclipse acaba, as Sombras se desfazem na luz do sol.')], head=('', 'Como é')),
      '<div class="prints"><figure><img src="img/prints/eclipse_sol.jpg" alt="O sol coberto" loading="lazy"><figcaption>O sol coberto</figcaption></figure><figure><img src="img/prints/eclipse_sombras.jpg" alt="Sombras no eclipse" loading="lazy"><figcaption>Sombras no eclipse</figcaption></figure></div>']),
]

ARMAS.extend([
    ('magicblocks:leviathan_chestplate', 'Feita com as <b>Escamas de Leviatã</b>. Tem um <b>modelo 3D próprio</b>: o capacete é a cabeça do Leviatã (o seu rosto aparece pela boca), o peitoral tem o anel e asas de verdade saindo das costas, as ombreiras têm espinhos e as botas, garras. Cada peça tem <b>2 de armadura a mais que a de netherita</b> e 4 de resistência. <b>Pintura</b>: na Mesa de Ferraria, sem molde, a peça (de Leviatã ou da Besta Celestial) com um <b>corante</b> pinta as escamas cinzas e com um <b>minério</b> (ou gema/barra: diamante, esmeralda, redstone, lápis, ouro, cobre, ametista, quartzo...) pinta as partes roxas; na Celestial elas são uma <b>galáxia animada</b> na cor do minério.',
     ['<div class="pieces">%s</div>' % ''.join(slot('magicblocks:leviathan_' + p) for p in ['helmet', 'chestplate', 'leggings', 'boots']),
      crafting('leviathan_chestplate'),
      table([('Cada peça', 'Corta <b>15% do dano</b> recebido (as 4 juntas deixam só 40%: protege <b>2,5x mais</b>)'),
             ('4 peças', '<b>Nenhum dano do void</b>: nem o void normal nem o ar da dimensão do Vazio machucam'), ('Nadar', 'Cada peça nada <b>35% mais rápido</b> (as 4: 2,4x)')], head=('Vestindo', 'Efeito')),
      '<h4>Armadura Elemental de Leviatã</h4><p>No <b>Nature Infuser</b>, uma peça da <a href="#elemental-chestplate">Armadura Elemental</a> na entrada e uma <b>Escama de Leviatã</b> na alimentação. A peça mantém o <b>elemento e os encantamentos</b>, ganha +2 de armadura, +1,5 de resistência e conta como peça de Leviatã (os 15% por peça e a proteção do void com as 4).</p>',
      infuser('magicblocks:elemental_chestplate', 'magicblocks:leviathan_scale', 'magicblocks:elemental_chestplate')]),
    ('magicblocks:abyssal_chestplate', 'Armadura do Vazio feita na bancada com <b>Cristal Abissal</b> e <b>Fragmento do Vazio</b>. Tem os mesmos números da <b>netherita</b> (não queima na lava). Cada peça tira <b>25%</b> do dano do void e do ar do Vazio (dá para misturar com outras peças que resistem ao void); com <b>4 peças</b>, nenhum dano.',
     ['<div class="pieces">%s</div>' % ''.join(slot('magicblocks:abyssal_' + p) for p in ['helmet', 'chestplate', 'leggings', 'boots']),
      crafting('abyssal_helmet'), crafting('abyssal_chestplate'), crafting('abyssal_leggings'), crafting('abyssal_boots')]),
    ('magicblocks:beast_sword', 'Uma adaga de garra do Leviatã com <b>50 de dano</b>, feita com 2 Garras sobre 1 Escama. Na <b>segunda mão</b>, o botão direito bate exatamente como na principal (dano, encantamentos, crítico), e cada mão tem a <b>própria recarga</b>: dá para alternar direita e esquerda.',
     [crafting('beast_sword'),
      '<h4>Defesa</h4><p>Com duas armas "duas mãos" (uma em cada mão), <b>segure o botão direito</b> (sem shift; um clique rápido continua sendo o golpe da segunda mão): elas se cruzam e bloqueiam como escudo o que vem de frente. As adagas da besta só defendem durante a Fúria.</p><h4>Fúria da Besta</h4><p>Com uma adaga em cada mão (comum, Celestial ou Lâmina do Caos), segure <b>Shift + botão direito</b> por 3 segundos e solte. Enquanto carrega, as adagas se cruzam e um círculo de aura vermelha cresce nos pés.</p>',
      table([('Bônus', '+25% de dano, Regeneração I e +35% de velocidade'),
             ('Custo', '4 de mana ao ativar e mais 4 a cada 20s (renova sozinha enquanto houver mana e as duas adagas)'),
             ('Escudos', 'As adagas desativam escudos como um machado'),
             ('Dash (R)', 'No lugar da rolagem: um dash vermelho que corta quem estiver no caminho (12 de dano e fogo)')], head=('', 'Fúria da Besta'))]),
    ('magicblocks:manilium_beast_sword', 'A Espada da Besta com Manilium: <b>60 de dano</b> e lâmina roxa-escura com galáxia. Feita no <b>Nature Infuser</b> (mantém encantamentos e nome). Durante a Fúria da Besta a galáxia fica vermelha.',
     [infuser('magicblocks:beast_sword', 'magicblocks:manilium_ingot', 'magicblocks:manilium_beast_sword')]),
    ('magicblocks:chaos_blade', 'A lâmina negra-carmesim com galáxia: <b>65 de dano</b> e sobe com Estrelas igual à Espada de Manilium. Feita no <b>Altar de Rituais</b>: a Espada da Besta (comum ou Celestial) no altar e <b>4 Barras de Manilium + 4 Cristais Instáveis</b> nos pedestais. Como são 8 itens, o altar aceita também 4 pedestais nas <b>diagonais</b>, a 2 blocos dele.',
     ['<p class="tip">Funciona com a Fúria da Besta como as outras adagas.</p>',
      '<p class="tip"><b>Skin acorrentada</b>: no Nature Infuser, a Lâmina do Caos com uma <b>Corrente</b> vira a Lâmina do Caos Acorrentada (veios vermelhos incandescentes que viram galáxia vermelha na Fúria).</p>']),
    ('magicblocks:solar_chestplate', 'A armadura que a <b>Guardiã do Sol</b> veste, no estilo das estátuas antigas: elmo espartano com a abertura em T (o seu rosto aparece) e uma <b>crista de chifres em V</b>, asinhas brancas dos lados, ombreiras grandes em camadas com espinhos, peitoral em divisas com o <b>sol</b> no meio, saiote de placas e grevas pontudas. As placas são de aço escuro, com <b>detalhes brancos</b> e <b>pontas douradas</b>. Feita na <b>Mesa de Ferraria</b>: o <b>Molde de Melhoria do Sol</b>, uma peça da <a href="#abyssal-chestplate">Armadura Abissal</a> e uma <b>Barra de Metal Solar</b> (mantém os encantamentos).',
     ['<div class="pieces">%s</div>' % ''.join(slot('magicblocks:solar_' + p) for p in ['helmet', 'chestplate', 'leggings', 'boots']),
      crafting('solar_upgrade_smithing_template'),
      smithing3('magicblocks:solar_upgrade_smithing_template', 'magicblocks:abyssal_chestplate', 'magicblocks:sunsteel_ingot', 'magicblocks:solar_chestplate'),
      table([('Cada peça', 'A proteção da Armadura da Besta <b>+2</b> e corta <b>19% do dano</b>; quem bate em você <b>pega fogo</b>'),
             ('4 peças', '<b>Imune a fogo</b>, ao <b>void</b> e ao ar do Vazio; a esquiva (R) vira o <b>dash amarelo</b> da Guardiã, que corta quem estiver no caminho')], head=('Vestindo', 'Efeito')),
      '<p class="tip"><b>Pintura</b> (Mesa de Ferraria, sem molde): um <b>corante</b> tinge as placas de aço e um <b>minério</b> (ou gema/barra: diamante, esmeralda, redstone, lápis, ametista...) pinta as <b>pontas douradas</b>. A Barra de Metal Solar volta para o dourado.</p>']),
    ('magicblocks:solar_dagger', 'Adaga de <b>Metal Solar</b> com <b>60 de dano</b> que <b>bota fogo</b> em quem acerta. Como as adagas da Besta, é <b>duas mãos</b> (na segunda mão o botão direito golpeia) e, com uma em cada mão, <b>Shift + segurar o direito</b> por 3s entra na <b>Fúria</b>, só que <b>amarela</b>: aura, onda e dash amarelos.',
     [crafting('solar_dagger'),
      '<p class="tip">As partes douradas das adagas, da lança, do escudo e das espadas também pintam com minério na Mesa de Ferraria.</p>']),
    ('magicblocks:solar_spear', 'Lança de <b>Metal Solar</b>: <b>65 de dano</b>, alcance <b>1,5 bloco maior</b> e bota fogo. <b>Segure o botão direito</b> para carregar o <b>arremesso de luz</b> (o mesmo da Guardiã): um círculo amarelo mostra onde vai cair (cresce com a carga, até 48 blocos) e, ao soltar, a lança de luz explode em área com fogo (até 38 de dano; 3 de mana).',
     [crafting('solar_spear')]),
    ('magicblocks:solar_shield', 'Escudo redondo com o sol no meio. Defende como um escudo comum e, <b>enquanto defende</b>, <b>projéteis</b> (flechas, bolas de fogo...) e <b>magias</b> que vêm de frente <b>voltam para quem atirou</b>. <b>Defendendo, aperte o botão esquerdo para aparar</b>: no próximo <b>1 segundo</b> um golpe corpo a corpo volta inteiro no atacante (e bota fogo). Aparar gasta <b>1 de mana</b> e desativa o escudo por <b>3 segundos</b>.',
     [note('<b>Altar de Rituais</b>: um escudo comum no altar, <b>4 Barras de Metal Solar</b> nos pedestais normais e <b>4 Barras do Vazio</b> nas diagonais. Veja a aba <a href="fabricacao.html#solar-shield">Fabricação</a>.')]),
    ('magicblocks:solar_sword', 'Espada de <b>Metal Solar</b> com <b>70 de dano</b> que bota fogo. Como a Espada de Manilium, guarda um <b>Bloco Mágico</b> (no Nature Infuser) e usa as habilidades dele.',
     [crafting('solar_sword'), infuser('magicblocks:solar_sword', 'magicblocks:fire_block', 'magicblocks:solar_sword')]),
    ('magicblocks:radiant_sword', 'A Espada de Metal Solar abençoada pelas mariposas: igual a ela (70 de dano, fogo, guarda um Bloco Mágico), mas cada golpe tem <b>20% de chance</b> de invocar uma <b>Mariposa Radiante</b> que voa até o alvo e morde (<b>2 corações</b> por mordida). No máximo <b>10 mariposas</b> por jogador; cada uma dura 30 segundos.',
     [note('<b>Altar de Rituais</b>: a Espada de Metal Solar no altar, <b>2 Almas Radiantes</b> e <b>2 Asas de Mariposa</b> nos pedestais. Mantém o bloco guardado, a pintura e os encantamentos.')]),
    ('magicblocks:molten_manilium_bucket', 'Com o <b>Tinkers\' Construct</b> instalado, o Manilium vira material de ferramentas, armaduras e escudo. Ele derrete na fornalha virando <b>Manilium Derretido</b>, um líquido com uma <b>galáxia animada</b>. Derrete a <b>950°</b>, então a fornalha com lava comum já funciona. Escamas (45 mb) e Garras (90 mb) de Leviatã também derretem no mesmo líquido, e o novo material <b>Leviatã</b> deixa as espadas do Tinkers "duas mãos" e com a Fúria da Besta. O líquido machuca como o void (sem fogo) e não queima itens. Com o <b>Silent Gear</b> instalado, Manilium e Barra do Vazio viram materiais com encantabilidade alta.',
     [table([('Ferramentas (Tinkers)', 'Nível netherita, Enderference e Experienced'),
             ('Armaduras (Tinkers)', 'Proteção Mágica'),
             ('Manilium (Silent Gear)', 'Stellar, Renew e Magnetic'),
             ('Barra do Vazio (Silent Gear)', 'Void Ward, Hard e Adamant'), ('Escama de Leviatã (Silent Gear)', 'Besta (espadas, adagas, facas e katanas ficam duas mãos e entram na Fúria) e Light'), ('Cristal Abissal (Silent Gear)', 'Rasgo do Vazio (Wither)'), ('Cristal Instável (Silent Gear)', 'Surto de Mana (chance de devolver mana a cada golpe)')], head=('Material', 'Traços')),
      '<p class="tip">Os itens do próprio Magic &amp; Blocks continuam iguais e encantáveis. Sem esses mods instalados nada disso aparece.</p>']),
])

VAZIO = [
    ('magicblocks:gray_grass', 'Uma dimensão de <b>ilhas flutuantes</b> cinzentas embaixo do mundo. Só se entra pelo <b>void do Overworld</b>: quem cair e passar da <b>camada -100</b> vai para lá (antes do dano do void normal, ninguém morre no caminho) (o void do Nether, do End e do próprio Vazio não leva). Ao chegar aparece o <b>Pedestal do Retorno</b>, inquebrável, com um portal que leva ao seu ponto de spawn. O céu é escuro e cheio de buracos negros, e lá é bem mais fácil achar Orbes de Mana.',
     [table([('Planícies do Vazio', 'Ilhas enormes e inteiras'), ('Abismos do Vazio', 'As mesmas planícies cortadas por ravinas até o fundo'),
             ('Ilhas do Vazio', 'Várias ilhas separadas'), ('Planícies de Luz', 'Douradas e iluminadas: árvores e arbustos dourados, Gira-Sóis, mariposas brilhantes, o raro Minério de Metal do Sol e o Templo Solar'), ('Pântano Abissal', 'Floresta de mangues com raízes sobre lama funda, lagos roxos com algas e vitórias-régias, manchas de sculk, carpete de musgo, ametistas, luzes perolizadas e líquen brilhante; Lesmas Estelares e, raramente, o Colosso Fraturado')], head=('Bioma', 'Como é')),
      '<p class="tip">No céu de todos os biomas do Vazio podem aparecer <b>Ruínas Flutuantes</b>: ilhotas de pedra com pilares quebrados, ligadas por correntes, com um baú de tesouros na do meio.</p>',
      '<h4>O ar do Vazio</h4>',
      table([('Sem proteção', '<b>25% da sua vida</b> a cada 20 segundos (ignora armadura)'),
             ('Cada peça que resiste ao void (Besta, Besta Celestial, Abissal, Metal Solar ou Elemental de Void; dá para misturar)', 'Tira <b>25%</b> desse dano e do dano do void normal'),
             ('4 peças (o Bloco de Void na mão vale 2)', 'Nenhum dano'),
             ('Camadas -20 a -50 (Abismo Verdadeiro)', 'Dano pesado, Fraqueza e Escuridão; nada protege. Só a Âncora Abissal te puxa de volta'),
             ('Abaixo da camada -50', 'O buraco negro vermelho gigante te engole: morte, como no void normal')], head=('Situação', 'Dano'))]),
    ('magicblocks:void_mana_ore', 'Os minérios das ilhas do Vazio.',
     [table([('Minério de Mana do Vazio', 'O mais comum', '1 a 2 Orbes de Mana (Fortuna aumenta)'),
             ('Minério de Vazio', 'Picareta de ferro', '1 Pepita do Vazio (com Fortuna, no máximo 2)'),
             ('Minério de Cristal Abissal', 'Picareta de diamante', 'Cristal Abissal'),
             ('Minério de Vazio Profundo', 'Raro e sempre sozinho, picareta de diamante', '1 Pepita do Vazio (com Fortuna, no máximo 2)')], head=('Minério', 'Como', 'Solta'))]),
    ('magicblocks:void_shard', 'Sai de <b>9 Pepitas do Vazio</b> (que caem dos Minérios de Vazio) e aparece no baú da Forja. 4 fragmentos viram 1 Essência do Void. Na <b>Fornalha Natural</b>, depois de <b>120 segundos</b>, vira uma <b>Barra do Vazio</b> (a fornalha comum não aceita; coloque com o mouse ou por funil).',
     [crafting('void_shard_from_nuggets'), crafting('void_essence_from_shards')]),
    ('magicblocks:void_bar', 'Feita na <b>Fornalha Natural</b> com um Fragmento do Vazio (120 segundos). Também cai do Leviatã. É material do Silent Gear.',
     [note('Fragmento do Vazio na Fornalha Natural (120s) ou drop do Leviatã.')]),
    ('magicblocks:void_star', 'No <b>Nature Infuser</b>: Estrela de Mana Despertada + Barra do Vazio. Depois da Despertada, cada Estrela do Vazio dá <b>+1</b> na armadura de Manilium (até <b>+15</b>) ou na espada (até <b>+150</b>). Jogada no buraco da <a href="#void-leviathan-spawn-egg">Toca do Abismo</a>, chama o Leviatã.',
     [infuser('magicblocks:awakened_mana_star', 'magicblocks:void_bar', 'magicblocks:void_star')]),
    ('magicblocks:abyss_rock', 'A "madeira" do Vazio: formações de pedra tortas espalhadas pelas ilhas, com um <b>Núcleo do Abismo</b> escondido na base. Enquanto o núcleo existir, a formação devolve <b>1 bloco a cada 30 segundos</b>. Quebrando o núcleo (picareta de ferro) ela para de crescer, e o núcleo faz a <b>Lanterna do Abismo</b>: um lampião com um mini buraco negro girando dentro (luz 15).',
     [crafting('abyss_lantern')]),
    ('magicblocks:abyssal_anchor', 'Se você cair no <b>Abismo Verdadeiro</b> (camadas -20 a -50 do Vazio), ela te puxa de volta ao último chão firme e se quebra.',
     [crafting('abyssal_anchor')]),
    ('magicblocks:void_jellyfish_spawn_egg', 'As criaturas do Vazio. As do Overworld não nascem lá.',
     [table([('Água-viva do Vazio', 'Passiva: flutua em pulsos e brilha', 'Gel do Vazio (comida: Queda Lenta por 30s)'),
             ('Mariposa Cinzenta', 'Passiva: voa até o bloco iluminado mais perto e fica rodopiando', 'Pó de Mariposa (poção estranha + pó = Visão Noturna)'),
             ('Sombra Errante', 'Agressiva: some e reaparece nas suas costas', '—'),
             ('Devorador', 'Agressivo: boca flutuante que cospe mini buracos negros', '15% de chance de Orbe de Mana')], head=('Criatura', 'Comportamento', 'Solta'))]),
    ('magicblocks:forge_bench', '<b>A Forja</b> é uma estrutura rara do Vazio (no mínimo uns 2500 blocos uma da outra): muralha redonda de pedra negra com contrafortes de Pedra do Abismo, telhado cônico, a fornalha grande com chaminé, bigornas, altos-fornos e um baú com loot. No centro fica a <b>Bancada da Forja</b> (3x1), que ainda vai ser usada para forjar uma super espada.',
     ['<p class="tip">Para gerar uma onde você está (operador): <code>/magicblocks structure forge</code>.</p>']),
    ('magicblocks:void_leviathan_spawn_egg', 'A <b>Toca do Abismo</b> é uma arena redonda do Vazio com um buraco muito fundo no meio. Jogue uma <b>Estrela do Vazio</b> no buraco: o <b>Leviatã do Vazio</b>, um dragão-serpente no estilo Rayquaza, sai em espiral e um pedestal com o <b>Cristal do Vazio</b> sobe no meio. Todos os ataques mostram antes onde vão acertar.',
     [table([('Fase 1', 'Barra de 5 pontos. Golpes não fazem nada: faça o <b>laser</b> dele acertar o cristal (o cristal devolve uma onda que tira 1 ponto). Com 3 pontos ele se enfurece e ataca 35% mais rápido. O laser vem a cada 4 ataques.'),
             ('Transição', 'Ele destrói o cristal e empurra todo mundo para a beira.'),
             ('Fase 2', '1500 de vida. Ele fica enrolado no meio da arena e o buraco é tapado.')], head=('', 'Como funciona')),
      table([('Meteoros', '1 e 2', 'Círculos vermelhos no chão'), ('Buraco negro', '1', 'Puxa a arena inteira e arranca pedras da borda'),
             ('Metralhadora', '1', 'Mini buracos negros saindo da cabeça'), ('Laser', '1', 'Carrega 5s; acertar o cristal é o objetivo'),
             ('Mergulho', '1 e 2', 'Sobe em cima de você e desce com uma onda de choque'), ('Bote', '1 e 2', 'Avança rápido e morde'),
             ('Rugido', '1 e 2', 'Empurra todo mundo e deixa lento'), ('Investida', '2', 'Corre na faixa vermelha, seguindo você até pouco antes'),
             ('Laser varrendo', '2', 'Sobe devagar de baixo para cima'), ('Lasers do céu', '2', 'Caem nos círculos roxos'),
             ('Nova', '2', 'Anéis de tiros para todos os lados')], head=('Ataque', 'Fase', 'Como é')),
      '<p class="tip">O corpo inteiro pode ser acertado (50% do dano; a cabeça leva 100%). <b>Magias</b>, projéteis e explosões dão <b>50% a mais</b>, e nenhum golpe passa de <b>100 de dano</b>. Se a arena ficar vazia por 1 minuto ele volta para o buraco. Comandos de operador: <code>/magicblocks structure den</code> gera uma Toca e <code>/magicblocks leviathan</code> chama o Leviatã na Toca mais perto.</p>']),
    ('magicblocks:leviathan_scale', 'O Leviatã solta <b>12 a 28 Escamas</b>, <b>2 a 8 Garras</b>, o <b>Coração do Leviatã</b> (um bloquinho rosa que pulsa e brilha), Cristais Abissais, sucata de netherita, 1 Orbe de Mana, Essência do Void e Barras do Vazio. As escamas fazem a <a href="armas-e-armaduras.html#leviathan-chestplate">Armadura de Leviatã</a> e as garras, a <a href="armas-e-armaduras.html#beast-sword">Espada da Besta</a>.',
     ['<div class="pieces">%s</div>' % ''.join(slot(i) for i in ['magicblocks:leviathan_scale', 'magicblocks:leviathan_claw', 'magicblocks:leviathan_heart']),
      '<p class="tip">Uma <b>Garra</b> no Nature Infuser com a Espada de Manilium deixa a espada <b>"duas mãos"</b>: na segunda mão, o botão direito bate como na principal.</p>']),
    ('magicblocks:fractured_colossus_spawn_egg', 'O <b>Colosso Fraturado</b> é um mini-chefe raro das Planícies e do Pântano Abissal: um golem de pedra abissal rachado, com cristais roxos brilhando nas fendas. <b>Todo ataque é avisado antes</b>.',
     [table([('Pancada', 'Ergue os braços e um <b>círculo vermelho</b> aparece no chão onde vai cair (1,5s). Quem estiver dentro leva 15 de dano e voa'),
             ('Lança de Cristal', 'Uma <b>linha vermelha</b> mostra o caminho (1,25s) e um feixe de cristal corta a linha (11 de dano)'),
             ('Erupção de Cristais', '<b>5 círculos roxos</b> aparecem em volta de você (1,5s) e espinhos de cristal sobem de cada um (10 de dano)'), ('Investida', 'Uma <b>faixa vermelha</b> no chão mostra o caminho (1,25s) e ele corre por ela atropelando quem estiver na frente (14 de dano)'), ('Fratura', 'Com 2/3 e 1/3 da vida ele se parte e solta <b>2 Fragmentos</b> (pequenos, só dão a pancada)')], head=('Ataque', 'Como é')),
      '<p>Solta o <b>Núcleo Fraturado</b>, 2 a 5 Cristais Abissais e 1 a 3 Essências do Void (nunca Barra do Vazio nem Orbe de Mana). O núcleo faz o <b>Martelo Fraturado</b>: a cada 1,5s o golpe faz um tremor que joga os monstros em volta para cima.</p>',
      crafting('fractured_hammer')]),
    ('magicblocks:star_slug_spawn_egg', 'A <b>Lesma Estelar</b> é passiva e bem lenta, com estrelinhas piscando dentro do corpo. Por onde passa deixa um <b>Rastro Estelar</b> brilhante que some sozinho depois de uns 15 segundos. Vive nas Planícies de Luz e no Pântano Abissal e solta <b>Gosma Estelar</b> (1 gosma = 2 Bolsas de Tinta Brilhante).', []),
    ('magicblocks:sunturn', 'O <b>Gira-Sol</b> nasce nas Planícies de Luz: a flor vira a cabeça para o jogador mais perto e dá <b>Visão Noturna</b> a quem estiver a até 6 blocos. Brilha e pode ser replantado em grama, terra ou Grama Luminosa.', []),
    ('magicblocks:golden_door', 'A <b>Madeira Dourada</b> das árvores das Planícies de Luz (brilha de leve): tábuas, escadas, laje, cerca, portão, porta, alçapão, botão, placa de pressão, madeira e as versões descascadas (machado no tronco).', []),
    ('magicblocks:solar_empress_spawn_egg', 'O <b>Templo Solar</b> aparece (raro) nas <b>Planícies de Luz</b>: uma plataforma redonda de quartzo com raios de ouro e 8 colunas. Acima do meio flutua o <b>Núcleo Solar</b>, um buraco negro amarelo cujo centro é um bloco de pedra luminosa. Ponha <b>Asas de Mariposa</b> nos pedestais das pontas e uma <b>Alma Radiante</b> no do meio: o templo se desfaz e vira uma <b>arena de 9 ilhas</b> sobre o void, o buraco negro reage e nasce a <b>Guardiã do Sol</b>: uma guerreira toda de <b>Armadura de Metal Solar</b>, com asas de luz e um sol inteiro atrás das costas.',
     ['<p>Ela tem <b>3 fases de 1500 de vida</b>, numa <b>ordem sorteada</b>. Cada fase é uma arma; na troca ela joga a arma anterior fora e pega a nova. Todo ataque é <b>avisado em amarelo</b> no chão antes (círculos e faixas com borda escura).</p>',
      table([('Golpes', 'De perto, uma adaga de cada vez (faixa amarela na frente dela)'),
             ('Giro', 'Um disco amarelo em volta dela; depois gira com as adagas perseguindo você entre as ilhas'),
             ('Raios do céu', 'Levanta a mão direita: <b>círculos amarelos</b> em você e em volta; depois caem raios de luz'),
             ('Dash entre ilhas', 'Uma <b>faixa amarela</b> mostra o caminho e ela corta até a sua ilha (nunca cai no void)'),
             ('Fúria (metade da vida)', 'Vai para o centro, carrega e solta uma onda; fica com a <b>aura amarela</b>, mais rápida e mais forte')],
            head=('Adagas Solares', 'Como é')),
      table([('Voo', 'Voa em volta da arena sempre olhando para você. A cada <b>3 ataques</b> desce ao centro para <b>descansar</b> (leva 50% a mais de dano)'),
             ('Investida', 'Faixa amarela e um círculo onde vai cair: ela sobe e desce em cima de você'),
             ('Lança arremessada', 'Ergue a lança; um <b>círculo amarelo grande</b> segue você e trava; a lança cai e explode em área com fogo'),
             ('Raios do céu', 'A mesma chuva de raios, espalhada pela arena (3 ondas)')], head=('Lança', 'Como é')),
      table([('Escudo', 'Levanta o escudo na frente do corpo e uma <b>cúpula dourada de hexágonos</b> aparece em volta dela (com um som de sino): <b>não bata!</b> Quem bate leva de volta o mesmo dano; projéteis são bloqueados (magias passam)'),
             ('Corte de luz', 'Faixa amarela comprida no chão; um corte de luz corre por ela'),
             ('Raios do céu', 'A mesma chuva de raios (3 ondas)')], head=('Espada e Escudo', 'Como é')),
      '<p>Golpes <b>físicos</b> (espada, machado, flecha, tridente) tiram no máximo <b>10</b>; <b>magias</b> (cajados, Blocos Mágicos...) tiram o dano normal. Os golpes dela <b>botam fogo</b>.</p>',
      '<p>Ao morrer ela é <b>sugada para o buraco negro</b> do Núcleo Solar, gira, encolhe e <b>explode</b>, soltando o <b>Coração da Luz</b>, 10 a 20 barras e 2 a 4 blocos de <b>ouro</b> e 3 a 5 <b>Minérios de Metal do Sol</b>. Quando ela nasce os pedestais somem; depois da luta eles voltam na ilha do meio e dá para chamá-la de novo.</p>',
      '<div class="pieces">%s</div>' % ''.join(slot(i) for i in ['magicblocks:moth_wing', 'magicblocks:radiant_soul', 'magicblocks:moth_wing', 'magicblocks:light_heart']),
      '<p class="tip">Para gerar um templo onde você está (operador): <code>/magicblocks structure solar</code>.</p>']),
    ('magicblocks:radiant_soul', 'A <b>Alma Radiante</b> cai das <b>Mariposas</b> (cinzenta e brilhante) com <b>1% de chance</b> quando um jogador as mata. Vai no pedestal do meio do Templo Solar.', []),
    ('magicblocks:sunsteel_ore', 'O <b>Minério de Metal do Sol</b> só aparece nas <b>Planícies de Luz</b>, dentro da pedra do vazio, e é bem raro (picareta de diamante). A Guardiã do Sol também solta. Na <b>fornalha</b> (ou no alto-forno) vira a <b>Barra de Metal Solar</b>.', []),
]


MAGICOS.extend([
    ('magicblocks:sculk_block', 'O <b>Bloco de Sculk Roxo</b>: no <b>Nature Infuser</b>, o Bloco de Sculk na entrada e uma <b>Vitória-régia</b> na alimentação. Funciona igual, mas tudo fica <b>roxo</b>: o bloco (que agora usa <b>óculos escuros</b>), o <b>Estrondo Sônico</b> e o <b>Warden aliado</b> (pele e luzes roxas, e o estrondo dele também).',
     [infuser('magicblocks:sculk_block', 'minecraft:lily_pad', 'magicblocks:sculk_block')]),
])

# ---- entradas 1.0.105 ----
ARMAS.extend([
    ('magicblocks:gem_bench', 'Joias encaixáveis: armas, cajados e a Espada de Manilium têm <b>2 encaixes</b>, cada peça de armadura <b>1</b> e a Manopla Solar <b>5</b>. Na <b>Bancada de Joias</b>, coloque o item no slot da esquerda e as joias nos encaixes da direita (tirar a joia devolve ela). As joias são feitas no <b>Nature Infuser</b>: um <b>Diamante</b> na entrada e o catalisador na alimentação.',
     [crafting('gem_bench'),
      table([('Rubi', 'Pó de Blaze', '+1 a 8% de dano e o alvo pega fogo'),
             ('Safira', 'Gelo Compactado', 'O alvo fica lento por 0,5 a 3s'),
             ('Topázio', 'Barra de Cobre', '4 a 15% de chance de um choque (+5 de dano)'),
             ('Ônix', 'Barra do Vazio', '-1 a 8% de dano recebido (até 40% somando tudo)'),
             ('Jade', 'Maçã Dourada', '+1 a 8 de vida máxima'),
             ('Ametista', 'Orbe de Mana', '+1 a 4 de mana máxima'),
             ('Pedra Solar', 'Barra de Metal Solar', '+2 a 10% de velocidade'),
             ('Opala', 'Membrana de Phantom', '-4 a 16% de recarga da esquiva')], head=('Joia', 'Catalisador', 'Efeito')),
      note('Cada joia <b>sorteia o valor</b> quando é pega (em passos de 0,5; quanto maior, mais rara). Na <b>Fornalha de Herfestus</b> (uma em cada entrada), duas joias iguais com o <b>mesmo valor</b> viram uma com <b>+0,5</b>; é o único jeito de subir o valor.')]),
    ('magicblocks:solar_gauntlet', 'A <b>Manopla Solar</b>, de Metal Solar com o Coração da Luz, tem <b>5 encaixes</b> e aparece <b>vestida na mão</b> do jogador, com as joias nos nós dos dedos e a grande nas costas da mão, em primeira e terceira pessoa. Vai no slot de <b>mãos</b> do Curios, ou é só <b>segurar</b> (em qualquer mão) que ela se veste no braço. Os efeitos das joias dela <b>valem o tempo todo</b>; <b>sem o Curios instalado</b>, valem só de ela estar no <b>inventário</b>. Com <b>5 joias diferentes</b> vira o <b>Poder Infinito</b>: tudo vale 1,5x e as joias pulsam. Segurada, o soco com ela dá <b>4 de dano</b>; vestida no Curios (ou na segunda mão), o soco de mão vazia bate +6.',
     [crafting('solar_gauntlet')]),
    ('magicblocks:solar_wings', 'As <b>Asas Solares</b> são as asas de luz da Guardiã do Sol. Vão no slot do peito e <b>planam igual à elytra</b>, sem gastar durabilidade e <b>sem precisar de foguetes</b>: voando, aperte <b>R</b> para ganhar embalo (<b>1 de mana</b>). Só aparecem no jogador quando ele começa a voar: abrem, batem devagar (a onda corre da base até a ponta) e dobram um pouco a cada batida.',
     [note('<b>Altar de Rituais</b>: uma <b>Elytra</b> no altar, <b>2 Asas de Mariposa</b>, <b>2 Asas Brilhantes</b> e <b>2 Barras de Metal Solar</b> nos pedestais (use também os das diagonais). A Asa de Mariposa cai das Mariposas e a Asa Brilhante das Mariposas Brilhantes (3% cada).')]),
])

RECURSOS.extend([
    ('magicblocks:soul_pearl', 'Com o mod <b>Corpse</b>: use a <b>Pérola da Alma</b> para puxar o seu <b>corpo</b> (com tudo o que estava com você) do lugar da última morte até você, mesmo de outra dimensão ou do <b>fundo do Vazio</b>. Ela só é gasta se achar o corpo.',
     [crafting('soul_pearl')]),
])

CRIATURAS.extend([
    ('magicblocks:mimic_spawn_egg', 'O <b>Mímico</b> anda pela Superfície <b>disfarçado de qualquer criatura do mod</b> (pacífica ou não), passeando devagar como ela. Se você chegar a <b>4 blocos</b> ou ficar <b>olhando para ele</b>, o disfarce treme, incha e estoura num <b>monstro de espelho de 2,5 blocos</b>: corpo de vidro escuro, um espelho rachado no peito que se abre como uma <b>boca vertical cheia de dentes</b>, seis olhos acesos e braços com <b>lâminas de vidro</b>. Se apanhar disfarçado, se revela na hora (e o primeiro golpe pega pela metade).',
     [table([('Retalho', 'Um <b>disco prateado</b> na frente dele: cruza as lâminas no alto e corta em X'),
             ('Salto', 'Um disco prateado em você: agacha, pula e cai espalhando cacos'),
             ('Reflexo', 'Uma <b>faixa prateada</b> até você: desliza como um reflexo, corta e <b>cega</b>')], head=('Ataque', 'Como é')),
      '<p class="tip">80 de vida. Solta 1 a 3 <b>Fragmentos de Espelho das Almas</b>.</p>']),
])

VAZIO.extend([
    ('magicblocks:ember_heart', 'A <b>Forja Primordial</b> é uma dimensão de planícies. Para abrir: vá até <b>A Forja</b> do Vazio e jogue um <b>Coração da Luz</b> na fornalha de lava (o 3x3 de lava): a lava vira o <b>Portal da Forja</b>. Do outro lado você chega no chão, ao lado do portal de volta (ele te leva de volta para perto da fornalha). É uma <b>grande planície de Grama Vermelha</b>, sempre de dia, com o <b>céu azul</b> como o do Overworld (com nuvens), menos o sol: no lugar dele está um <b>sol gigante em colapso</b> (coroa, ondas de choque e rachaduras escuras).',
     [table([('Planícies Vermelhas', 'Grama Vermelha e raízes carmesim, com árvores de Madeira Densa espalhadas'),
             ('Bosque Denso', 'Muitas árvores de Madeira Densa juntas')], head=('Bioma', 'Como é')),
      '<p>Por baixo da grama fica a <b>Pedra da Forja</b>, dura como <b>obsidiana</b> (só sai com picareta de diamante). Ela é <b>rica em minérios</b> (veios de <b>qualquer minério</b>, de todos os mods instalados, e o <b>Minério de Coração de Brasa</b>), mas ainda tem bem mais pedra do que minério. O <b>Coração de Brasa</b> é brasa viva: queima <b>40 itens</b> numa fornalha.</p>']),
    ('magicblocks:dwarf_spawn_egg', 'Na Forja vivem os <b>Anões</b>: baixinhos, barbudos, de capacete de ferro e com um <b>machado de pedra</b>. São <b>neutros</b>, como os piglins zumbis: só brigam com quem bate neles, e aí os anões em volta entram junto. Os golpes são <b>marcados no chão</b> antes, como os dos chefes.',
     [table([('Machadada', 'Disco na frente dele: ergue o machado e desce'),
             ('Salto', 'Disco em você: agacha, pula e cai com o machado, jogando para cima')], head=('Ataque', 'Como funciona')),
      '<p class="tip">Os anões soltam <b>ferro</b> e <b>pão</b> (e às vezes o machado).</p>']),
    ('magicblocks:dense_log', 'As árvores da Forja são de <b>Madeira Densa</b>, uma madeira escura nova. O tronco é pesado: demora <b>o dobro</b> de um tronco normal para quebrar, mas cada um vira <b>8 tábuas</b>. Tem todas as variantes: tábuas, escadas, laje, cerca, portão, porta, alçapão, botão, placa de pressão, madeira e as versões descascadas pelo machado.',
     []),
    ('magicblocks:forgestone_bricks', 'A <b>Pedra da Forja</b> e o <b>Voidstone</b> (do Vazio) viram <b>tijolos</b>: 4 pedras em quadrado dão 4 tijolos. Com os tijolos dá para fazer <b>escadas</b>, <b>lajes</b> e <b>muros</b> (na bancada ou no cortador de pedra). Os de Pedra da Forja também são duros como obsidiana.',
     []),
    ('minecraft:glass', '<b>Armadura transparente</b>: qualquer peça de armadura + <b>Vidro</b> no <b>Nature Infuser</b> fica invisível no corpo (continua protegendo normalmente) e ganha <b>Transparente</b> no nome. Manoplas e luvas também: o modelo no braço some e fica só a mão do jogador, em primeira e terceira pessoa. Para voltar ao normal, coloque a peça com outro Vidro.',
     []),
])

# ---- entradas 1.0.149 - 1.0.155 ----
VAZIO.extend([
    ('magicblocks:mithril_ore', 'O <b>Mithril</b> é raro como o diamante e só aparece na <b>dimensão da Forja</b>, dentro da Pedra da Forja (abaixo da altura 48). Precisa de picareta de diamante. O minério solta <b>Mithril Bruto</b>, que na fornalha vira uma <b>Pepita de Mithril</b>; <b>9 pepitas</b> fazem uma <b>Barra de Mithril</b>. A Forja agora também tem <b>cavernas e cânions</b> como os do Overworld.',
     [crafting('mithril_ingot')]),
    ('magicblocks:forge_furnace', 'A <b>Fornalha de Forja</b> cozinha <b>1,5x mais rápido</b> que a Fornalha Natural e só queima <b>Coração de Brasa</b> (cada um vale <b>10 itens</b>). Cozinha tudo o que a fornalha comum cozinha e é a única que transforma a <b>Pedra da Forja</b> em <b>Pedra da Forja Refinada</b>.',
     [crafting('forge_furnace')]),
    ('magicblocks:refined_forgestone_bricks', 'A <b>Pedra da Forja Refinada</b> (Pedra da Forja cozida na Fornalha de Forja) e os <b>Tijolos de Pedra Refinada</b>, com texturas próprias. Os dois têm <b>escadas</b>, <b>lajes</b> e <b>muros</b>, e os tijolos têm a versão <b>cinzelada</b> com uma runa de brasa.',
     [crafting('refined_forgestone_bricks'), crafting('chiseled_refined_forgestone_bricks')]),
    ('magicblocks:forge_pedestal', 'O <b>Pedestal da Forja</b> funciona como os outros pedestais (inclusive na formação de 8) e é o único aceito nos <b>rituais de nível 2</b>: <b>12 Pedestais da Forja</b> em volta do altar, cada item no seu lugar (vale também a formação girada 90°).',
     [crafting('forge_pedestal'),
      '<pre class="ritual">S _ _ M _ _ S\n_ X _ _ _ X _\nM _ _ A _ _ M\n_ X _ _ _ X _\nS _ _ M _ _ S</pre>',
      note('<b>Fornalha de Herfestus</b>: a <b>Fornalha de Forja</b> no altar, <b>Barras de Metal Solar</b> nos cantos (S), <b>Barras de Mithril</b> no meio dos lados (M) e <b>Tijolos de Pedra da Forja</b> por dentro (X). Usa 20.000 de energia de natureza.')]),
    ('magicblocks:herfestus_furnace', 'A <b>Fornalha de Herfestus</b> tem <b>duas entradas</b> que cozinham ao mesmo tempo, <b>2x mais rápido</b> que a Fornalha Natural. Queima <b>Coração de Brasa</b> (10 itens) ou <b>energia de natureza</b> pelos cabos (7.200 por item, 6x o gasto da Fornalha Natural). Com <b>Minério de Ignus</b> numa entrada e <b>Barra de Mithril</b> na outra, faz a <b>Barra de Ignus</b>.',
     []),
    ('magicblocks:ignus_ingot', 'O <b>Herfestus</b> solta <b>2 a 4 Minérios de Ignus</b>. Na Fornalha de Herfestus, junto com uma Barra de Mithril, vira a <b>Barra de Ignus</b>, o metal de fogo dele.',
     []),
])

RECURSOS.extend([
    ('magicblocks:mana_thread', 'A <b>Linha de Mana</b> é uma linha azul, como a da aranha, infundida com mana (sai 2 por vez). Faz a <b>Bolsa de Orbes de Mana</b>, a Bolsa Melhorada do ferreiro goblin e o <b>Arco de Mana</b>.',
     [infuser('minecraft:string', 'magicblocks:mana_essence', 'magicblocks:mana_thread')]),
    ('magicblocks:limit_breaker', 'O <b>Quebra-Limites</b> só existe no <b>criativo</b>. No inventário ou no slot de amuleto do Curios, seus golpes <b>ignoram o limite de dano por golpe dos chefes</b> (Kraken, Ronin, Pantan0, Lobisomem Alfa, Guardiã do Sol e Leviatã).',
     []),
    ('magicblocks:shade_crystal', 'O <b>Cristal do Vazio</b> cai das Sombras Errantes e agora também de <b>qualquer mob morto na dimensão do Vazio</b> (10% de chance, mais com Saque).',
     []),
])

ARMAS.extend([
    ('magicblocks:mana_bow', 'O <b>Arco de Mana</b> (Cristais Instáveis e Linha de Mana) atira normal quando há flechas. <b>Sem flechas</b>, gasta <b>1 de mana</b> por tiro e atira uma <b>Flecha de Mana</b> azul (<b>1,5x o dano</b> de uma flecha comum). A animação de puxar mostra a flecha comum ou a de mana.',
     [crafting('mana_bow')]),
    ('magicblocks:ronin_katana', 'Hierarquia das armas e armaduras (do mais fraco ao mais forte): Instáveis, Lobo e Coroa Goblin; Ork, Adaga dos Viajantes, Mago e Elemental; Abissal e Martelo Fraturado; Manilium; Leviatã; Metal Solar e Besta Celestial; Lâmina do Caos; Katana do Ronin (100), Adagas do Pantan0 (80) e Martelo de Herfestus (90). Os tiers de cima ficam todos acima da netherita e cortam um pouco mais do dano (9% Abissal, 14% Manilium, 19% Leviatã e 26% com o conjunto de Metal Solar ou Besta Celestial), e os chefes causam <b>25% a mais</b> de dano.',
     []),
])

CRIATURAS.extend([
    ('magicblocks:eclipse_wyrm_spawn_egg', 'O <b>Wyrm do Eclipse</b> agora é um <b>monstro raro</b> do Vazio, não um chefe: aparece do nada voando (sem ninho), com uns <b>3 blocos de largura</b>. No ar dá <b>Rasantes</b> e <b>Chuva de Estrelas</b>; a cada 3 a 5 ataques <b>pousa</b> e dá 1 ou 2 <b>Investidas</b> ou <b>Cuspes de Laser</b>, e volta a voar. Todo golpe é marcado no chão.',
     []),
    ('magicblocks:primate_necklace', 'A <b>transformação em gorila</b> (Colar de Primata vestido; Shift + direito de mão vazia por 2s): o 3º soco seguido vira uma <b>Pancada</b> em área, o <b>R</b> dá uma cambalhota, e a árvore tem <b>Berro</b>, <b>Soco no Chão</b>, <b>Pedregulho Rolante</b> (um bloco gigante que sai rolando reto e atropela tudo no caminho) e <b>Investida</b>.',
     []),
])



# ---- entradas 1.0.156 - 1.0.157 ----
MAGICOS.extend([
    ('magicblocks:redstone_block', 'Os <b>Blocos de Redstone</b> (normal e Instável) podem ser <b>pintados</b> com qualquer tinta na bancada: o bloco na mão e no cajado e <b>todos os ataques</b> (faíscas, Corrente Carmesim, Kamehameha, Explosão Carmesim, o laser do céu e até a cor do céu) ficam na cor da tinta; tinta vermelha volta ao normal. No cajado, o <b>laser do céu do Redstone Instável</b> mira até <b>75 blocos</b>, desce como uma coluna gigante e cava do teto do mundo <b>até o fundo da bedrock</b>.',
     []),
])

ARMAS.extend([
    ('magicblocks:werewolf_glove', 'A <b>Árvore das Manoplas</b> (Mesa de Maestria com a Luva de Lobisomem ou a Manopla Solar): <b>Punho de Ferro</b> (+10%), <b>Soco Carregado</b> (avança e soca 2x a 4x) → <b>Mãos Pesadas</b> (atordoa e enfraquece), <b>Onda de Choque</b> (soco no chão, 5 blocos) → <b>Abalo</b> (8 blocos e lentidão), <b>Fúria do Lutador</b> (transformação: +30% de dano, velocidade e roubo de vida, gasta mana) → <b>Berserker</b>, e o <b>Campeão</b>. A Luva de Lobisomem não tem mais garras.',
     []),
    ('magicblocks:mana_bow', 'Novas habilidades da <b>Árvore do Arco</b> (no botão de bater, sem puxar): <b>Marca do Caçador</b> (o alvo aparece pelas paredes e leva +20% de dano), <b>Chuva de Flechas</b> (18 a 30 flechas caem numa área) e <b>Tiro Triplo</b> (a próxima flecha sai em leque). A <b>Flecha Perfurante</b> e o <b>Tiro Preciso</b> gastam 1 de mana. Mirando mais de 6s, a mira começa a balançar.',
     []),
    ('magicblocks:goblin_greatsword', 'Árvore da Espada: o <b>Aparar</b> agora se compra no meio da árvore; o Ronin ensina <b>Imbuir Mana</b> ou o <b>Corte Limpo</b> (uma barra com vermelho, amarelo e verde: solte no verde para um corte em área de 2x o dano). Entregando os <b>Ossos de Ork</b>, o <b>Rei Goblin</b> fica fortalecido para sempre (maior, 480 de vida, <b>Terremoto de Osso</b> com anéis para pular e <b>Chuva de Lâminas</b>); vencendo ele assim, ele ensina o <b>Arremesso da Espada</b> (a espada vai e volta cortando).',
     []),
    ('magicblocks:void_rifle', 'O <b>Rifle do Vazio</b> agora é como num jogo de tiro: <b>segure o direito para mirar</b> (zoom, a arma vai para o meio da tela e o tiro sai certeiro: 12 de dano, 48 blocos) e <b>atire com o esquerdo</b> (sem mirar: 9 de dano e o tiro abre). Mirando, um <b>retículo</b> na cor dos cristais mostra onde o tiro vai, e dá para <b>segurar o esquerdo</b> para atirar a cada recarga. Cada tiro dá um coice na arma, e os <b>cristais podem ser pintados</b> com corante.',
     []),
])

CRIATURAS.extend([
    ('magicblocks:jonkey_spawn_egg', 'Gorila (Colar de Primata): a árvore agora abre só <b>clicando com o colar numa Mesa de Maestria</b>, tem ícones próprios e duas habilidades novas: <b>Rugido de Guerra</b> (Força II, Resistência e Velocidade por 1 minuto para você e os aliados) e <b>Agarrão</b> (agarra e arremessa). O <b>Berro</b> chega a 26 blocos, a carga tem uma <b>barra verde</b>, o colar aparece no peito e o item seguro aparece na mão do gorila.',
     []),
])

RECURSOS.extend([
    ('magicblocks:nature_harvester', 'O <b>Coletor de Colheita</b> guarda a colheita nos seus <b>5 slots</b> (direito no bloco abre; funis e baús encostados puxam). O <b>Tablet de Mana</b> abre a rede em <b>outra dimensão</b> se houver um <b>sinalizador aceso</b> a até 30 blocos. O <b>goblin xamã</b> sempre vende a <b>Orbe de Mana Condensada Instável</b>, que guarda mais mana a cada nível dele (10, 15, 20, 30); o resto das ofertas é sorteado, e cada Orbe de armazenamento acima da 1ª custa a anterior + 64 moedas.',
     []),
])


# ---- entradas 1.0.158 - 1.0.159 ----
ARMAS.extend([
    ('magicblocks:leather_gauntlet', 'A <b>Manopla de Couro</b> (couro em volta, lã em cima e linha no meio) veste na mão: <b>3 de dano</b>, durabilidade de pedra e <b>sem tempo de espera</b> para bater, em qualquer mão (na segunda mão, o botão direito soca). Com ela o jogador luta como um boxeador, com <b>animações próprias</b> em primeira e terceira pessoa: base de guarda, jab reto, corrida, Soco Carregado e Onda de Choque. A skill <b>Bloquear</b> da Árvore das Manoplas (só no botão direito) levanta a guarda depois de 1,5s segurando e bloqueia como um escudo.',
     [crafting('leather_gauntlet')]),
    ('magicblocks:enchanted_gauntlet', 'A <b>Manopla Encantada</b> (Cristal Instável, ferro e Cristal Instável; Essência de Mana dos lados da Manopla de Couro; Tecido de Mago embaixo) dá <b>5 de dano</b>, tem 400 de durabilidade, é muito encantável e <b>15%</b> dos socos soltam uma faísca arcana (+3 de dano mágico). As duas manoplas podem ser <b>reforçadas</b> na bancada com 4 lingotes de ferro ou ouro, diamantes ou netheritas em cruz em volta delas (mais dano e a durabilidade da ferramenta daquele metal). A Luva de Lobisomem agora tem as garras na palma e 10% de chance de deixar o alvo enjoado e sangrando.',
     [crafting('enchanted_gauntlet')]),
])


# ---- entradas 1.0.162 ----
ARMAS.extend([
    ('magicblocks:metal_gauntlet', 'A <b>Luva de Metal</b> só sai da forja do <b>ferreiro goblin</b> (aba Armas): 6 barras de ferro, 1 corrente e 6 ossos de ork. <b>15 de dano</b>, 900 de durabilidade, placas de ferro, anel de corrente e espetos de osso nos nós. Como todas as manoplas, bate sem tempo de espera em qualquer mão, e o soco da segunda mão alcança meio bloco a mais que a principal.',
     []),
    ('magicblocks:void_gauntlet', 'A <b>Manopla do Vazio</b> é feita com os materiais do Vazio (Fragmentos, Cristal Abissal, Barras e uma Pepita do Vazio). <b>15 de dano</b> e 1.800 de durabilidade: cada soco <b>puxa os inimigos</b> a 4 blocos do alvo para perto dele, e 20% abrem um <b>mini buraco negro</b> (+6 de dano mágico em volta).',
     [crafting('void_gauntlet')]),
])

# ---- entradas 1.0.166 ----
ARMAS.extend([
    ('magicblocks:iron_gauntlet', 'A <b>Manopla de Ferro</b>: a Manopla de Couro no meio e 4 lingotes de ferro em cruz. <b>7 de dano</b>, 250 de durabilidade, placas de ferro no braço.',
     [crafting('iron_gauntlet')]),
    ('magicblocks:golden_gauntlet', 'A <b>Manopla de Ouro</b>: a Manopla de Couro e 4 lingotes de ouro em cruz. <b>6 de dano</b> e muito encantável.',
     [crafting('golden_gauntlet')]),
    ('magicblocks:diamond_gauntlet', 'A <b>Manopla de Diamante</b>: a Manopla de Ferro e 4 diamantes em cruz. <b>10 de dano</b>, com uma gema acesa nas costas da mão.',
     [crafting('diamond_gauntlet')]),
    ('magicblocks:netherite_gauntlet', 'A <b>Manopla de Netherita</b>: Melhoria de Netherita na mesa de ferraria sobre a de diamante. <b>13 de dano</b>, filetes de ouro escuro, não queima na lava.',
     [smithing3('minecraft:netherite_upgrade_smithing_template', 'magicblocks:diamond_gauntlet', 'minecraft:netherite_ingot', 'magicblocks:netherite_gauntlet')]),
    ('magicblocks:manilium_gauntlet', 'A <b>Manopla de Manilium</b>: <b>18 de dano</b> e a <b>galáxia</b> nas placas, como os outros itens de Manilium (no braço, em primeira e terceira pessoa). 20% dos socos <b>explodem em estrelas</b> (+6 de dano mágico em volta do alvo).',
     [smithing('magicblocks:netherite_gauntlet', 'magicblocks:manilium_gauntlet')]),
])


# ---- entradas 1.0.164 ----
ARMAS.extend([
    ('magicblocks:leather_gauntlet', 'Transformações das manoplas: segure <b>Shift + botão direito</b> com <b>uma manopla em cada mão</b> por 3s e solte (a Manopla do Destino é a única que transforma sozinha). <b>Punhos Cerrados</b> imbui mana nas manoplas (+15% de dano, Velocidade I e Resistência I; 1 de mana a cada 20s) e a melhoria <b>Espírito de Luta</b> envolve o corpo inteiro em mana (+25% de dano, Velocidade II e Resistência II; 1 de mana a cada 10s). A <b>Fúria do Lutador</b> também virou transformação, e o <b>Soco Carregado</b> agora joga o jogador para a frente junto com a rajada.',
     [table([('Punhos Cerrados', '+15% de dano, Velocidade I, Resistência I, 1 de mana a cada 20s'),
             ('Espírito de Luta', '+25% de dano, Velocidade II, Resistência II, 1 de mana a cada 10s')], head=('Transformação', 'Efeito'))]),
])
CRIATURAS.extend([
    ('magicblocks:ember_boar_spawn_egg', 'O <b>Javali de Brasa</b> vive nas planícies e deltas da <b>Forja Primordial</b>, perto dos <b>vulcões gigantes</b> (cones de basalto e pedra-negra de até 42 blocos, com cratera de lava e rios de magma). Tem 90 de vida, pelo carvão com rachaduras de lava acesas e é imune a fogo. Todos os golpes são marcados no chão antes.',
     [table([('Pancada', 'De perto: cabeçada com as presas que joga para cima e queima'),
             ('Investida', 'Faixa no chão: abaixa a cabeça, raspa o chão e dispara em linha reta; se bater numa parede, fica tonto'),
             ('Pisada', 'Disco em volta: empina e bate no chão como o Golem de Fogo, soltando um anel de fogo (pule por cima)')],
            head=('Ataque', 'Como funciona'))]),
])
RECURSOS.extend([
    ('magicblocks:boar_tusk', 'A <b>Presa de Javali</b> cai do Javali de Brasa (50%, +10% por nível de Pilhagem). É uma peça da futura <b>Espada do Apocalipse</b>.',
     []),
])


# ---- entradas 1.0.171 ----
RECURSOS.extend([
    ('magicblocks:home_pearl', 'A <b>Pérola do Lar</b> (pérola do fim + qualquer cama, na bancada): com ela no inventário, o golpe que te mataria te leva de volta para o <b>ponto de nascimento</b> (a cama ou a âncora de renascimento; sem elas, o nascimento do mundo) com metade da vida e <b>sem perder nada</b>. Gasta uma pérola por vez; o /kill continua matando.',
     [note('Bancada: <b>Pérola do Fim</b> + <b>qualquer cama</b> (sem formato).')]),
])

# ---- entradas 1.0.175 ----
RECURSOS.extend([
    ('magicblocks:enchanted_mana_fruit', 'A <b>Fruta de Mana Encantada</b>: uma Maçã Dourada no meio de 8 Frutas de Mana. Comer devolve <b>10 de mana</b> e dá <b>Regeneração II</b> e <b>Resistência II</b> por 1 minuto e <b>Absorção V</b> por 2:30.',
     [crafting('enchanted_mana_fruit')]),
    ('magicblocks:alpha_fang', 'A <b>Presa do Alfa</b> cai sempre do Lobisomem Alfa. É uma das peças da <b>Espada do Apocalipse</b>, junto com o Cabo, o Fragmento de Lâmina Forjada, a Presa de Javali, o Bico do Kraken e o Coração do Eclipse.',
     []),
    ('magicblocks:emerald_heart', 'Os <b>corações dos chefes</b> (Esmeralda Colossal, Leviatã do Vazio, Guardiã do Sol, Herfestus e Wyrm do Eclipse) são <b>troféus</b>: na bancada, junte um coração com a Espada ou o Machado de Manilium (<b>+0,2 de dano</b> por coração, sem limite), com uma manopla (+0,2 até a manopla chegar a <b>30</b>) ou com qualquer peça de armadura (<b>+1 de armadura</b>; cada tipo de coração uma vez em cada peça).',
     []),
])

# ---- entradas 1.0.183 ----
RECURSOS.extend([
    ('magicblocks:apocalypse_hilt', 'O <b>Cabo da Espada do Apocalipse</b> junta as peças das grandes batalhas: Presa do Alfa, Coração do Eclipse, Bico do Kraken, Presa de Javali, Fragmento de Lâmina Forjada, Barra de Manilium, Tecido do Mago Selvagem, Caco do Espelho da Alma e <b>1 Garra de Leviatã</b>. A lâmina ainda está perdida.',
     [crafting('apocalypse_hilt')]),
])
ARMAS.extend([
    ('magicblocks:apocalypse_sword', 'A <b>Espada do Apocalipse</b>, a obra maior da Herfestus, com a lâmina longa de obsidiana e núcleo de brasa. <b>500 de dano</b>, inquebrável, não queima. 20% dos golpes abrem a <b>Ruptura</b> (40% do dano e fogo a 4 blocos). <b>Por enquanto só no criativo.</b>',
     []),
])

# ---- entradas 1.0.185 a 1.0.200 ----
CRIATURAS.extend([
    ('magicblocks:herfestus_heart', '<b>Herfestus, a Mestra da Forja</b>: quando o martelo gigante esmaga o Aprendiz fortalecido, ela desce do céu num feixe de luz e pega o Martelo de Forja. 3000 de vida, no máximo 100 por golpe, e todo ataque é marcado no chão antes. <b>Forja:</b> Chuva de Espadas, Tridentes, Salto (a área bate 1 s depois), Investida do Martelo, Chuva de Bigornas e Redemoinho do Martelo. <b>Runas (2000):</b> sobe na bigorna, dano ×1,5, golpes mais rápidos, a arena racha. <b>Golem da Forja (1000):</b> a arena se parte em 4 com lava; o Escudo de Tijolos (1000) só quebra com picareta ou martelo da forja e cobre a barra de vida. <b>Mana:</b> no máximo 20 por golpe, espadas de Manilium que explodem e troca de arma a cada 3 golpes (Lâmina do Caos, Katana do Ronin, Lança Solar, Espadão Goblin, marreta). Vencida, vira <b>treinadora</b>: troca a Forja Divina e depois conserta o Núcleo do Golem.',
     [note('Drops: Coração de Herfestus, Núcleo do Golem Quebrado, Marreta da Mestra (10%), 3–6 Barras de Ignus e 2–4 de Netherita.')]),
])
BLOCOS.extend([
    ('magicblocks:divine_forge', 'A <b>Forja Divina</b> grava runas nos itens. Item em cima, Barra de Ignus ou troféu de chefe no meio (troféus dobram a chance das épicas e lendárias) e corante embaixo (a cor do símbolo). Cada posição tem <b>Gravar</b> ou <b>Trocar</b>. Limites: capacete 1, peitoral 3, calça 3, bota 1, armas e ferramentas 2, escudo 3. São 37 runas (Roubo de Vida, Fênix, Veio, Amplo, Escalada, Campo de Força, Combo...), cada uma com um símbolo japonês que aparece brilhando na peça equipada.',
     [note('A Herfestus troca por: 1 bigorna, 6 Barras de Ignus, 1 Diário do Aprendiz, 2 Blocos de Metal Solar, 3 Blocos Verdadeiros e 10 obsidianas.')]),
    ('magicblocks:sunsteel_block', 'O <b>Bloco de Metal Solar</b> guarda 9 barras. A Herfestus pede 2 para forjar a Forja Divina.',
     [crafting('sunsteel_block')]),
    ('magicblocks:herfestus_heart', 'O <b>Coração de Herfestus</b>: um bloquinho de lava que nunca esfria, com cubos de brasa vermelhos subindo em volta.', []),
])
RECURSOS.extend([
    ('magicblocks:broken_golem_core', 'O <b>Núcleo do Golem Quebrado</b> cai sempre da Herfestus. Ela ensina a consertá-lo depois da Forja Divina.', []),
    ('magicblocks:golem_core', 'O <b>Núcleo do Golem</b>: vestido no peitoral ou no colar do Curios, segure Shift + direito com a mão vazia por 2 s para virar golem (3,2 blocos, 35% menos dano, socos fortes, o 3º soco racha o chão). Shift + direito num bloco escolhe do que o golem é feito. A árvore dele (Mesa de Maestria) dá Pancada, Erupção, Escudo de Tijolos, Arremesso, Avalanche e o Titã da Forja.',
     [note('A Herfestus conserta: Núcleo do Golem Quebrado, 4 Barras de Mithril, 1 Orbe de Mana e 4 Barras de Ignus.')]),
    ('magicblocks:soul_stone', 'A <b>Pedra da Alma</b>: uma alma presa em pedra lapidada, o coração da Alma da Espada.', [crafting('soul_stone')]),
    ('magicblocks:apocalypse_soul', 'A <b>Alma da Espada</b> é outra peça da Espada do Apocalipse: na forja, vai no meio, entre o Cabo e a Lâmina (que ainda não existe).',
     [crafting('apocalypse_soul')]),
])
ARMAS.extend([
    ('magicblocks:herfestus_master_hammer', 'A <b>Marreta da Mestra</b> (10% da Herfestus): <b>120 de dano</b>, põe fogo e quebra o Escudo de Tijolos do Golem. O Golpe da Forja é habilidade da Árvore do Machado.', []),
    ('magicblocks:apocalypse_hilt', 'O <b>Cabo da Espada do Apocalipse</b> já é uma espada: <b>60 de dano</b>, inquebrável, e aceita runas.', [crafting('apocalypse_hilt')]),
])
for _lst in (ARMAS,):   # a Espada do Apocalipse com os numeros novos
    for _i, _e in enumerate(_lst):
        if _e[0] == 'magicblocks:apocalypse_sword':
            _lst[_i] = (_e[0], 'A <b>Espada do Apocalipse</b>, a obra maior da Herfestus: <b>500 de dano</b>, alcance de 30 blocos, sem espera entre golpes, empurrão forte (Repulsão IV), inquebrável. 20% dos golpes abrem a <b>Ruptura</b>. <b>Por enquanto só no criativo.</b>', _e[2])
# ---- entradas 1.0.201 a 1.0.210 ----
ARMAS.extend([
    ('magicblocks:alpha_sword', 'A <b>Espada do Alfa</b>: 2 Presas do Alfa e 1 osso. <b>15 de dano</b> e <b>1,5x</b> contra lobisomens (as criaturas e jogadores transformados).',
     [crafting('alpha_sword')]),
    ('magicblocks:wyvern_chestplate', 'A <b>Armadura de Escamas de Wyvern</b> protege como a de diamante, cada peça deixa a rolagem <b>0,2 s mais rápida</b> e o peitoral <b>plana como uma elytra</b>, abrindo asas de wyvern nas costas. Vestida, vira a cabeça de uma wyvern com chifres dourados, escamas em camadas, espinhos na coluna, cauda e garras.',
     [crafting('wyvern_helmet'), crafting('wyvern_chestplate'), crafting('wyvern_leggings'), crafting('wyvern_boots')]),
    ('magicblocks:wyvern_gauntlet', 'A <b>Manopla de Wyvern</b>: como a de netherita (13 de dano) e cada soco que acerta te leva um pouco para a frente, colado no alvo.',
     [crafting('wyvern_gauntlet')]),
    ('magicblocks:slime_bracelet', 'O <b>Bracelete Gosmento</b> (o Rei Slime solta quebrado) vai no slot de bracelete do Curios (sem o Curios, basta estar no inventário) e dá um estilo de luta de mão vazia: <b>Chicote de Slime</b> de 5 blocos (6 de dano), <b>bolha</b> no direito que segura 20 de dano (corações azuis; 10 s de recarga) e a <b>Rajada de Punhos</b> segurando o ataque (2 a 8 braços de slime que socam e quicam). Quebrado, cada ataque gasta 1 de mana. No Infusor: Pedra de Mana conserta, corante muda a cor e Tinta Brilhante faz brilhar no escuro.',
     [infuser('magicblocks:slime_bracelet', 'magicblocks:mana_stone', 'magicblocks:slime_bracelet')]),
    ('magicblocks:apocalypse_blade_raw', 'A <b>Lâmina Bruta do Apocalipse</b> sai da bancada com 8 espadas e o Bracelete Gosmento. Para afiar: clique num <b>rebolo</b> com ela na mão (ela fica deitada em cima), segure um martelo da forja em cada mão (Martelo de Forja ou Marreta da Mestra) e clique de novo. Minijogo em 3ª pessoa: marteladas no ritmo e pelo menos 5 testes de reação; errar um teste racha a lâmina e recomeça (~1 minuto). Esc sai.',
     [crafting('apocalypse_blade_raw')]),
    ('magicblocks:apocalypse_blade', 'A <b>Lâmina do Apocalipse</b> afiada. Na Forja do Vazio, aqueça a Bancada da Forja com <b>4 corações de chefe</b> nos Pedestais da Forja em volta, ponha o Cabo na esquerda, a Alma no meio e a Lâmina na direita e clique com um martelo da forja: A e D alternados no ritmo com testes de reação (~30 s). No fim nasce a Espada do Apocalipse.',
     [note('Afiando a Lâmina Bruta no rebolo.')]),
])
CRIATURAS.extend([
    ('magicblocks:blue_slime_spawn_egg', 'O <b>Slime Azul</b>: gel azul meio transparente, 10 de vida, em pântanos, manguezais e cavernas exuberantes. Pula e a cada 5 s dá uma Investida pela faixa marcada no chão.',
     [note('Solta Gosma Azul (4 viram uma bola de slime, 9 viram um Bloco de Slime Azul Denso) e às vezes um Cristal Instável.')]),
    ('magicblocks:slime_king_spawn_egg', 'O <b>Rei Slime</b>: use o Núcleo de Slime Azul num Slime Azul e ele cresce até <b>4,5 blocos</b>. Mini-chefe sem barra de vida: 1000 de vida, 15% menos dano físico e coroa de ouro. Golpes marcados no chão: <b>Salto Esmagador</b>, <b>Invocação</b> de Slimes Azuis e <b>Investida</b>.',
     [crafting('blue_slime_core'), note('Solta o Bracelete Gosmento (quebrado), muita Gosma Azul, Blocos Densos e um Cristal Instável.')]),
])
RECURSOS.extend([
    ('magicblocks:blue_goo', 'A <b>Gosma Azul</b> do Slime Azul: 4 viram uma bola de slime e 9 um Bloco de Slime Azul Denso.', [crafting('blue_goo_slime_ball')]),
    ('magicblocks:emerald_prince_heart', 'O <b>Coração do Príncipe das Esmeraldas</b>: o troféu do Príncipe, um mini bloco de esmeralda flutuando que brilha e solta lascas. Conta como coração de chefe.', []),
])
BLOCOS.extend([
    ('magicblocks:dense_blue_slime', 'O <b>Bloco de Slime Azul Denso</b> quica como o de slime. 8 deles em volta de um Cristal Instável fazem o Núcleo de Slime Azul.', [crafting('dense_blue_slime')]),
])
for _lst in (ARMAS, VAZIO, BLOCOS, CRIATURAS):   # textos que mudaram
    for _i, _e in enumerate(_lst):
        if _e[0] == 'magicblocks:apocalypse_sword':
            _lst[_i] = (_e[0], 'A <b>Espada do Apocalipse</b>: <b>500 de dano</b>, alcance de 30 blocos, sem espera entre golpes, empurrão forte, inquebrável. Nasce na <b>Bancada da Forja do Vazio</b> com o Cabo, a Alma e a Lâmina do Apocalipse (veja a Lâmina).', _e[2])
        elif _e[0] == 'magicblocks:eclipse_wyrm_spawn_egg':
            _lst[_i] = (_e[0], 'A <b>Wyvern do Eclipse</b>: mini-dragão de 2 patas com as asas nos braços, criatura normal e rara que aparece em bandos de 1 a 3 nas Planícies do Vazio. Voa circulando o alvo, dá Rasante no disco marcado, morde e cospe chama do vazio numa faixa marcada.',
                        [note('Solta de 14 a 26 Escamas de Wyvern (pilhagem não muda) e às vezes (8%) o Coração do Eclipse.')])
# ---- entradas 1.0.212 a 1.0.214 ----
ARMAS.extend([
    ('magicblocks:whip', 'O <b>Chicote</b> (linha, couro e ferro) estala a até <b>7 blocos</b>, dá 4 de dano e puxa quem acertar para perto de você.',
     [crafting('whip')]),
    ('magicblocks:kraken_whip', 'O <b>Chicote de Tentáculo</b> (tentáculos do Kraken sobre o Chicote): 8 de dano e puxa. <b>Segurando o ataque</b>, o tentáculo agarra o alvo e o segura na sua frente. No <b>direito</b> ele estala e, se pegar num bloco (até 20 blocos), gruda e você fica <b>pendurado balançando</b>: pular sobe pela corda, direito de novo solta e lança outra vez, Shift + ataque solta.',
     [crafting('kraken_whip')]),
    ('magicblocks:mithril_chestplate', 'A <b>Armadura de Mithril</b>: 1 de proteção e 1 de resistência a mais por peça que a de Metal Solar, <b>30% de corte</b> com o conjunto e quase nenhum empurrão. Com as 4 peças, cair do mundo não mata: você volta para o último chão firme.',
     [crafting('mithril_helmet'), crafting('mithril_chestplate'), crafting('mithril_leggings'), crafting('mithril_boots')]),
    ('magicblocks:mithril_pickaxe', 'As <b>Ferramentas de Mithril</b> (nível de netherita, com uma Barra de Ferro no lugar do graveto) quebram os recursos da Forja (Pedra da Forja, tijolos, Pedra Refinada, minérios e Madeira Densa) na velocidade em que o ferro quebra a pedra do mundo normal.',
     [crafting('mithril_sword'), crafting('mithril_pickaxe'), crafting('mithril_axe'), crafting('mithril_shovel'), crafting('mithril_hoe')]),
])
# ---- entradas 1.0.287 a 1.0.297 (The Marksman Update) ----
ARMAS.extend([
    ('magicblocks:mana_revolver', 'O <b>Revólver de Mana</b> é uma arma de fogo com tambor de <b>6 balas</b>. O <b>esquerdo</b> atira (um tiro a cada 0,4 s) e segurar o <b>direito</b> mira com zoom. A bala é um projétil de mana muito rápido, <b>100% preciso</b>, que vai até onde você enxerga e deixa um rastro de mana: <b>7 de dano</b> (9 mirando). Recarregue no <b>R</b> ou atire com o tambor vazio: cada recarga custa <b>1 de mana</b> e 1 de durabilidade (a rolagem no R continua funcionando). Gira na mão ao sacar (também em terceira pessoa), <b>Y</b> inspeciona e a mira própria mostra as balas num arco. Mirando, a arma balança de leve com a respiração. As partes rosas podem ser <b>pintadas</b> juntando o revólver com um corante na bancada. Conta para a <b>Árvore do Atirador</b>.',
     [crafting('mana_revolver')]),
    ('magicblocks:elemental_shotgun', 'A <b>Escopeta Elemental</b> tem <b>2 cartuchos</b>. Imbua qualquer <b>Bloco Mágico</b> nela pela infusão do <a href="fabricacao.html">Nature Infuser</a>: o bloco decide o que ela atira. O <b>esquerdo</b> atira, segurar o <b>direito</b> mira (o leque fecha) e o <b>R</b> recarrega cartucho por cartucho; começar a recarga dos 2 custa <b>1 de mana</b>. Cada tiro empurra o alvo uma vez só, não uma vez por bolinha.',
     [table([('Quase todos os blocos', 'Leque de <b>miniaturas girando</b> do próprio bloco, cada uma com o efeito do elemento'),
              ('Água', '<b>Não dá dano</b>: empurra forte e apaga o fogo'),
              ('Gelo', 'Dano normal, congela e empurra <b>3x mais</b>'),
              ('Trovão', 'As bolinhas <b>ricocheteiam nas paredes</b> e soltam raios em cadeia'),
              ('Fogo', '<b>4 mini super bolas de fogo</b>, com menos dano e explosão menor'),
              ('TNT', '<b>3 mini TNTs</b>'),
              ('Sol', '<b>3 lasers solares</b> que atravessam os alvos'),
              ('Folha, Dourado, Baú e Slime', 'Não entram na escopeta')], head=('Bloco', 'Tiro')), crafting('elemental_shotgun')]),
    ('magicblocks:hunter_bow', 'O <b>Arco de Caçador</b> tem o dobro do tamanho de um arco e fica deitado na horizontal na sua frente, como uma besta. Demora <b>2 s</b> para puxar inteiro, mas a flecha voa <b>50% mais rápido</b> e vai cerca do <b>dobro da distância</b>. Usa flechas de verdade (normais, espectrais e com efeito), mostra as mãos em primeira pessoa e tem mira própria com um contador de flechas. As habilidades da <b>Árvore do Atirador</b> (Marca do Caçador, Chuva de Flechas, Tiro Triplo e Tiro Preciso) agora só põem a <b>habilidade</b> em recarga: dá para continuar atirando com o arco.',
     [crafting('hunter_bow')]),
    ('magicblocks:goblin_blowpipe', 'A <b>Zarabatana Goblin</b> agora pode ser usada: tubo de bambu em 3D, segurado na boca com as duas mãos. <b>Toque</b> no direito para um sopro rápido (80% da força de um arco). <b>Segure</b> para mirar e encher a <b>barra de fôlego</b>: quanto mais cheia, mais longe e mais forte o dardo (até <b>110%</b> de um arco); mirando, a cruz da mira some. Segurou demais, a barra esvazia rápido e você fica com <b>Náusea por 3 s</b>. Usa flechas como munição; os dardos dão <b>50% mais dano</b> que um arco e <b>envenenam</b> o alvo.',
     [note('O goblin arqueiro vende no nível 2 (veja a <a href="criaturas.html#wooden-coin">Moeda de Madeira</a>). Os goblins arqueiros também atiram com ela.')]),
])
RECURSOS.extend([
    ('magicblocks:alpha_claw', 'A <b>Garra do Alfa</b>, escura e afiada como obsidiana. Duas garras e um osso fazem a <a href="armas-e-armaduras.html#alpha-sword">Espada do Alfa</a> (que antes usava as Presas do Alfa).',
     [note('50% de chance ao matar o <b>Lobisomem Alfa</b> (+10% por nível de Pilhagem).')]),
    ('magicblocks:class_reset_orb', 'O <b>kit inicial</b> escolhe a sua <b>classe</b>, que dá <b>+10% de dano</b> com as armas dela: <b>Atirador</b> (arco e armas de fogo), <b>Guerreiro</b> (espada e escudo), <b>Bárbaro</b> (machado e escudo), <b>Mago</b> (Blocos Mágicos, varinhas e cajados), <b>Explorador</b> (chicote), <b>Lanceiro</b> (lança e escudo), <b>Ladino</b> (adaga) e <b>Lutador</b> (manoplas). As classes com escudo recebem <b>10% menos dano</b> segurando um escudo. Quem já tinha o kit ganhou um <b>Orbe do Iniciante</b> para escolher a classe. O <b>Orbe do Recomeço</b> deixa trocar de classe (sem receber os itens do kit de novo). A Árvore do Arco virou a <b>Árvore do Atirador</b>, que vale também para o Revólver de Mana, o Rifle do Vazio e o Canhão de Dragão; as habilidades das armas de fogo ficam na tecla <b>V</b>.',
     [note('O Orbe do Recomeço é vendido pelo <b>Mercador Anão</b> por <b>24 barras de ouro</b>.')]),
])
CRIATURAS.extend([
    ('magicblocks:capybara_spawn_egg', 'As <b>Capivaras</b> são bichinhos pacíficos que piscam, mexem as orelhas, mastigam e deitam para descansar. Matar uma tem <b>5% de chance</b> de acordar o <b>Cappyzilla</b> (+1% a cada capivara morta sem ele aparecer). Ele sai do chão com tremor e cegueira: uma capivara kaiju com <b>50.000 de vida</b>, e <b>todo golpe é avisado antes</b>: Pisão, Golpe de Cauda, Sopro Ardente, Chuva de Espinhos e Rugido. Com <b>50%</b> de vida entra em <b>fúria</b>: dá investidas, solta um raio para o céu e os cristais das costas acendem um a um. Com <b>20%</b> chama <b>capivaras-espírito</b> que o curam: derrube-as primeiro. As capivaras-espírito fogem dos jogadores.',
     [note('Solta 1 Estrela do Nether, 16 a 24 diamantes, 24 a 40 esmeraldas, 4 sucatas de netherita (+1 por nível de Pilhagem), 2 maçãs douradas encantadas, 8 maçãs douradas e o troféu do Cappyzilla. Tem duas conquistas: matar uma capivara e acordar o Cappyzilla.')]),
    ('magicblocks:broken_primate_necklace', 'O <b>Colar de Primata Quebrado</b> agora pode ser vestido, como o Amuleto do Alfa quebrado: ainda vira gorila (agachado, segure), mas <b>sem as vantagens da árvore</b> e gastando o <b>dobro de mana</b>. O <a href="#primate-necklace">Colar de Primata</a> inteiro agora também pode ser <b>preso num peitoral</b> na bancada; ponha o peitoral sozinho na bancada para soltar.',
     []),
])
for _lst in (ARMAS, RECURSOS, BLOCOS, CRIATURAS):   # textos que mudaram na 1.0.297
    for _i, _e in enumerate(_lst):
        if _e[0] == 'magicblocks:alpha_sword':
            _lst[_i] = (_e[0], _e[1].replace('2 Presas do Alfa', '2 <a href="recursos.html#alpha-claw">Garras do Alfa</a>'), _e[2])
        elif _e[0] == 'magicblocks:soul_mirror':
            _lst[_i] = (_e[0], _e[1].replace('Primeiro peça o <b>Espelho da Alma Inativo</b> ao <b>ferreiro goblin</b> (na forja dele, depois de ganhar a confiança do Rei Goblin): 8 <b>Fragmentos de Espelho das Almas</b> + 1 <b>slime</b>. Depois desperte-o no <b>Altar de Rituais</b> (o inativo no altar + <b>Orbe de Mana</b>, <b>Estrela do Nether</b>, <b>Essência de Mana</b> e um <b>Bloco Verdadeiro</b>).', 'Junte os <b>8 Fragmentos de Espelho das Almas</b> no <a href="fabricacao.html">Altar de Rituais</a>: um <b>Bloco de Slime</b> no altar e os fragmentos nos 8 pedestais (10.000 de energia). Sai o <b>Espelho da Alma (Rachado)</b>; junte-o com uma <b>Pedra de Mana</b> na bancada para consertar.'), list(_e[2]) + [crafting('soul_mirror_repair')])
        elif _e[0] == 'magicblocks:divine_forge':
            _lst[_i] = (_e[0], _e[1] + ' ' + 'A mais rara é a <b>Runa da Gula</b> (mítica, <b>0,5%</b> de chance a cada sorteio): vai em qualquer arma ou equipamento e cada monstro morto com ela soma <b>+0,1 de dano para sempre</b> (o bônus aparece na descrição do item). No lugar do símbolo, o item ganha uma <b>aura vermelha</b>. Trocar uma Gula pede confirmação num botão vermelho à esquerda do Trocar.', _e[2])
        elif _e[0] == 'magicblocks:ork_bone_sword':
            _lst[_i] = (_e[0], _e[1], [x.replace('<tr><td>Espelho da Alma Inativo</td><td>8 Fragmentos de Espelho + 1 slime</td><td><b>Só sai daqui</b> (não tem mais receita na bancada)</td></tr>', '') for x in _e[2]])
# ---- entradas 1.0.253 a 1.0.315: Wyvern domada, Rei das Wyverns, escudos, Atirador parte 2, Blazesteel e braceletes, Jardim das Almas ----
def shield_icon(mat):
    t = Image.open(os.path.join(MOD_TEX, 'entity/shield/%s.png' % mat)).convert('RGBA').crop((1, 1, 13, 23))
    out = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    out.paste(t.resize((15, 28), Image.NEAREST), (9, 2))
    return out


ICON_BUILDERS.update({'magicblocks:%s_shield' % _m: (lambda _m=_m: shield_icon(_m)) for _m in
                      ('stone', 'iron', 'golden', 'diamond', 'netherite', 'mage', 'elemental', 'abyssal', 'manilium',
                       'leviathan', 'celestial', 'wyvern', 'mithril')})
ICON_BUILDERS.update({
    'magicblocks:cappy_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (0x8C, 0x5A, 0x2E)), vtex('item/spawn_egg_overlay'), (0x3F, 0x7A, 0x4A))),
    'magicblocks:penitent_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (0x2E, 0x3A, 0x4A)), vtex('item/spawn_egg_overlay'), (0x7F, 0xE3, 0xF0))),
    'magicblocks:renegade_harpy_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (0xED, 0xEF, 0xF3)), vtex('item/spawn_egg_overlay'), (0xC0, 0x28, 0x1F))),
    'magicblocks:harpy_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (0xED, 0xEF, 0xF3)), vtex('item/spawn_egg_overlay'), (0x5D, 0x87, 0xB8))),
    'magicblocks:harpy_queen_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (0xED, 0xEF, 0xF3)), vtex('item/spawn_egg_overlay'), (0xE8, 0xC0, 0x4A))),
    'magicblocks:traveler_harpy_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (0xED, 0xEF, 0xF3)), vtex('item/spawn_egg_overlay'), (0x2F, 0x6F, 0x8F))),
    'magicblocks:renegade_trainer_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (0xC0, 0x28, 0x1F)), vtex('item/spawn_egg_overlay'), (0xED, 0xEF, 0xF3))),
    'magicblocks:glass_salamander_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (0x9F, 0xB4, 0xC8)), vtex('item/spawn_egg_overlay'), (0xFF, 0x9A, 0x2A))),
    'magicblocks:ash_heron_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (0x6E, 0x64, 0x66)), vtex('item/spawn_egg_overlay'), (0xFF, 0x8A, 0x1E))),
    'magicblocks:lava_bubble_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (0xFF, 0x7A, 0x1A)), vtex('item/spawn_egg_overlay'), (0xFF, 0xE2, 0x7A))),
    'magicblocks:jailer_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (0x1B, 0x1F, 0x26)), vtex('item/spawn_egg_overlay'), (0x5A, 0xA9, 0xC8))),
    'magicblocks:wyvern_king_spawn_egg': lambda: flat(layered(tint(vtex('item/spawn_egg'), (0x0C, 0x06, 0x14)), vtex('item/spawn_egg_overlay'), (0xA0, 0x51, 0xFF))),
    'magicblocks:dragon_cannon': lambda: flat(mtex('item/dragon_cannon_icon')),
    'magicblocks:capitalism_block': lambda: iso(vtex('block/emerald_block'), vtex('block/emerald_block')),
})
VANILLA_PT.update({
    'minecraft:snowball': 'Bola de Neve', 'minecraft:packed_ice': 'Gelo Compactado', 'minecraft:rotten_flesh': 'Carne Podre',
    'minecraft:nether_star': 'Estrela do Nether', 'minecraft:netherite_scrap': 'Sucata de Netherita', 'minecraft:enchanted_golden_apple': 'Maçã Dourada Encantada',
    'minecraft:golden_apple': 'Maçã Dourada', 'minecraft:blaze_powder': 'Pó de Blaze', 'minecraft:copper_ingot': 'Barra de Cobre',
    'minecraft:glowstone_dust': 'Pó de Pedra Luminosa', 'minecraft:prismarine_crystals': 'Cristais de Prismarinho', 'minecraft:leather': 'Couro',
    'minecraft:soul_sand': 'Areia das Almas', 'minecraft:bone': 'Osso', 'minecraft:chain': 'Corrente', 'minecraft:moss_block': 'Bloco de Musgo',
    'minecraft:flowering_azalea': 'Azaleia Florida', 'minecraft:mossy_cobblestone': 'Pedregulho Musgoso', 'minecraft:iron_ingot': 'Barra de Ferro',
    'minecraft:bread': 'Pão', 'minecraft:gold_nugget': 'Pepita de Ouro', 'minecraft:cooked_porkchop': 'Costeleta de Porco Cozida',
    'minecraft:magma_cream': 'Creme de Magma', 'minecraft:netherite_ingot': 'Barra de Netherita', 'minecraft:heart_of_the_sea': 'Coração do Mar',
    'minecraft:nautilus_shell': 'Concha de Náutilo', 'minecraft:glowstone_dust': 'Pó de Pedra Luminosa', 'minecraft:emerald': 'Esmeralda',
    'minecraft:diamond': 'Diamante',
    'minecraft:fire_charge': 'Carga de Fogo', 'minecraft:phantom_membrane': 'Membrana de Phantom', 'minecraft:lapis_lazuli': 'Lápis-lazúli',
    'minecraft:golden_carrot': 'Cenoura Dourada', 'minecraft:iron_nugget': 'Pepita de Ferro', 'minecraft:bamboo': 'Bambu',
    'minecraft:flint_and_steel': 'Isqueiro', 'minecraft:stone_button': 'Botão de Pedra', 'minecraft:crossbow': 'Besta',
    'minecraft:hay_block': 'Fardo de Feno', 'minecraft:glass': 'Vidro', 'minecraft:gold_ingot': 'Barra de Ouro',
    'minecraft:shears': 'Tesoura', 'minecraft:saddle': 'Sela', 'minecraft:emerald_block': 'Bloco de Esmeralda',
})
CRIATURAS.extend([
    ('magicblocks:wyvern_saddle', 'A <b>Wyvern do Eclipse</b> pode ser <b>domada</b>: enfraqueça uma selvagem (até <b>30% da vida</b>) e dê <b>carne crua</b>. '
     'Domada, <b>Shift + mão vazia</b> troca entre deitada, seguindo e livre; clique com a <b>Sela</b> e a <b>Armadura</b> para vestir (a tesoura tira) e com a mão vazia para montar. '
     'Montado: <b>W/A/S/D</b> anda, <b>Espaço</b> sobe e decola, <b>Shift</b> desce, <b>Ctrl</b> acelera (barra de aceleração no HUD), <b>C</b> desmonta e '
     '<b>segurar R</b> solta o sopro na direção do olhar. Indo para a frente ela sobe ou desce conforme você olha; com sela ela paira parada. '
     'A tecla de inventário montado abre o inventário dela (sela, armadura, relíquia e atributos). Cada Wyvern tem velocidade e aceleração próprias, '
     'regenera sozinha e assusta zumbis, aranhas, creepers, esqueletos e slimes. Ela defende o dono, mas se o dono bater demais (75% da vida) ela volta a ser selvagem.',
     [crafting('wyvern_saddle'),
      note('O <b>Amuleto de Vínculo</b> guarda a sua Wyvern (direito nela) e solta de novo (direito num bloco). Segurando o direito por 1,5 s ele '
           '<b>teleporta a Wyvern até você</b>, até de outra dimensão (5 de mana).'),
      crafting('wyvern_bond_amulet')]),
    ('magicblocks:iron_wyvern_barding', 'As <b>Armaduras de Wyvern</b> cobrem costas, pescoço, cabeça e cauda da Wyvern domada. Cobre, Ferro, Ouro e Diamante '
     'são feitas com lingotes em volta do bloco; a de <b>Netherita</b> sai do Diamante na Mesa de Ferraria. As especiais partem da de Netherita. '
     '<b>Vidro</b> no Nature Infuser deixa a armadura invisível.',
     [table([('Instável', '14 de armadura, 3 de resistência. Cada sopro sorteia um elemento: <b>Água</b>, <b>Fogo vermelho</b> (só acende criaturas), <b>Raio</b> (atordoa) ou <b>Gelo</b> (congela e deixa lento)', 'Netherita + 4 Cristais Instáveis'),
             ('Manilium', '16 de armadura, 3,5 de resistência, placas com galáxia. Sem poder especial', 'Netherita + 4 Barras de Manilium'),
             ('Vazio', '17 de armadura, 4 de resistência. Todos os ataques <b>20% mais fortes</b>; sopro, bola de fogo, laser e golpes carregam 1 s antes e saem maiores (sopro roxo do vazio)', 'Netherita + 4 Barras e 4 Cristais do Vazio'),
             ('Metal Solar', '20 de armadura, 5 de resistência. O sopro vira <b>fogo</b> e todos os ataques queimam e dão dano extra de fogo', '<a href="fabricacao.html">Ritual</a>: a de Manilium no altar, 1 Bloco e 4 Barras de Metal Solar e 3 Blocos de Ferro')],
            head=('Armadura', 'Efeito', 'Receita')),
      crafting('iron_wyvern_barding'), crafting('unstable_wyvern_barding'), crafting('void_wyvern_barding')]),
    ('magicblocks:draconic_nest', 'O <b>Ninho de Treino Dracônico</b>: com o <b>Amuleto de Vínculo</b> guardando uma Wyvern, clique no ninho para ver as habilidades dela e '
     'trocar as <b>três equipadas</b>: uma de <b>Sopro</b>, uma de <b>Ataque Físico</b> e uma de <b>Mobilidade</b> (com teclas próprias para o golpe pesado e a mobilidade). '
     'Para ensinar uma habilidade nova, use o <b>Pergaminho de Habilidade</b> na própria Wyvern domada: ela aprende para sempre e o pergaminho é gasto. '
     'O <b>terceiro espaço</b> do inventário da Wyvern leva uma <b>relíquia</b>: a <b>Coroa do Rei das Wyverns</b> (ataques +20%, 20% menos dano recebido, '
     'velocidade +20% e aceleração +15%) ou as <b>Bolsas de Transporte</b> (um baú duplo nas costas, aberto com <b>B</b> montado; não sai enquanto tiver itens).',
     [crafting('draconic_nest'), crafting('wyvern_transport_bags')]),
    ('magicblocks:wyvern_king_spawn_egg', 'O <b>Rei das Wyverns</b> dorme numa caverna de uma <b>ilha redonda isolada</b> das Planícies do Vazio (50 blocos de vazio em volta). '
     'Ponha o <b>Coração do Eclipse</b> no pedestal na frente dele para acordá-lo. <b>Fase 1</b>, no chão: 1.500 de vida e no máximo 50 de dano por golpe; todo ataque '
     'tem <b>aviso dourado</b>, e se você desviar do mergulho de cabeça ele fica <b>atordoado 8 s</b>. Ao chegar a 0 ele destrói a ilha ("Hora de iniciar o voo!") e cresce: '
     '<b>fase 2</b> no ar, com 2.000 de vida, e <b>só ataques de Wyvern</b> tiram mais que 1. As Wyverns dos jogadores levam só 20% do dano dele. '
     'Se ninguém ficar na arena por 20 s, ele volta a dormir e a ilha volta.',
     [note('Solta 14 a 36 <b>Escamas Absolutas</b>, o <b>Coração do Rei</b>, o <b>Troféu de Wyvern</b> (uma mini Wyvern de asas de galáxia; vale como coração de chefe), '
           'o <b>Núcleo de Wyvern</b> (peça do Canhão de Dragão), o <b>Pergaminho do Rugido Desarmador</b> e, com 50% de chance, a <b>Coroa do Rei das Wyverns</b>.')]),
    ('magicblocks:cappy_spawn_egg', 'O <b>Cappy</b> é uma capivara pistoleira de chapéu de xerife e lenço verde que mora num <b>estande de tiro no deserto</b>. '
     'Converse com ele para fazer as <b>quatro provações</b> do Atirador. Só valem <b>armas de atirador</b> (arcos, bestas e armas de fogo): bater nele com outra coisa não adianta.',
     [table([('1. Alvos', 'Fique no quadrado do meio e derrube os alvos que aparecem', '3 níveis de XP e flechas'),
             ('2. Duelo', 'Duelo contra o Cappy. Saia das <b>marcas vermelhas</b> que ele põe no chão antes do tiro', 'XP e o <b>Revólver de Treino</b>'),
             ('3. Alvos em movimento', 'Primeiro entregue <b>10 cenouras douradas</b>; depois os alvos andam devagar (mire à frente)', 'XP e flechas'),
             ('4. O Juiz Dracônico', 'Luta de chefe com <b>três fases</b>: cada tiro dele é marcado no chão e, quando ele para para recarregar, é a sua chance. '
              'Com metade da vida ele solta o <b>dragão da Sentença</b>; no fim fica furioso. Na <b>Sentença</b>, saia do círculo ou se esconda', 'O <b>Chapéu de Atirador</b> e a escolha entre o <b>Manto do Atirador</b> e o <b>Posicionamento Estratégico</b>')],
            head=('Provação', 'Como é', 'Prêmio')),
      note('Cada vitória na última provação (revanches contam) tem <b>10%</b> de chance de soltar a <a href="armas-e-armaduras.html#draconic-sentence">Sentença Dracônica</a> '
           'e <b>15%</b> o troféu do Cappy. <b>Shift + direito</b> nele compra um <b>Revólver de Treino</b> por 5 moedas de prata. '
           'O nó mestre da <b>Árvore do Atirador</b> pede as quatro provações.')]),
    ('magicblocks:penitent_spawn_egg', 'O <b>Jardim das Almas Penitentes</b> é um bioma do Nether: relva azulada, flores que brilham, árvores penitentes, cemitérios, '
     'correntes penduradas, estátuas com placas e uma capela em ruínas com baú (o <b>Livro das Penitências</b> fica no atril). Aqui as almas que morreram devendo '
     'se ajoelham e pagam a penitência. <b>Penitentes</b> (24 de vida) <b>só atacam quem está de armadura</b>: sem armadura dá para passar em paz. '
     '<b>Carcereiros</b> (45 de vida) jogam a corrente de longe, puxam você para perto e te prendem por 2 s. Quebrar uma <b>Lápide</b> às vezes solta a alma presa: '
     'um Penitente zangado ou uma Essência Penitente.',
     [note('Penitentes soltam <b>Essência Penitente</b> e areia das almas; Carcereiros soltam <b>Corrente Espiritual</b>, ossos e, às vezes, correntes. '
           'A <a href="armas-e-armaduras.html#thorn-crown">Coroa de Espinhos da Morte</a> faz as criaturas do Jardim nunca atacarem você.')]),
    ('magicblocks:soul_altar', 'A <b>Morte</b> é a dona do Jardim das Almas Penitentes. O <b>Altar das Almas</b> fica no centro da <b>Prisão das Almas</b>, uma construção rara '
     'de pedra-negra no Jardim: clique nele com <b>4 Essências Penitentes</b> para chamá-la (520 de vida). Ela luta com a <b>foice</b> (Ceifada em meia-lua e Colheita, '
     'um avanço em linha que aplica Wither) ou com a <b>corrente</b> (Laço, que puxa e prende, e Giro em volta), trocando de arma a cada 2 ou 3 ataques. '
     'Com <b>50%</b> da vida ela <b>arranca a alma</b> dos jogadores: cada um faz o <b>Teste da Alma</b>, segurando <b>A e D</b> para manter a alma no centro da balança. '
     'Se alguém passar, a Morte fica <b>exposta</b> (de joelhos, leva 50% a mais); quem falha perde metade da vida. Com <b>20%</b> entra em fúria: fica mais rápida e '
     'correntes caem do teto em cima dos jogadores.',
     [note('Solta 3 a 5 Correntes Espirituais, 2 a 4 Essências Penitentes, a <a href="armas-e-armaduras.html#death-scythe">Foice da Morte</a> e, com 20% de chance, '
           'a <a href="armas-e-armaduras.html#thorn-crown">Coroa de Espinhos da Morte</a>.')]),
])

RECURSOS.extend([
    ('magicblocks:blaze_essence', 'A <b>Essência de Blaze</b> é o fogo vivo de um Blaze: drop raro (5%, +2% por nível de Pilhagem). No '
     '<a href="fabricacao.html#blazesteel">Nature Infuser</a>, uma barra de ferro com a essência vira uma <b>Barra de Blazesteel</b>.', []),
    ('magicblocks:blazesteel_ingot', 'A <b>Barra de Blazesteel</b> (barra de ferro + Essência de Blaze no Infusor) faz a '
     '<a href="armas-e-armaduras.html#blazesteel-chestplate">Armadura de Blazesteel</a> e o <a href="armas-e-armaduras.html#blazesteel-ring">Anel de Blazesteel</a>.', []),
    ('magicblocks:penitent_essence', 'A <b>Essência Penitente</b> é o resto de uma alma que pagou a penitência. Cai dos Penitentes do Jardim das Almas Penitentes; '
     '4 delas no Altar das Almas chamam <a href="criaturas.html#soul-altar">a Morte</a>.', []),
    ('magicblocks:spirit_chain', 'A <b>Corrente Espiritual</b>, que um dia prendeu almas, cai dos Carcereiros do Jardim das Almas Penitentes (e de 3 a 5 por vitória contra a Morte).', []),
    ('magicblocks:absolute_scale', 'Os despojos do <a href="criaturas.html#wyvern-king-spawn-egg">Rei das Wyverns</a>: <b>Escamas Absolutas</b> (14 a 36 por vitória), '
     'o <b>Coração do Rei</b> (sempre 1) e o <b>Núcleo de Wyvern</b>, a peça do <a href="armas-e-armaduras.html#dragon-cannon">Canhão de Dragão</a>.', []),
])

BLOCOS.extend([
    ('magicblocks:penitent_planks', 'A <b>madeira das árvores penitentes</b> do Jardim das Almas Penitentes: Tronco, Tábuas, Escada, Laje, Cerca e Portão Penitentes. '
     'A <b>Relva Penitente</b> cobre o chão do Jardim, a <b>Flor Penitente</b> (azul, brilha no escuro) vira corante ciano e as <b>Lápides</b> dos cemitérios às vezes soltam uma alma presa.',
     [crafting('penitent_planks'), crafting('penitent_stairs'), crafting('penitent_fence'), crafting('cyan_dye_from_penitent_flower')]),
])

MAGICOS.extend([
    ('magicblocks:capitalism_block', 'O <b>Bloco Mágico do Capitalismo</b> é vendido às vezes (10%) pelo <b>Clérigo mestre</b> por <b>128 esmeraldas</b>.',
     [table([('Na mão ao negociar', 'Toda troca custa só <b>1 item</b>', '10 por troca'),
             ('Shift + direito num aldeão', 'Repõe todas as trocas dele', '3'),
             ('Bater numa árvore', 'Derruba a árvore inteira', '1'),
             ('Na Escopeta Elemental', 'Os chumbos derrubam árvores e colhem e replantam plantações maduras', '-'),
             ('No Cajado Ancestral (segurar o direito)', '<b>Sol do Capitalismo</b>: um sol de esmeralda sobe ao céu por 10 s e os aldeões em volta jogam itens das trocas para você. Conquista "Lokolow, essa é pra você"', '12')])]),
])

ARMAS.extend([
    ('minecraft:bow', 'Na 1.0.298 o dano de todas as armas do Atirador foi rebalanceado, e cada arma mostra o dano na <b>primeira linha da descrição</b>. '
     '<b>Força</b>, <b>Fraqueza</b> e a <b>Runa da Gula</b> valem para as balas (na escopeta, cada chumbo leva uma parte). As armas de fogo ganharam animação de recarga em terceira pessoa.',
     [table([('Revólver de Mana', '15 (18 mirando)'), ('Pistola do Juramento', '20 (24 mirando), x1,5 no alvo jurado'),
             ('Pistola Improvisada', '5 (6 mirando)'), ('Pistola Instável', '12 (14 mirando)'), ('Revólver de Treino', '2'),
             ('Escopeta Elemental', '35 de perto'), ('Rifle de Caça', '15 (tiro na cabeça x1,5)'), ('Sentença Dracônica', '50; o dragão 20'),
             ('Rifle do Vazio', '9 (12 mirando)'), ('Canhão de Dragão', '35 direto, 45 mirando, 15 em área'),
             ('Arco comum', '6 a 10'), ('Arco de Caçador', '8 a 15'), ('Arco de Mana', '6 a 10; flecha de mana 10 a 15'),
             ('Mão do Atirador Morto', '12 a 20'), ('Zarabatana Goblin', '10 a 15 + veneno'), ('Estilingue de Cobre', '4 a 6 (conforme a munição e a puxada)')],
            head=('Arma', 'Dano'))]),
    ('magicblocks:improvised_pistol', 'A <b>Pistola Improvisada</b> é a primeira pistola do Atirador: cano de bambu e muita fé. Pente de <b>5 balas de chumbo</b>, '
     '<b>5 de dano</b> (6 mirando). O <b>esquerdo</b> atira, o <b>direito</b> mira e o <b>R</b> recarrega gastando <b>1 pepita de ferro por bala</b>.',
     [crafting('improvised_pistol')]),
    ('magicblocks:unstable_pistol', 'A <b>Pistola Instável</b> leva o Cristal Instável: pente de <b>8</b>, <b>12 de dano</b> (14 mirando) e <b>recarrega com mana</b>. '
     'Cada tiro sai de um elemento: <b>fogo</b> queima, <b>gelo</b> deixa lento e <b>choque</b> pula para o inimigo mais perto; a cor do cristal mostra o próximo tiro. '
     'Às vezes ela <b>falha e te dá um choque</b> (8%, 4% mirando). Habilidade fixa <b>Sobrecarga</b> (tecla <b>V</b>, 2 de mana): os 3 próximos tiros saem mais fortes, '
     'mas a chance de falha sobe para 20%.',
     [crafting('unstable_pistol')]),
    ('magicblocks:copper_slingshot', 'O <b>Estilingue de Cobre</b>: segure o direito para puxar e solte para atirar; quanto mais puxar, mais forte e mais longe. Mostra as duas mãos em primeira pessoa.',
     [table([('Pedregulho', '4 de dano'), ('Pepita de ferro', '6 de dano'), ('Pepita de ouro', '5 de dano e <b>ricocheteia</b> para outro inimigo'),
             ('Cascalho', '<b>Cega</b> por 2 s'), ('Areia', 'Cega por 2 s e pode <b>atordoar</b> por 2 s')], head=('Munição', 'Efeito')),
      crafting('copper_slingshot')]),
    ('magicblocks:oath_pistol', 'A <b>Pistola do Juramento</b>, de prata com runas e Garras do Alfa, atira balas de mana: tambor de <b>6</b>, '
     '<b>20 de dano</b> (24 mirando), <b>R</b> recarrega gastando 1 pepita de ferro por bala; sem mirar o tiro espalha um pouco. '
     'Habilidade fixa <b>Jurar</b> (tecla <b>V</b>, 1 de mana): jura o monstro na mira. Enquanto o juramento durar, todo tiro nele é <b>crítico (1,5x)</b> e o '
     '<b>persegue atravessando paredes</b>, mas você perde meio coração a cada 2 s, ignorando a armadura (uma runa dourada flutua sobre o alvo). '
     'Matar o alvo cumpre o juramento: <b>3 corações e 2 de mana</b> de volta. Guardar a pistola, se afastar ou jurar de novo quebra o juramento. '
     'As partes douradas podem ser <b>pintadas</b> com corante na bancada.',
     [crafting('oath_pistol')]),
    ('magicblocks:hunting_rifle', 'O <b>Rifle de Caça</b> é um rifle de pederneira carregado pela boca: <b>um tiro por recarga</b>. O <b>esquerdo</b> atira, '
     'segurar o <b>direito</b> leva a arma ao olho com <b>zoom</b> e o tiro sai certeiro (sem mirar ele espalha um pouco). O <b>R</b> recarrega: a pólvora e depois a '
     'pepita de ferro descem pelo cano (<b>1 pólvora e 1 pepita por tiro</b>). Bala reta de <b>15 de dano</b> e <b>50 blocos</b>, tiro na cabeça <b>x1,5</b>.',
     [crafting('hunting_rifle')]),
    ('magicblocks:draconic_sentence', 'A <b>Sentença Dracônica</b> é o rifle que o Cappy usa na última provação: coronha de madeira e o cano virando um dragão dourado. '
     'Atira como o Rifle de Caça, mas sem pólvora: cada recarga gasta só <b>1 pepita de ferro</b>, e cada tiro dá <b>50 de dano</b>. '
     'Habilidade fixa <b>Dragão</b> (tecla <b>V</b>, 1 de mana, descansa 8 s): solta um <b>dragão japonês</b> que serpenteia atrás da última criatura que você acertou '
     '(ou de quem estiver na mira), morde e incendeia quem encostar (20 de dano). Ele não atravessa blocos.',
     [note('Não tem receita: <b>10%</b> de chance a cada vitória contra o <a href="criaturas.html#cappy-spawn-egg">Cappy</a> na última provação (revanches contam).')]),
    ('magicblocks:dead_marksman_hand', 'A <b>Mão do Atirador Morto</b> é uma besta de madeira podre agarrada por uma luva de ossos que se mexe sozinha. '
     'Segure o direito para armar o virote, como uma besta; armada, o direito dispara e a <b>Mão mira sozinha</b> no alvo dela (primeiro quem te ataca, depois o de menos vida). '
     '15% das vezes ela <b>discorda</b> e atira no monstro mais forte. <b>12 a 20 de dano</b> e 35% de chance de <b>Wither</b>. Depois de 3 minutos sem matar ela fica '
     '<b>com fome</b> e aperta a sua mão (meio coração a cada 5 s); 5 abates em 30 s a deixam <b>saciada</b> por 20 s (arma duas vezes mais rápido e não discorda). '
     'Usa flechas ou, sem elas, ossos. Conta como arco para a Árvore do Atirador.',
     [note('Não tem receita: só em baús de masmorras, postos avançados de saqueadores, mansões da floresta, cidades antigas, fortalezas e bastiões.')]),
    ('magicblocks:training_revolver', 'O <b>Revólver de Treino</b> é o que o Cappy usa nos duelos: balas de chumbo de <b>2 de dano</b>, tambor de 6, '
     '<b>inquebrável</b> e a recarga <b>não gasta mana</b>.',
     [note('Prêmio da segunda provação do <a href="criaturas.html#cappy-spawn-egg">Cappy</a>, ou compre dele (Shift + direito) por 5 moedas de prata.')]),
    ('magicblocks:gunslinger_hat', 'O <b>Chapéu de Atirador</b> (o chapéu de xerife do Cappy) dá <b>+15% de dano com armas de atirador</b>, na cabeça ou no slot de cabeça do Curios. '
     'Como capacete protege como o de diamante. Inquebrável.',
     [note('Prêmio da última provação do <a href="criaturas.html#cappy-spawn-egg">Cappy</a>.')]),
    ('magicblocks:gunslinger_mantle', 'Depois da última provação, o Cappy deixa escolher <b>um</b> de dois prêmios. O <b>Manto do Atirador</b> é um peitoral com a proteção do de ferro: '
     'armas de atirador <b>carregam e recarregam 15% mais rápido</b> e você anda <b>20% mais rápido</b>. O <b>Posicionamento Estratégico</b> é uma habilidade ativa da '
     'Árvore do Atirador (botão de bater, <b>1 de mana</b>, recarga de 8 s): teleporta você até <b>15 blocos</b> para onde está mirando (no máximo 3 blocos acima ou abaixo), '
     'deixando um rastro de dash. Ela aparece na árvore como presente do Cappy e não pode ser comprada.', []),
    ('magicblocks:dragon_cannon', 'O <b>Canhão de Dragão</b> é uma manopla de Metal Solar vestida na mão e no antebraço, com o Núcleo do Eclipse e o Núcleo de Wyvern. '
     'Segure o <b>direito</b> para mirar (zoom leve e retículo); o <b>esquerdo</b> dispara uma <b>lança dourada de energia solar</b> por segundo, com coice. '
     'A lança explode na primeira criatura ou bloco (some depois de 50 blocos): <b>35 de dano direto</b> (45 mirando) e <b>15 em área</b>. Acerto direto gasta a '
     'armadura do alvo (uma peça sorteada perde 25 de durabilidade, as outras 10). Nunca quebra nem acende blocos. Só na mão principal. Usa a Árvore do Atirador.',
     [crafting('dragon_cannon'),
      note('O <b>Núcleo do Eclipse</b> sai de um <a href="fabricacao.html#eclipse-core">ritual</a> e o <b>Núcleo de Wyvern</b> cai do '
           '<a href="criaturas.html#wyvern-king-spawn-egg">Rei das Wyverns</a>.')]),
    ('magicblocks:iron_shield', 'Os <b>Escudos de material</b>: Pedra, Ferro, Ouro, Diamante e Netherita, e das armaduras do mod (Mago, Elemental, Abissal, Manilium, Leviatã, '
     'Celestial, Wyvern e Mithril). Defendem como o escudo comum, mudando a textura e a durabilidade. <b>Qualquer escudo na mão</b> (em qualquer mão, mesmo sem levantar) '
     'tira um pouco de cada dano: 0,5 o de madeira, 1 o de ferro, 1,5 o de diamante e 2 do de netherita para cima.',
     [note('Bancada: um escudo no meio e 4 do material em cruz (o Celestial usa o Escudo do Leviatã e Barras de Manilium).'),
      crafting('iron_shield'), crafting('diamond_shield'), crafting('netherite_shield')]),
    ('magicblocks:blazesteel_chestplate', 'A <b>Armadura de Blazesteel</b>: placas escuras com detalhes dourados, ombreiras grandes e núcleos laranja que brilham no escuro. '
     'Defesa de diamante, um pouco mais resistente. Com o <b>conjunto completo</b> você fica <b>imune ao fogo</b>.',
     [crafting('blazesteel_helmet'), crafting('blazesteel_chestplate'), crafting('blazesteel_leggings'), crafting('blazesteel_boots')]),
    ('magicblocks:blazesteel_ring', 'O <b>Anel de Blazesteel</b> vai no slot de anel ou de bracelete do Curios e dá <b>+20% de mana máxima</b>. No '
     '<a href="fabricacao.html">Altar de Rituais</a> o fogo dentro dele desperta: é a base dos três <b>braceletes do Nether</b>. Os braceletes funcionam no inventário, '
     'na mão secundária ou no Curios (o do Curios tem prioridade e só cabe um lá); <b>G</b> liga e desliga e passa pelos três (com o Talismã, agachado + G). '
     'Braceletes, o Bracelete de Slime e o Orbe do Iniciante <b>não se perdem ao morrer</b>.',
     [crafting('blazesteel_ring')]),
    ('magicblocks:crimson_bracelet', 'O <b>Bracelete Carmesim</b> põe um círculo mágico de fogo carmesim na palma da mão. De mão vazia, o <b>esquerdo</b> dispara '
     '<b>mini bolas de fogo</b> (10 de dano, 6 cargas); a mana só é gasta ao recarregar, <b>1 para cada 3 cargas</b> (R recarrega, ou sozinho quando acabam). '
     '<b>Segurar o direito</b> aquece uma barra; ao soltar sai uma <b>bola de fogo vermelha</b> muito rápida, de até <b>35 de dano</b>, que gasta todas as cargas.',
     [note('<a href="fabricacao.html#crimson-bracelet">Ritual</a>: Anel de Blazesteel no altar com 4 Essências de Blaze, 2 Essências de Mana e 2 Cargas de Fogo.')]),
    ('magicblocks:celestial_bracelet', 'O <b>Bracelete Celeste</b> cria círculos de luz celeste. <b>Pulo duplo</b> cria plataformas 3x3 embaixo dos pés: pular sobe, agachar desce, '
     'e o voo acaba ao pisar num bloco, com outro pulo duplo ou sem mana (1 de mana a cada 5 s, 4 vezes mais em luta de chefe, até 20 blocos acima do chão). '
     'De mão vazia, <b>segurar o direito</b> cria um <b>escudo na frente</b> (2 de mana, aguenta 300 de dano); com ele ativo, o <b>esquerdo</b> lança um '
     '<b>escudo grande 3x3</b> que dura até 10 s e é uma parede para quem não é aliado. Os escudos só protegem pela frente, e você e seus aliados atacam através deles.',
     [note('<a href="fabricacao.html#celestial-bracelet">Ritual</a>: Anel de Blazesteel no altar com 4 Essências de Mana, 2 Membranas de Phantom, 1 Lápis-lazúli e 1 Cogumelo de Mana.')]),
    ('magicblocks:light_bracelet', 'O <b>Bracelete de Luz</b> ilumina em volta sem gastar mana. De mão vazia, o <b>esquerdo</b> usa a <b>Luz Restauradora</b>: cura <b>20% da vida máxima</b> '
     'de quem estiver na mira (1 de mana); sem alvo, olhando para baixo, cura você. <b>Segure o direito</b> para carregar o <b>clarão</b> e solte com a carga cheia (2 de mana): '
     'quem não for aliado e estiver olhando fica com a tela branca por 2 s, e os mobs ficam atordoados. Paredes protegem do clarão, que leva 8 s para recarregar.',
     [note('<a href="fabricacao.html#light-bracelet">Ritual</a>: Anel de Blazesteel no altar com 4 Essências de Mana, 2 Maçãs Douradas, 1 Fruta de Mana e 1 Poção de Cura Instantânea II.')]),
    ('magicblocks:death_scythe', 'A <b>Foice da Morte</b>: arma pesada que seca a vida do alvo a cada golpe (<b>Wither por 3 s</b>) e, ao matar, colhe a alma e <b>cura 2 corações</b>.',
     [note('Sempre cai da <a href="criaturas.html#soul-altar">Morte</a>.')]),
    ('magicblocks:thorn_crown', 'A <b>Coroa de Espinhos da Morte</b> vai na cabeça ou no slot de cabeça do Curios. Penitentes e Carcereiros <b>nunca atacam você</b>, mas o resto do mundo '
     'machuca <b>20% mais</b>. <b>Segunda morte</b>: uma vez a cada 10 minutos, um golpe fatal te deixa com <b>4 corações</b> e solta uma onda de almas que empurra tudo em volta.',
     [note('Drop raro da <a href="criaturas.html#soul-altar">Morte</a> (20%).')]),
])
for _lst in (ARMAS, RECURSOS):   # textos que mudaram na 1.0.298 e depois
    for _i, _e in enumerate(_lst):
        if _e[0] == 'magicblocks:mana_revolver':
            _lst[_i] = (_e[0], _e[1].replace('<b>7 de dano</b> (9 mirando)', '<b>15 de dano</b> (18 mirando)'), _e[2])



# ---- Novidades da 1.0.316 em diante e do Magic Update (22-12): Reino das Nuvens e harpias, Lagos de Lava,
# braceletes novos, armaduras de mago, Cirrita e a Foice da Morte nova.
HARPY_SKILLS = table([
    ('Rajada de Asas', 'Ativa (mão vazia): bate as asas, <b>6 de dano</b> e joga longe tudo num cone de 14 blocos. Com <b>Penas Cortantes</b>, +8 (14 no total).', '1'),
    ('Rasante', 'Ativa (voando, mão vazia): segure para mirar e solte. Mergulha acertando tudo no caminho; <b>Mergulho Mortal</b> dá +25% e deixa lento.', '1'),
    ('Investida em Parafuso', 'Ativa: gira como uma broca uns 10 blocos para a frente, atravessando e acertando vários.', '1'),
    ('Penas Leves', 'A forma gasta 1 de mana a cada <b>30 s</b> em vez de 15 s.', '-'),
    ('Garras de Rapina / Plumagem Densa', '+10% de dano / +10% de redução de dano transformada.', '-'),
    ('Corrente Ascendente', 'Sobe mais rápido voando (segure o pulo).', '-'),
    ('Harpia Real', 'O nó final: asas maiores com penas douradas, crista maior, <b>+15% de dano</b> e voo mais rápido. Libera a pintura das penas.', '-'),
    ('Grito da Tempestade', 'Ativa (missão 1 da Líder Renegada): coroa de seis raios, joga longe tudo em 7 blocos com <b>10 de dano</b>; os 4 mais perto levam um raio (+6, atordoados) e o eco do trovão dá mais 5.', '-'),
    ('Coroa de Vento', 'Passiva (missão 4 da Líder Renegada): depois de 3 s sem levar dano, uma coroa de vento anula o próximo golpe, joga longe quem bateu e dá Velocidade II por 2 s.', '-'),
    ('Asas de Comando', 'Passiva (missão 5 da Líder Renegada): as harpias selvagens te deixam em paz e as de perto atacam quem te machuca, com Força e Velocidade por 10 s.'),
    ('Garra do Falcão', 'Ativa (missão 2 da Líder Renegada): voando, segure 2 s, marque um alvo e solte para mergulhar (<b>20 de dano</b>, o alvo cai e fica lento) e voltar para o alto.', '-'),
    ('Olhos de Águia', 'Atacando de cima, +20% de dano.', '-'),
    ('Fogo', 'Elemento (missão 5): <b>Alma de Fogo</b> (imune a fogo transformada), <b>Voo Flamejante</b> (segure 3 s: voa e ataca mais rápido nas próprias chamas, perdendo 1 coração por segundo; quem encosta pega fogo) e <b>Canhão de Chamas</b> (bola de fogo dos pés, 10 de dano em 2,5 blocos, sem quebrar blocos).', '-'),
    ('Folha', 'Elemento: <b>Alma da Floresta</b> (Regeneração perto da natureza), <b>Escudo de Folhas</b> (uma folha gigante segura um golpe e vira espinhos; recarga de 1,5 min) e <b>Reforços da Natureza</b> (segure 2 s: 3 abelhas lutam por você e o pólen cura).', '-'),
    ('Água', 'Elemento: <b>Voo Aquático</b> (rápida na água, fôlego 70% maior), <b>Corrente Marinha</b> (segure 2 s: redemoinho que puxa, afoga e explode no fim) e <b>Tempestade</b> (chuva em 10 blocos: os outros ficam 20% mais lentos e cai um raio a cada 2 s).', '-'),
    ('Raio', 'Elemento: <b>Para-Raios</b>, <b>Dash Relâmpago</b> (o choque salta para até 3 inimigos) e <b>Voo da Luz</b> (dispara no dobro da velocidade, com um clarão que cega quem está a 6 blocos).', '-'),
], head=('Habilidade', 'O que faz', 'Mana'))

CRIATURAS.extend([
    ('magicblocks:harpy_necklace', 'O <b>Colar da Harpia</b> transforma você em <b>harpia</b>: vestido, <b>Shift + segurar o direito</b> de mão vazia. '
     'Transformada você <b>voa</b> (pule duas vezes), não leva dano de queda, recebe <b>25% menos dano</b> e causa <b>15% mais</b>; gasta 1 de mana a cada 15 s. '
     'Voando, os itens das mãos ficam presos nos pés. O colar tem uma árvore própria de habilidades (espaços <b>Usar</b> e <b>Segurar Bater</b>), '
     'pode ser pintado com corantes na bancada e <b>não se perde ao morrer</b>. Em <b>Forma</b> você escolhe a aparência: Harpia, Rainha (com a Harpia Real), '
     'Viajante (com o colar da Viajante) ou Renegada (missão 3 da Líder Renegada).',
     [note('Prêmio da primeira <b>Corrida de Aros</b> da <a href="criaturas.html#rainha-das-harpias">Rainha das Harpias</a>. '
           'Juntando com a <b>Pena do Viajante</b> na bancada vira o <b>Colar da Harpia Viajante</b> (libera a forma Viajante).'),
      crafting('traveler_necklace'), HARPY_SKILLS]),
    ('magicblocks:harpy_mane', 'A <b>Crina de Harpia</b> vai na cabeça (ou no slot de cabeça do Curios): as transformações gastam mana <b>na metade do ritmo</b> '
     '(o tempo entre cada desconto dobra). Vale para a harpia, o gorila e as outras formas.',
     [note('Prêmio da primeira vitória no <b>duelo</b> contra a <a href="criaturas.html#rainha-das-harpias">Rainha das Harpias</a>.')]),
])

RECURSOS.extend([
    ('magicblocks:cirrita_ingot', 'A <b>Cirrita</b> é o metal do céu. O <b>Minério de Cirrita</b> só aparece nas ilhas do <a href="estruturas.html#reino-das-nuvens">Reino das Nuvens</a> '
     'e precisa de picareta de ferro. Ele solta <b>Cirrita Bruta</b>, que só assa na <b>Fornalha Natural</b> (com energia de natureza): <b>15 s</b> por barra. '
     'Na fornalha comum não funciona. A Harpia Viajante também vende Cirrita Bruta.',
     [note('Minério de Cirrita &rarr; Cirrita Bruta &rarr; Fornalha Natural &rarr; Barra de Cirrita.')]),
    ('magicblocks:cloud_berry', 'A <b>Baga-de-Nuvem</b> cresce nas plantações do Reino das Nuvens (plante a baga como semente; madura, ela brilha). '
     'Mata a fome (3) e é a <b>moeda da Harpia Viajante</b>.', []),
    ('magicblocks:traveler_feather', 'A <b>Pena do Viajante</b> só aparece em algumas visitas da <a href="criaturas.html#harpia-viajante">Harpia Viajante</a> '
     '(uma por visita), trocada por <b>64 Bagas-de-Nuvem</b> e uma Barra de Cirrita. Com o Colar da Harpia na bancada vira o <b>Colar da Harpia Viajante</b>.',
     [crafting('traveler_necklace')]),
    ('magicblocks:living_ember', 'A <b>Brasa Viva</b> cai das <a href="criaturas.html#borbulha">Borbulhas</a> derrubadas antes de estourar (35%), nos <b>Lagos de Lava</b> do Nether.', []),
    ('magicblocks:ash_feather', 'A <b>Pena de Cinzas</b> cai da <a href="criaturas.html#garca-de-cinzas">Garça de Cinzas</a>, nos <b>Lagos de Lava</b> do Nether (0 a 2, mais com Pilhagem).', []),
])

BLOCOS.extend([
    ('magicblocks:cloud_block', 'Os blocos do <b>Reino das Nuvens</b>. A <b>Nuvem</b> e a <b>Nuvem Densa</b> são fofas: cair nelas dá só <b>20% do dano de queda</b>, '
     'e nuvens coladas viram uma massa só, sem grade por dentro. Os <b>Cristais de Cirrita</b> enfeitam as ilhas, a <b>Flor Celeste</b> e as <b>Folhas Celestes</b> '
     'brilham, e o <b>Ovo de Harpia</b> fica nos ninhos: quebrar um deixa bravas as harpias num raio de 24 blocos.',
     [table([('Nuvem / Nuvem Densa', 'Blocos das ilhas; dano de queda reduzido a 20%.'),
             ('Cristal de Cirrita', 'Decoração das ilhas soltas; a Harpia Viajante vende.'),
             ('Flor Celeste', 'Flor que brilha (luz 9).'),
             ('Folhas Celestes', 'Folhas da Árvore Celeste da praça.'),
             ('Ovo de Harpia', 'Luz fraca; quebrar irrita as harpias por perto.')], head=('Bloco', 'Como é'))]),
])

ARMAS.extend([
    ('magicblocks:cirrita_sword', 'As <b>ferramentas de Cirrita</b> são leves e rápidas, com <b>+35% de dano</b>, e mineram como diamante (durabilidade 1700). '
     'A <b>Espada de Cirrita</b> joga o alvo <b>para o alto</b> a cada golpe.',
     [crafting('cirrita_sword'), crafting('cirrita_pickaxe'), crafting('cirrita_axe')]),
    ('magicblocks:blazesteel_sword', 'A <b>Espada de Blazesteel</b> tem a lâmina longa forjada em blazesteel, com um <b>fio de brasa</b> no meio que brilha no escuro. '
     '<b>30 de dano</b> e cada golpe <b>põe fogo</b> no alvo por 5 s. Não queima na lava. É uma espada comum: classe <b>Guerreiro</b> e árvore da Espada.',
     [crafting('blazesteel_sword')]),
    ('magicblocks:wind_route', 'A <b>Rota do Vento</b>: óculos de aviador com uma pena. Vai na cabeça (capacete ou Curios). Voando de <b>elytra, wyvern ou harpia</b>, '
     'aparecem <b>aros de vento</b> uns 10 blocos à frente; passar por dentro dá um impulso.',
     [note('Vendida pela <a href="criaturas.html#harpia-viajante">Harpia Viajante</a> por 32 Bagas-de-Nuvem.')]),
    ('magicblocks:blade_bracelet', 'O <b>Bracelete de Lâminas</b> põe <b>espadas de mana</b> nas suas costas, apontadas para a mira. Tudo de mão vazia: '
     '<b>segurar o direito</b> cria uma espada por segundo (2 de mana cada), até <b>5</b>; o <b>esquerdo</b> arremessa uma por clique (<b>20 de dano</b>, mais o bônus '
     'de Inteligência e Força). Quando você é atacado, uma espada guardada entra na frente, <b>bloqueia o golpe</b> e some. Corantes na bancada pintam as espadas; '
     'juntando com uma <b>Barra de Ignus</b>, sem espadas guardadas o esquerdo dispara uma nova por 1 de mana.',
     [note('<a href="fabricacao.html#blade-bracelet">Ritual</a>: Anel de Blazesteel no altar com 4 Essências de Mana e 2 Espadas de Diamante.')]),
    ('magicblocks:portal_bracelet', 'O <b>Bracelete de Portais</b> abre dois portais ligados. De mão vazia, o <b>esquerdo</b> dispara a ponta vermelha e o <b>direito</b> a azul. '
     'Na parede o portal tem 2 blocos de altura; no chão e no teto, 1. Dá para <b>ver o outro lado</b>, tudo atravessa (até projéteis) e você mantém o embalo. '
     'Desligado, os portais somem; ligado, voltam no mesmo lugar e mantêm os chunks carregados.',
     [note('<a href="fabricacao.html#portal-bracelet">Ritual</a>: Anel de Blazesteel no altar com 2 Essências de Mana, 2 Pérolas do Ender, 2 Obsidianas, '
           '1 Cristal de Teleporte e 1 Fragmento de Espelho das Almas.')]),
    ('magicblocks:smoldering_bracelet', 'O <b>Bracelete Fumegante</b> é a evolução do Carmesim: hastes de blaze flutuam em volta do pulso. Ligado, '
     '<b>segurar o direito</b> de mão vazia solta <b>tiros de fogo</b> (9 de dano) que aceleram de 1 a 4 por segundo. Não tem munição: cada tiro <b>esquenta a mão</b> '
     '(barra na mira), que esfria 10% a cada 10 s; se encher, gasta <b>2 de mana</b> e esfria de vez. Batendo com o círculo ligado há <b>50%</b> de chance de um '
     '<b>soco de fogo</b> (+6, põe fogo e empurra). Com dois Fumegantes e as duas mãos livres, atira com as duas. Conta para <b>Mago, Atirador e Lutador</b>.',
     [note('<a href="fabricacao.html#smoldering-bracelet">Ritual</a>: Bracelete Carmesim no altar com 4 Varas de Blaze, 1 Barra de Blazesteel, '
           '2 Essências de Blaze e 1 Orbe de Mana (10.000 de energia).')]),
    ('magicblocks:wind_bracelet', 'O <b>Bracelete do Vento</b> (por enquanto só no criativo): de mão vazia, <b>segurar o direito</b> solta um vento contínuo que empurra tudo '
     'para onde você mira, sem dano (1 de mana a cada 5 s); o <b>esquerdo</b> dá uma rajada para a frente que joga <b>você</b> para trás. Depois do impulso você não '
     'leva dano de queda por alguns segundos.', []),
    ('magicblocks:infernal_mage_robe', 'A <b>Armadura de Mago Infernal</b>: chapéu de aba larga com borlas, gola em camadas, mangas de sino e saia em 3 camadas, com peças '
     'de metal escuro. Defesa de <b>diamante</b>. O <b>conjunto completo</b> dá <b>+4 de mana máxima</b>, <b>Resistência ao Fogo</b> e <b>+10% de dano de fogo</b> '
     '(e as hastes de blaze aparecem).',
     [note('A <b>Malha de Blazesteel</b> (Tecido de Mago + Barra de Blazesteel, sem forma) é o material; as peças também levam Tecido Mágico Selvagem.'),
      crafting('blazesteel_mesh'), crafting('infernal_mage_hat'), crafting('infernal_mage_robe'), crafting('infernal_mage_pants'), crafting('infernal_mage_boots')]),
    ('magicblocks:manilium_sorcerer_coat', 'A <b>Armadura de Feiticeiro de Manilium</b>: sobretudo comprido com acabamentos verde-água, chapéu de ponta caída e o círculo mágico. '
     'Defesa de <b>netherita</b>. O <b>conjunto completo</b>: imune ao void, mana volta <b>25% mais rápido</b>, <b>+5% de dano mágico</b>, <b>-35% de dano mágico recebido</b>, '
     'feitiços vão <b>25% mais longe</b> e um <b>campo de força</b> que bloqueia um golpe e recarrega em 10 s (contorno azul nos ícones quando está pronto).',
     [note('O <b>Tecido de Manilium</b> sai do <a href="fabricacao.html#manilium-cloth">ritual</a>: Barra de Netherita no altar com Tecido de Mago, Linha de Mana e '
           'Essência de Mana. Cada peça é a de <b>netherita</b> + Tecido de Manilium na <b>mesa de ferraria</b> com o molde de Manilium.'),
      smithing3('magicblocks:manilium_upgrade_smithing_template', 'minecraft:netherite_chestplate', 'magicblocks:manilium_cloth', 'magicblocks:manilium_sorcerer_coat')]),
])

for _lst in (ARMAS,):   # textos que mudaram no Magic Update
    for _i, _e in enumerate(_lst):
        if _e[0] == 'magicblocks:death_scythe':
            _lst[_i] = (_e[0], 'A <b>Foice da Morte</b> fica entre a lança e a espada: <b>25 de dano</b>, do tamanho de uma lança, com a lâmina lá na frente. '
                        'Cada golpe seca a vida do alvo (<b>Wither por 3 s</b>); matar colhe a alma, <b>cura 2 corações</b> e devolve <b>3% da durabilidade</b> '
                        '(10% num chefe). Conta como espada e como lança (<b>Guerreiro e Lanceiro</b>). Na Mesa de Maestria ela não abre árvore: abre só o espaço '
                        'de habilidade, onde vai uma habilidade que você já aprendeu nas árvores da <b>Espada</b> ou da <b>Lança</b>.', _e[2])
        elif _e[0] == 'magicblocks:celestial_bracelet':
            _lst[_i] = (_e[0], _e[1] + ' <b>Modo guarda</b>: com espada, machado ou lança na mão e a outra mão livre, <b>Shift + segurar o direito</b> ergue o '
                        'escudo pequeno na outra mão (conta como escudo para as classes de escudo).', _e[2])

import dados_criaturas
dados_criaturas.CRIATURAS_DADOS.extend([
    dict(key='harpia', name='Harpia', egg='harpy_spawn_egg', model='proc:harpy', loot='harpy',
         spawn='<b>Nativa</b>: anda pelo <a href="estruturas.html#reino-das-nuvens">Reino das Nuvens</a> e renasce 10 minutos depois de morrer. '
               '<b>Selvagem</b>: voa pelo mundo, rodeando no ar.',
         desc='30 de vida. Toda <b>rajada</b> mostra antes uma faixa vermelha no chão (aviso) e só sai depois: dá para desviar. A harpia cansa a cada 2 rajadas. '
              'As nativas defendem o reino dos monstros, enxergam através das paredes e avisam as outras; as selvagens atacam o jogador sozinhas. '
              'Quebrar um <b>Ovo de Harpia</b> deixa bravas as harpias em volta.'),
    dict(key='rainha-das-harpias', name='Rainha das Harpias (chefe)', egg='harpy_queen_spawn_egg', model='proc:harpy_queen',
         spawn='No trono do palácio do <a href="estruturas.html#reino-das-nuvens">Reino das Nuvens</a>; as provas são na arena atrás dele.',
         desc='Treinadora do reino, com as <b>Provas do Céu</b>: <b>1.</b> Defesa do Ninho (a pé, 3 minutos de ondas de monstros); <b>2.</b> Corrida de Aros '
              '(25 aros em volta da cidade; a primeira vez dá o <b>Colar da Harpia</b>); <b>3.</b> Tempestade (fique dentro do círculo enquanto as rajadas tentam '
              'te jogar para fora); <b>4.</b> Duelo no ar com barra de chefe (5.000 de vida): na metade vira a fase aérea, e no golpe final você corre pela coroa. '
              'A primeira vitória dá a <b>Crina de Harpia</b>. Depois dá para pedir revanche.',
         drops=[('magicblocks:harpy_necklace', '1', 'Corrida de Aros (1ª vez)'), ('magicblocks:harpy_mane', '1', 'duelo (1ª vitória)')]),
    dict(key='harpia-viajante', name='Harpia Viajante', egg='traveler_harpy_spawn_egg', model='proc:traveler_harpy',
         spawn='Aparece de vez em quando perto de um jogador no mundo normal, como o Vendedor Ambulante, e vai embora depois de uns 40 minutos.',
         desc='Mensageira que troca coisas do céu por <b>Baga-de-Nuvem</b>: Cirrita Bruta (24), Cristal de Cirrita (12), Nuvens, Flores e Folhas Celestes, '
              'poção, Ovo de Harpia (20) e a <b>Rota do Vento</b> (32). Em algumas visitas vende a <b>Pena do Viajante</b>. Se apanhar, foge e não volta naquela visita.'),
    dict(key='harpia-renegada', name='Harpia Renegada', egg='renegade_harpy_spawn_egg', model='proc:renegade_harpy', loot='harpy',
         spawn='No <a href="estruturas.html#ninho-das-renegadas">Ninho das Renegadas</a>, no topo dos picos irregulares, congelados e pedregosos.',
         desc='Harpias brancas com detalhes vermelhos que largaram o Reino das Nuvens. <b>Neutras</b>: defendem o ninho dos monstros e revidam se apanharem. '
              'Provocam quem passa usando a Crina da Rainha.'),
    dict(key='salamandra-de-vidro', name='Salamandra de Vidro', egg='glass_salamander_spawn_egg', model='proc:glass_salamander',
         spawn='<b>Lagos de Lava</b> (Nether), andando sobre a lava.',
         desc='Lagarto de vidro vulcânico com o fogo aparecendo por dentro (20 de vida). <b>Neutra</b>: só ataca quem bate nela. Com água (balde, poção de água '
              'ou entrando na água) vira <b>estátua de obsidiana</b> por 10 s: não anda, não apanha, e a picareta tira até 3 vidros dela.'),
    dict(key='garca-de-cinzas', name='Garça de Cinzas', egg='ash_heron_spawn_egg', model='proc:ash_heron', loot='ash_heron',
         spawn='<b>Lagos de Lava</b> (Nether), dentro dos lagos rasos.',
         desc='Ave alta de pernas de basalto que pesca na lava (12 de vida). <b>Pacífica</b>: se alguém chega perto sem se agachar, ou se apanha, levanta voo '
              'soltando cinza e pousa uns 3 s depois.'),
    dict(key='borbulha', name='Borbulha', egg='lava_bubble_spawn_egg', model='proc:lava_bubble', loot='lava_bubble',
         spawn='<b>Lagos de Lava</b> (Nether): nasce em bando quando um gêiser entra em erupção, ou sobre a lava.',
         desc='Bolha de lava viva (6 de vida) que anda aos pulos, até por cima da lava. Perto do alvo, <b>estoura</b>: queima, empurra e acende o chão em volta. '
              'Estourando não deixa nada; derrubada antes, solta Creme de Magma e Brasa Viva.'),
    dict(key='esmeralda-colossal', name='Esmeralda Colossal (chefe)', egg='colossal_emerald', model='proc:colossal_emerald',
         link='estruturas.html#caverna-de-esmeralda',
         spawn='Na <a href="estruturas.html#caverna-de-esmeralda">Caverna de Esmeralda</a>, um bloco gigante de esmeralda adormecido entre os cristais.',
         desc='Chefe de <b>1.000 de vida</b> feito de esmeralda: <b>só picaretas ferem ela</b>. Pula pela arena, ergue cristais que a curam e se cura '
              'de novo em certos pontos da vida. Derrotada, solta o <b>Coração de Esmeralda</b> (usado na Picareta de Esmeralda) e às vezes o <b>Mini Colosso</b>.',
         drops=[('magicblocks:emerald_heart', '1', '100%'), ('minecraft:emerald', '24', '100%'), ('minecraft:emerald_block', '6', '100%'),
                ('minecraft:diamond', '6', '100%'), ('minecraft:netherite_scrap', '2', '100%'), ('minecraft:nether_star', '1', '100%'),
                ('magicblocks:mana_essence', '6', '100%'), ('minecraft:enchanted_book', '1', '100%'), ('magicblocks:small_colossus', '1', '5%')]),
    dict(key='principe-das-esmeraldas', name='Príncipe das Esmeraldas (chefe)', egg='emerald_prince', model='proc:emerald_prince',
         link='estruturas.html#caverna-de-esmeralda',
         spawn='Na <a href="estruturas.html#caverna-de-esmeralda">Caverna de Esmeralda</a>: desperte a Colossal com a <b>Picareta de Esmeralda</b> no inventário.',
         desc='A versão desperta da Esmeralda Colossal, mais forte. Além do que a Colossal solta, dá <b>Essência de Minerador</b>, <b>Orbe de Mana</b>, '
              'um <b>Lingote de Netherite</b> e o troféu <b>Coração do Príncipe das Esmeraldas</b>. A chance do Mini Colosso sobe para 20%.',
         drops=[('magicblocks:emerald_prince_heart', '1', '100%'), ('magicblocks:miner_essence', '1', '100%'), ('magicblocks:mana_orb', '1', '100%'),
                ('minecraft:netherite_ingot', '1', '100%'), ('minecraft:emerald_block', '16', '100%'), ('magicblocks:emerald_heart', '1', '100%'),
                ('magicblocks:small_colossus', '1', '20%')]),
    dict(key='mini-colosso', name='Mini Colosso', egg='small_colossus', model='proc:mini_colossus', entry='magicblocks:small_colossus',
         spawn='Nasce do bloquinho <b>Mini Colosso</b>, que cai da Esmeralda Colossal (5%) e do Príncipe das Esmeraldas (20%).',
         desc='A Colossal em miniatura. Dome com <b>Esmeraldas</b>; cresce em 3 estágios (150 dias, ou mais rápido com Blocos de Esmeralda): '
              'segue você, depois atira estilhaços nos monstros, e no estágio 3 vira uma montaria que rola e dá investidas.'),
    dict(key='mestre-andarilho', name='Mestre Andarilho', egg='camp_master', model='skin', layers=[('camp_master.png', None, False)],
         spawn='No <a href="estruturas.html#acampamento">Acampamento</a> das planícies.',
         desc='Mestre de armas do Acampamento (2.000 de vida): dá os <b>treinos de espada, lança e adaga</b>. Se não houver um Caçador por perto, '
              'chama um para o acampamento.'),
    dict(key='cacador', name='Caçador', egg='camp_hunter', model='skin', layers=[('camp_hunter.png', None, False)],
         spawn='No <a href="estruturas.html#acampamento">Acampamento</a>, junto do Mestre Andarilho.',
         desc='Caçador de chapéu de couro e aljava. Clique nele com <b>Orelhas de Goblin</b> na mão: paga <b>2 a 4 Moedas de Prata</b> por orelha.'),
    dict(key='mago-midas', name='Mago Midas', egg='midas_piglin_spawn_egg', model=None,
         spawn='Nas ondas da <b>Lua Roxa</b>, junto com os zumbis magos.',
         desc='Piglin bruto que virou mago (60 de vida), vestido de ouro. Às vezes vem acompanhado de um Zumbi Mago de Folha. '
              'Como os outros magos, solta Essência de Mana.',
         drops=[('magicblocks:mana_essence', '1', '10%')]),
    dict(key='mimico-das-sombras', name='Mímico das Sombras (mini-chefe)', egg='shadow_mimic_spawn_egg', model='proc:mimic',
         spawn='Quando um jogador mata um <a href="#mimico">Mímico</a>, há <b>5%</b> de chance de ele se erguer das sombras.',
         desc='Um Mímico bem mais forte (600 de vida, 14 de ataque, 10 de armadura) que surge com um tremor e caça o jogador mais perto. '
              'Troca de forma de tempos em tempos ou quando perde muita vida.'),
    dict(key='vaga-lume', name='Vaga-lume', egg='firefly_spawn_egg', model='proc:firefly',
         spawn='À noite, ao ar livre, em <b>florestas</b>, <b>planícies</b> e <b>pântanos</b>.',
         desc='Bichinho que pisca no escuro e voa baixo sobre a grama (1 de vida). Dá para guardar num <b>Pote de Vaga-lumes</b>, que vira uma luminária.'),
])

# ---- Reorganização das abas (Magic Update 22-12): Dimensões ganha a Forja Primordial, o Nether e o Vazio;
# Blocos Mágicos vira uma seção de Blocos; Classes e Estruturas são abas novas.
import dados_mundo

FORJA_IDS = ['magicblocks:ember_heart', 'magicblocks:dwarf_spawn_egg', 'magicblocks:dense_log', 'magicblocks:forgestone_bricks']
NETHER_IDS = ['magicblocks:penitent_spawn_egg', 'magicblocks:soul_altar']
LAVA_ENTRY = ('magicblocks:ember_flower',
              'Os <b>Lagos de Lava</b> são um bioma do Nether: uma megaplanície de lagos rasos de lava com trilhas de crosta resfriada, '
              '<b>pilares de basalto</b> até o teto e <b>costelas gigantes</b> meio afundadas. Na beira dos lagos, na pedra-negra, no basalto e '
              'no magma, nascem as <b>Flores de Brasa</b>, laranja e brilhantes.',
              [table([('Gêiser de Lava', 'Boca de pedra-negra que fumega sem parar; de tempos em tempos <b>ronca</b> (aviso) e, 1,5 s depois, cospe uma '
                       'coluna de lava. Quem estiver em cima voa e pega fogo. Quando um lago ferve, nascem Borbulhas.'),
                      ('Garça de Cinzas', 'Ave alta de pernas de basalto que anda nos lagos rasos e pesca na lava. Pacífica: se você chegar perto sem '
                       'se agachar (ou bater nela), levanta voo soltando cinza e pousa logo depois.'),
                      ('Salamandra de Vidro', 'Lagarto de vidro vulcânico que anda sobre a lava. Neutra. Com água (balde, poção de água ou entrando '
                       'na água) vira estátua de obsidiana por 10 s, e a picareta tira até 3 vidros dela.'),
                      ('Borbulha', 'Bolha de lava viva que anda aos pulos, até por cima da lava, e estoura perto do alvo: queima, empurra e acende o '
                       'chão. Derrubada antes de estourar, solta Creme de Magma e Brasa Viva.')], head=('', 'Como é'))])
ARMAS.extend([e for e in VAZIO if e[0] == 'minecraft:glass'])
DIM_ENTRIES = {
    'forja-primordial': [e for e in VAZIO if e[0] in FORJA_IDS],
    'nether': [e for e in CRIATURAS if e[0] in NETHER_IDS] + [LAVA_ENTRY],
    'o-vazio': [e for e in VAZIO if e[0] not in FORJA_IDS and e[0] != 'minecraft:glass'],
}
CRIATURAS[:] = [e for e in CRIATURAS if e[0] not in NETHER_IDS]
DIMENSOES = [e for d in dados_mundo.DIMENSOES for e in DIM_ENTRIES[d['key']]]
N_BLOCOS = len(BLOCOS)

ARMAS.append(('magicblocks:fate_gauntlet', 'A <b>Manopla do Destino</b> fica cravada na fenda do <b>Meteoro do Destino</b>, uma estrutura raríssima do <b>Vazio</b>: mais ou menos <b>um a cada 10.000 blocos</b>. O rastro da queda serve de entrada. Só sai do chão com a <b>mão vazia</b> (botão direito). Começa com <b>5 de dano</b> e a runa da <b>Gula</b>, que não sai: cada criatura morta com ela na mão soma <b>+0,5 de dano</b>, até <b>100</b> no total. Aos <b>50 de dano</b> ela <b>desperta</b>: as linhas acendem e o <b>G</b> abre a roda de habilidades, usadas com o <b>botão direito</b> (agachado, vale a habilidade da Árvore das Manoplas). Desperta, dá para <b>pintar</b> as linhas e a magia com corantes. Só dá para usar <b>uma</b>: com duas, a da segunda mão volta para o inventário.',
    [table([
        ('Segurar', 'Prende a criatura que você olha (até 20 blocos) e leva para onde você mirar, até clicar de novo ou guardar a manopla. Não pega jogadores nem chefes.', 'Nada'),
        ('Transformar', 'Toma a aparência de um jogador e esconde a armadura e a manopla. Clique de novo para voltar.', '1 por minuto; de graça com 100 de dano'),
        ('Empurrar', 'Joga a criatura que você olha uns 10 blocos para trás.', 'Nada'),
        ('Reforçar', 'Liga e desliga: +50% de dano com a manopla.', '1 a cada 5 s; de graça a partir de 80 de dano'),
        ('Projétil', '25% do dano total em um alvo só, com empurrão.', '1 por tiro; de graça com 100 de dano'),
        ('Arremesso', 'Com uma criatura segura, o botão esquerdo a lança. Quem ela acertar leva 50% do dano total, e ela também; quem estiver encostado leva metade disso.', '1 por arremesso; de graça com 100 de dano'),
        ('Clone', 'Uma cópia sua sai correndo, briga e atrai quem te ataca, menos os chefes. Em até 10 segundos, cercada ou ao ser derrubada, estoura com 60% do dano total. Clique de novo para estourar antes. Recarga de 20 segundos.', '2; de graça com 100 de dano'),
        ('Voltar no Tempo', 'Refaz seus últimos 5 segundos de trás para frente e devolve a vida que você tinha. Nada te acerta no caminho. Recarga de 30 segundos.', '3; de graça com 100 de dano'),
    ], ('Habilidade', 'O que faz', 'Mana'))]))

# ---- Magic Update 2 (1.0.352 a 1.0.449): a Capital, o Bloco de Comando, o General Ork, a aldeia goblin que cresce, a Líder
# Renegada, o Soberano dos Afogados, a provação do Rei com o Xifty, montarias, artefatos do Engenheiro, auras e minigames.
CAPITAL_LINK = 'dimensoes.html#dim-capital'


def _first_frame_icon(*names):
    """Ícone de textura animada (tira vertical): primeiro quadro de cada camada, uma por cima da outra."""
    out = None
    for n in names:
        im = Image.open(os.path.join(MOD_TEX, 'item', n + '.png')).convert('RGBA')
        im = im.crop((0, 0, im.width, im.width)).resize((16, 16), Image.LANCZOS)
        out = im if out is None else Image.alpha_composite(out, im)
    return flat(out)


ICON_BUILDERS['magicblocks:rift_spear'] = lambda: _first_frame_icon('rift_spear', 'rift_spear_glow')
# o Cajado da Alma Ardente é desenhado por código (builtin/entity): ícone = Cajado Ancestral em brasa
ICON_BUILDERS['magicblocks:burning_soul_staff'] = lambda: tint(Image.open(os.path.join(SITE, 'img', 'icons', 'magicblocks_ancestral_staff.png')).convert('RGBA'), (255, 120, 60))
M_ = 'magicblocks:'

ARMAS.extend([
    ('magicblocks:burning_soul_staff', 'O <b>Cajado da Alma Ardente</b> é a evolução do Cajado Ancestral (fica com tudo o que ele tinha). Com um <b>Bloco Mágico</b> '
     'equipado, os poderes do bloco ficam <b>30% mais fortes</b>, com <b>20% mais alcance</b>, e põem fogo no alvo. Alguns blocos ganham um poder próprio: '
     'Gelo carrega 40% mais rápido, TNT lança 2 TNTs em leque, o Vazio abre um buraco maior, a onda do Sculk chega a 32 blocos, o Dourado faz o Midas na metade '
     'do tempo, a floresta da Folha apaga o fogo de quem cura, a Água vira vapor fervendo e o Fogo solta 4 orbes. <b>Sem bloco</b>: onda de fogo em leque ou '
     'bola de alma carregada.',
     [note('<a href="fabricacao.html#burning-soul-staff">Ritual</a>: Cajado Ancestral no altar com 4 Barras de Blazesteel, 2 Varas de Blaze, 1 Orbe de Mana e '
           '1 Coração de Brasa (15.000 de energia). Os Cajados Ancestral e Arcano também ganharam uma <b>magia básica sem bloco</b>: raio rápido, ou raio '
           'carregado que explode.')]),
    ('magicblocks:war_cleaver', 'O <b>Cutelo de Guerra</b> é o machado de batalha do <a href="criaturas.html#general-ork">General Ork</a>. Conta como <b>espada e machado</b> '
     '(Guerreiro e Bárbaro) e, na Mesa de Maestria, abre um espaço de habilidade com as da Espada e do Machado. Cada monstro morto com ele na mão soma '
     '<b>+0,5 de dano</b>, guardado no próprio cutelo, até <b>+80</b> (160 mortes): as manchas de sangue acendem em +40 e brilham vermelhas em +80. '
     'Dá <b>dano dobrado em orks</b>.',
     [note('Cai do General Ork: certo na primeira vitória, depois 10%. Dá para <b>entregar ao Rei Goblin</b> (clique com o cutelo olhando para ele): ele passa a '
           'bater em dobro nos orks e paga <b>16 esmeraldas</b>, mais 1 a cada +2 de dano que o cutelo já tinha (até 56).')]),
    ('magicblocks:royal_sword', 'A <b>Espada Real</b> é exclusiva da <a href="%s">Ferraria Real</a>, só para quem venceu o <b>General</b> da Capital. '
     '<b>40 de dano</b>, e a cada 4 golpes sai o <b>Corte Real</b>.' % CAPITAL_LINK, []),
    ('magicblocks:royal_whetstone', 'A <b>Pedra de Amolar Real</b>, feita pelo Ferreiro da Capital. No <b>cinto do Curios ou na barra de atalhos</b> ela age sozinha: '
     'cada golpe corpo a corpo dá <b>+3 de dano</b> e gasta 1 de durabilidade da pedra. <b>Ativa</b>: com a pedra na segunda mão e a arma na principal, segure '
     'o botão de usar por 5 s (animação de amolar, com o minigame <b>Afiar a Lâmina</b>): a arma ganha <b>+20% de dano</b> por uma quantidade de golpes que '
     'aparece na descrição e na tela a cada ataque.', []),
    ('magicblocks:sovereign_trident', 'O <b>Tridente Soberano</b> (Lanceiro e Atirador): <b>40 de dano</b>, +1 de alcance, 50% de chance de afogar o alvo e mais '
     'velocidade molhado. Na mão, a água não atrapalha (anda, pula, respira e minera como fora dela), dá para <b>voar dentro da água</b> (dois toques no pulo) '
     'e não há dano de queda. Tem um espaço de habilidade só dele, com a <b>Fúria das Marés</b>: o botão direito entra e sai do <b>modo de tiro</b>; '
     'um toque no esquerdo atira uma esfera de água (5% da água) e segurar carrega um <b>laser</b> de 15 golpes de 3 a 5 de dano, que vai de 10 a 40 blocos '
     'conforme a carga e gasta toda a água. Vazio, ele enche com 2 de mana em 1 s (de graça na água ou na chuva).',
     [note('Feito na 4ª provação do <a href="criaturas.html#soberano-dos-afogados">Soberano dos Afogados</a>: tridente comum, bigorna, Coração do Mar e 4 barras de ouro.')]),
    ('magicblocks:rift_spear', 'A <b>Lança da Fenda</b>, do <a href="criaturas.html#xifty">Xifty</a>: <b>85 de dano</b> e inquebrável. Cada golpe deixa um '
     '<b>corte no ar</b> que acerta de novo 1 s depois e rouba um efeito bom do inimigo por até 10 s. Botão direito: arremessa a lança e abre uma fenda; '
     'aperte de novo para sair por ela com um golpe em área. O fragmento flutua numa coroa de ouro e as partes de luz brilham no escuro.',
     [note('Garantida na primeira vitória contra o Xifty, na 4ª provação do Rei da Capital.')]),
    ('magicblocks:reinforced_chestplate', 'A <b>Armadura Reforçada</b> tem <b>25% mais defesa que a de diamante</b>: elmo com viseira e crista, peitoral com '
     'emblema, ombreiras, joelheiras e botas com biqueira.',
     [note('Vendida pelo <b>Ferreiro</b> da <a href="%s">Capital</a> por moedas de prata e material.' % CAPITAL_LINK)]),
    ('magicblocks:night_goggles', 'Os <b>Óculos de Visão Noturna</b> dão visão noturna no espaço do capacete (2 de armadura) ou no de cabeça do Curios.',
     [crafting('night_goggles')]),
    ('magicblocks:mutant_tooth', 'Os <b>artefatos do Engenheiro</b> da <a href="%s">Capital</a>, vendidos por moedas de prata (vários também aparecem em baús do mundo: '
     'masmorra, mina, fortaleza, templos, naufrágio, tesouro enterrado, iglu, cidade antiga e cidade do End). Todos aparecem em 3D no jogador.' % CAPITAL_LINK,
     [table([
         ('Dente de Mutante', 'Cinto do Curios ou vestido como calça (8 de defesa; também imbuído numa calça na Bancada da Natureza): o Amuleto do Alfa e os '
          'Colares da Harpia, do Primata e o Núcleo do Golem não gastam mana para transformar nem para manter a forma. Fica pendurado na cintura.'),
         ('Relógio Arcano', 'Amuleto: mostra o dia, a hora e a recarga dos itens da barra.'),
         ('Monóculo Analisador', 'Capacete (1 de defesa) ou cabeça do Curios: vida e armadura da criatura que você olha e barra de vida em cima de cada uma.'),
         ('Bússola de Pó Estelar', 'Botão direito: direção e distância da estrutura do mod mais perto que você ainda não visitou.'),
         ('Pulseira Antigravidade', 'Se você cair no vazio, volta para o último chão firme (recarga de 5 min). Não age no Overworld nem na Capital.'),
         ('Engrenagem da Sorte', 'Amuleto: +1 de Pilhagem.'),
         ('Cinto de Ferramentas', 'Ao começar a quebrar um bloco, troca para a melhor ferramenta da barra (agachado não troca).'),
         ('Medidor de Mana', 'Amuleto: mostra a mana exata e quanto falta para o próximo ponto.'),
         ('Botas de Gelo Rúnico', '2 de defesa: congelam a água e esfriam a lava em pedra negra por 3 s, até montado. Agachado desliga.'),
         ('Elmo de Mergulho', 'Capacete (2 de defesa) ou cabeça do Curios: o fôlego não acaba e você enxerga no escuro debaixo d\'água.'),
         ('Amplificador de Talismã', 'Amuleto: +25% de dano nos ataques com um Bloco Mágico na mão.'),
         ('Garfo de Bebê', 'No cinto ou na barra, come sozinho as comidas do inventário. Clique com ele para escolher até 9 comidas em "Pode comer" ou '
          '"Não pode comer". Comidas que fazem mal ficam por último.'),
         ('Trombeta do Cerco', 'Começa na hora um Cerco à Capital (45 de prata).'),
     ], head=('Artefato', 'O que faz'))]),
])

RECURSOS.extend([
    ('magicblocks:silver_coin', 'A <b>Moeda de Prata</b> é o dinheiro da <a href="%s">Capital</a>: lojas, Guilda, Estábulo e a viagem de carroça (10 moedas). '
     'Todo kit inicial vem com 10 a 50 moedas, os baús do mundo também têm, o Caçador do Acampamento paga por Orelhas de Goblin e a Guilda paga os contratos.' % CAPITAL_LINK, []),
    ('magicblocks:cure_crystal', 'O <b>Médico</b> da Capital vende o <b>Cristal de Cura</b> (cura 5 de vida) e o <b>Anel de Reparo Vital</b> (dobra toda a cura, '
     'no inventário ou no Curios), além de poções de cura e regeneração, mel, melancia reluzente e maçã dourada.', []),
    ('magicblocks:bestiary', 'O <b>Bestiário</b> tem todas as criaturas do mod, com um capítulo por dimensão (Superfície, Nether, Vazio, Forja Primordial e Capital). '
     'Cada criatura mostra o modelo 3D, a dificuldade (Couro a Manilium), onde aparece e os drops com a chance. Todo jogador recebe um ao entrar no mundo. '
     'O <b>Guia</b> agora segue a sua progressão em 8 capítulos, cada um com um objetivo que libera o próximo.',
     [crafting('bestiary')]),
    ('magicblocks:war_horn', 'O <b>Chifre de Guerra</b> cai do General Ork (20%): ao tocar, os goblins perto ganham <b>Força e Velocidade</b> por 30 s (espera de 60 s).', []),
    ('magicblocks:smith_manual', 'O <b>Manual do Ferreiro</b> é a parte secreta do Ferreiro da Capital: aparece depois de 3 encomendas. No cinto ou na barra, ao '
     'olhar para um rebolo com joia, a joia igual do inventário vai sozinha para a segunda mão. Errar o minigame de <b>Lapidar Joia</b> tem 50% de chance '
     'de não quebrar a joia.', []),
])

CRIATURAS.extend([
    ('magicblocks:griffin_whistle', 'As <b>montarias arcanas</b> são vendidas pelo <b>Cavalariço</b> no Estábulo da <a href="%s">Capital</a>. O apito chama a '
     'montaria; perto dela, guarda de volta (com a vida); longe, ela vem até você. Só o dono monta. Se cair em combate, descansa no apito por 5 minutos e '
     'volta com a vida cheia.' % CAPITAL_LINK,
     [table([
         ('Apito do Grifo (120 de prata)', 'O Grifo anda e voa. Voar gasta fôlego (barra acima da hotbar), que recarrega no chão. Pular levanta voo, olhar para '
          'baixo desce, correr acelera. Sem dano de queda. Leva um baú (clique com um baú; agachado abre) e 2 jogadores.'),
         ('Apito do Lobo Rúnico (80 de prata)', 'Muito rápido, sobe blocos inteiros, pula alto e aguenta quedas de até 10 blocos. As runas brilham no escuro '
          'e um corante pinta as runas.'),
         ('Petisco de Montaria (4 por 3 de prata)', 'Cura 12 de vida e enche o fôlego.'),
         ('Ferraduras Rúnicas', 'Da Ferraria Real: +15% de velocidade no Lobo ou no Grifo.'),
     ], head=('Item', 'O que faz'))]),
    ('magicblocks:wyvern_pillion', 'A <b>Garupa de Wyvern</b> vai na wyvern domada: ela passa a levar <b>+1 jogador</b> atrás do dono.', [crafting('wyvern_pillion')]),
    ('magicblocks:renegade_necklace', 'O <b>Colar da Harpia Renegada</b> (vermelho) é o prêmio da Caçada da <a href="criaturas.html#lider-renegada">Líder Renegada</a> '
     'para quem ainda não tem colar. Com ele as penas ficam vermelhas, e o visual de mercador vira um mercador renegado. Segurando a <b>Pena do Viajante</b> e '
     'clicando com o botão direito, a pena prende no colar (vestido ou no inventário) e ele vira o <b>Colar da Viajante Renegada</b>, que vale como os dois e '
     'mantém cor, nome e encantamentos.', []),
    ('magicblocks:test_aura_wand', 'As <b>auras</b> são contornos em volta do corpo, da armadura e da arma. A aba <b>Testes</b> do criativo tem a <b>Varinha de Auras</b>, '
     'que liga uma aura em quem estiver na mira (um corante na outra mão muda a cor), e os <b>itens de treino dos minigames</b>, que não gastam nem dão nada. '
     'Nas lutas: o Rei solta uma fumaça laranja que esquenta a cada golpe que leva, o General brilha em luz amarela de paladino, o Pantan0 junta fumaça roxa '
     'na transformação, o Espírito de Luta envolve o corpo numa Fumaça Viva azul e as Fúrias, numa fumaça vermelha.',
     [table([
         ('Contornos', 'Chama, Fúria, Relâmpago, Sombra, Cristal, Ondas, Sagrada, Água, Veneno, Galáxia, Prisma, Pixelada, Neon, Pulsar, Arco-íris, Duas Cores, '
          'Cometa, Tracejado, Interferência e Manilium.'),
         ('Fumaças', 'Fumaça, Véu, Brasa, Espectral, Arco-íris, Manilium e Fumaça Viva.'),
         ('Minigames', 'Caldeirão (Alquimista), Lapidar Joia (gemas no rebolo), Afiar a Lâmina (Pedra de Amolar), Forjar a Espada, Balança da Vida e da Morte e '
          'Equilíbrio da Alma (ataques da Morte), Disputa de Espadas (W, A, S e D na ordem, melhor de 3, contra o Rei ou na Investida Real) e as provações '
          'de cada mestre.'),
     ], head=('', 'Quais'))]),
])

for _lst in (ARMAS, CRIATURAS):   # textos que mudaram no Magic Update 2
    for _i, _e in enumerate(_lst):
        if _e[0] == 'magicblocks:death_scythe':
            _lst[_i] = (_e[0], _e[1].replace('<b>25 de dano</b>', '<b>35 de dano</b>'), _e[2])
        elif _e[0] == 'magicblocks:celestial_bracelet':
            _lst[_i] = (_e[0], _e[1].split(' <b>Modo guarda</b>')[0] + ' <b>Na segunda mão</b> ele é um escudo pequeno: segure o botão direito para '
                        'levantar, com qualquer coisa (ou nada) na mão principal; com espada, machado ou lança, o escudo sobe direto, sem agachar. '
                        'Conta como escudo para as classes de escudo e segura até o lança-chamas.', _e[2])
        elif _e[0] == 'magicblocks:wind_route':
            _lst[_i] = (_e[0], 'A <b>Rota do Vento</b>: óculos de aviador com uma pena. Vai na cabeça (capacete ou Curios). Uma harpia transformada com eles '
                        '<b>plana como de elytra</b> segurando o botão de correr, e segurar W bate as asas para a frente, até subindo.', _e[2])

for _m in dados_criaturas.CRIATURAS_DADOS:
    if _m['key'] == 'rei-goblin':
        _m['desc'] = ('O dono da Aldeia Goblin. Pede <b>20 Ossos de Ork</b> (dá a Coroa Goblin) e, quando o Construtor chega, uma provação: levantar um '
                      '<b>Pomar</b>, uma <b>Mina</b>, um <b>Silo</b> e um <b>Estoque</b> (fale com ele para ver o que falta). Os colhedores levam a colheita para o '
                      'silo e os mineiros levam os minérios (inclusive os do mod) para o estoque. Pronta a aldeia, vem o <b>Ataque dos Orks</b>: 3 ondas de uma '
                      'direção só, que derrubam os muros; todos os goblins lutam e a 3ª onda traz o <a href="#general-ork">General Ork</a>. Vencer dá '
                      'esmeraldas, diamantes, Ossos de Ork e o troféu do Ork. Ele também compra o <b>Cutelo de Guerra</b>.')
    elif _m['key'] == 'ronin':
        _m['desc'] = ('Dá as provas da espada. No duelo ele <b>só toma dano de espada</b>: com machado, lança ou punho ele avisa e não se fere. '
                      'Os avanços e o salto param antes de paredes e de buracos.')
    elif _m['key'] == 'pantano':
        _m['desc'] = ('Dá as provações da adaga. Depois da terceira ele avisa que falta a <b>quarta</b>, que ensina o <b>Foco</b> (Shift + botão direito '
                      'com uma adaga em cada mão) e pede uma Adaga Abissal na mochila.')
    elif _m['key'] == 'morte':
        _m['desc'] = ('Ceifador de <b>780 de vida</b>, com barra de chefe própria. Ataque novo, a <b>Balança da Vida e da Morte</b>: ela acorrenta você e uma '
                      'balança aparece na tela; o botão esquerdo põe peso na Vida e o direito tira. Deixe a balança equilibrada por 1,5 s antes dos 10 s '
                      'para soltar as correntes e fazer a Morte cambalear; se não, você toma 20% da vida máxima, ignorando a armadura. A fase da alma é o '
                      '<b>Equilíbrio da Alma</b>. Solta 1 Essência Penitente (50%).')

dados_criaturas.CRIATURAS_DADOS.extend([
    dict(key='lider-renegada', name='Líder Renegada', egg='renegade_trainer_spawn_egg', model='proc:renegade_harpy',
         spawn='No trono do <a href="estruturas.html#ninho-das-renegadas">Ninho das Renegadas</a>. Maior que as outras e fica parada no trono.',
         desc='Dá <b>5 missões</b>: <b>1.</b> Reconstruir a vila (20 Bagas-de-Nuvem e 32 troncos) ensina o <b>Grito da Tempestade</b>; <b>2.</b> Caçada (5 coelhos '
              'fora da montanha) dá a <b>Garra do Falcão</b> e o Colar da Harpia Renegada; <b>3.</b> Defesa do Ninho (3 ondas de harpias invasoras) libera a '
              '<b>Forma Renegada</b>; <b>4.</b> A energia estranha (3 Bonecos de Slime, os Blocos Verdadeiros de Fogo, Água, Raio e Folha e 1 Orbe de Mana) '
              'ensina a <b>Coroa de Vento</b>; <b>5.</b> As Magas Renegadas (4 magas que atiram magia dos blocos) deixa você escolher o seu <b>elemento de '
              'harpia</b> para sempre (Fogo, Folha, Água ou Raio, cada um com três magias) e dá as <b>Asas de Comando</b>. Chance do troféu ao vencer o duelo.'),
    dict(key='general-ork', name='General Ork (chefe)', egg='ork_general_spawn_egg', model=None,
         spawn='Lidera a 3ª onda do Ataque dos Orks à <a href="estruturas.html#aldeia-goblin">Aldeia Goblin</a>, com o Chefe Ork de guarda-costas. '
               'Também vem na última onda do Cerco à Capital.',
         desc='<b>900 de vida</b> e barra de chefe. Usa os golpes do Ork e mais: <b>Toque do Chifre</b> (chama 2 orks, no máximo 4, e dá Força aos orks perto) '
              'e <b>Estandarte</b> (crava uma bandeira com onda de choque; os orks em volta tomam metade do dano enquanto ela estiver de pé: quebre a bandeira). '
              'Na metade da vida rasga a capa, os olhos e as runas ficam vermelhos e vem o <b>Redemoinho</b> (anel vermelho no chão avisa): gira cortando '
              'várias vezes e no fim fica tonto, tomando +35% de dano. O troféu do General cai em 15% das vitórias.',
         drops=[(M_ + 'war_cleaver', '1', '1ª vitória; depois 10%'), (M_ + 'war_horn', '1', '20%'), (M_ + 'ork_bone', 'vários', '100%')]),
    dict(key='bloco-de-comando', name='Bloco de Comando (chefe)', egg='command_boss', model=None,
         spawn='Ritual no <a href="fabricacao.html#command-boss">Altar de Rituais</a> (o <a href="estruturas.html#santuario-do-comando">Santuário do Comando</a> '
               'já tem o altar meio montado).',
         desc='Um bloco de comando gigante que voa, com <b>2.000 de vida</b>. Cada ataque é um "comando" que aparece na tela e é marcado no chão antes: '
              'teleportar você para o alto, gaiola de vidro, TNT, raio laser, mergulho no chão (quando cai fica vulnerável e leva mais dano), tempestade de '
              'raios, invocar monstros, noite e zona da morte. Três fases, como os três tipos de bloco de comando: <b>Impulso</b> (laranja), <b>Repetição</b> '
              '(roxo) e <b>Corrente</b> (verde, que executa dois comandos ao mesmo tempo).',
         drops=[('minecraft:nether_star', '1', '100%'), ('minecraft:diamond', '8', '100%'), (M_ + 'mana_orb', '2', '100%')]),
    dict(key='soberano-dos-afogados', name='Soberano dos Afogados (chefe)', egg='drowned_sovereign_spawn_egg', model='skin',
         layers=[('drowned_sovereign.png', None, False)],
         spawn='Na <a href="estruturas.html#cupula-do-soberano">Cúpula do Soberano</a>, no fundo dos oceanos profundos.',
         desc='Mestre do tridente, com <b>4 provações</b>: <b>1.</b> começa sozinha quando você entra na cúpula: 1.000 de vida, estocada, salto e um jato de '
              'água que só se evita atrás das pedras; <b>2.</b> um Coração do Mar para fazer as pazes ensina a <b>Barreira de Haste</b>; <b>3.</b> defender o '
              'coração da cúpula de 4 ondas de <b>Afogados Invasores</b>, ao lado dele, ensina a <b>Hélice</b>; <b>4.</b> tridente comum, bigorna, Coração do Mar '
              'e 4 barras de ouro viram o <b>Tridente Soberano</b>. A Barreira de Haste e a Hélice também são compradas na árvore da Lança.'),
    dict(key='general', name='General (Capital)', egg='capital_general', model='skin', layers=[('capital_general.png', None, False)],
         spawn='No castelo da <a href="%s">Capital</a>: entrar no castelo abre a tela de desafio. Depois de vencido, espera na entrada.' % CAPITAL_LINK,
         desc='As <b>Provações do General</b>: primeiro a guarda real (guardas de espada e escudo, lanceiros, arqueiros e uma maga, com 200 de vida cada, que '
              'marcam os golpes no chão, cercam, fazem chuva de flechas, revivem e põem barreiras), depois o <b>General</b> (600 de vida, 3 fases): corte '
              'lunar, investida, ondas de choque, chuva de lâminas, postura de contra-ataque e chama a guarda em 60% e 30% da vida. Ninguém morre: quem perde '
              'acorda fora da arena. Vencer libera a sala do trono e a Espada Real. <b>Revanche</b> a cada vez 5% mais forte, com 15% de chance do troféu.'),
    dict(key='rei-da-capital', name='Rei da Capital', egg='capital_king', model='skin', layers=[('capital_king.png', None, False)],
         spawn='No trono do castelo da <a href="%s">Capital</a>, ao lado da <b>Rainha</b>. Só quem venceu o General passa da linha da sala do trono.' % CAPITAL_LINK,
         desc='Quatro provações: <b>1.</b> entregar o <b>coração de três chefes diferentes</b> (clique neles na tela), senão ele nem conversa. '
              '<b>2.</b> Peça "Por favor, me treine": duelo sem barra de vida, em que você precisa acertar 3 golpes na hora certa. Ele luta em 3 fases '
              '(Investida de Corte, Passo Fantasma, Estrela da Coroa, Giro Real, Lâmina em Queda com onda no chão, Investida Imparável que ricocheteia), '
              'cada golpe dele tira um terço da sua vida, e a cada 3 ataques vem a <b>Investida Real</b>, que abre a <b>Disputa de Espadas</b> (W, A, S e D na '
              'ordem); vencer a disputa atordoa o Rei por 3 s. Nada de voar nem de colocar blocos. Ensina a <b>Investida Real</b> (segure 1,2 s e solte; '
              'contra outro jogador armado também abre a disputa) e vencer sem comer nem beber rende 64 moedas de prata. <b>3.</b> <b>Corrida do Rei</b> pelos '
              '3 andares da cidade, passando pelos arcos com os guardas tentando atrasar (cada guarda derrubado devolve 5 s); 64 moedas na primeira vitória. '
              '<b>4.</b> <b>Lado a Lado</b>: o Rei luta com um machado gigante (9 ataques; quando o machado prende no chão é a hora de bater) até o '
              '<a href="#xifty">Xifty</a> cair do céu, e daí os dois lutam juntos.'),
    dict(key='xifty', name='Xifty, o Ladrão de Coroas (chefe)', egg='capital_xifty', model='skin', layers=[('capital_xifty.png', None, False)],
         spawn='Cai do céu num meteoro, por uma fenda, no meio da 4ª provação do <a href="#rei-da-capital">Rei da Capital</a>.',
         desc='Chefe com cenas próprias, dez ataques e uma transformação: lança arremessada que abre fendas, cortes cruzados, ondas pelo chão, choque de lâminas '
              'com o Rei em volta de você e, transformado, lanças saindo de fendas e o redemoinho roubado do Rei. Contra ele dá para morrer de verdade (o totem '
              'funciona). No fim, ele segura a sua lâmina entre as mãos: acerte 5 brechas douradas antes de errar 3. Nada de blocos, baldes ou voo.',
         drops=[(M_ + 'rift_spear', '1', '1ª vitória')]),
    dict(key='ladrao', name='Ladrão', egg='capital_thief_spawn_egg', model='skin', layers=[('capital_thief.png', None, False)],
         spawn='No 1º andar da <a href="%s">Capital</a>, disfarçado de morador.' % CAPITAL_LINK,
         desc='Rouba o item da sua mão e sai correndo. Se apanhar, revida com o item roubado (arcos, bestas e armas de fogo atiram, tridentes e poções são '
              'arremessados, escudos bloqueiam, espadas investem, machados quebram o escudo) e com magia dos blocos, cajados e braceletes. Marca no chão '
              'antes de atacar. Derrotado, devolve o item e paga moedas de prata.'),
    dict(key='gente-da-capital', name='Gente da Capital', egg='capital_guard', model='skin', layers=[('capital_guard.png', None, False)],
         spawn='Por toda a <a href="%s">Capital</a>.' % CAPITAL_LINK,
         desc='<b>Moradores</b> (cada um com a sua aparência) andam pela cidade e reconstroem o que foi destruído; <b>32 guardas</b> patrulham, lutam em grupo e '
              'marcam os golpes no chão; <b>Arqueiros e Magos de Batalha</b> se espalham pela cidade; <b>Médicos</b> reanimam os caídos e 2 <b>Magos '
              'Curandeiros</b> andam com 3 guardas de escolta. Ninguém morre: fica caído até ser reanimado (atacar um caído mata de verdade), e os mortos '
              'voltam a cada 10 minutos. Atacar um morador chama os guardas.'),
    dict(key='lojistas-da-capital', name='Lojistas da Capital', egg='shopkeeper_smithy', model='skin', layers=[('shopkeeper_smithy.png', None, False)],
         spawn='Nas lojas do nível de baixo da <a href="%s">Capital</a> e no Estábulo.' % CAPITAL_LINK,
         desc='<b>Ferreiro</b> (Ferraria Real: Katana do Ronin, Adaga Abissal, Armadura Reforçada, Pedra de Amolar, Ferraduras e a Espada Real), <b>Mestre da '
              'Guilda</b> (contratos de caça, gato perdido, entregas, coleta e pesca, pagos em prata), <b>Alquimista</b> (elixires no caldeirão), <b>Médico</b>, '
              '<b>Engenheiro</b> (artefatos) e <b>Cavalariço</b> (montarias). Não morrem: caídos, descansam no balcão por 5 minutos.'),
    dict(key='grifo', name='Grifo', egg='griffin', model=None,
         spawn='Montaria do Estábulo da <a href="%s">Capital</a> (Apito do Grifo).' % CAPITAL_LINK,
         desc='Patas de águia na frente e de leão atrás, 60 de vida. Anda, voa gastando fôlego, plana sem fôlego, leva baú e 2 jogadores e não leva dano de queda.'),
    dict(key='lobo-runico', name='Lobo Rúnico', egg='runic_wolf', model=None,
         spawn='Montaria do Estábulo da <a href="%s">Capital</a> (Apito do Lobo Rúnico).' % CAPITAL_LINK,
         desc='50 de vida, muito rápido, sobe blocos inteiros e pula alto. As runas pulsam no escuro, brilham mais correndo e mudam de cor com corante.'),
])
for _e in dados_mundo.ESTRUTURAS:
    if _e['key'] == 'ninho-das-renegadas':
        _e['about'] = ('Um salão em cúpula embaixo do cume, com colunas de pedra cintadas de madeira, estandartes, praça com fogueira, ninhos de feno, poleiros, '
                       'alvos de treino, estalactites e uma <b>claraboia</b> aberta até o topo do pico. Ao norte, o trono da <b>Líder Renegada</b>; a oeste, o '
                       'canto das magas. Um túnel com arco de pedra leva à plataforma de pouso de toldo vermelho. As renegadas só defendem a caverna.')
        _e['mob'] = 'lider-renegada'
    elif _e['key'] == 'aldeia-goblin':
        _e['about'] += (' Com a provação do Rei, a aldeia ganha <b>Pomar, Mina, Silo e Estoque</b>, e depois enfrenta o <b>Ataque dos Orks</b> com o '
                        'General Ork.')
    elif _e['key'] == 'acampamento':
        _e['about'] += (' O <b>Viajante</b> espera com a carroça: leva você para a <a href="%s">Capital</a> por 10 moedas de prata.' % CAPITAL_LINK)

dados_mundo.ESTRUTURAS.extend([
    {'key': 'santuario-do-comando', 'name': 'Santuário do Comando', 'icon': 'minecraft:command_block', 'group': 'Superfície',
     'where': 'Planícies (rara, no mínimo 5.000 blocos entre um e outro).', 'mob': 'bloco-de-comando',
     'about': 'Ruína com o Altar de Rituais semi-montado e já carregado. As pistas do ritual estão nas pedras: raios no chão com as cores de cada golem, pilares '
              'com molduras e uma inscrição. As molduras nunca soltam os blocos mágicos.'},
    {'key': 'cupula-do-soberano', 'name': 'Cúpula do Soberano', 'icon': 'magicblocks:sovereign_trident', 'group': 'Oceano',
     'where': 'Fundo dos oceanos profundos.', 'entry': 'magicblocks:sovereign_trident', 'mob': 'soberano-dos-afogados',
     'about': 'Redoma de vidro seca no fundo do mar, com ruínas afogadas em volta e muitos afogados. Entrar começa a 1ª provação do <b>Soberano dos Afogados</b>.'},
    {'key': 'meteoro-do-destino', 'name': 'Meteoro do Destino', 'icon': 'magicblocks:fate_gauntlet', 'group': 'Vazio',
     'where': 'Qualquer bioma do Vazio (raríssimo, mais ou menos um a cada 10.000 blocos).', 'entry': 'magicblocks:fate_gauntlet',
     'about': 'Cratera de borda erguida nas cores do Vazio, com o meteoro rachado ao meio, o miolo verde aceso (Rocha e Miolo do Destino) e a '
              '<b>Manopla do Destino</b> cravada na fenda. O rastro da queda é a rampa de entrada.'},
    {'key': 'cidade-da-capital', 'name': 'A Capital', 'icon': 'magicblocks:silver_coin', 'group': 'Capital',
     'where': 'Dimensão própria: o Viajante do Acampamento leva por 10 moedas de prata.', 'mob': 'gente-da-capital',
     'about': 'Ilha voadora de 3 níveis: a cidade com as casas da plebe, o comércio com as lojas e o Estábulo, e o castelo com a arena e o campo de treino. '
              'Veja tudo na <a href="%s">aba Dimensões</a>.' % CAPITAL_LINK},
])

dados_mundo.DIMENSOES.append({
    'key': 'capital', 'name': 'A Capital', 'icon': 'magicblocks:silver_coin',
    'enter': ('Fale com o <b>Viajante</b>, que espera com a carroça em todo <a href="estruturas.html#acampamento">Acampamento</a>: por <b>10 moedas de prata</b> '
              '(clique de novo em até 5 s para pagar) ele leva você pela estrada. O Viajante da praça traz você de volta de graça.'),
    'about': ('Uma ilha voadora em 3 níveis no meio do espaço (o céu gira com o tempo, com nebulosas e estrelas cadentes). <b>Cair da ilha</b> leva de volta à '
              'praça, mas tira 80% da vida que você tinha. <b>Morrer</b> manda os itens para um baú duplo na entrada (ou o corpo, com o mod Corpse). '
              'Blocos da cidade quebrados não dão item e, como o que as explosões destroem, são reconstruídos pelos moradores um tempo depois; '
              'os blocos que você colocou quebram normalmente.'),
    'biomes': [
        ('Nível 1: a cidade (200x200)', 'Praça da entrada com fonte de ametista, casas da plebe com cama e fornalha, muros, balistas nos cantos e o Ladrão.',
         [('Gente da Capital', 'gente-da-capital'), ('Ladrão', 'ladrao')]),
        ('Nível 2: o comércio (140x140)', 'Guilda, Ferraria, Alquimista, Médico e Engenheiro, cada loja com balcão e um outdoor no telhado, e o Estábulo.',
         [('Lojistas da Capital', 'lojistas-da-capital'), ('Grifo', 'grifo'), ('Lobo Rúnico', 'lobo-runico')]),
        ('Nível 3: o castelo (100x100)', 'Muralha com torres, palácio de três andares com sala do trono e aposentos reais, jardins, a arena das provações e o '
         'campo de treino.', [('General', 'general'), ('Rei e Rainha', 'rei-da-capital'), ('Xifty', 'xifty')]),
    ],
    'extra': ('<b>Cerco à Capital</b>: a cada 3 a 5 dias de jogo (ou na hora, com a Trombeta do Cerco) goblins e harpias saem de fendas em 3 ondas; a última traz '
              'um Ork e o General Ork. Os guardas defendem, e as 6 <b>balistas</b> (clique direito monta, 24 de dano) ajudam. Vencer dá 30 moedas de prata. '
              '<b>Alquimista</b>: o elixir vai para o item da mão (armadura vestida, arma ou ferramenta na mão) e dura pela durabilidade; fazer de novo o '
              'mesmo elixir sobe o nível. O preparo é o minigame do caldeirão.'),
    'structures': ['cidade-da-capital'],
})
DIM_ENTRIES['capital'] = [e for e in ARMAS if e[0] in ('magicblocks:royal_sword', 'magicblocks:reinforced_chestplate')] + \
    [e for e in CRIATURAS if e[0] == 'magicblocks:griffin_whistle']
DIMENSOES = [e for d in dados_mundo.DIMENSOES for e in DIM_ENTRIES[d['key']]]



PAGES = [
    ('recursos', 'Recursos', 'Materiais, essências e itens úteis.', RECURSOS),
    ('blocos', 'Blocos', 'Blocos que você coloca no mundo e os Blocos Mágicos, que flutuam na mão e dão poderes elementais.', BLOCOS + MAGICOS),
    ('armas-e-armaduras', 'Armas e Armaduras', 'Sets de armadura, armas, ferramentas e equipamentos.', ARMAS),
    ('criaturas', 'Criaturas', 'Cada criatura com o modelo 3D, onde aparece e o que solta; eventos e mecânicas.', CRIATURAS),
    ('dimensoes', 'Dimensões', 'Forja Primordial, os biomas novos do Nether, o Vazio e a Capital: como entrar, biomas e criaturas.', DIMENSOES),
]

# Abas do topo, na ordem da reorganização; as secundárias ficam depois, menores.
TABS = [('recursos', 'Recursos'), ('blocos', 'Blocos'), ('classes', 'Classes'), ('armas-e-armaduras', 'Armas e Armaduras'),
        ('criaturas', 'Criaturas'), ('dimensoes', 'Dimensões'), ('estruturas', 'Estruturas'), ('fabricacao', 'Fabricação'),
        ('integracoes', 'Integrações')]
TABS_MINOR = [('sets', 'Sets'), ('balanceamento', 'Balanceamento')]

# ===================================================================== html

SUPPORT = 'https://livepix.gg/newgswolf101'


def anchor(item_id):
    return item_id.split(':')[1].replace('_', '-')


DISPLAY = {
    'magicblocks:fire_spirit_spawn_egg': 'Espíritos Elementais',
    'magicblocks:arcane_sentinel_spawn_egg': 'Torre Arcana e Sentinela Arcana',
    'magicblocks:unstable_pickaxe': 'Ferramentas Instáveis',
    'magicblocks:mana_sapling': 'Árvore de Mana',
    'magicblocks:lunar_fragment': 'Lua Roxa',
    'minecraft:enchanted_book': 'Atributos (tecla K)',
    'magicblocks:mage_robe': 'Armadura de Mago',
    'minecraft:spawner': 'Masmorra Elemental',
    'magicblocks:elemental_chestplate': 'Armadura Elemental',
    'magicblocks:capybara_spawn_egg': 'Capivaras e o Cappyzilla',
    'magicblocks:class_reset_orb': 'Classes e Orbe do Recomeço',
}


def display_name(item_id):
    if item_id == 'magicblocks:manilium_chestplate':
        return 'Armadura de Manilium'
    if item_id == 'magicblocks:nature_workbench':
        return 'Nature Infuser'
    if item_id in DISPLAY:
        return DISPLAY[item_id]
    n = name(item_id)
    if item_id.endswith('_spawn_egg'):
        n = re.sub(r'^Ovo Gerador (de|do|da) ', '', n)
    return n


def topbar(active):
    def link(slug, title, cls=''):
        c = ' '.join(x for x in (cls, 'on' if slug == active else '') if x)
        return '<a href="%s.html"%s>%s</a>' % (slug, ' class="%s"' % c if c else '', title)
    tabs = ''.join(link(s_, t) for s_, t in TABS) + '<span class="tabs-sep"></span>' + ''.join(link(s_, t, 'minor') for s_, t in TABS_MINOR)
    return ('<header class="top"><a class="brand" href="index.html"><img src="img/logo.png" alt="">Magic &amp; Blocks <small>wiki</small></a>'
            '<nav class="tabs">%s</nav><a class="btn small" href="%s" target="_blank" rel="noopener">&#10084; Apoiar</a></header>') % (tabs, SUPPORT)


def _asset_version():
    """Versão (hash) do CSS e do JS: muda o endereço quando eles mudam, para o navegador não usar cópia antiga."""
    import hashlib
    h = hashlib.md5()
    for f in ('style.css', 'wiki.js'):
        h.update(open(os.path.join(SITE, f), 'rb').read())
    return h.hexdigest()[:8]


def page(title, body, active=''):
    return ('<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>%s — Magic &amp; Blocks Wiki</title><link rel="icon" href="img/logo.png">'
            '<link rel="preconnect" href="https://fonts.googleapis.com">'
            '<link href="https://fonts.googleapis.com/css2?family=Press+Start+2P&family=Nunito:wght@400;700;900&display=swap" rel="stylesheet">'
            '<link rel="stylesheet" href="style.css?v=' + _asset_version() + '"></head><body>%s%s'
            '<footer>Magic &amp; Blocks — mod para Minecraft 1.20.1 (Forge). Minecraft é marca da Mojang; este mod não é oficial. '
            '<a href="%s" target="_blank" rel="noopener">Apoie o mod</a>.</footer>'
            '<script src="wiki.js?v=' + _asset_version() + '"></script></body></html>') % (html.escape(title), topbar(active), body, SUPPORT)


def entry_keys(entries):
    """Âncora de cada entrada; um item que aparece de novo na mesma página ganha -2, -3..."""
    seen, keys = {}, []
    for item_id, _, _ in entries:
        k = anchor(item_id)
        seen[k] = seen.get(k, 0) + 1
        keys.append(k if seen[k] == 1 else '%s-%d' % (k, seen[k]))
    return keys


def entry_title(item_id, intro, repeated):
    """Nome da entrada. Quando o item não tem nome próprio ou já apareceu na página, usa o primeiro destaque do texto."""
    n = display_name(item_id)
    raw = n == item_id.split(':')[1]
    if raw or repeated:
        m = re.search(r'<b>([^<]{3,60})</b>', intro)
        if m:
            t = html.unescape(m.group(1)).strip()
            return t[0].upper() + t[1:]
    return n


def category_page(slug, title, subtitle, entries):
    top_side, top_cards = sets_cards() if slug == 'armas-e-armaduras' else ('', '')
    keys = entry_keys(entries)
    titles = [entry_title(i, intro, k != anchor(i)) for k, (i, intro, _) in zip(keys, entries)]
    side = ''.join('<a href="#%s"><img src="%s" alt="">%s</a>' % (k, icon(i), html.escape(t))
                   for k, t, (i, _, _) in zip(keys, titles, entries))
    cards = ''
    for k, t, (item_id, intro, extras) in zip(keys, titles, entries):
        cards += ('<article class="entry" id="%s" data-name="%s"><div class="head"><span class="slot big"><img src="%s" alt=""></span>'
                  '<div><h3>%s</h3><p>%s</p></div></div>%s</article>') % (
            k, html.escape(t.lower()), icon(item_id), html.escape(t), intro, ''.join(extras))
    extra_top = ''
    if slug == 'blocos':
        # a partir de N_BLOCOS começam os Blocos Mágicos (antiga aba própria)
        magic_head = ('<h2 class="sec" id="blocos-magicos">Blocos Mágicos</h2><div class="callout"><b>Mana:</b> você tem 10 de mana (o orbe entre a vida e a fome), '
                      'que recupera 1 a cada 2 minutos. Cada poder gasta um pouco (veja a coluna "Mana"). Sem mana, o '
                      '<a href="recursos.html#soul-converter">Conversor de Almas</a> paga com XP.</div>')
        sides = side.split('</a>')
        side = '<div class="side-sep first">Blocos</div>' + '</a>'.join(sides[:N_BLOCOS]) + '</a><div class="side-sep">Blocos Mágicos</div>' + '</a>'.join(sides[N_BLOCOS:])
        arts = cards.split('</article>')
        cards = '</article>'.join(arts[:N_BLOCOS]) + '</article>' + magic_head + '</article>'.join(arts[N_BLOCOS:])
    body = ('<div class="layout"><aside class="side"><input id="busca" type="search" placeholder="Buscar..." aria-label="Buscar">'
            '<div class="side-list">%s</div></aside><main><h1>%s</h1><p class="sub">%s</p>%s%s</main></div>') % (
        side, title, subtitle, extra_top, cards)
    if top_cards:
        body = ('<div class="layout"><aside class="side"><input id="busca" type="search" placeholder="Buscar..." aria-label="Buscar">'
                '<div class="side-list"><div class="side-sep first">Sets de armadura</div>%s<div class="side-sep">Armas e equipamentos</div>%s</div></aside>'
                '<main><h1>%s</h1><p class="sub">%s</p><h2 class="sec first">Sets de armadura</h2>%s'
                '<h2 class="sec">Armas e equipamentos em detalhe</h2>%s</main></div>') % (top_side, side, title, subtitle, top_cards, cards)
    return page(title, body, slug)


# ===================================================================== balanceamento (aba propria)

def balance_page():
    rows = ''.join('<tr><td>%s</td><td>%s</td></tr>' % r for r in [
        ('<code>/apelar</code>', 'Mostra a dificuldade atual (o padrão é <b>x1</b>).'),
        ('<code>/apelar 2</code>', 'Deixa tudo <b>2x mais difícil</b>. Aceita de <b>0.25</b> a <b>10</b>, com decimais (ex.: <code>/apelar 1.5</code>).'),
        ('<code>/apelar 1</code>', 'Volta ao normal.'),
        ('<code>/apelar 0.5</code>', 'Abaixo de 1 deixa <b>mais fácil</b>: monstros mais fracos e materiais caindo mais.')])
    eff = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % r for r in [
        ('Vida dos monstros', 'x multiplicador', 'Todos os monstros: do jogo, do mod e os chefes (golens, Sentinela, Arauto).'),
        ('Dano dos monstros', 'x multiplicador', 'Golpes e ataques que usam o dano do monstro.'),
        ('Velocidade', 'não muda', 'Os monstros andam e atacam na mesma velocidade de sempre, em qualquer dificuldade.'),
        ('Armadura (só do mod)', '+2 por ponto acima de 1', 'Monstros e chefes do Magic &amp; Blocks ficam mais duros.'),
        ('Drops raros do mod', 'caem multiplicador vezes menos', 'Fragmentos Lunares e do Eclipse, Diamante Instável, Essência de Mana e do Void, Orbes de Mana, Estilhaços Instáveis e Barras de Manilium. Com x2 cai metade (a parte quebrada vira chance). O <b>loot dos chefes</b> (golens e Esmeralda Colossal) <b>não muda</b>.')])
    body = ('<main class="page-text"><h1>Balanceamento</h1>'
            '<p class="sub">Achou fácil demais? Use o comando <b>/apelar</b> para deixar o mundo mais difícil (ou mais fácil).</p>'
            '<div class="callout">O comando é de <b>operador</b> (precisa de cheats no singleplayer ou ser OP no servidor). '
            'Vale para o <b>mundo inteiro</b>, fica salvo no mundo e muda <b>na hora</b> os monstros que já existem.</div>'
            '<h2>Como usar</h2><table class="abil tbl"><tr><th>Comando</th><th>O que faz</th></tr>%s</table>'
            '<h2>O que muda</h2><table class="abil tbl"><tr><th>O quê</th><th>Quanto</th><th>Detalhes</th></tr>%s</table>'
            '<h2>Exemplos</h2><ul class="steps">'
            '<li><b>x1</b> (padrão): o mod como foi pensado.</li>'
            '<li><b>x1.5</b>: um pouco mais de desafio, bom para quem já conhece o mod.</li>'
            '<li><b>x2</b>: monstros com o dobro de vida e dano; materiais do mod caem metade.</li>'
            '<li><b>x3 ou mais</b>: para servidores e grupos que querem sofrer. Golens com 3x vida (525 corações!).</li></ul>'
            '<p class="tip">Os itens únicos dos chefes (como o Bloco Mágico que o golem devolve como Verdadeiro) <b>nunca</b> ficam mais raros.</p>'
            '</main>') % (rows, eff)
    return page('Balanceamento', body, 'balanceamento')


# ===================================================================== rituais (aba propria)

# (id, nome, catalisador, itens nos 4 pedestais em cruz [N, S, L, O], itens nas 4 diagonais ou None, energia, resultado
#  (item ou None), efeito, observacao)
RITUAIS = [
    ('mana_orb', 'Orbe de Mana', 'magicblocks:elemental_diamond', ['magicblocks:mana_essence'] * 4, None, 4000,
     'magicblocks:mana_orb', 'Cria uma <b>Orbe de Mana</b>.', ''),
    ('transmutation', 'Transmutação', 'minecraft:diamond',
     ['magicblocks:mana_essence', 'magicblocks:mana_essence', 'minecraft:emerald', 'minecraft:emerald'], None, 6000,
     'magicblocks:elemental_diamond', 'Transforma o diamante em <b>2 Cristais Instáveis</b>.', ''),
    ('rain', 'Chuva', 'magicblocks:mana_orb',
     ['minecraft:water_bucket', 'minecraft:water_bucket', 'minecraft:prismarine_crystals', 'minecraft:prismarine_crystals'], None, 5000,
     None, 'Chove por <b>10 minutos</b>.', 'Os baldes voltam vazios para os pedestais.'),
    ('clear', 'Céu Limpo', 'magicblocks:mana_orb',
     ['minecraft:sunflower', 'minecraft:sunflower', 'minecraft:glowstone_dust', 'minecraft:glowstone_dust'], None, 5000,
     None, 'Para a chuva e, se for noite, <b>pula para a manhã</b>.', ''),
    ('storm', 'Tempestade', 'magicblocks:mana_orb',
     ['minecraft:lightning_rod', 'minecraft:lightning_rod', 'minecraft:gunpowder', 'minecraft:gunpowder'], None, 8000,
     None, 'Tempestade com raios por <b>5 minutos</b>.', ''),
    ('purple_moon', 'Lua Roxa', 'minecraft:ender_eye',
     ['minecraft:amethyst_shard', 'minecraft:amethyst_shard', 'magicblocks:mana_essence', 'magicblocks:mana_essence'], None, 15000,
     None, 'Chama a <b>Lua Roxa</b> agora (se for noite) ou na próxima noite.', ''),
    ('eclipse', 'Eclipse Solar', 'magicblocks:lunar_fragment',
     ['minecraft:sunflower', 'minecraft:sunflower', 'minecraft:obsidian', 'minecraft:obsidian'], None, 15000,
     None, 'Chama o <b>Eclipse Solar</b> agora (se for dia) ou no próximo meio-dia.', ''),
    ('blessing', 'Bênção', 'minecraft:golden_apple',
     ['magicblocks:mana_essence', 'minecraft:blaze_powder', 'minecraft:feather', 'minecraft:sugar'], None, 8000,
     None, 'Força II, Velocidade II, Regeneração e Resistência por <b>5 minutos</b> para todos a até 12 blocos.', ''),
    ('knowledge', 'Conhecimento', 'minecraft:book',
     ['magicblocks:lunar_fragment', 'magicblocks:lunar_fragment', 'magicblocks:mana_orb', 'magicblocks:mana_orb'], None, 20000,
     None, '<b>+1 ponto de habilidade</b> para quem começou o ritual.', ''),
    ('elemental_armor', 'Armadura Elemental', 'magicblocks:elemental_chestplate',
     ['magicblocks:fire_block', 'magicblocks:elemental_diamond', 'magicblocks:mana_essence', 'magicblocks:mana_essence'], None, 8000,
     'magicblocks:elemental_chestplate', 'A peça ganha o <b>elemento do bloco</b> (mantém os encantamentos).',
     'Use o Bloco Mágico do elemento que quiser (na imagem, Fogo). Para o <b>Void</b>, use a <b>Essência do Void</b>: o Bloco de Void não serve. '
     'O bloco tem 70% de chance de voltar para o pedestal.'),
    ('awakened_star', 'Estrela Despertada', 'magicblocks:mana_star',
     ['magicblocks:lunar_fragment', 'magicblocks:fire_block', 'magicblocks:void_essence', 'minecraft:nether_star'], None, 25000,
     'magicblocks:awakened_mana_star', 'Cria a <b>Estrela de Mana Despertada</b>.',
     'Qualquer Bloco Mágico serve (na imagem, Fogo); ele tem 70% de chance de voltar para o pedestal.'),
    ('golem', 'Invocação do Golem', 'magicblocks:fire_block',
     ['magicblocks:mana_orb', 'magicblocks:mana_orb', 'magicblocks:elemental_diamond', 'magicblocks:elemental_diamond'], None, 20000,
     'magicblocks:ruin_pedestal', 'Cria o <b>Invocador</b> do golem do elemento do bloco: coloque onde quiser para lutar com ele.',
     'O Bloco Mágico no altar <b>não é gasto</b>.'),
    ('chaos_blade', 'Lâmina do Caos', 'magicblocks:beast_sword', ['magicblocks:manilium_ingot'] * 4, ['magicblocks:elemental_diamond'] * 4, 30000,
     'magicblocks:chaos_blade', 'Transforma a Espada da Besta (comum ou Celestial) na <b>Lâmina do Caos</b> (mantém encantamentos).', ''),
    ('structure_compass', 'Bússola de Estruturas', 'minecraft:compass', ['magicblocks:mana_essence'] * 4, ['minecraft:cobweb'] * 4, 8000,
     'minecraft:compass', 'Cria a <b>Bússola Encantada de Estruturas</b> (caixa de ametista; com ela na mão a <b>distância até o alvo</b> aparece acima da hotbar): botão direito abre uma lista com busca de todas as estruturas '
     '(do jogo e de outros mods); escolha uma e ela aponta para a mais perto.', ''),
    ('biome_compass', 'Bússola de Biomas', 'minecraft:compass', ['magicblocks:mana_essence'] * 4, ['minecraft:oak_leaves'] * 4, 8000,
     'minecraft:compass', 'Cria a <b>Bússola Encantada de Biomas</b>: lista com busca de todos os biomas; escolha um e ela aponta para o mais perto.',
     'Qualquer folha serve (na imagem, Carvalho).'),
    ('mana_totem', 'Totem de Mana', 'minecraft:totem_of_undying', ['magicblocks:mana_orb', 'magicblocks:mana_orb', 'magicblocks:manilium_ingot', 'magicblocks:mana_star'],
     ['magicblocks:abyssal_crystal', 'magicblocks:abyssal_crystal', 'magicblocks:void_bar', 'magicblocks:void_bar'], 30000,
     'magicblocks:mana_totem', 'Cria o <b>Totem da Imortalidade de Mana</b>: salva da morte gastando 10 de mana (não se gasta) e vincula itens à alma no Infuser.', ''),
    ('solar_shield', 'Escudo Solar', 'minecraft:shield', ['magicblocks:sunsteel_ingot'] * 4, ['magicblocks:void_bar'] * 4, 30000,
     'magicblocks:solar_shield', 'Cria o <b>Escudo Solar</b> (aparar com o botão esquerdo defendendo).', ''),
    ('radiant_sword', 'Espada Radiante', 'magicblocks:solar_sword',
     ['magicblocks:radiant_soul', 'magicblocks:radiant_soul', 'magicblocks:moth_wing', 'magicblocks:moth_wing'], None, 25000,
     'magicblocks:radiant_sword', 'Transforma a Espada de Metal Solar na <b>Espada Radiante</b> (mantém bloco, pintura e encantamentos).', ''),
    ('sun_block', 'Bloco Solar', 'magicblocks:light_heart', ['magicblocks:fire_block'] * 4, ['magicblocks:mana_orb'] * 4, 40000,
     'magicblocks:sun_block', 'Cria o <b>Bloco Solar</b>.', 'Os 4 Blocos de Fogo precisam ser <b>Verdadeiros</b> (os que o golem de fogo devolve).'),
]

RIT_DIR = os.path.join(SITE, 'img', 'rituais')


def ritual_image(rid, catalyst, cross, diag):
    """A foto de cima do altar com o icone de cada item em cima do seu pedestal (e o catalisador no altar)."""
    base = Image.open(os.path.join(RIT_DIR, 'base8.png' if diag else 'base4.png')).convert('RGBA')
    c = 480
    spots = [(c, c - 322), (c, c + 322), (c + 322, c), (c - 322, c)]
    if diag:
        spots += [(c - 214, c - 214), (c + 214, c - 214), (c - 214, c + 214), (c + 214, c + 214)]
    items = list(cross) + list(diag or [])

    def put(item_id, x, y, size):
        ic = Image.open(os.path.join(SITE, icon(item_id))).convert('RGBA').resize((size, size), Image.NEAREST)
        sh = Image.new('RGBA', ic.size, (0, 0, 0, 0))
        sh.putalpha(ic.getchannel('A').point(lambda a: int(a * 0.55)))
        base.alpha_composite(sh, (x - size // 2 + 5, y - size // 2 + 6))
        base.alpha_composite(ic, (x - size // 2, y - size // 2))

    for item_id, (x, y) in zip(items, spots):
        put(item_id, x, y, 84)
    # catalisador no altar, com um brilho roxo em volta
    glow = Image.new('RGBA', base.size, (0, 0, 0, 0))
    gp = glow.load()
    for yy in range(c - 80, c + 80):
        for xx in range(c - 80, c + 80):
            d = ((xx - c) ** 2 + (yy - c) ** 2) ** 0.5
            if d < 80:
                gp[xx, yy] = (200, 120, 255, int(110 * (1 - d / 80.0)))
    base.alpha_composite(glow)
    put(catalyst, c, c, 104)
    out = os.path.join(RIT_DIR, rid + '.png')
    base.convert('RGB').save(out, optimize=True)
    return 'img/rituais/%s.png' % rid


def rituals_page():
    side = ''.join('<a href="#%s"><img src="%s" alt="">%s</a>' % (rid.replace('_', '-'), icon(cat), html.escape(nome))
                   for rid, nome, cat, *_ in RITUAIS)
    cards = ''
    for rid, nome, cat, cross, diag, energy, out, effect, obs in RITUAIS:
        img = ritual_image(rid, cat, cross, diag)
        counts = {}
        for it in list(cross) + list(diag or []):
            counts[it] = counts.get(it, 0) + 1
        peds = ''.join('<li>%s<span>%dx %s</span></li>' % (slot(it), n, html.escape(name(it))) for it, n in counts.items())
        res = ('<p class="rit-out">Resultado: %s <b>%s</b></p>' % (slot(out), html.escape(name(out)))) if out else ''
        cards += ('<article class="entry ritual" id="%s" data-name="%s"><div class="rit-img"><img src="%s" alt="%s visto de cima" loading="lazy"></div>'
                  '<div class="rit-info"><h3>%s</h3><p>%s</p>'
                  '<p class="rit-cat">No altar: %s <b>%s</b></p><p class="rit-lbl">Nos pedestais%s:</p><ul class="rit-list">%s</ul>'
                  '<p class="rit-energy">Energia de natureza: <b>%s</b></p>%s%s</div></article>') % (
            rid.replace('_', '-'), html.escape(nome.lower()), img, html.escape(nome), html.escape(nome), effect,
            slot(cat), html.escape(name(cat)), ' (os 8: em cruz e nas diagonais)' if diag else ' (os 4 em cruz)', peds,
            '{:,}'.format(energy).replace(',', '.'), res, ('<p class="tip">%s</p>' % obs) if obs else '')
    intro = ('<div class="callout"><b>Como montar:</b> coloque o <b>Altar de Rituais</b> e <b>4 Pedestais</b> a 3 blocos dele '
             '(norte, sul, leste e oeste), na mesma altura. Rituais de 8 itens usam também <b>4 pedestais nas diagonais</b>, a 2 blocos. '
             'Ligue o altar à energia de natureza pelos cabos, clique no altar com o <b>catalisador</b>, ponha os itens nos pedestais '
             '(qualquer ordem) e clique no altar de <b>mão vazia</b>. Um funil embaixo do altar recebe o resultado.</div>')
    body = ('<div class="layout"><aside class="side"><input id="busca" type="search" placeholder="Buscar..." aria-label="Buscar">'
            '<div class="side-list">%s</div></aside><main><h1>Rituais</h1><p class="sub">Todos os rituais do Altar, vistos de cima: '
            'cada item aparece em cima do pedestal onde vai.</p>%s%s</main></div>') % (side, intro, cards)
    return side, intro, cards


# ===================================================================== infusor (aba propria)

# (ancora, nome, entrada, catalisador (None = conversao simples, sem catalisador), resultado, segundos, texto, observacao)
INFUSOES = [
    ('cristal-instavel', 'Cristal Instável', 'minecraft:diamond', None, 'magicblocks:elemental_diamond', 10,
     'Conversão simples: só o diamante, sem catalisador. Gasta combustível vegetal.', ''),
    ('estrela-de-mana', 'Estrela de Mana', 'minecraft:nether_star', 'magicblocks:mana_orb', 'magicblocks:mana_star', 30, 'Cria a <b>Estrela de Mana</b>.', ''),
    ('estrela-do-vazio', 'Estrela do Vazio', 'magicblocks:awakened_mana_star', 'magicblocks:void_bar', 'magicblocks:void_star', 40,
     'A Estrela de Mana Despertada vira a <b>Estrela do Vazio</b>.', ''),
    ('reforco-armadura', 'Reforço da Armadura de Manilium', 'magicblocks:manilium_chestplate', 'magicblocks:mana_star', 'magicblocks:manilium_chestplate', 15,
     '<b>+1 de defesa</b> por estrela, até +5. Com a <b>Estrela Despertada</b> vai de +5 até +10, e com a <b>Estrela do Vazio</b> de +10 até +15.',
     'Vale para qualquer peça de Manilium e para a armadura da Besta Celestial.'),
    ('reforco-espada', 'Reforço da Espada', 'magicblocks:manilium_sword', 'magicblocks:mana_star', 'magicblocks:manilium_sword', 15,
     '<b>+1 de dano</b> por estrela, até +50. Com a <b>Estrela Despertada</b> vai até +120 e com a <b>Estrela do Vazio</b> até +150.',
     'Vale para a Espada de Manilium e a Lâmina do Caos.'),
    ('espada-com-bloco', 'Espada com Bloco Mágico', 'magicblocks:manilium_sword', 'magicblocks:fire_block', 'magicblocks:manilium_sword', 15,
     'A Espada de Manilium vazia recebe o <b>Bloco Mágico</b> na guarda e ganha os poderes dele.', 'Qualquer Bloco Mágico serve (na imagem, Fogo).'),
    ('espada-duas-maos', 'Espada Duas Mãos', 'magicblocks:manilium_sword', 'magicblocks:leviathan_claw', 'magicblocks:manilium_sword', 20,
     'A Espada de Manilium fica <b>duas mãos</b>: na segunda mão, o botão direito bate como na principal.', ''),
    ('espada-besta-celestial', 'Espada da Besta Celestial', 'magicblocks:beast_sword', 'magicblocks:manilium_ingot', 'magicblocks:manilium_beast_sword', 30,
     'A Espada da Besta vira a <b>Espada da Besta Celestial</b> (60 de dano, galáxia roxa). Mantém encantamentos e nome.', ''),
    ('lamina-do-caos-acorrentada', 'Lâmina do Caos Acorrentada', 'magicblocks:chaos_blade', 'minecraft:chain', 'magicblocks:chaos_blade', 20,
     'Skin da Lâmina do Caos no estilo das <b>Lâminas do Caos</b>: lâmina curva escura com <b>veios vermelhos incandescentes</b>, cabo enrolado e uma corrente pendurada. Na <b>Fúria</b> os veios viram uma <b>galáxia vermelha</b>. Mantém dano, encantamentos e nome.', ''),
    ('cajado-com-bloco', 'Cajado com Bloco Mágico', 'magicblocks:ancestral_staff', 'magicblocks:fire_block', 'magicblocks:ancestral_staff', 15,
     'O Cajado Ancestral vazio recebe o <b>Bloco Mágico</b> e ganha o poder dele.', 'Qualquer Bloco Mágico menos Baú e Slime (na imagem, Fogo).'),
    ('cajado-arcano', 'Cajado Arcano', 'magicblocks:ancestral_staff', 'magicblocks:mana_stone', 'magicblocks:arcane_staff', 30,
     'O Cajado Ancestral vira o <b>Cajado Arcano</b>: carrega mais rápido e pode devolver mana. Mantém o bloco e os encantamentos.', ''),
    ('armadura-elemental-leviata', 'Armadura Elemental de Leviatã', 'magicblocks:elemental_chestplate', 'magicblocks:leviathan_scale', 'magicblocks:elemental_chestplate', 25,
     'A peça Elemental ganha <b>+2 de armadura, +1,5 de resistência</b> e conta como peça de Leviatã. Mantém o elemento e os encantamentos.', ''),
    ('peitoral-conversor', 'Peitoral com Conversor de Almas', 'minecraft:iron_chestplate', 'magicblocks:soul_converter', 'minecraft:iron_chestplate', 15,
     'O <b>Conversor de Almas</b> fica embutido no peitoral.', 'Qualquer peitoral serve.'),
    ('molde-manilium', 'Molde de Melhoria de Manilium', 'minecraft:netherite_upgrade_smithing_template', 'magicblocks:mana_essence',
     'magicblocks:manilium_upgrade_smithing_template', 20, 'Cria o <b>Molde de Melhoria de Manilium</b>.', ''),
    ('molde-esmeralda-real', 'Molde de Esmeralda Real', 'minecraft:netherite_upgrade_smithing_template', 'magicblocks:emerald_heart',
     'magicblocks:royal_emerald_template', 30, 'Cria o <b>Molde de Esmeralda Real</b>.', ''),
    ('spawner-manilium', 'Spawner de Manilium', 'magicblocks:lifeless_spawner', 'magicblocks:manilium_ingot', 'magicblocks:manilium_spawner', 30,
     'O Spawner sem Vida vira o <b>Spawner de Manilium</b>.', ''),
    ('melhoria-velocidade', 'Melhoria de Velocidade (Spawner)', 'minecraft:smooth_stone', 'minecraft:sugar', 'magicblocks:spawner_upgrade_speed', 15,
     'Melhoria do Spawner de Manilium: <b>mais rápido</b>.', ''),
    ('melhoria-area', 'Melhoria de Área (Spawner)', 'minecraft:smooth_stone', 'minecraft:beacon', 'magicblocks:spawner_upgrade_chunk', 30,
     'Melhoria do Spawner de Manilium: <b>funciona sem jogador perto</b>.', ''),
    ('melhoria-quantidade', 'Melhoria de Quantidade (Spawner)', 'minecraft:smooth_stone', 'minecraft:zombie_head', 'magicblocks:spawner_upgrade_count', 20,
     'Melhoria do Spawner de Manilium: <b>mais criaturas</b> por vez.', 'Qualquer cabeça de criatura serve.'),
    ('melhoria-dormente', 'Melhoria Dormente (Spawner)', 'minecraft:smooth_stone', 'minecraft:soul_sand', 'magicblocks:spawner_upgrade_dormant', 20,
     'Melhoria do Spawner de Manilium: as criaturas nascem <b>sem IA e sem som</b>.', ''),
    ('fogo-vermelho', 'Bloco de Fogo Vermelho', 'magicblocks:fire_block', 'minecraft:redstone_block', 'magicblocks:fire_block', 15,
     'O Bloco de Fogo fica na <b>variante vermelha</b>: todos os ataques ficam vermelhos.', ''),
    ('tnt-ativa', 'Bloco de TNT Ativo', 'magicblocks:tnt_block', 'minecraft:tnt', 'magicblocks:tnt_block', 20,
     'O Bloco de TNT fica <b>ativo</b>: a TNT arremessada e a nuclear quebram blocos.', ''),
    ('redstone-instavel', 'Bloco de Redstone Instável', 'magicblocks:redstone_block', 'magicblocks:tnt_block', 'magicblocks:redstone_block', 30,
     'O Bloco de Redstone vira o <b>Instável</b>: os lasers quebram blocos.',
     'A alimentação é o <b>Bloco de TNT Ativo</b> (faça antes: Bloco de TNT + TNT comum). O Bloco de TNT normal não serve.'),
    ('bloco-de-gelo', 'Bloco de Gelo', 'magicblocks:water_block', 'minecraft:blue_ice', 'magicblocks:ice_block', 20,
     'O Bloco de Água vira o <b>Bloco de Gelo</b>.', ''),
    ('muda-de-mana', 'Muda de Mana', 'minecraft:oak_sapling', 'magicblocks:mana_essence', 'magicblocks:mana_sapling', 15,
     'Qualquer muda vira a <b>Muda de Mana</b>.', 'Qualquer muda serve (menos a própria Muda de Mana).'),
]

# ---- 1.0.253 a 1.0.315: nomes, rituais e infusões ----
DISPLAY.update({
    'magicblocks:cappy_spawn_egg': 'Cappy, o treinador de tiro',
    'magicblocks:wyvern_king_spawn_egg': 'Rei das Wyverns',
    'magicblocks:wyvern_saddle': 'Wyvern domada',
    'magicblocks:draconic_nest': 'Habilidades e relíquias da Wyvern',
    'magicblocks:iron_wyvern_barding': 'Armaduras de Wyvern',
    'magicblocks:iron_shield': 'Escudos de material',
    'magicblocks:penitent_spawn_egg': 'Jardim das Almas Penitentes',
    'magicblocks:soul_altar': 'A Morte',
    'magicblocks:blazesteel_chestplate': 'Armadura de Blazesteel',
    'magicblocks:penitent_planks': 'Madeira Penitente',
    'minecraft:bow': 'Dano das armas do Atirador',
    'magicblocks:gunslinger_mantle': 'Manto do Atirador e Posicionamento Estratégico',
})

RITUAIS.extend([
    ('eclipse_core', 'Núcleo do Eclipse', 'magicblocks:eclipse_heart', ['magicblocks:sunsteel_ingot'] * 4, ['magicblocks:lunar_fragment'] * 4, 20000,
     'magicblocks:eclipse_core', 'Cria o <b>Núcleo do Eclipse</b>, o coração do <a href="armas-e-armaduras.html#dragon-cannon">Canhão de Dragão</a>.', 'Os itens podem ir em qualquer ordem.'),
    ('sunsteel_wyvern_barding', 'Armadura de Wyvern de Metal Solar', 'magicblocks:manilium_wyvern_barding',
     ['magicblocks:sunsteel_block', 'magicblocks:sunsteel_ingot', 'magicblocks:sunsteel_ingot', 'magicblocks:sunsteel_ingot'],
     ['magicblocks:sunsteel_ingot', 'minecraft:iron_block', 'minecraft:iron_block', 'minecraft:iron_block'], 20000,
     'magicblocks:sunsteel_wyvern_barding', 'Cria a <b>Armadura de Wyvern de Metal Solar</b>: sopro de fogo e ataques que queimam.', ''),
    ('crimson_bracelet', 'Bracelete Carmesim', 'magicblocks:blazesteel_ring', ['magicblocks:blaze_essence'] * 4,
     ['magicblocks:mana_essence', 'magicblocks:mana_essence', 'minecraft:fire_charge', 'minecraft:fire_charge'], 8000,
     'magicblocks:crimson_bracelet', 'Cria o <a href="armas-e-armaduras.html#crimson-bracelet">Bracelete Carmesim</a>.', ''),
    ('celestial_bracelet', 'Bracelete Celeste', 'magicblocks:blazesteel_ring', ['magicblocks:mana_essence'] * 4,
     ['minecraft:phantom_membrane', 'minecraft:phantom_membrane', 'minecraft:lapis_lazuli', 'magicblocks:mana_mushroom'], 8000,
     'magicblocks:celestial_bracelet', 'Cria o <a href="armas-e-armaduras.html#celestial-bracelet">Bracelete Celeste</a>.', ''),
    ('light_bracelet', 'Bracelete de Luz', 'magicblocks:blazesteel_ring', ['magicblocks:mana_essence'] * 4,
     ['minecraft:golden_apple', 'minecraft:golden_apple', 'magicblocks:mana_fruit', 'minecraft:potion'], 8000,
     'magicblocks:light_bracelet', 'Cria o <a href="armas-e-armaduras.html#light-bracelet">Bracelete de Luz</a>.', 'A poção é de <b>Cura Instantânea II</b>.'),
])
RITUAIS.extend([
    ('blade_bracelet', 'Bracelete de Lâminas', 'magicblocks:blazesteel_ring', ['magicblocks:mana_essence'] * 4,
     ['minecraft:diamond_sword', 'minecraft:diamond_sword'], 8000,
     'magicblocks:blade_bracelet', 'Cria o <a href="armas-e-armaduras.html#blade-bracelet">Bracelete de Lâminas</a>.', 'Só 2 pedestais diagonais são usados.'),
    ('portal_bracelet', 'Bracelete de Portais', 'magicblocks:blazesteel_ring',
     ['magicblocks:mana_essence', 'magicblocks:mana_essence', 'minecraft:ender_pearl', 'minecraft:ender_pearl'],
     ['minecraft:obsidian', 'minecraft:obsidian', 'magicblocks:teleport_crystal', 'magicblocks:soul_mirror_shard'], 8000,
     'magicblocks:portal_bracelet', 'Cria o <a href="armas-e-armaduras.html#portal-bracelet">Bracelete de Portais</a>.', ''),
    ('smoldering_bracelet', 'Bracelete Fumegante', 'magicblocks:crimson_bracelet', ['minecraft:blaze_rod'] * 4,
     ['magicblocks:blazesteel_ingot', 'magicblocks:blaze_essence', 'magicblocks:blaze_essence', 'magicblocks:mana_orb'], 10000,
     'magicblocks:smoldering_bracelet', 'Evolui o Carmesim no <a href="armas-e-armaduras.html#smoldering-bracelet">Bracelete Fumegante</a>.', ''),
    ('manilium_cloth', 'Tecido de Manilium', 'minecraft:netherite_ingot',
     ['magicblocks:mage_cloth', 'magicblocks:mana_thread', 'magicblocks:mana_essence'], None, 12000,
     'magicblocks:manilium_cloth', 'Cria o <b>Tecido de Manilium</b>, material da Armadura de Feiticeiro.', 'Só 3 pedestais: o quarto fica vazio.'),
])

INFUSOES.extend([
    ('blazesteel', 'Barra de Blazesteel', 'minecraft:iron_ingot', 'magicblocks:blaze_essence', 'magicblocks:blazesteel_ingot', 15,
     'A barra de ferro vira uma <b>Barra de Blazesteel</b>.', 'A Essência de Blaze é um drop raro do Blaze.'),
])


INF_DIR = os.path.join(SITE, 'img', 'infusor')


def infuser_image(key, inp, cat, out):
    """A tela do Nature Infuser (da textura do mod) com a seta cheia e os itens nos slots: entrada em cima, catalisador
    embaixo (na alimentacao) e o resultado a direita."""
    os.makedirs(INF_DIR, exist_ok=True)
    tex = Image.open(os.path.join(MOD, 'assets', 'magicblocks', 'textures', 'gui', 'nature_infuser.png')).convert('RGBA')
    gui = tex.crop((0, 0, 176, 78))
    border = tex.crop((0, 0, 176, 3)).transpose(Image.FLIP_TOP_BOTTOM)
    gui.alpha_composite(border, (0, 75))
    gui.alpha_composite(tex.crop((176, 0, 200, 11)), (76, 39))   # seta cheia
    s = 4
    img = gui.resize((176 * s, 78 * s), Image.NEAREST)

    def put(item_id, x, y):
        ic = Image.open(os.path.join(SITE, icon(item_id))).convert('RGBA').resize((16 * s, 16 * s), Image.NEAREST)
        img.alpha_composite(ic, (x * s, y * s))

    put(inp, 44, 20)
    if cat:
        put(cat, 44, 54)
    put(out, 116, 37)
    img.convert('RGB').save(os.path.join(INF_DIR, key + '.png'), optimize=True)
    return 'img/infusor/%s.png' % key


def infuser_page():
    side = ''.join('<a href="#%s"><img src="%s" alt="">%s</a>' % (k, icon(o), html.escape(n)) for k, n, _, _, o, *_ in INFUSOES)
    cards = ''
    for key, nome, inp, cat, out, secs, text, obs in INFUSOES:
        img = infuser_image(key, inp, cat, out)
        cards += ('<article class="entry ritual infusion" id="%s" data-name="%s"><div class="rit-img"><img src="%s" alt="%s no Nature Infuser" loading="lazy"></div>'
                  '<div class="rit-info"><h3>%s</h3><p>%s</p>'
                  '<p class="rit-cat">Entrada: %s <b>%s</b></p>%s<p class="rit-out">Resultado: %s <b>%s</b></p>'
                  '<p class="rit-energy">Tempo: <b>%d segundos</b></p>%s</div></article>') % (
            key, html.escape(nome.lower()), img, html.escape(nome), html.escape(nome), text, slot(inp), html.escape(name(inp)),
            ('<p class="rit-cat">Catalisador (embaixo): %s <b>%s</b></p>' % (slot(cat), html.escape(name(cat)))) if cat else '',
            slot(out), html.escape(name(out)), secs, ('<p class="tip">%s</p>' % obs) if obs else '')
    intro = ('<div class="callout"><b>Como usar:</b> ponha o item no slot de <b>cima</b> e o catalisador no slot de <b>baixo</b> '
             '(o da alimentação). O Nature Infuser precisa de <b>natureza em volta</b> (plantas, folhas e grama perto). '
             'Na infusão ele gasta 1 catalisador e a entrada e não queima combustível; a conversão simples (sem catalisador) '
             'usa combustível vegetal no slot de baixo. O resultado mantém encantamentos, dano e nome da entrada.</div>')
    body = ('<div class="layout"><aside class="side"><input id="busca" type="search" placeholder="Buscar..." aria-label="Buscar">'
            '<div class="side-list">%s</div></aside><main><h1>Nature Infuser</h1><p class="sub">Todas as receitas do Infusor, como '
            'aparecem na tela dele: entrada em cima, catalisador embaixo e o resultado à direita.</p>%s%s</main></div>') % (side, intro, cards)
    return side, intro, cards


def crafting_page():
    """Aba Fabricação: Rituais e Infusor, cada um na sua sub-aba."""
    r_side, r_intro, r_cards = rituals_page()
    i_side, i_intro, i_cards = infuser_page()
    tabs = [('fab-rituais', 'Rituais'), ('fab-infusor', 'Infusor')]
    side = ('<div class="side-sep first">Rituais</div><a href="#fab-rituais"><img src="%s" alt="">Como montar o altar</a>%s'
            '<div class="side-sep">Infusor</div><a href="#fab-infusor"><img src="%s" alt="">Como usar o infusor</a>%s') % (
        _safe_icon('magicblocks:ritual_altar'), r_side, _safe_icon('magicblocks:nature_workbench'), i_side)
    panes = ('<section class="subpane" data-pane-id="fab-rituais"><article class="entry" id="fab-rituais" data-name="altar de rituais">'
             '<h3>Altar de Rituais</h3><p>Todos os rituais do Altar, vistos de cima: cada item aparece em cima do pedestal onde vai.</p>%s</article>%s</section>'
             '<section class="subpane" data-pane-id="fab-infusor"><article class="entry" id="fab-infusor" data-name="nature infuser">'
             '<h3>Nature Infuser</h3><p>Todas as receitas do Infusor, como aparecem na tela dele: entrada em cima, catalisador embaixo e o resultado à direita.</p>%s</article>%s</section>') % (
        r_intro, r_cards, i_intro, i_cards)
    body = ('<div class="layout"><aside class="side"><input id="busca" type="search" placeholder="Buscar..." aria-label="Buscar">'
            '<div class="side-list">%s</div></aside><main><h1>Fabricação</h1><p class="sub">O que se faz fora da bancada: os <b>rituais</b> do '
            'Altar e as receitas do <b>Nature Infuser</b>. (As receitas de bancada aparecem em cada item da wiki.)</p>%s%s</main></div>') % (
        side, _subtabs(tabs), panes)
    return page('Fabricação', body, 'fabricacao')


# ===================================================================== integracoes (aba propria)

INTEGRACOES = [
    ('jei', 'JEI (Just Enough Items)', 'magicblocks:nature_workbench',
     'Todas as receitas especiais do Magic &amp; Blocks aparecem no JEI, além das receitas normais de bancada e fornalha.',
     [table([('Nature Infuser', 'Todas as conversões e infusões: entrada + catalisador &rarr; resultado, com o tempo. Clique na <b>seta</b> do Nature Infuser para abrir as receitas dele.'),
             ('Altar de Rituais', 'Os 15 rituais vistos de cima, como no jogo: o catalisador no altar, os itens em volta nos pedestais (em cruz e nas diagonais), o resultado e a energia. Rituais de clima e evento mostram o efeito.'),
             ('Receitas especiais', 'Aparência do Bloco de Folha e do Bloco de Baú, formato do Bloco de Slime, cor do Spawner e tirar o bloco da Espada de Manilium aparecem como receitas de bancada; a pintura das armaduras da Besta aparece na Mesa de Ferraria.'),
             ('Informações', 'Todo item do mod com descrição no livro-guia ganha uma página de informação no JEI (máquinas, mecânicas, criaturas...).'),
             ('Como abrir', 'Aperte <b>R</b> (receita) ou <b>U</b> (usos) em cima do Nature Infuser, do Altar, do Pedestal ou de qualquer item do mod.')],
            head=('Categoria', 'O que mostra'))]),
    ('tinkers', 'Tinkers\' Construct', 'magicblocks:molten_manilium_bucket',
     'Com o Tinkers\' Construct instalado, o Manilium, o Leviatã, o <b>Metal Solar</b> e o <b>Metal do Vazio</b> viram materiais de ferramentas, armaduras e escudos, e os metais derretem na fornalha.',
     [table([('Manilium', 'Barra, bloco', 'Durabilidade 1800, ataque 4,5, mineração 9, nível netherita', 'Enderference e Experienced; armaduras: Proteção Mágica'),
             ('Leviatã', 'Escama (1) e Garra (2)', 'Durabilidade 1500, ataque 5, mineração 7, nível netherita', 'Jagged e Lightweight; espadas, cutelos e adagas com Leviatã ficam <b>duas mãos</b> e entram na <b>Fúria da Besta</b>'),
             ('Metal Solar', 'Barra de Metal Solar (ou fundido)', 'Durabilidade 1700, ataque 5,5, mineração 9, nível netherita', 'Solar Powered e Fiery; armaduras: Proteção contra Fogo'),
             ('Metal do Vazio', '<b>Só fundido</b> (liga na fornalha)', 'Durabilidade 2200, ataque 5, mineração 8, nível netherita', 'Enderference e Dense; armaduras: Enderdodging')],
            head=('Material', 'Feito com', 'Ponta de ferramenta', 'Traços')),
      '<h4>Manilium Derretido</h4>',
      table([('Temperatura', '950° (a fornalha com lava comum já derrete)'),
             ('Barra / Bloco', '90 mb / 810 mb'),
             ('Escama / Garra de Leviatã', '45 mb / 90 mb'),
             ('O líquido', 'Galáxia animada; machuca como o void (sem fogo) e não queima itens')], head=('', 'Manilium Derretido')),
      '<h4>Metal Solar e Metal do Vazio</h4>',
      table([('Metal Solar Derretido', 'Barra de Metal Solar = 90 mb, Minério = 180 mb (1150°)', 'Funde de volta em Barra de Metal Solar'),
             ('Vazio Derretido', 'Barra do Vazio = 90 mb, Pepita = 10 mb (1000°)', 'Funde de volta em Barra do Vazio'),
             ('Cristal Abissal Derretido', 'Cristal Abissal = 100 mb (1000°)', 'Ingrediente da liga'),
             ('Metal do Vazio Derretido', '<b>Liga</b>: 90 mb de Vazio Derretido + 100 mb de Cristal Abissal Derretido = 90 mb (1300°)', 'Funda as peças direto nos moldes')],
            head=('Líquido', 'De onde vem', 'Uso')),
      '<p class="tip">Armaduras do Tinkers ou do Silent Gear feitas com Metal do Vazio, Barra do Vazio ou Metal Solar contam como peças de proteção contra o void (25% cada).</p>']),
    ('silentgear', 'Silent Gear', 'magicblocks:manilium_ingot',
     'Com o Silent Gear instalado, seis itens do mod viram materiais para peças de ferramentas, armas e armaduras.',
     [table([('Barra de Manilium', 'Stellar, Renew e Magnetic', 'Muito encantável, a mais rara'),
             ('Barra do Vazio (Metal do Vazio)', 'Void Ward, Hard e Adamant', 'A mais resistente (2600 de durabilidade); armaduras protegem do void'),
             ('Barra de Metal Solar', 'Fiery, Flame Ward, Brilliant e Lustrous', 'O maior dano (11) e incendeia; armaduras protegem do void'),
             ('Escama de Leviatã', '<b>Besta</b> e Light', 'Besta: espadas, adagas, facas, katanas e machetes ficam duas mãos e entram na Fúria da Besta'),
             ('Cristal Abissal', '<b>Rasgo do Vazio</b>', 'Os golpes aplicam Wither'),
             ('Cristal Instável', '<b>Surto de Mana</b> e Brittle', 'Cada golpe tem 5% por nível de devolver 1 de mana')],
            head=('Material', 'Traços', 'Destaque'))]),
    ('curios', 'Curios', 'magicblocks:soul_converter',
     'Com o Curios instalado, alguns itens podem ir nos slots extras de acessório (e continuam funcionando).',
     [table([('Conversor de Almas', 'Amuleto (necklace)', 'Paga a mana com XP quando ela acaba'),
             ('Talismã dos Blocos', 'Cinto (belt)', 'A roda de blocos continua funcionando'),
             ('Lanterna de Mana', 'Cinto (belt)', 'Continua iluminando'),
             ('Bolsa de Orbes', 'Cinto (belt)', 'A mana das orbes dentro dela continua sendo usada')], head=('Item', 'Slot', 'Efeito'))]),
]


def integrations_page():
    logo = lambda k, ic: 'img/mods/%s.png' % k if os.path.exists(os.path.join(SITE, 'img', 'mods', k + '.png')) else icon(ic)
    side = ''.join('<a href="#%s"><img src="%s" alt="">%s</a>' % (k, logo(k, ic), html.escape(n.replace('\\', ''))) for k, n, ic, _, _ in INTEGRACOES)
    cards = ''
    for key, nome, ic, intro, extras in INTEGRACOES:
        cards += ('<article class="entry" id="%s" data-name="%s"><div class="head"><img class="modlogo" src="%s" alt="Logo do %s">'
                  '<div><h3>%s</h3><p>%s</p></div></div>%s</article>') % (key, html.escape(nome.lower()), logo(key, ic), html.escape(nome.replace('\\', '')), nome, intro, ''.join(extras))
    body = ('<div class="layout"><aside class="side"><input id="busca" type="search" placeholder="Buscar..." aria-label="Buscar">'
            '<div class="side-list">%s</div></aside><main><h1>Integrações</h1><p class="sub">Mods que conversam com o Magic &amp; Blocks. '
            'Todos são <b>opcionais</b>: sem eles nada disso aparece e o mod funciona normalmente.</p>%s</main></div>') % (side, cards)
    return page('Integrações', body, 'integracoes')


# ===================================================================== sets (aba propria)

ARMOR_TEX = os.path.join(MOD_TEX, 'models', 'armor')
SETS_DIR = os.path.join(SITE, 'img', 'sets')
SET_FRAMES = 24

# Dano mostrado nos cards (do código do mod: 1 + bônus do material + dano da arma)
DANO = {
    'unstable_sword': '7', 'unstable_gauntlet': '11', 'unstable_whip': '7 (até 3x carregado)', 'unstable_pistol': '12 (14 mirando)',
    'elemental_shotgun': '35 de perto', 'unstable_bow': 'flecha +1,5',
    'crimson_bracelet': '10 por bola; 35 carregada', 'wyvern_gauntlet': '13',
    'manilium_sword': '38 + 1 por Estrela de Mana', 'manilium_battleaxe': '42', 'manilium_gauntlet': '18 (+6 mágico em 20%)',
    'abyssal_dagger': '80', 'manilium_beast_sword': '60',
    'solar_dagger': '60', 'solar_spear': '65', 'solar_sword': '70', 'sunsteel_battleaxe': '78', 'solar_whip': '14 (até 3x carregado)',
    'solar_gauntlet': '10 (soco vestido +6)', 'mithril_sword': '9', 'mithril_axe': '11', 'mithril_pickaxe': '7',
    'werewolf_glove': None,
}

# (âncora, nome, textura, modelo, cor padrão da tinta, [capacete, peitoral, calças, botas], defesa por peça,
#  resistência, repulsão, entrada da wiki com o texto do set (ou texto próprio), [itens do set])
SETS = [
    ('mago', 'Mago', 'mage', 'mage', None, ['mage_hat', 'mage_robe', 'mage_pants', 'mage_boots'], (3, 7, 5, 3), 1, 0,
     'magicblocks:mage_robe', ['mage_shield', 'mage_cloth']),
    ('lobo', 'Lobo', 'wolf', 'wolf', 0x8C8C94, ['wolf_helmet', 'wolf_chestplate', 'wolf_leggings', 'wolf_boots'], (3, 6, 5, 2), 1, 0,
     'magicblocks:wolf_helmet', ['werewolf_glove', 'wolf_pelt']),
    ('elemental', 'Elemental e Instável', 'elemental_mage_none', 'mage', None,
     ['elemental_helmet', 'elemental_chestplate', 'elemental_leggings', 'elemental_boots'], (3, 8, 6, 3), 2.5, 0.05,
     'magicblocks:elemental_chestplate', ['elemental_shield', 'unstable_sword', 'unstable_pickaxe', 'unstable_dagger', 'unstable_spear',
                                          'unstable_gauntlet', 'unstable_whip', 'unstable_bow', 'unstable_pistol', 'elemental_shotgun']),
    ('blazesteel', 'Blazesteel', 'blazesteel', 'vanilla', None,
     ['blazesteel_helmet', 'blazesteel_chestplate', 'blazesteel_leggings', 'blazesteel_boots'], (3, 8, 6, 3), 2.5, 0.05,
     'magicblocks:blazesteel_chestplate', ['blazesteel_sword', 'blazesteel_ring', 'crimson_bracelet', 'celestial_bracelet', 'light_bracelet',
                                           'blade_bracelet', 'portal_bracelet', 'smoldering_bracelet']),
    ('mago-infernal', 'Mago Infernal', 'infernal_mage', 'infernal', None,
     ['infernal_mage_hat', 'infernal_mage_robe', 'infernal_mage_pants', 'infernal_mage_boots'], (3, 8, 6, 3), 2, 0,
     'magicblocks:infernal_mage_robe', ['blazesteel_mesh', 'wild_mage_cloth', 'smoldering_bracelet', 'blazesteel_sword']),
    ('wyvern', 'Escamas de Wyvern', 'wyvern', 'wyvern', None,
     ['wyvern_helmet', 'wyvern_chestplate', 'wyvern_leggings', 'wyvern_boots'], (3, 8, 6, 3), 2, 0,
     'magicblocks:wyvern_chestplate', ['wyvern_gauntlet', 'wyvern_shield']),
    ('manilium', 'Manilium', 'manilium', 'manilium', 0x7FE6FF,
     ['manilium_helmet', 'manilium_chestplate', 'manilium_leggings', 'manilium_boots'], (4, 9, 7, 4), 5, 0.12,
     'magicblocks:manilium_chestplate', ['manilium_sword', 'manilium_battleaxe', 'manilium_gauntlet', 'manilium_shield']),
    ('feiticeiro-de-manilium', 'Feiticeiro de Manilium', 'manilium_sorcerer', 'sorcerer', None,
     ['manilium_sorcerer_hat', 'manilium_sorcerer_coat', 'manilium_sorcerer_pants', 'manilium_sorcerer_boots'], (3, 8, 6, 3), 3, 0.1,
     'magicblocks:manilium_sorcerer_coat', ['manilium_cloth', 'mana_thread']),
    ('abissal', 'Abissal', 'abyssal', 'vanilla', None,
     ['abyssal_helmet', 'abyssal_chestplate', 'abyssal_leggings', 'abyssal_boots'], (4, 8, 7, 3), 4, 0.1,
     'magicblocks:abyssal_chestplate', ['abyssal_dagger', 'abyssal_anchor', 'abyssal_shield']),
    ('leviata', 'Leviatã (Besta)', 'leviathan', 'leviathan', 0xFFFFFF,
     ['leviathan_helmet', 'leviathan_chestplate', 'leviathan_leggings', 'leviathan_boots'], (5, 10, 7, 5), 6.5, 0.15,
     'magicblocks:leviathan_chestplate', ['leviathan_shield', 'leviathan_claw']),
    ('besta-celestial', 'Besta Celestial', 'celestial_beast', 'leviathan', None,
     ['celestial_beast_helmet', 'celestial_beast_chestplate', 'celestial_beast_leggings', 'celestial_beast_boots'], (6, 10, 8, 6), 8, 0.2,
     'A armadura do Leviatã fundida com a de Manilium: na <b>Mesa de Ferraria</b>, o <b>Molde de Melhoria de Leviatã</b> + a peça de Leviatã + '
     'a peça de Manilium. As partes roxas viram uma <b>galáxia animada</b> e ela conta como peça de Manilium nos reforços do Nature Infuser.',
     ['manilium_beast_sword', 'celestial_shield']),
    ('metal-solar', 'Metal Solar', 'solar', 'solar', 0x6B7080,
     ['solar_helmet', 'solar_chestplate', 'solar_leggings', 'solar_boots'], (6, 10, 8, 6), 10, 0.2,
     'magicblocks:solar_chestplate', ['solar_dagger', 'solar_spear', 'solar_sword', 'sunsteel_battleaxe', 'solar_whip', 'solar_gauntlet',
                                      'solar_wings', 'solar_shield']),
    ('mithril', 'Mithril', 'mithril', 'mithril', None,
     ['mithril_helmet', 'mithril_chestplate', 'mithril_leggings', 'mithril_boots'], (7, 11, 9, 7), 11, 0.3,
     'magicblocks:mithril_chestplate', ['mithril_sword', 'mithril_axe', 'mithril_pickaxe', 'mithril_shovel', 'mithril_hoe', 'mithril_shield']),
]


def _where_index():
    """nome do item (título de um slot de resultado) -> (página, âncora) da entrada que mostra a receita."""
    out = {}
    for slug, _, _, entries in PAGES:
        for key, (item_id, intro, extras) in zip(entry_keys(entries), entries):
            for n in re.findall(r'slot big" title="([^"]+)"', ''.join(extras)):
                out.setdefault(html.unescape(n), (slug + '.html', key))
    for rid, nome, cat, cross, diag, energy, res, *_ in RITUAIS:
        if res:
            out.setdefault(name(res), ('fabricacao.html', rid))
    for key, nome, inp, cat, res, *_ in INFUSOES:
        out.setdefault(name(res), ('fabricacao.html', key))
    return out


def where(item_id, idx, widx, fallback=None):
    """Para onde um item leva: a entrada dele, a receita/ritual/infusão que o produz, ou onde obter."""
    if item_id in idx:
        return '%s.html#%s' % (idx[item_id][0], idx[item_id][1])
    w = widx.get(name(item_id))
    if w:
        return '%s#%s' % w
    return fallback


def _entry_index():
    """id -> (página, âncora, texto) da primeira entrada de cada item."""
    idx = {}
    for slug, _, _, entries in PAGES:
        for key, (item_id, intro, _) in zip(entry_keys(entries), entries):
            idx.setdefault(item_id, (slug, key, intro))
    return idx


def _plain(htmltext):
    return html.unescape(re.sub(r'<[^>]+>', '', htmltext))


def _short(text, limit=190):
    """As primeiras frases de um texto, até ~limit caracteres."""
    text = _plain(text).strip()
    out = ''
    for frase in re.split(r'(?<=[.!?])\s+', text):
        if out and len(out) + len(frase) > limit:
            break
        out = (out + ' ' + frase).strip()
    if len(out) > limit + 60:
        out = out[:limit].rsplit(' ', 1)[0] + '…'
    return out


def _item_text(item_id, idx):
    p = item_id.split(':')[1]
    for k in ('guide.magicblocks.desc.' + p,):
        if LANG.get(k):
            return _short(LANG[k])
    if item_id in idx:
        return _short(idx[item_id][2])
    tips = [strip_codes(v) for k, v in LANG.items() if k.startswith('tooltip.magicblocks.' + p) and '%s' not in v and '%d' not in v]
    if tips:
        return _short(' '.join(tips))
    if p.endswith('_shield'):
        return 'Escudo de material: defende como o comum e, na mão (qualquer mão), tira um pouco de cada dano que você leva.'
    return ''


def _armor_layers(tex, tint, accent=None):
    def L(n):
        p = os.path.join(ARMOR_TEX, n + '.png')
        return Image.open(p) if os.path.exists(p) else None
    layers = [('outer', L(tex + '_layer_1') or L(tex + '_outer'), tint, False), ('inner', L(tex + '_layer_2') or L(tex + '_inner'), tint, False)]
    for suf in ('_layer_%d_overlay', '_accent_layer_%d', '_border_layer_%d'):
        a = accent if suf == '_accent_layer_%d' else None      # acento tingido (ex.: dourado da Guardiã do Sol), brilhando
        layers += [('outer', L(tex + suf % 1), a, a is not None), ('inner', L(tex + suf % 2), a, a is not None)]
    layers += [('outer', L(tex + '_glow_1') or L(tex + '_layer_1_glow'), None, True), ('inner', L(tex + '_glow_2') or L(tex + '_layer_2_glow'), None, True)]
    return layers


def set_sprite(slug, tex, model, tint):
    """Tira com SET_FRAMES ângulos da armadura no suporte (gira na página). Só redesenha se algo mudou."""
    out = os.path.join(SETS_DIR, slug + '.png')
    deps = [os.path.join(SITE, 'modelos_armadura.json'), os.path.join(SITE, 'armadura_stand.py')]
    deps += [os.path.join(ARMOR_TEX, f) for f in os.listdir(ARMOR_TEX) if f.startswith(tex + '_')]
    if os.path.exists(out) and os.path.getmtime(out) >= max(os.path.getmtime(d) for d in deps if os.path.exists(d)):
        return 'img/sets/%s.png' % slug
    if jar is None or not os.path.exists(deps[0]):
        return None
    stand = Image.open(io.BytesIO(jar.read('assets/minecraft/textures/entity/armorstand/wood.png')))
    models = json.load(open(deps[0], encoding='utf-8'))
    frames = armadura_stand.render_frames(models, model, _armor_layers(tex, tint), stand,
                                          yaws=[-30 + i * 360.0 / SET_FRAMES for i in range(SET_FRAMES)])
    fw, fh = frames[0].size
    strip = Image.new('RGBA', (fw * len(frames), fh), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        strip.paste(f, (i * fw, 0))
    os.makedirs(SETS_DIR, exist_ok=True)
    strip.quantize(colors=255, method=Image.FASTOCTREE, dither=Image.NONE).save(out, optimize=True)
    print('  set desenhado:', slug)
    return 'img/sets/%s.png' % slug


def sets_page():
    side, cards = sets_cards()
    body = ('<div class="layout"><aside class="side"><input id="busca" type="search" placeholder="Buscar..." aria-label="Buscar">'
            '<div class="side-list">%s</div></aside><main><h1>Sets</h1><p class="sub">Cada conjunto de armadura com as peças, a defesa, '
            'o modelo no suporte (arraste para girar) e as armas e itens do mesmo material, do mais fraco ao mais forte.</p>%s</main></div>') % (side, cards)
    return page('Sets', body, 'sets')


def sets_cards():
    idx = _entry_index()
    widx = _where_index()
    side, cards = '', ''
    for slug, nome, tex, model, tint, pieces, defense, tough, kb, desc, items in SETS:
        ids = ['magicblocks:' + p for p in pieces]
        side += '<a href="#%s"><img src="%s" alt="">%s</a>' % (slug, icon(ids[1]), html.escape(nome))
        own = idx.get(desc) if desc.startswith('magicblocks:') else None
        fb = ('%s.html#%s' % (own[0], own[1])) if own else '#%s' % slug
        rows = ''.join('<li><a class="pc-link" href="%s">%s<span class="pc-name">%s</span><span class="pc-def">+%d</span></a></li>' % (
            where(i, idx, widx, fb), slot(i), html.escape(display_name(i)), d) for i, d in zip(ids, defense))
        stats = ('<div class="set-stats"><span><b>%d</b> armadura</span><span><b>%s</b> resistência</span>%s</div>') % (
            sum(defense), ('%g' % (tough * 4)).replace('.', ','),
            '<span><b>%d%%</b> menos empurrão</span>' % min(100, round(kb * 400)) if kb else '')
        if desc.startswith('magicblocks:') and desc in idx:
            pg, key, intro = idx[desc]
            text = '<p>%s</p><a class="more" href="%s.html#%s">Ver tudo na wiki &rarr;</a>' % (_short(intro, 420), pg, key)
        else:
            text = '<p>%s</p>' % desc
        sprite = set_sprite(slug, tex, model, tint)
        stand = ('<div class="spin" role="img" aria-label="Armadura %s num suporte, girando" style="background-image:url(%s)" data-frames="%d"></div>'
                 '<span class="spin-hint">arraste para girar</span>') % (html.escape(nome), sprite, SET_FRAMES) if sprite else ''
        item_cards = ''
        for p in items:
            iid = 'magicblocks:' + p
            dano = DANO.get(p)
            href = where(iid, idx, widx)
            nm = html.escape(display_name(iid))
            item_cards += ('<%s class="set-item"%s>%s<div><h4>%s</h4>%s<p>%s</p></div></%s>') % (
                'a' if href else 'div', ' href="%s"' % href if href else '', slot(iid), nm,
                '<span class="dmg">&#9876; %s de dano</span>' % dano if dano else '', html.escape(_item_text(iid, idx)), 'a' if href else 'div')
        cards += ('<section class="set entry" id="%s" data-name="%s"><div class="set-top"><div class="set-main"><h2>%s</h2>'
                  '<ul class="set-pieces">%s</ul>%s%s</div><div class="set-stand">%s</div></div>%s</section>') % (
            slug, html.escape(nome.lower()), html.escape(nome), rows, stats, text, stand,
            '<div class="set-items">%s</div>' % item_cards if item_cards else '')
    return side, cards


# ===================================================================== criaturas (cartões com modelo 3D)

import dados_criaturas

MOB_TEX = os.path.join(MOD, 'assets', 'magicblocks', 'textures', 'entity')
MOBS_DIR = os.path.join(SITE, 'img', 'mobs')
LOOT_DIR = os.path.join(MOD, 'data', 'magicblocks', 'loot_tables', 'entities')
MOB_ICON_FALLBACK = {'colossal_emerald': 'magicblocks:emerald_heart', 'emerald_prince': 'magicblocks:emerald_prince_heart',
                     'small_colossus': 'magicblocks:small_colossus', 'camp_master': 'minecraft:iron_sword', 'camp_hunter': 'magicblocks:goblin_ear',
                     'fire_golem_spawn_egg': 'magicblocks:fire_block', 'herfestus_master_spawn_egg': 'magicblocks:herfestus_spawn_egg',
                     'death_spawn_egg': 'magicblocks:soul_altar'}


def _qty(fns):
    q, loot = '', False
    for f in fns:
        n = f.get('function', '').split(':')[-1]
        c = f.get('count')
        if n == 'set_count' and c is not None:
            if isinstance(c, dict):
                a, b = c.get('min'), c.get('max')
                q = str(a) if a == b else '%s a %s' % (a, b)
            else:
                q = str(c)
        elif n == 'looting_enchant':
            loot = True
    return q + (' (+Pilhagem)' if loot and q else '')


def _chance(conds):
    for c in conds:
        if 'chance' in c:
            return '%g%%' % round(c['chance'] * 100, 1)
    return None


def loot_drops(name_):
    """Drops de uma loot table de entidade: [(item, quantidade, chance)]."""
    path = os.path.join(LOOT_DIR, name_ + '.json')
    if not os.path.exists(path):
        return []
    out = []
    for pool in json.load(open(path, encoding='utf-8')).get('pools', []):
        pc = _chance(pool.get('conditions', []))
        for e in pool.get('entries', []):
            if e.get('type') != 'minecraft:item' or 'name' not in e:
                continue
            ch = _chance(e.get('conditions', [])) or pc
            qty = _qty(e.get('functions', []))
            out.append((e['name'], qty, ch or ('sempre' if not qty.startswith('0') else 'às vezes')))
    return out


def mob_sprite(key, model, layers):
    """Tira com os ângulos do mob (como a dos sets), guardada em img/mobs/<key>.png."""
    out = os.path.join(MOBS_DIR, key + '.png')
    deps = [os.path.join(SITE, f) for f in ('modelos_mobs.json', 'modelos_armadura.json', 'armadura_stand.py', 'modelos_procedurais.json')]
    deps += [os.path.join(MOB_TEX, t) for t, _, _ in layers]
    if os.path.exists(out) and os.path.getmtime(out) >= max(os.path.getmtime(d) for d in deps if os.path.exists(d)):
        return 'img/mobs/%s.png' % key
    if not os.path.exists(deps[0]):
        return None
    yaws = [-35 + i * 360.0 / SET_FRAMES for i in range(SET_FRAMES)]
    old = (armadura_stand.W, armadura_stand.H, armadura_stand.SS)
    armadura_stand.W, armadura_stand.H, armadura_stand.SS = 240, 320, 3
    try:
        if model.startswith('armor:'):    # corpo (pele 64x64) vestindo um set de armadura: 'armor:<modelo>:<textura>:<cor>'
            _, amodel, atex, atint, aacc = (model + ':').split(':')[:5]
            skins = json.load(open(deps[1], encoding='utf-8'))
            md = dict(skins[amodel]); md['skin'] = skins['skin']['outer']
            ls = [('skin', Image.open(os.path.join(MOB_TEX, t)), tint, glow) for t, tint, glow in layers]
            frames = armadura_stand.render_frames({'x': md}, 'x', ls + _armor_layers(atex, int(atint, 16) if atint else None, int(aacc, 16) if aacc else None),
                                                  yaws=yaws, pitch=8)
        elif model.startswith('proc:'):     # mob desenhado por código no jogo: quads capturados
            procs = json.load(open(os.path.join(SITE, 'modelos_procedurais.json'), encoding='utf-8'))
            if model[5:] not in procs:       # ainda não capturado: o card fica com o ovo
                return None
            texs = {'textures/entity/' + t: Image.open(os.path.join(MOB_TEX, t)) for t, _, _ in layers}
            armadura_stand.TRANSLUCENT = 'slime' in model
            texs['textures/misc/white.png'] = Image.new('RGBA', (4, 4), (255, 255, 255, 255))
            for q in procs[model[5:]]:      # texturas usadas pelos quads (blocos do jogo e do mod, entidades)
                t = q['tex']
                if t in texs:
                    continue
                ns, rel = t.split(':', 1) if ':' in t else (None, t)
                img = None
                for cand in ([os.path.join(MOD, 'assets', ns or 'magicblocks', rel)] if ns != 'minecraft' else []):
                    if os.path.exists(cand):
                        img = Image.open(cand)
                if img is None and jar is not None and ns in (None, 'minecraft'):
                    try:
                        img = Image.open(io.BytesIO(jar.read('assets/minecraft/' + rel)))
                    except KeyError:
                        pass
                if img is not None:
                    img = img.convert('RGBA')
                    if img.height > img.width:      # textura animada: só o primeiro quadro
                        img = img.crop((0, 0, img.width, img.width))
                texs[t] = img
            texs = {k: v for k, v in texs.items() if v is not None}
            frames = armadura_stand.render_captured_frames(procs[model[5:]], texs, yaws=yaws, pitch=8)
        else:
            models = json.load(open(deps[0], encoding='utf-8'))
            skins = json.load(open(deps[1], encoding='utf-8'))
            ld = skins['skin']['outer'] if model in ('skin', 'player') else models.get(model)
            if model == 'player':           # modelo do jogador: braço/perna esquerdos próprios + camadas de cima
                ld = json.loads(json.dumps(ld))
                ch = ld['root']['children']
                ch['left_arm']['cubes'] = [[32, 48, 0, -1, -2, -2, 4, 12, 4, 0, 0, 0], [48, 48, 0, -1, -2, -2, 4, 12, 4, .25, .25, .25]]
                ch['right_arm']['cubes'].append([40, 32, 0, -3, -2, -2, 4, 12, 4, .25, .25, .25])
                ch['left_leg']['cubes'] = [[16, 48, 0, -2, 0, -2, 4, 12, 4, 0, 0, 0], [0, 48, 0, -2, 0, -2, 4, 12, 4, .25, .25, .25]]
                ch['right_leg']['cubes'].append([0, 32, 0, -2, 0, -2, 4, 12, 4, .25, .25, .25])
                ch['body']['cubes'].append([16, 32, 0, -4, 0, -2, 8, 12, 4, .25, .25, .25])
            if ld is None:
                return None
            imgs = [(Image.open(os.path.join(MOB_TEX, t)), tint, glow) for t, tint, glow in layers]
            frames = armadura_stand.render_entity_frames(ld, imgs, yaws=yaws, pitch=8)
    finally:
        armadura_stand.TRANSLUCENT = False
        armadura_stand.W, armadura_stand.H, armadura_stand.SS = old
    if not frames:
        return None
    fw, fh = frames[0].size
    strip = Image.new('RGBA', (fw * len(frames), fh), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        strip.paste(f, (i * fw, 0))
    os.makedirs(MOBS_DIR, exist_ok=True)
    strip.quantize(colors=255, method=Image.FASTOCTREE, dither=Image.NONE).save(out, optimize=True)
    print('  mob desenhado:', key)
    return 'img/mobs/%s.png' % key


def _mob_icon_id(m):
    egg = m['egg']
    return MOB_ICON_FALLBACK.get(egg) or 'magicblocks:' + egg


def creatures_page():
    idx = _entry_index()
    widx = _where_index()
    side, cards = '', ''
    for m in dados_criaturas.CRIATURAS_DADOS:
        key, nome = m['key'], m['name']
        entry = idx.get(m['entry']) if m.get('entry') else None
        desc = m.get('desc') or (_short(entry[2], 430) if entry else '')
        more = ''
        if entry:
            more = '<a class="more" href="%s.html#%s">Ver tudo na wiki &rarr;</a>' % (entry[0], entry[1])
        elif m.get('link'):
            more = '<a class="more" href="%s">Ver tudo na wiki &rarr;</a>' % m['link']
        drops = list(m.get('drops', []))
        if m.get('loot'):
            have = {d[0] for d in drops}
            drops = [d for d in loot_drops(m['loot']) if d[0] not in have] + drops
        sprite = mob_sprite(key, m['model'], m.get('layers', [])) if m.get('model') else None
        iid = _mob_icon_id(m)
        side += '<a href="#%s"><img src="%s" alt="">%s</a>' % (key, icon(iid), html.escape(nome))
        if sprite:
            stage = ('<div class="spin" role="img" aria-label="%s girando" style="background-image:url(%s)" data-frames="%d"></div>'
                     '<span class="spin-hint">arraste para girar</span>') % (html.escape(nome), sprite, SET_FRAMES)
        else:
            stage = '<img class="mob-egg" src="%s" alt="%s">' % (icon(iid), html.escape(nome))
        dcards = ''
        for item, qty, chance in drops:
            href = where(item, idx, widx)
            nm = html.escape(display_name(item))
            info = ' &middot; '.join(x for x in (html.escape(qty) if qty else '', chance if chance else '') if x)
            dcards += '<%s class="drop"%s>%s<div><b>%s</b><span>%s</span></div></%s>' % (
                'a' if href else 'div', ' href="%s"' % href if href else '', slot(item), nm, info, 'a' if href else 'div')
        cards += ('<section class="mob entry" id="%s" data-name="%s"><div class="mob-top"><div class="mob-stage">%s</div>'
                  '<div class="mob-info"><h2>%s</h2><div class="mob-box"><h4>Onde aparece</h4><p>%s</p></div>'
                  '<div class="mob-box"><h4>Sobre</h4><p>%s</p>%s</div></div></div>%s</section>') % (
            key, html.escape(nome.lower()), stage, html.escape(nome), m.get('spawn', ''), desc, more,
            '<div class="mob-drops"><h4>Drops</h4><div class="drop-list">%s</div></div>' % dcards if dcards else '')
    # o restante do conteúdo antigo da página (estruturas, eventos, mecânicas)
    old = [e for e in CRIATURAS]
    okeys = entry_keys(old)
    otitles = [entry_title(i, intro, k != anchor(i)) for k, (i, intro, _) in zip(okeys, old)]
    side += '<div class="side-sep">Estruturas, eventos e mecânicas</div>' + ''.join(
        '<a href="#%s"><img src="%s" alt="">%s</a>' % (k, icon(i), html.escape(t)) for k, t, (i, _, _) in zip(okeys, otitles, old))
    rest = ''
    for k, t, (item_id, intro, extras) in zip(okeys, otitles, old):
        rest += ('<article class="entry" id="%s" data-name="%s"><div class="head"><span class="slot big"><img src="%s" alt=""></span>'
                 '<div><h3>%s</h3><p>%s</p></div></div>%s</article>') % (k, html.escape(t.lower()), icon(item_id), html.escape(t), intro, ''.join(extras))
    body = ('<div class="layout"><aside class="side"><input id="busca" type="search" placeholder="Buscar..." aria-label="Buscar">'
            '<div class="side-list">%s</div></aside><main><h1>Criaturas</h1><p class="sub">Cada criatura com o modelo 3D (arraste para girar), '
            'onde aparece, o que faz e o que solta. Clique num drop para ver como conseguir o item.</p>%s'
            '<h2 class="sec">Estruturas, eventos e mecânicas</h2>%s</main></div>') % (side, cards, rest)
    return page('Criaturas', body, 'criaturas')


HOME_TOPICS = [
    ('recursos', 'Recursos', 'Materiais, essências e itens úteis.', None),
    ('blocos', 'Blocos', 'Blocos do mundo e os Blocos Mágicos que flutuam na mão.', None),
    ('classes', 'Classes', 'As 8 classes e os itens de cada uma.', ['magicblocks:apprentice_wand', 'minecraft:iron_sword', 'magicblocks:iron_spear', 'magicblocks:iron_dagger', 'magicblocks:iron_gauntlet']),
    ('armas-e-armaduras', 'Armas e Armaduras', 'Sets, armas, ferramentas e equipamentos.', None),
    ('criaturas', 'Criaturas', 'Modelos 3D, onde aparecem e o que soltam.', None),
    ('dimensoes', 'Dimensões', 'Forja Primordial, Nether, Vazio e a Capital.', [d['icon'] for d in dados_mundo.DIMENSOES]),
    ('estruturas', 'Estruturas', 'Torres, aldeias, arenas e covis pelo mundo.', [e['icon'] for e in dados_mundo.ESTRUTURAS[:5]]),
    ('fabricacao', 'Fabricação', 'Rituais do Altar e receitas do Nature Infuser.', ['magicblocks:mana_orb', 'magicblocks:blazesteel_ingot', 'magicblocks:smoldering_bracelet', 'magicblocks:portal_bracelet', 'magicblocks:manilium_cloth']),
    ('integracoes', 'Integrações', 'JEI, Tinkers, Silent Gear e Curios.', ['minecraft:book']),
]


HOME_NEWS = [
    ('estruturas.html#reino-das-nuvens', 'magicblocks:cloud_block', 'Reino das Nuvens', 'Ilhas no céu do mundo, a pelo menos 2000 blocos uma da outra'),
    ('criaturas.html#rainha-das-harpias', 'magicblocks:harpy_queen_spawn_egg', 'Rainha das Harpias', 'As Provas do Céu, o Colar da Harpia e a Crina'),
    ('criaturas.html#lider-renegada', 'magicblocks:renegade_harpy_spawn_egg', 'Harpias Renegadas', 'O Ninho nos picos e as missões da Líder'),
    ('dimensoes.html#dim-nether', 'magicblocks:ember_flower', 'Lagos de Lava', 'Bioma do Nether com gêiseres, garças, salamandras e borbulhas'),
    ('armas-e-armaduras.html#smoldering-bracelet', 'magicblocks:smoldering_bracelet', 'Braceletes novos', 'Fumegante, Lâminas, Portais e o modo guarda do Celeste'),
    ('armas-e-armaduras.html#manilium-sorcerer-coat', 'magicblocks:manilium_sorcerer_coat', 'Armaduras de mago', 'Mago Infernal e Feiticeiro de Manilium'),
    ('armas-e-armaduras.html#blazesteel-sword', 'magicblocks:blazesteel_sword', 'Espada de Blazesteel', 'Lâmina longa, 30 de dano e põe fogo'),
    ('armas-e-armaduras.html#death-scythe', 'magicblocks:death_scythe', 'Foice da Morte nova', '25 de dano, do tamanho de uma lança, conta como espada e lança'),
    ('recursos.html#cirrita-ingot', 'magicblocks:cirrita_ingot', 'Cirrita', 'O metal do céu e as ferramentas de Cirrita'),
    ('criaturas.html', 'magicblocks:small_colossus', 'Criaturas em 3D', 'Quase todas as criaturas com modelo 3D, e cards novos (Esmeralda Colossal, Vaga-lume...)'),
]


HOME_MOBS = ['rainha-das-harpias', 'kraken', 'cappyzilla', 'morte', 'principe-das-esmeraldas', 'guardia-do-sol', 'leviata-do-vazio',
             'herfestus', 'jonkey', 'golem-de-musgo', 'capivara', 'salamandra-de-vidro']


def mob_showcase():
    """Vitrine da página inicial: criaturas com modelo 3D girando, cada uma leva ao card."""
    names = {m['key']: m['name'] for m in dados_criaturas.CRIATURAS_DADOS}
    cards = ''
    for key in HOME_MOBS:
        if key not in names or not os.path.exists(os.path.join(MOBS_DIR, key + '.png')):
            continue
        nome = re.sub(r'\s*\(.*\)$', '', names[key])
        cards += ('<a class="mob-card" href="criaturas.html#%s"><div class="spin small" role="img" aria-label="%s girando" '
                  'style="background-image:url(img/mobs/%s.png)" data-frames="%d"></div><b>%s</b></a>') % (
            key, html.escape(nome), key, SET_FRAMES, html.escape(nome))
    if not cards:
        return ''
    return ('<section class="showcase"><h2>Criaturas em 3D <a href="criaturas.html">ver todas &rarr;</a></h2>'
            '<div class="mob-row">%s</div></section>') % cards


def news():
    items = ''.join('<a class="drop" href="%s">%s<div><b>%s</b><span>%s</span></div></a>' % (href, _safe_slot(i), html.escape(t), html.escape(d))
                    for href, i, t, d in HOME_NEWS)
    return '<section class="news"><h2>Novidades</h2><div class="drop-list">%s</div></section>' % items


def home():
    pages = {slug: entries for slug, _, _, entries in PAGES}
    cards = ''
    for slug, title, sub, ic in HOME_TOPICS:
        ids = ic or [i for i, _, _ in pages.get(slug, [])[:5]] or ['magicblocks:mana_orb']
        icons = ''.join('<img src="%s" alt="">' % icon(i) for i in ids[:5])
        count = len(pages[slug]) if slug in pages else None
        more = '%d páginas &rarr;' % count if count else 'Abrir &rarr;'
        cards += '<a class="topic" href="%s.html"><div class="icons">%s</div><h3>%s</h3><p>%s</p><span>%s</span></a>' % (
            slug, icons, title, sub, more)
    body = ('<main class="home"><img class="logo" src="img/logo.png" alt="Magic & Blocks">'
            '<p class="lead">A wiki oficial do <b>Magic &amp; Blocks</b>: blocos mágicos que flutuam na mão, mana, o Nature Infuser, '
            'equipamento de Manilium, magos e muito mais para Minecraft 1.20.1 (Forge).</p>'
            '<div class="pills"><span>Minecraft 1.20.1</span><span>Forge 47</span><span><a href="integracoes.html">JEI, Tinkers, Silent Gear e Curios</a></span><span>PT-BR / EN</span></div>'
            '%s%s<div class="topics">%s</div>'
            '<section class="support"><h2>Apoie o mod</h2><p>Curtiu? Seu apoio ajuda a criar novos blocos, criaturas e atualizações.</p>'
            '<a class="btn" href="%s" target="_blank" rel="noopener">&#10084; Apoiar pelo LivePix</a></section></main>') % (news(), mob_showcase(), cards, SUPPORT)
    return page('Início', body)


# ===================================================================== classes, dimensões e estruturas (abas novas)

CLASS_ORDER = ['guerreiro', 'barbaro', 'lanceiro', 'ladino', 'lutador', 'explorador', 'atirador', 'mago']
CLASS_NOTES = {
    'guerreiro': 'A Foice da Morte também conta (é das classes Guerreiro e Lanceiro).',
    'barbaro': '',
    'lanceiro': 'O Bracelete Celeste também conta: com espada, machado ou lança na mão, Shift + segurar o direito ergue o escudo pequeno na segunda mão.',
    'ladino': '',
    'lutador': 'O Bracelete Fumegante também conta, e funciona junto com a manopla (só o soco).',
    'explorador': '',
    'atirador': 'O Bracelete Carmesim e o Bracelete Fumegante também contam.',
    'mago': 'Todos os braceletes contam como arma do Mago (ligados, de mão vazia). As armaduras de Mago, Infernal e de Feiticeiro dão bônus aos itens do Mago.',
}
SHIELD_CLASSES = ('guerreiro', 'barbaro', 'lanceiro')
_GUNS = ('bow', 'crossbow', 'revolver', 'pistol', 'rifle', 'shotgun', 'blowpipe', 'cannon', 'slingshot')


def _mod_items():
    """Ids dos itens do mod que têm nome (item.* ou block.* no pt_br), sem ícones de habilidade e ovos."""
    out = []
    for k in LANG:
        m = re.match(r'^(item|block)\.magicblocks\.([a-z0-9_]+)$', k)
        if m and not m.group(2).startswith('skill_icon') and not m.group(2).endswith('_spawn_egg'):
            iid = 'magicblocks:' + m.group(2)
            if iid not in out:
                out.append(iid)
    return out


def class_items(cls, items, magic_ids):
    def p(i):
        return i.split(':')[1]
    sel = []
    for i in items:
        n = p(i)
        ok = False
        if cls == 'guerreiro':
            ok = n.endswith('_sword') or n in ('ronin_katana', 'goblin_greatsword', 'death_scythe')
        elif cls == 'barbaro':
            ok = (n.endswith('_axe') and not n.endswith('pickaxe')) or n.endswith('_battleaxe')
        elif cls == 'lanceiro':
            ok = n.endswith('_spear') or n in ('death_scythe', 'celestial_bracelet')
        elif cls == 'ladino':
            ok = n.endswith('_dagger')
        elif cls == 'lutador':
            ok = n.endswith('_gauntlet') or n in ('werewolf_glove', 'smoldering_bracelet')
        elif cls == 'explorador':
            ok = n.endswith('_whip') or n == 'whip'
        elif cls == 'atirador':
            ok = any(n == g or n.endswith('_' + g) for g in _GUNS) or n in ('crimson_bracelet', 'smoldering_bracelet')
        elif cls == 'mago':
            ok = (i in magic_ids and n.endswith('_block')) or n in ('apprentice_wand', 'ancestral_staff', 'arcane_staff') \
                or (n.endswith('_bracelet') and n != 'slime_bracelet')
        if ok and not n.endswith(('_base', '_body', '_cylinder', '_tube', '_frame', '_band', '_pouch', '_icon', '_3d', '_broken')):
            sel.append(i)
    return sel


def _subtabs(panes):
    return '<div class="subtabs" role="tablist">%s</div>' % ''.join(
        '<button type="button" data-pane="%s">%s</button>' % (pid, html.escape(title)) for pid, title in panes)


def _safe_slot(item_id):
    """Slot do item; itens sem textura simples (modelo próprio) ganham o ícone genérico em vez de quebrar a página."""
    try:
        return slot(item_id)
    except Exception:
        n = html.escape(display_name(item_id))
        return '<span class="slot" title="%s"><img src="%s" alt="%s"></span>' % (n, icon('magicblocks:mana_orb'), n)


def _safe_icon(item_id):
    try:
        return icon(item_id)
    except Exception:
        return icon('magicblocks:mana_orb')


def classes_page():
    idx = _entry_index()
    widx = _where_index()
    items = _mod_items()
    magic_ids = {i for i, _, _ in MAGICOS}
    side, panes, tabs = '', '', []
    for cls in CLASS_ORDER:
        nome = LANG.get('class.magicblocks.' + cls, cls)
        weapons = LANG.get('class.magicblocks.%s.weapons' % cls, '')
        pid = 'classe-' + cls
        tabs.append((pid, nome))
        lst = class_items(cls, items, magic_ids)
        icon_id = lst[0] if lst else 'magicblocks:mana_orb'
        side += '<a href="#%s"><img src="%s" alt="">%s</a>' % (pid, _safe_icon(icon_id), html.escape(nome))
        cards = ''
        for i in lst:
            href = where(i, idx, widx)
            txt = _item_text(i, idx)
            cards += '<%s class="drop"%s>%s<div><b>%s</b><span>%s</span></div></%s>' % (
                'a' if href else 'div', ' href="%s"' % href if href else '', _safe_slot(i), html.escape(display_name(i)),
                html.escape(txt), 'a' if href else 'div')
        shield = ('<p class="tip">Escudos também contam, e com um escudo na mão você leva <b>10% menos dano</b>. '
                  'Veja os escudos de material em <a href="armas-e-armaduras.html">Armas e Armaduras</a>.</p>') if cls in SHIELD_CLASSES else ''
        note_ = '<p class="tip">%s</p>' % CLASS_NOTES[cls] if CLASS_NOTES.get(cls) else ''
        panes += ('<section class="entry subpane" id="%s" data-name="%s"><div class="head"><span class="slot big"><img src="%s" alt=""></span>'
                  '<div><h3>%s</h3><p><b>+10%% de dano</b> com %s. Clique num item para ver como conseguir.</p></div></div>%s%s'
                  '<div class="drop-list">%s</div></section>') % (
            pid, html.escape(nome.lower()), _safe_icon(icon_id), html.escape(nome), html.escape(weapons), note_, shield, cards)
    intro = ('<div class="callout">A classe é escolhida junto com o <b>kit inicial</b> (o Orbe do Iniciante; todo kit também vem com uma '
             '<b>Bússola Encantada de Estruturas</b>). Cada classe dá <b>+10%% de dano</b> com as armas dela, incluindo as vanilla e as de outros mods do mesmo tipo. O '
             '<a href="%s">Orbe do Recomeço</a> deixa trocar de classe.</div>') % (where('magicblocks:class_reset_orb', idx, widx) or 'criaturas.html')
    body = ('<div class="layout"><aside class="side"><input id="busca" type="search" placeholder="Buscar..." aria-label="Buscar">'
            '<div class="side-list">%s</div></aside><main><h1>Classes</h1><p class="sub">As 8 classes e os itens de cada uma, com uma breve descrição.</p>'
            '%s%s%s</main></div>') % (side, intro, _subtabs(tabs), panes)
    return page('Classes', body, 'classes')


def _mob_links(mobs):
    out = []
    for nome, key in mobs:
        out.append('<a href="criaturas.html#%s">%s</a>' % (key, html.escape(nome)) if key else html.escape(nome))
    return out


def _struct_cards(keys):
    by = {e['key']: e for e in dados_mundo.ESTRUTURAS}
    return '<div class="drop-list">%s</div>' % ''.join(
        '<a class="drop" href="estruturas.html#%s">%s<div><b>%s</b><span>%s</span></div></a>' % (
            k, _safe_slot(by[k]['icon']), html.escape(by[k]['name']), html.escape(_plain(by[k]['where']))) for k in keys)


def dimensions_page():
    keys_all = entry_keys(DIMENSOES)
    side, panes, tabs = '', '', []
    pos = 0
    for d in dados_mundo.DIMENSOES:
        ents = DIM_ENTRIES[d['key']]
        keys = keys_all[pos:pos + len(ents)]
        pos += len(ents)
        pid = 'dim-' + d['key']
        tabs.append((pid, d['name']))
        side += '<div class="side-sep">%s</div><a href="#%s"><img src="%s" alt="">Como entrar e biomas</a>' % (html.escape(d['name']), pid, _safe_icon(d['icon']))
        rows = table([('<b>%s</b>' % html.escape(b), desc, ', '.join(_mob_links(mobs))) for b, desc, mobs in d['biomes']],
                     head=('Bioma', 'Como é', 'Criaturas'))
        overview = ('<article class="entry" id="%s" data-name="%s"><div class="head"><span class="slot big"><img src="%s" alt=""></span>'
                    '<div><h3>%s</h3><p>%s</p></div></div><h4>Como entrar</h4><p>%s</p><h4>Biomas e criaturas</h4>'
                    '%s%s<h4>Estruturas</h4>%s</article>') % (
            pid, html.escape(d['name'].lower()), _safe_icon(d['icon']), html.escape(d['name']), d['about'], d['enter'], rows,
            '<p class="tip">%s</p>' % d['extra'] if d.get('extra') else '', _struct_cards(d['structures']))
        titles = [entry_title(i, intro, k != anchor(i)) for k, (i, intro, _) in zip(keys, ents)]
        side += ''.join('<a href="#%s"><img src="%s" alt="">%s</a>' % (k, icon(i), html.escape(t)) for k, t, (i, _, _) in zip(keys, titles, ents))
        cards = ''.join(('<article class="entry" id="%s" data-name="%s"><div class="head"><span class="slot big"><img src="%s" alt=""></span>'
                         '<div><h3>%s</h3><p>%s</p></div></div>%s</article>') % (k, html.escape(t.lower()), icon(i), html.escape(t), intro, ''.join(ex))
                        for k, t, (i, intro, ex) in zip(keys, titles, ents))
        panes += '<section class="subpane" data-pane-id="%s">%s%s</section>' % (pid, overview, cards)
    body = ('<div class="layout"><aside class="side"><input id="busca" type="search" placeholder="Buscar..." aria-label="Buscar">'
            '<div class="side-list">%s</div></aside><main><h1>Dimensões</h1><p class="sub">Como entrar em cada dimensão, os biomas, a descrição de cada um '
            'e as criaturas que aparecem neles.</p>%s%s</main></div>') % (side, _subtabs(tabs), panes)
    return page('Dimensões', body, 'dimensoes')


def structures_page():
    idx = _entry_index()
    side, cards, group = '', '', None
    for e in dados_mundo.ESTRUTURAS:
        if e['group'] != group:
            group = e['group']
            side += '<div class="side-sep%s">%s</div>' % (' first' if not cards else '', html.escape(group))
            cards += '<h2 class="sec%s">%s</h2>' % (' first' if not cards else '', html.escape(group))
        links = []
        if e.get('entry') and e['entry'] in idx:
            pg, k, _ = idx[e['entry']]
            links.append('<a class="more" href="%s.html#%s">Ver tudo na wiki &rarr;</a>' % (pg, k))
        if e.get('mob'):
            links.append('<a class="more" href="criaturas.html#%s">Ver a criatura &rarr;</a>' % e['mob'])
        side += '<a href="#%s"><img src="%s" alt="">%s</a>' % (e['key'], _safe_icon(e['icon']), html.escape(e['name']))
        cards += ('<article class="entry" id="%s" data-name="%s"><div class="head"><span class="slot big"><img src="%s" alt=""></span>'
                  '<div><h3>%s</h3><p><b>Onde:</b> %s</p></div></div><p>%s</p>%s</article>') % (
            e['key'], html.escape(e['name'].lower()), _safe_icon(e['icon']), html.escape(e['name']), e['where'], e['about'], ' &middot; '.join(links))
    body = ('<div class="layout"><aside class="side"><input id="busca" type="search" placeholder="Buscar..." aria-label="Buscar">'
            '<div class="side-list">%s</div></aside><main><h1>Estruturas</h1><p class="sub">Onde cada estrutura aparece e o que tem dentro. '
            'A <b>Bússola Encantada de Estruturas</b> (vem em todo kit inicial) aponta para elas.</p>%s</main></div>') % (side, cards)
    return page('Estruturas', body, 'estruturas')


def redirect(target):
    return ('<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Magic &amp; Blocks Wiki</title>'
            '<meta http-equiv="refresh" content="0; url=%s"><script>location.replace(%r + location.hash)</script></head>'
            '<body><a href="%s">Esta página mudou de lugar</a></body></html>') % (target, target, target)


def write(fname, text):
    with open(os.path.join(SITE, fname), 'w', encoding='utf-8') as f:
        f.write(text)
    print('ok', fname)


MOB_ICON_FALLBACK.update({'command_boss': 'minecraft:command_block', 'capital_general': 'magicblocks:royal_sword', 'capital_king': 'magicblocks:royal_sword',
                          'capital_xifty': 'magicblocks:rift_spear', 'capital_guard': 'minecraft:iron_sword', 'shopkeeper_smithy': 'magicblocks:silver_coin',
                          'griffin': 'magicblocks:griffin_whistle', 'runic_wolf': 'magicblocks:runic_wolf_whistle',
                          'ork_general_spawn_egg': 'magicblocks:war_cleaver', 'drowned_sovereign_spawn_egg': 'magicblocks:sovereign_trident',
                          'capital_thief_spawn_egg': 'magicblocks:silver_coin'})
RITUAIS.extend([
    ('burning_soul_staff', 'Cajado da Alma Ardente', 'magicblocks:ancestral_staff', ['magicblocks:blazesteel_ingot'] * 4,
     ['minecraft:blaze_rod', 'minecraft:blaze_rod', 'magicblocks:mana_orb', 'magicblocks:ember_heart'], 15000,
     'magicblocks:burning_soul_staff', 'Evolui o Cajado Ancestral no <a href="armas-e-armaduras.html#burning-soul-staff">Cajado da Alma Ardente</a>.', ''),
    ('command_boss', 'Bloco de Comando', 'magicblocks:mana_star',
     ['magicblocks:fire_block', 'magicblocks:water_block', 'magicblocks:thunder_block', 'magicblocks:gilded_block'],
     ['magicblocks:ice_block', 'magicblocks:redstone_block', 'magicblocks:tnt_block', 'magicblocks:mana_orb'], 30000,
     'minecraft:command_block', 'Chama o <a href="criaturas.html#bloco-de-comando">Bloco de Comando</a> (chefe).',
     'Os 7 blocos precisam ser os <b>Verdadeiros</b> (dados pelos golens).'),
])

HOME_NEWS[:0] = [
    (CAPITAL_LINK, 'magicblocks:silver_coin', 'A Capital', 'Cidade voadora com lojas, Guilda, castelo, General, Rei e Cerco'),
    ('criaturas.html#xifty', 'magicblocks:rift_spear', 'Rei, Xifty e Lança da Fenda', 'Quatro provações do Rei e um chefe que cai do céu'),
    ('criaturas.html#bloco-de-comando', 'minecraft:command_block', 'Bloco de Comando', 'Chefe que executa comandos, no Santuário das planícies'),
    ('criaturas.html#soberano-dos-afogados', 'magicblocks:sovereign_trident', 'Soberano dos Afogados', 'Cúpula no fundo do mar e o Tridente Soberano'),
    ('criaturas.html#general-ork', 'magicblocks:war_cleaver', 'General Ork e a aldeia goblin', 'Pomar, Mina, Silo, Estoque e o Ataque dos Orks'),
    ('criaturas.html#lider-renegada', 'magicblocks:renegade_necklace', 'Líder Renegada', 'Cinco missões e os elementos da harpia'),
    ('criaturas.html#griffin-whistle', 'magicblocks:griffin_whistle', 'Montarias arcanas', 'Grifo e Lobo Rúnico, do Estábulo da Capital'),
    ('armas-e-armaduras.html#mutant-tooth', 'magicblocks:mutant_tooth', 'Artefatos do Engenheiro', 'Dente de Mutante, monóculo, bússola e mais 10'),
]
del HOME_NEWS[12:]   # a página inicial mostra só as 12 novidades mais recentes
DISPLAY.update({'magicblocks:mutant_tooth': 'Artefatos do Engenheiro', 'magicblocks:griffin_whistle': 'Montarias Arcanas',
                'magicblocks:test_aura_wand': 'Auras e Minigames', 'magicblocks:reinforced_chestplate': 'Armadura Reforçada',
                'magicblocks:cure_crystal': 'Loja do Médico'})


write('index.html', home())
for slug, title, sub, entries in PAGES:
    if slug == 'criaturas':
        write(slug + '.html', creatures_page())
    elif slug == 'dimensoes':
        write(slug + '.html', dimensions_page())
    else:
        write(slug + '.html', category_page(slug, title, sub, entries))
write('classes.html', classes_page())
write('estruturas.html', structures_page())
# endereços antigos continuam funcionando (com a âncora)
write('o-vazio.html', redirect('dimensoes.html'))
write('blocos-magicos.html', redirect('blocos.html'))
write('sets.html', sets_page())
write('balanceamento.html', balance_page())
write('fabricacao.html', crafting_page())
write('rituais.html', redirect('fabricacao.html'))
write('infusor.html', redirect('fabricacao.html'))
write('integracoes.html', integrations_page())

if MISSING_RECIPES:
    print('receitas que nao existem mais (puladas):', ', '.join(MISSING_RECIPES))
