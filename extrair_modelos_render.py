"""Captura os mobs desenhados por código (renderers de caixas) rodando o render real do mod, sem o Minecraft.

Diferente do extrair_modelos_procedurais.py (que prepara cada classe à mão), este compila o arquivo do renderer como
está e vai criando sozinho o que falta, lendo os erros do javac: classes do jogo e do mod viram "stubs" com os campos e
métodos usados (o tipo é ajustado pelo próprio erro), e classes de desenho do pacote client são copiadas de verdade.
Valores de animação ficam em zero, então o mob sai na pose de descanso. Os quads vão para modelos_procedurais.json
(junto dos que já estão lá).

Uso: python extrair_modelos_render.py [chave ...]      (sem chave: todos de TARGETS)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

_ARGS, sys.argv = sys.argv, sys.argv[:1]     # o outro módulo lê sys.argv como pasta do código
import extrair_modelos_procedurais as P
sys.argv = _ARGS

SITE = P.SITE
SRC = P.SRC
CLIENT = P.CLIENT
MAX_ROUNDS = 400

# chave -> (arquivo do renderer em client/, expressão do renderer, classe da entidade, código extra de preparo da entidade `e`)
TARGETS = {
    # chave: (arquivo, renderer, entidade, preparo)
    'capybara': ('WildlifeRenderers', 'new WildlifeRenderers.CapybaraRenderer(null)', 'CapybaraEntity', ''),
    'firefly': ('WildlifeRenderers', 'new WildlifeRenderers.FireflyRenderer(null)', 'FireflyEntity', ''),
    'moss_golem': ('WildlifeRenderers', 'new WildlifeRenderers.MossGolemRenderer(null)', 'MossGolemEntity', ''),
    'void_jellyfish': ('VoidMobRenderers', 'new VoidMobRenderers.JellyfishRenderer(null)', 'VoidJellyfishEntity', ''),
    'gray_moth': ('VoidMobRenderers', 'new VoidMobRenderers.MothRenderer(null)', 'GrayMothEntity', ''),
    'devourer': ('VoidMobRenderers', 'new VoidMobRenderers.DevourerRenderer(null)', 'DevourerEntity', ''),
    'void_leviathan': ('VoidMobRenderers', 'new VoidMobRenderers.LeviathanRenderer(null)', 'VoidLeviathanEntity', ''),
    'star_slug': ('VoidExtraRenderers', 'new VoidExtraRenderers.SlugRenderer(null)', 'StarSlugEntity', ''),
    'fractured_colossus': ('VoidExtraRenderers', 'new VoidExtraRenderers.ColossusRenderer(null)', 'FracturedColossusEntity', ''),
    'kraken': ('KrakenRenderer', 'new KrakenRenderer(null)', 'KrakenEntity', ''),
    'jonkey': ('JonkeyRenderer', 'new JonkeyRenderer(null)', 'JonkeyEntity', ''),
    'herfestus': ('HerfestusRenderer', 'new HerfestusRenderer(null)', 'HerfestusEntity', ''),
    'herfestus_master': ('HerfestusMasterRenderer', 'new HerfestusMasterRenderer(null)', 'HerfestusMasterEntity', ''),
    'eclipse_wyrm': ('EclipseWyrmRenderer', 'new EclipseWyrmRenderer(null)', 'EclipseWyrmEntity', ''),
    'colossal_emerald': ('ColossalEmeraldRenderer', 'new ColossalEmeraldRenderer(null)', 'ColossalEmeraldEntity', '', {'emergeTicks': '-1f'}),
    'emerald_prince': ('ColossalEmeraldRenderer', 'new ColossalEmeraldRenderer(null)', 'ColossalEmeraldEntity', '', {'isKing': 'true', 'emergeTicks': '-1f'}),
    'mini_colossus': ('MiniColossusRenderer', 'new MiniColossusRenderer(null)', 'MiniColossusEntity', ''),
    'leaf_spirit': ('LeafSpiritRenderer', 'new LeafSpiritRenderer(null)', 'LeafSpiritEntity', ''),
    'wyvern_swarm': ('WyvernSwarmRenderer', 'new WyvernSwarmRenderer(null)', 'WyvernSwarmEntity', ''),
    'redstone_turret': ('RedstoneTurretRenderer', 'new RedstoneTurretRenderer(null)', 'RedstoneTurretEntity', ''),
    'wyvern_king': ('EclipseWyrmRenderer', 'new EclipseWyrmRenderer(null)', 'EclipseWyrmEntity', '', {'isKing': 'true', 'crowned': 'true'}),
    'draconic_dragon': ('DraconicDragonRenderer', 'new DraconicDragonRenderer(null)', 'DraconicDragonEntity', ''),
    'glass_salamander': ('LavaCreatureRenderers', 'new LavaCreatureRenderers.Salamander(null)', 'GlassSalamanderEntity', ''),
    'ash_heron': ('LavaCreatureRenderers', 'new LavaCreatureRenderers.Heron(null)', 'AshHeronEntity', ''),
    'lava_bubble': ('LavaCreatureRenderers', 'new LavaCreatureRenderers.Bubble(null)', 'LavaBubbleEntity', ''),
}

# implementações de verdade (não stub) de funções de matemática usadas nas poses
MTH = '''package net.minecraft.util;
public class Mth {
  public static float m_14179_(float d, float a, float b) { return a + d * (b - a); }
  public static float m_14189_(float d, float a, float b) { return a + d * (b - a); }
  public static double m_14139_(double d, double a, double b) { return a + d * (b - a); }
  public static float m_14036_(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
  public static int m_14045_(int v, int a, int b) { return v < a ? a : v > b ? b : v; }
  public static double m_14008_(double v, double a, double b) { return v < a ? a : v > b ? b : v; }
  public static float m_14116_(float a) { return (float) Math.sqrt(a); }
  public static float m_14031_(float a) { return (float) Math.sin(a); }
  public static float m_14089_(float a) { return (float) Math.cos(a); }
  public static float m_14177_(float a) { float f = a % 360f; if (f >= 180f) f -= 360f; if (f < -180f) f += 360f; return f; }
  public static double m_14175_(double a) { double f = a % 360d; if (f >= 180d) f -= 360d; if (f < -180d) f += 360d; return f; }
  public static float m_14154_(float a) { return Math.abs(a); }
  public static int m_14143_(float a) { return (int) Math.floor(a); }
  public static int m_14107_(double a) { return (int) Math.floor(a); }
  public static int m_14167_(float a) { return (int) Math.ceil(a); }
  public static float m_14148_(float a, float b, float c) { return a + c * m_14177_(b - a); }
  public static float m_144920_(float a, float b, float c) { return a + c * m_14177_(b - a); }
  public static double m_14005_(double a) { return Math.abs(a); }
  public static float m_184631_(float a, float b, float c) { return a < b ? b : a > c ? c : a; }
  public static float m_14187_(float a) { return a * a; }
  public static int m_14169_(float d, float a, float b) { return (int) (a + d * (b - a)); }
  public static final float f_13994_ = (float) Math.PI;
  public static final float f_144830_ = (float) (Math.PI * 2);
  public static final float f_144831_ = (float) (Math.PI / 2);
  public static final float f_144832_ = (float) (Math.PI / 180);
}'''

RENDERTYPE_BODY = ('{ for (Object o : a) if (o instanceof net.minecraft.resources.ResourceLocation) return new RenderType((net.minecraft.resources.ResourceLocation) o); '
                   'return new RenderType(new net.minecraft.resources.ResourceLocation("minecraft", "textures/misc/white.png")); }')

# ---------------------------------------------------------------- blocos (mobs feitos de blocos)
import zipfile
RES = os.path.join(os.path.dirname(SRC), 'resources', 'assets')
_JARS = [os.environ.get('MB_MC_JAR') or '', os.path.expanduser('~/.cache/mb-wiki/client.jar'), os.path.expanduser('~/.minecraft/versions/1.20.1/1.20.1.jar'),
         '/tmp/claude-1000/s/120257687246/scratchpad/mcjar/client.jar']
JAR = next((zipfile.ZipFile(j) for j in _JARS if j and os.path.exists(j)), None)
SRG = {}
for _f in (os.path.join(os.path.dirname(SITE), 'Magic&Blocks Bedrock', 'conversor', 'dados_vanilla', 'srg.tsv'),):
    if os.path.exists(_f):
        for _l in open(_f, encoding='utf-8'):
            a = _l.rstrip('\n').split('\t')
            if len(a) == 2:
                SRG[a[0]] = a[1]


def _asset(ns, rel):
    if ns == 'minecraft':
        try:
            return JAR.read('assets/minecraft/' + rel).decode('utf-8') if JAR else None
        except KeyError:
            return None
    f = os.path.join(RES, ns, rel)
    return open(f, encoding='utf-8').read() if os.path.exists(f) else None


def _split(ref, ns='minecraft'):
    return ref.split(':', 1) if ':' in ref else (ns, ref)


def block_faces(rid):
    """'ns:nome' -> 'topo|lado|base' (caminhos de textura como 'textures/block/x.png' ou 'ns:textures/...')."""
    ns, name = _split(rid)
    bs = _asset(ns, 'blockstates/%s.json' % name)
    model = '%s:block/%s' % (ns, name)
    if bs:
        d = json.loads(bs)
        v = d.get('variants')
        if v:
            m = next(iter(v.values()))
            m = m[0] if isinstance(m, list) else m
            model = m.get('model', model)
        elif d.get('multipart'):
            m = d['multipart'][0]['apply']
            model = (m[0] if isinstance(m, list) else m).get('model', model)
    tex = {}
    for _ in range(8):
        mns, mpath = _split(model, ns)
        txt = _asset(mns, 'models/%s.json' % mpath)
        if not txt:
            break
        d = json.loads(txt)
        for k, val in d.get('textures', {}).items():
            tex.setdefault(k, val)
        if 'parent' not in d:
            break
        model = d['parent']

    def res(k, depth=0):
        val = tex.get(k)
        while val and val.startswith('#') and depth < 6:
            val = tex.get(val[1:]); depth += 1
        return val
    def pick(*ks):
        for k in ks:
            val = res(k)
            if val:
                tns, tp = _split(val)
                return ('textures/%s.png' % tp) if tns in ('minecraft', 'magicblocks') else '%s:textures/%s.png' % (tns, tp)
        return 'textures/block/%s.png' % name
    side = pick('side', 'all', 'texture', 'north', 'front', 'cross', 'particle')
    return '%s|%s|%s' % (pick('top', 'end', 'up', 'all', 'texture', 'side', 'particle'), side,
                         pick('bottom', 'end', 'down', 'all', 'texture', 'side', 'particle'))


def vanilla_block(srg):
    name = SRG.get(srg, '').split('.')[-1].lower() or 'stone'
    return block_faces('minecraft:' + name)


BLOCKBOX = r"""package com.magicblocks.client;
import com.mojang.blaze3d.vertex.*;
import net.minecraft.client.renderer.*;
import net.minecraft.world.level.block.state.BlockState;
public final class BlockBoxCache {
  // cubo 0..1 com a textura do bloco em cada face (topo, lado, base)
  static final float[][][] F = {
    {{0,1,0},{0,1,1},{1,1,1},{1,1,0}}, {{0,0,1},{0,0,0},{1,0,0},{1,0,1}},
    {{1,1,0},{1,0,0},{0,0,0},{0,1,0}}, {{0,1,1},{0,0,1},{1,0,1},{1,1,1}},
    {{0,1,0},{0,0,0},{0,0,1},{0,1,1}}, {{1,1,1},{1,0,1},{1,0,0},{1,1,0}}};
  static final float[][] UV = {{0,0},{0,1},{1,1},{1,0}};
  public static void render(PoseStack pose, MultiBufferSource buf, BlockState s, int light, int overlay) {
    String[] t = s.id.split("\\|");
    for (int f = 0; f < 6; f++) {
      String tex = f == 0 ? t[0] : f == 1 ? t[2] : t[1];
      int rgb = tex.contains("leaves") && !tex.contains("cherry") && !tex.contains("azalea") ? 0x48B518 : tex.contains("grass_block_top") || tex.endsWith("/grass.png") ? 0x91BD59 : 0xFFFFFF;
      String ns = "minecraft", path = tex;
      if (tex.contains(":")) { ns = tex.substring(0, tex.indexOf(':')); path = tex.substring(tex.indexOf(':') + 1); }
      VertexConsumer vc = buf.m_6299_(RenderType.m_110458_(new net.minecraft.resources.ResourceLocation(ns, path)));
      for (int i = 0; i < 4; i++) {
        float[] p = F[f][(i + 1) % 4]; float[] uv = UV[(i + 1) % 4];
        vc.m_252986_(pose.m_85850_().m_252922_(), p[0], p[1], p[2]).m_6122_(rgb >> 16 & 255, rgb >> 8 & 255, rgb & 255, 255)
          .m_7421_(uv[0], uv[1]).m_86008_(overlay).m_85969_(light).m_252939_(pose.m_85850_().m_252943_(), 0, 1, 0).m_5752_();
      }
    }
  }
}
"""

FIXED_DEFAULTS = {
    'net.minecraft.resources.ResourceLocation': 'new net.minecraft.resources.ResourceLocation("minecraft", "textures/misc/white.png")',
    'org.joml.Quaternionf': 'new org.joml.Quaternionf(0, 1, 0, 0)',
    'org.joml.Matrix3f': 'null',
}

ENTITY_BASE = '''  public double xo, yo, zo;
  public net.minecraft.world.phys.Vec3 m_20182_() { return new net.minecraft.world.phys.Vec3(0, 0, 0); }
  public net.minecraft.world.phys.Vec3 m_20318_(float p) { return new net.minecraft.world.phys.Vec3(0, 0, 0); }
  public net.minecraft.world.phys.Vec3 m_20252_(float p) { return new net.minecraft.world.phys.Vec3(0, 0, 1); }
  public net.minecraft.world.phys.Vec3 m_20184_() { return new net.minecraft.world.phys.Vec3(0, 0, 0); }
  public double m_20185_() { return 0; }
  public double m_20186_() { return 0; }
  public double m_20189_() { return 0; }
  public float m_146908_() { return 0; }
  public float m_146909_() { return 0; }
  public float m_5675_(float p) { return 0; }
  public float m_5686_(float p) { return 0; }
  public float m_20206_() { return 2; }
  public float m_20205_() { return 1; }
  public int m_19879_() { return 1; }
  public boolean m_20160_() { return false; }
  public boolean m_20159_() { return false; }
  public boolean m_6084_() { return true; }
  public net.minecraft.world.entity.Entity m_6688_() { return null; }
'''

VERTEX_CONSUMER = '''package com.mojang.blaze3d.vertex;
import org.joml.*;
public interface VertexConsumer {
  VertexConsumer m_5483_(double x, double y, double z);
  default VertexConsumer m_252986_(Matrix4f m, float x, float y, float z) { double[] a = m.m;
    return m_5483_(a[0]*x + a[4]*y + a[8]*z + a[12], a[1]*x + a[5]*y + a[9]*z + a[13], a[2]*x + a[6]*y + a[10]*z + a[14]); }
  VertexConsumer m_6122_(int r, int g, int b, int a);
  VertexConsumer m_7421_(float u, float v);
  default VertexConsumer m_85950_(float r, float g, float b, float a) { return m_6122_((int) (r * 255), (int) (g * 255), (int) (b * 255), (int) (a * 255)); }
  default VertexConsumer m_86008_(int o) { return this; }
  default VertexConsumer m_85969_(int l) { return this; }
  default VertexConsumer m_7122_(int u, int v) { return this; }
  default VertexConsumer m_7120_(int u, int v) { return this; }
  default VertexConsumer m_5601_(float x, float y, float z) { return this; }
  default VertexConsumer m_252939_(Matrix3f n, float x, float y, float z) { return this; }
  default void m_7404_(int r, int g, int b, int a) { }
  default void m_141991_() { }
  void m_5752_();
}
'''

VEC3 = '''  public double f_82479_, f_82480_, f_82481_;
  public static final Vec3 f_82478_ = new Vec3(0, 0, 0);
  public Vec3(double x, double y, double z) { f_82479_ = x; f_82480_ = y; f_82481_ = z; }
  public Vec3() { this(0, 0, 0); }
  public Vec3 m_82546_(Vec3 o) { return new Vec3(f_82479_ - o.f_82479_, f_82480_ - o.f_82480_, f_82481_ - o.f_82481_); }
  public Vec3 m_82549_(Vec3 o) { return new Vec3(f_82479_ + o.f_82479_, f_82480_ + o.f_82480_, f_82481_ + o.f_82481_); }
  public Vec3 m_82520_(double x, double y, double z) { return new Vec3(f_82479_ + x, f_82480_ + y, f_82481_ + z); }
  public Vec3 m_82492_(double x, double y, double z) { return m_82520_(-x, -y, -z); }
  public Vec3 m_82490_(double k) { return new Vec3(f_82479_ * k, f_82480_ * k, f_82481_ * k); }
  public Vec3 m_82542_(double x, double y, double z) { return new Vec3(f_82479_ * x, f_82480_ * y, f_82481_ * z); }
  public double m_82553_() { return Math.sqrt(f_82479_ * f_82479_ + f_82480_ * f_82480_ + f_82481_ * f_82481_); }
  public double m_82556_() { return f_82479_ * f_82479_ + f_82480_ * f_82480_ + f_82481_ * f_82481_; }
  public Vec3 m_82541_() { double l = m_82553_(); return l < 1e-4 ? f_82478_ : m_82490_(1 / l); }
  public double m_82526_(Vec3 o) { return f_82479_ * o.f_82479_ + f_82480_ * o.f_82480_ + f_82481_ * o.f_82481_; }
  public Vec3 m_82537_(Vec3 o) { return new Vec3(f_82480_ * o.f_82481_ - f_82481_ * o.f_82480_, f_82481_ * o.f_82479_ - f_82479_ * o.f_82481_, f_82479_ * o.f_82480_ - f_82480_ * o.f_82479_); }
  public double m_82554_(Vec3 o) { return m_82546_(o).m_82553_(); }
  public double m_82557_(Vec3 o) { return m_82546_(o).m_82556_(); }
  public Vec3 m_82496_(float a) { double c = Math.cos(a), s = Math.sin(a); return new Vec3(f_82479_, f_82480_ * c + f_82481_ * s, f_82481_ * c - f_82480_ * s); }
  public Vec3 m_82524_(float a) { double c = Math.cos(a), s = Math.sin(a); return new Vec3(f_82479_ * c + f_82481_ * s, f_82480_, f_82481_ * c - f_82479_ * s); }
  public Vec3 m_82535_(float a) { double c = Math.cos(a), s = Math.sin(a); return new Vec3(f_82479_ * c + f_82480_ * s, f_82480_ * c - f_82479_ * s, f_82481_); }
  public Vec3 m_165921_(Vec3 o, double t) { return new Vec3(f_82479_ + (o.f_82479_ - f_82479_) * t, f_82480_ + (o.f_82480_ - f_82480_) * t, f_82481_ + (o.f_82481_ - f_82481_) * t); }
  public static Vec3 m_82498_(float pitch, float yaw) { double f = Math.cos(-yaw * 0.017453292 - Math.PI), f1 = Math.sin(-yaw * 0.017453292 - Math.PI),
    f2 = -Math.cos(-pitch * 0.017453292), f3 = Math.sin(-pitch * 0.017453292); return new Vec3(f1 * f2, f3, f * f2); }
  public double m_7096_() { return f_82479_; }
  public double m_7098_() { return f_82480_; }
  public double m_7094_() { return f_82481_; }
'''

# classes do client que só atrapalham (shaders, efeitos, eventos): viram stub em vez de código de verdade
NO_COPY = {'CosmicRender', 'ShaderCompat', 'FxClient', 'RollClient', 'WeaponSkillClient', 'BlackHoleFx', 'ClientShake', 'KingFightClient'}

FORCE = {}
STUBS_NOW = {}     # stubs da rodada atual (para os valores padrão de enums)

PRIMS = {'float': '0f', 'double': '0d', 'int': '0', 'long': '0L', 'short': '(short) 0', 'byte': '(byte) 0', 'char': "'a'", 'boolean': 'false'}


class Stub:
    def __init__(s, fqn, base=''):
        s.fqn = fqn
        s.pkg, s.name = fqn.rsplit('.', 1) if '.' in fqn else ('', fqn)
        s.base = base            # código fixo (membros)
        s.ext = ''
        s.iface = False
        s.tparams = 0
        s.members = {}           # nome -> [kind, tipo, static]

    def default(s, t):
        if t in PRIMS:
            return PRIMS[t]
        if t in FIXED_DEFAULTS:
            return FIXED_DEFAULTS[t]
        st = STUBS_NOW.get(t)
        if st is not None and st.enum_consts():
            return '%s.%s' % (t, st.enum_consts()[0])
        box = {'Integer': '0', 'Float': '0f', 'Double': '0d', 'Boolean': 'false', 'Long': '0L', 'java.lang.Integer': '0', 'java.lang.Float': '0f'}
        if t in box:
            return box[t]
        if t == 'String':
            return '""'
        if t in ('void',):
            return ''
        if re.fullmatch(r'[A-Z]', t) or t.startswith('java.util.') or '<' in t or t.endswith('[]'):
            if t.endswith('[]'):
                return 'new %s{}' % t
            if t.startswith('java.util.List') or t == 'java.util.List' or t.startswith('java.util.ArrayList'):
                return 'new java.util.ArrayList()'
            return 'null'
        return 'new %s()' % t

    def enum_consts(s):
        if not s.fqn.startswith('com.magicblocks.'):
            return None
        parts = s.fqn.split('.')
        for k in range(len(parts), 2, -1):        # Classe.java ou Externa.java com o enum dentro
            f = os.path.join(SRC, *parts[:k]) + '.java'
            if os.path.exists(f):
                src = open(f, encoding='utf-8').read()
                m = re.search(r'\benum\s+%s\b[^{]*\{([^;}]*)' % re.escape(s.name), src)
                if not m:
                    return None
                body = re.sub(r'\([^()]*(\([^()]*\))*[^()]*\)', '', m.group(1))
                body = re.sub(r'//[^\n]*|/\*.*?\*/', '', body, flags=re.S)
                return [c.strip() for c in body.split(',') if re.fullmatch(r'\s*[A-Z_][A-Z0-9_]*\s*', c)]
        return None

    def code(s):
        out = []
        for n, (kind, t, st) in sorted(s.members.items()):
            mod = 'public ' + ('static ' if st else '')
            if kind == 'field' and s.fqn == 'net.minecraft.world.level.block.Blocks':
                out.append('  public static net.minecraft.world.level.block.Block %s = new net.minecraft.world.level.block.Block("%s");' % (n, vanilla_block(n)))
                continue
            if kind == 'field' and t == 'net.minecraftforge.registries.RegistryObject':
                out.append('  public static net.minecraftforge.registries.RegistryObject %s = new net.minecraftforge.registries.RegistryObject("%s");' % (n, block_faces('magicblocks:' + n.lower())))
                continue
            if kind == 'field':
                d = (FORCE.get(n) if n in FORCE and (FORCE[n] in ('true', 'false')) == (t == 'boolean') else None) or s.default(t)
                out.append('  %s%s %s%s;' % (mod, t, n, (' = ' + d) if d else ''))
            else:
                if s.iface and not st:
                    mod = 'public default '
                if s.name == 'RenderType' and t == 'RenderType':
                    out.append('  %sRenderType %s(Object... a) %s' % (mod, n, RENDERTYPE_BODY))
                    continue
                d = (FORCE.get(n) if n in FORCE and (FORCE[n] in ('true', 'false')) == (t == 'boolean') else None) or s.default(t)
                body = '{ }' if t == 'void' else '{ return %s; }' % (d if d else 'null')
                out.append('  %s%s %s(Object... a) %s' % (mod, t, n, body))
        tp = '<%s>' % ', '.join('T%d' % i for i in range(s.tparams)) if s.tparams else ''
        ec = s.enum_consts()
        if ec:
            out = [l for l in out if not re.search(r'\b(%s)\b\s*[=;]' % '|'.join(ec), l)]
            return '%s\npublic enum %s {\n  %s;\n%s\n%s\n}\n' % (('package %s;' % s.pkg) if s.pkg else '', s.name, ', '.join(ec), s.base, '\n'.join(out))
        head = ('public interface %s%s%s' % (s.name, tp, (' extends ' + s.ext) if s.ext else '')) if s.iface else \
            ('public class %s%s%s' % (s.name, tp, (' extends ' + s.ext) if s.ext else ''))
        ctor = '' if s.iface else '  public %s(Object... a) { }\n' % s.name
        return '%s\n%s {\n%s%s\n%s\n}\n' % (('package %s;' % s.pkg) if s.pkg else '', head, ctor, s.base, '\n'.join(out))


def seed_stubs():
    st = {}

    def add(fqn, base='', ext='', members=None, tparams=0, iface=False):
        x = Stub(fqn, base); x.ext = ext; x.tparams = tparams; x.iface = iface
        for n, v in (members or {}).items():
            x.members[n] = v
        st[fqn] = x
        return x
    add('net.minecraft.world.entity.Entity', base=ENTITY_BASE, members={'f_19797_': ['field', 'int', False], 'f_19853_': ['field', 'net.minecraft.world.level.Level', False]})
    add('net.minecraft.world.entity.LivingEntity', ext='net.minecraft.world.entity.Entity',
        members={'f_20916_': ['field', 'int', False], 'f_20919_': ['field', 'int', False], 'f_20884_': ['field', 'float', False], 'f_20883_': ['field', 'float', False],
                 'f_20886_': ['field', 'float', False], 'f_20885_': ['field', 'float', False]})
    add('net.minecraft.world.entity.Mob', ext='net.minecraft.world.entity.LivingEntity')
    add('net.minecraft.world.entity.PathfinderMob', ext='net.minecraft.world.entity.Mob')
    add('net.minecraft.world.entity.monster.Monster', ext='net.minecraft.world.entity.PathfinderMob')
    add('net.minecraft.world.entity.animal.Animal', ext='net.minecraft.world.entity.PathfinderMob')
    add('net.minecraft.world.phys.Vec3', base=VEC3)
    add('net.minecraft.world.item.ItemStack', base='  public static final ItemStack f_41583_ = new ItemStack();\n  public boolean m_41619_() { return true; }\n')
    add('net.minecraft.client.renderer.entity.EntityRendererProvider', base='')
    add('net.minecraft.client.renderer.entity.EntityRendererProvider.Context')
    add('net.minecraft.client.renderer.entity.EntityRenderer', tparams=1,
        base='  protected float f_114477_;\n  public void m_7392_(T0 e, float y, float p, com.mojang.blaze3d.vertex.PoseStack ps, net.minecraft.client.renderer.MultiBufferSource b, int l) { }\n')
    add('net.minecraft.client.renderer.RenderType', base='  public net.minecraft.resources.ResourceLocation tex;\n'
        '  public RenderType(net.minecraft.resources.ResourceLocation t) { tex = t; }\n', members={
            n: ['method', 'RenderType', True] for n in ('m_110458_', 'm_110473_', 'm_110431_', 'm_110446_', 'm_110452_', 'm_110488_', 'm_110454_', 'm_234338_', 'm_110470_')})
    add('net.minecraft.world.level.block.Block', base='  public String id = "textures/block/stone.png|textures/block/stone.png|textures/block/stone.png";\n'
        '  public Block(String i) { id = i; }\n'
        '  public net.minecraft.world.level.block.state.BlockState m_49966_() { return new net.minecraft.world.level.block.state.BlockState(id); }\n')
    add('net.minecraft.world.level.block.state.BlockState', base='  public String id;\n  public BlockState(String i) { id = i; }\n'
        '  public BlockState m_61124_(Object a, Object b) { return this; }\n'
        '  public net.minecraft.world.level.block.Block m_60734_() { return new net.minecraft.world.level.block.Block(id); }\n')
    add('net.minecraft.world.level.block.Blocks')
    add('net.minecraftforge.registries.RegistryObject', tparams=1, base='  public String id;\n  public RegistryObject(String i) { id = i; }\n'
        '  public Object get() { return new net.minecraft.world.level.block.Block(id); }\n')
    add('net.minecraft.client.Minecraft', base='  public static Minecraft m_91087_() { return new Minecraft(); }\n'
        '  public net.minecraft.client.renderer.block.BlockRenderDispatcher m_91289_() { return new net.minecraft.client.renderer.block.BlockRenderDispatcher(); }\n')
    add('net.minecraft.client.renderer.block.BlockRenderDispatcher', base='  public void m_110912_(net.minecraft.world.level.block.state.BlockState s, '
        'com.mojang.blaze3d.vertex.PoseStack p, net.minecraft.client.renderer.MultiBufferSource b, int l, int o) { com.magicblocks.client.BlockBoxCache.render(p, b, s, l, o); }\n')
    add('net.minecraft.client.renderer.entity.TntMinecartRenderer', base='  public static void m_234661_(net.minecraft.client.renderer.block.BlockRenderDispatcher d, '
        'net.minecraft.world.level.block.state.BlockState s, com.mojang.blaze3d.vertex.PoseStack p, net.minecraft.client.renderer.MultiBufferSource b, int l, boolean w) '
        '{ com.magicblocks.client.BlockBoxCache.render(p, b, s, l, 0); }\n')
    add('net.minecraft.client.renderer.texture.OverlayTexture', members={'f_118083_': ['field', 'int', True]},
        base='  public static int m_118090_(float a, boolean b) { return 0; }\n  public static int m_118093_(int a, int b) { return 0; }\n')
    return st


SEEDED = {'net.minecraft.world.entity.Entity', 'net.minecraft.world.entity.LivingEntity', 'net.minecraft.world.entity.Mob',
          'net.minecraft.world.entity.PathfinderMob', 'net.minecraft.world.entity.monster.Monster', 'net.minecraft.client.renderer.entity.EntityRenderer'}

FIXED = {k: v for k, v in P.STUBS.items() if k.split('/')[-1][:-5] in (
    'Matrix4f', 'Matrix3f', 'Quaternionf', 'Axis', 'ResourceLocation', 'VertexConsumer', 'PoseStack', 'MultiBufferSource', 'Capture')}


def fixed_names():
    return {k[:-5].replace('/', '.') for k in FIXED} | {'net.minecraft.util.Mth', 'com.magicblocks.client.SolarGearRenderer'}


def clean_source(src):
    src = re.sub(r'^@EventBusSubscriber\((?:.|\n)*?^\)\s*$', '', src, flags=re.M)
    src = re.sub(r'@(SubscribeEvent|OnlyIn|SuppressWarnings)\s*\([^)]*\)', '', src)
    src = re.sub(r'@(Override|SubscribeEvent|Nullable)\b', '', src)
    src = re.sub(r'^\s*@EventBusSubscriber\([^)]*\)\s*$', '', src, flags=re.M)
    # métodos de registro do Forge (recebem um evento) não interessam ao desenho
    while True:
        m = re.search(r'\n[ \t]*(?:public |private |protected )?static void \w+\(\s*[\w.$]*(?:Event|Register)[\w.$]*\s+\w+\s*\)\s*(?:throws [\w., ]+)?\{', src)
        if not m:
            break
        a = m.start(); b = P.block_end(src, src.index('{', m.start()))
        src = src[:a] + src[b + 1:]
    return src


ERR = re.compile(r'^(.*?\.java):(\d+): error: (.*)$')


def parse_errors(text):
    out, cur = [], None
    for line in text.splitlines():
        m = ERR.match(line)
        if m:
            cur = {'file': m.group(1), 'line': int(m.group(2)), 'msg': m.group(3), 'rest': []}
            out.append(cur)
        elif cur is not None:
            cur['rest'].append(line)
    return out


class Run:
    def __init__(s, key, tgt, tmp):
        s.key = key
        s.cls, s.expr, s.entity, s.setup = tgt[:4]
        s.force = tgt[4] if len(tgt) > 4 else {}      # membro da entidade -> valor fixo (ex.: {'isKing': 'true'})
        s.tmp = tmp
        s.stubs = seed_stubs()
        s.copied = {}            # fqn -> caminho do arquivo copiado (código real)
        s.imports = {}           # nome simples -> fqn, de todos os arquivos copiados
        s.log = []

    # ---------------------------------------------------------------- arquivos
    def copy_client(s, name):
        fqn = 'com.magicblocks.client.' + name
        if fqn in s.copied:
            return True
        if name in NO_COPY:
            return False
        if name == 'BlockBoxCache':
            dst = os.path.join(s.tmp, 'src', 'com/magicblocks/client', name + '.java')
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'w', encoding='utf-8').write(BLOCKBOX)
            s.copied[fqn] = dst
            return True
        path = os.path.join(CLIENT, name + '.java')
        if not os.path.exists(path):
            return False
        src = clean_source(open(path, encoding='utf-8').read())
        dst = os.path.join(s.tmp, 'src', 'com/magicblocks/client', name + '.java')
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'w', encoding='utf-8').write(src)
        s.copied[fqn] = dst
        for imp in re.findall(r'^import\s+([\w.]+)\s*;', src, flags=re.M):
            s.imports.setdefault(imp.rsplit('.', 1)[1], imp)
        return True

    def stub(s, fqn):
        head = fqn.split('.')[0]
        if '.' in fqn and head[:1].isupper():          # 'Externa.Interna' sem pacote: acha o pacote da externa
            full = s.resolve(head)
            if full and full != head:
                fqn = full + fqn[len(head):]
        if fqn in s.stubs:
            return s.stubs[fqn]
        if fqn.rsplit('.', 1)[0] in s.copied or fqn in s.copied:   # classe de verdade já copiada: nada de stub
            return Stub(fqn)
        x = Stub(fqn)
        if re.search(r'(Entity|Mob)$', x.name) and fqn.startswith('com.magicblocks.') and not fqn.startswith('com.magicblocks.client.'):
            x.ext = 'net.minecraft.world.entity.Mob'
        s.stubs[fqn] = x
        return x

    def write_all(s):
        root = os.path.join(s.tmp, 'src')
        files = list(s.copied.values())
        for rel, code in FIXED.items():
            if rel.endswith('VertexConsumer.java'):
                code = VERTEX_CONSUMER
            if rel == 'Capture.java':
                code = code.replace('return new VC(t.tex.path);', 'return new VC(t == null || t.tex == null ? "textures/misc/white.png" : t.tex.path);')
                code = code.replace('    public VertexConsumer m_6122_(int r', '    public VertexConsumer m_5483_(double px, double py, double pz) { x = px; y = py; z = pz; return this; }\n'
                                    '    public VertexConsumer m_6122_(int r', 1)
            if rel.endswith('Quaternionf.java'):
                code = code.rstrip().rstrip('}') + ('  public Quaternionf() { this(0, 1, 0, 0); }\n'
                    '  public Quaternionf rotationAxis(float rad, float ax, float ay, float az) { double l = Math.sqrt(ax*ax + ay*ay + az*az); '
                    'if (l < 1e-9) return new Quaternionf(); return new Quaternionf(ax / l, ay / l, az / l, Math.toDegrees(rad)); }\n'
                    '  public Quaternionf rotateAxis(float rad, float ax, float ay, float az) { return rotationAxis(rad, ax, ay, az); }\n}\n')
            if rel.endswith('Axis.java'):
                code = code.replace('f_252403_ = new Axis(0, 0, 1);', 'f_252403_ = new Axis(0, 0, 1), f_252495_ = new Axis(-1, 0, 0), '
                                    'f_252392_ = new Axis(0, -1, 0), f_252393_ = new Axis(0, 0, -1);')
                code = code.rstrip().rstrip('}') + '  public Quaternionf m_252961_(float rad) { return m_252977_((float) Math.toDegrees(rad)); }\n}\n'
            if rel == 'Capture.java':      # vai para o mesmo pacote do Dump
                rel, code = 'com/magicblocks/client/Capture.java', 'package com.magicblocks.client;\nimport com.mojang.blaze3d.vertex.*;\n' + code
            p = os.path.join(root, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'w', encoding='utf-8').write(code); files.append(p)
        p = os.path.join(root, 'net/minecraft/util/Mth.java'); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8').write(MTH); files.append(p)
        if 'com.magicblocks.client.SolarGearRenderer' not in s.copied:
            p = os.path.join(root, 'com/magicblocks/client/SolarGearRenderer.java'); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'w', encoding='utf-8').write(P.solar_stub()); files.append(p)
        # classes aninhadas de stubs (A.B) viram classes de topo com nome A$B? Não: viram membros estáticos da classe de fora
        nested = {}
        for fqn, x in s.stubs.items():
            outer = fqn.rsplit('.', 1)[0]
            if outer in s.stubs:
                nested.setdefault(outer, []).append(x)
        for fqn in [f for f in s.stubs if any(f.startswith(c + '.') for c in s.copied)]:
            del s.stubs[fqn]                       # stub aninhado numa classe que acabou copiada de verdade
        for fqn, x in s.stubs.items():
            if fqn.rsplit('.', 1)[0] in s.stubs:
                continue
            code = x.code()
            for inner in nested.get(fqn, []):
                ic = inner.code().split('\n', 1)[1].replace('public class', 'public static class', 1).replace('public interface', 'public static interface', 1)
                for deeper in nested.get(inner.fqn, []):
                    dc = deeper.code().split('\n', 1)[1].replace('public class', 'public static class', 1)
                    ic = ic.rstrip()[:-1] + dc + '\n}\n'
                code = code.rstrip()[:-1] + ic + '\n}\n'
            p = os.path.join(root, *fqn.split('.')) + '.java'
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'w', encoding='utf-8').write(code); files.append(p)
        dump = ('package com.magicblocks.client;\nimport com.mojang.blaze3d.vertex.*;\npublic class Dump { public static void main(String[] a) throws Exception { Capture c = new Capture(); '
                '%s e = new %s(); %s\n%s.m_7392_(e, 0f, 0f, new PoseStack(), c, 15728880);\n'
                'System.out.println("[" + String.join(",", c.quads) + "]"); } }') % (s.entity, s.entity, s.setup, s.expr)
        p = os.path.join(root, 'com/magicblocks/client/Dump.java'); open(p, 'w', encoding='utf-8').write(dump); files.append(p)
        return files

    def state(s):
        return repr(sorted((k, x.ext, x.iface, x.tparams, sorted(x.members.items())) for k, x in s.stubs.items())) + repr(sorted(s.copied))

    # ---------------------------------------------------------------- resolver nomes
    def resolve(s, simple, near_file=None):
        simple = simple.split('<')[0].strip()
        if '.' in simple and simple.split('.')[0][0].islower():
            return simple
        head = simple.split('.')[0]
        if near_file and os.path.exists(near_file):     # o import do próprio arquivo vale mais que um nome parecido
            m = re.search(r'^import\s+([\w.]*\.%s)\s*;' % re.escape(head), open(near_file, encoding='utf-8').read(), flags=re.M)
            if m:
                return m.group(1) + simple[len(head):]
        for fqn in list(s.stubs) + list(s.copied) + list(fixed_names()):
            if fqn.endswith('.' + simple) or fqn == simple:
                return fqn
        if head in s.imports:
            return s.imports[head] + simple[len(head):]
        if os.path.exists(os.path.join(CLIENT, head + '.java')):
            return 'com.magicblocks.client.' + simple
        if near_file and os.path.exists(near_file):
            src = open(near_file, encoding='utf-8').read()
            m = re.search(r'^import\s+([\w.]*\.%s)\s*;' % re.escape(head), src, flags=re.M)
            if m:
                return m.group(1) + simple[len(head):]
        return None

    def member_owner(s, e):
        loc = next((l for l in e['rest'] if l.strip().startswith('location:')), '')
        m = re.search(r'location: (?:variable \w+ of type|class|interface) ([\w.$<>?, ]+)', loc)
        if not m:
            return None
        t = m.group(1).split('<')[0].strip()
        fq = t if '.' in t and t[0].islower() else s.resolve(t, e['file'])
        return fq

    def line_text(s, e):
        try:
            lines = open(e['file'], encoding='utf-8').read().splitlines()
        except Exception:
            return ''
        i = e['line'] - 1
        txt = lines[i] if i < len(lines) else ''
        while i > 0 and txt.lstrip().startswith('.'):
            i -= 1
            txt = lines[i].rstrip() + txt.strip()
        return txt

    def stub_members_in_line(s, txt):
        names = set(re.findall(r'\.(\w+)', txt)) | set(re.findall(r'\b(\w+)\s*\(', txt))
        out = []
        for x in s.stubs.values():
            for n in x.members:
                if n in names:
                    out.append((x, n))
        return out

    # ---------------------------------------------------------------- um erro
    def fix(s, e):
        msg, rest = e['msg'], e['rest']
        sym = next((l for l in rest if l.strip().startswith('symbol:')), '')
        if msg.startswith('cannot find symbol') and sym:
            m = re.search(r'symbol:\s+(class|variable|method) (\w+)', sym)
            kind, name = m.group(1), m.group(2)
            if kind == 'class':
                loc = next((l for l in rest if l.strip().startswith('location:')), '')
                lm = re.search(r'location: (?:package|class|interface) ([\w.]+)', loc)
                if lm and lm.group(1)[0].islower() and '.' in lm.group(1) and not lm.group(1).startswith('com.magicblocks.client'):
                    s.stub(lm.group(1) + '.' + name); return True
                if lm and lm.group(1)[0].isupper() or (lm and not lm.group(1)[0].islower()):
                    owner = s.resolve(lm.group(1), e['file'])
                    if owner:
                        if owner in s.copied:
                            return False
                        s.stub(owner); s.stub(owner + '.' + name); return True
                fq = s.resolve(name, e['file'])
                if fq and fq.startswith('com.magicblocks.client.') and s.copy_client(fq.rsplit('.', 1)[1]):
                    return True
                if fq is None and s.copy_client(name):
                    return True
                if fq:
                    s.stub(fq); return True
                return False
            owner = s.member_owner(e)
            if kind == 'method' and re.search(r'\bsuper\.%s\s*\(' % name, s.line_text(e)):
                done = False
                for path in s.copied.values():
                    for sup in re.findall(r'\bextends\s+([\w.]+)', open(path, encoding='utf-8').read()):
                        fq = s.resolve(sup, path)
                        if fq in s.stubs and name not in s.stubs[fq].members:
                            s.stubs[fq].members[name] = ['method', 'float', False]; done = True
                return done
            if (owner is None or owner in s.copied) and re.match(r'[fm]_\d+_$', name):
                done = False
                for path in s.copied.values():
                    for sup in re.findall(r'\bextends\s+([\w.]+)', open(path, encoding='utf-8').read()):
                        fq = s.resolve(sup, path)
                        if fq in s.stubs and name not in s.stubs[fq].members:
                            s.stubs[fq].members[name] = ['field' if kind == 'variable' else 'method', 'float', False]; done = True
                if done:
                    return True
            if kind == 'variable' and name[0].isupper() and not name.isupper() and (owner is None or owner in s.copied):
                if s.copy_client(name) and 'com.magicblocks.client.' + name not in (s._tried if hasattr(s, '_tried') else set()):
                    s._tried = getattr(s, '_tried', set()) | {'com.magicblocks.client.' + name}
                    return True
                fq = s.resolve(name, e['file'])
                if fq and fq not in s.copied and fq not in s.stubs and fq not in fixed_names():
                    s.stub(fq); return True
            if owner is None:
                # variável solta: talvez seja uma classe do mesmo pacote (client) usada como Classe.CAMPO
                if kind == 'variable' and name[0].isupper():
                    if s.copy_client(name):
                        return True
                    fq = s.resolve(name, e['file'])
                    if fq:
                        s.stub(fq); return True
                return False
            if owner in s.copied or owner.split('.')[0] == 'java':
                return False
            if owner in fixed_names():
                return False
            x = s.stub(owner)
            if kind == 'variable' and re.fullmatch(r'[A-Z][a-z]\w*', name) and name not in x.members:
                s.stub(owner + '.' + name)               # Classe.Interna (enum/classe aninhada), não um campo
                return True
            if name not in x.members:
                t = 'float'
                if owner == 'net.minecraft.world.level.block.Blocks':
                    t = 'net.minecraft.world.level.block.Block'
                elif kind == 'variable' and owner.startswith('com.magicblocks.') and owner.rsplit('.', 1)[1].startswith('Mod') and name.isupper():
                    t = 'net.minecraftforge.registries.RegistryObject'
                x.members[name] = ['field' if kind == 'variable' else 'method', t, kind == 'variable' and t != 'float']
                return True
            return False
        if msg.startswith('package ') and msg.endswith('does not exist'):
            txt = s.line_text(e)
            m = re.match(r'\s*import\s+(static\s+)?([\w.]+)\s*;', txt)
            if m:
                fq = m.group(2)
                if m.group(1):
                    cls, mem = fq.rsplit('.', 1)
                    x = s.stub(cls); x.members.setdefault(mem, ['method', 'float', True]); return True
                if fq.startswith('com.magicblocks.client.'):
                    return s.copy_client(fq.rsplit('.', 1)[1])
                s.stub(fq); return True
            pk = re.match(r'package ([\w.]+) does not exist', msg).group(1)
            txt = s.line_text(e)
            m = re.search(re.escape(pk) + r'\.(\w+)', txt)
            if m:
                s.stub(pk + '.' + m.group(1)); return True
            return False
        m = re.match(r'non-static (method|variable) (\w+)', msg)
        if m:
            for x in s.stubs.values():
                if m.group(2) in x.members:
                    x.members[m.group(2)][2] = True
            return True
        if msg.startswith('incompatible types: bad type in conditional expression'):
            det = next((l.strip() for l in rest if 'cannot be converted to' in l), '')
            msg = 'incompatible types: ' + det
        m = re.match(r'incompatible types: (?:possible lossy conversion from )?([\w.<>\[\]?, ]+?) (?:cannot be converted )?to ([\w.<>\[\]?, ]+)$', msg)
        if m:
            src_t, dst_t = m.group(1).strip(), m.group(2).strip()
            src_t = {'Float': 'float', 'Integer': 'int', 'Double': 'double', 'Boolean': 'boolean', 'Long': 'long'}.get(src_t, src_t)
            txt = s.line_text(e)
            cands = [(x, n) for x, n in s.stub_members_in_line(txt) if x.members[n][1] == src_t or src_t in x.members[n][1]]
            # membros usados em conta/comparação são números de verdade: ficam por último
            num = lambda n: bool(re.search(r'\b%s\b(\s*\([^()]*\))?\s*(>=|<=|==|!=|[<>+\-*/%%])' % n, txt) or re.search(r'([<>+\-*/%%]|>=|<=)\s*\w*\.?%s\b' % n, txt))
            cands.sort(key=lambda xn: (not re.search(r'\b%s\s*\.\s*%s\b' % (xn[0].name, xn[1]), txt), num(xn[1])))
            if not cands and src_t.split('.')[-1] in [x.name for x in s.stubs.values()] and dst_t.split('.')[-1] in [x.name for x in s.stubs.values()]:
                a = s.resolve(src_t, e['file']); b = s.resolve(dst_t, e['file'])
                if 'instanceof' not in txt and a != b:
                    a, b = b, a
                if a in s.stubs and b in s.stubs and b not in SEEDED and s.stubs[b].ext in ('', 'net.minecraft.world.entity.Mob') and a != b \
                        and not s.stubs[a].iface:
                    s.stubs[b].ext = a; return True
            if not cands:
                return False
            if dst_t.split('<')[0] in ('T', 'E') or re.fullmatch(r'[A-Z]\d?', dst_t):
                dst_t = 'Object'
            fq = dst_t if dst_t in PRIMS or dst_t in ('String', 'Object') else (s.resolve(dst_t, e['file']) or dst_t)
            if '<' in dst_t:
                fq = (s.resolve(dst_t.split('<')[0], e['file']) or dst_t.split('<')[0])
            for x, n in cands[:1]:
                x.members[n][1] = fq
                if fq not in PRIMS and fq not in ('String', 'Object') and '.' in fq and fq not in s.stubs and fq not in fixed_names() and not fq.startswith('java.'):
                    s.stub(fq)
            return True
        m = re.match(r'(\w+) cannot be dereferenced', msg)
        if m:
            txt = s.line_text(e)
            cands = [(x, n) for x, n in s.stub_members_in_line(txt) if x.members[n][1] == m.group(1)
                     and re.search(r'\b%s\b(\s*\([^()]*\))?\s*\.\s*\w' % n, txt)]
            if cands:
                x, n = cands[0]
                t = 'auto.A_%s' % n
                s.stub(t); x.members[n][1] = t
                return True
            return False
        m = re.match(r"bad operand types? (?:\w+ )?for (?:binary|unary) operator '(&&|\|\||!)'", msg)
        if m:
            txt = s.line_text(e)
            near = set(re.findall(r'!\s*(?:\w+\s*(?:\([^()]*\))?\s*\.\s*)*(\w+)', txt))      # o que vem logo depois de '!'
            near |= set(re.findall(r'(\w+)\s*(?:\([^()]*\))?\s*(?:&&|\|\|)', txt))
            near |= set(re.findall(r'(?:&&|\|\|)\s*!?\s*(?:\w+\s*(?:\([^()]*\))?\s*\.\s*)*(\w+)', txt))
            cands = [(x, n) for x, n in s.stub_members_in_line(txt) if x.members[n][1] in ('float', 'int', 'double') and n in near
                     and not re.search(r'\b%s\b\s*(?:\([^()]*\))?\s*(?:[<>]=?|[!=]=|[+\-*/%%])' % n, txt)]
            if cands:
                cands[0][0].members[cands[0][1]][1] = 'boolean'; return True
            return False
        m = re.match(r'incomparable types: (\w+) and ([\w.]+)', msg)
        if m:
            cands = [(x, n) for x, n in s.stub_members_in_line(s.line_text(e)) if x.members[n][1] == m.group(1)]
            if cands:
                cands[0][0].members[cands[0][1]][1] = s.resolve(m.group(2), e['file']) or m.group(2); return True
            return False
        m = re.match(r'type ([\w.]+) does not take parameters', msg)
        if m:
            fq = s.resolve(m.group(1), e['file'])
            if fq in s.stubs:
                s.stubs[fq].tparams = max(1, s.stubs[fq].tparams); return True
            return False
        m = re.match(r'wrong number of type arguments; required (\d+)', msg)
        if m:
            txt = s.line_text(e); done = False
            for x in s.stubs.values():
                for mm in re.finditer(r'\b%s<' % re.escape(x.name), txt):
                    i, depth, n = mm.end(), 1, 1
                    while i < len(txt) and depth:
                        c = txt[i]; depth += (c == '<') - (c == '>'); n += (c == ',' and depth == 1); i += 1
                    if n > x.tparams:
                        x.tparams = n; done = True
            return done
        if msg.startswith('for-each not applicable'):
            txt = s.line_text(e)
            mm = re.search(r'for\s*\(\s*(?:final\s+)?([\w.<>]+)\s+\w+\s*:\s*(.*)\)\s*\{?\s*$', txt)
            if mm:
                elem = mm.group(1); elem = s.resolve(elem, e['file']) or elem if elem not in PRIMS else elem
                expr, depth, outer = mm.group(2), 0, ''
                for ch in expr:
                    if ch == '(':
                        depth += 1
                    if depth == 0:
                        outer += ch
                    if ch == ')':
                        depth -= 1
                names = re.findall(r'\.?(\w+)', outer)
                last = names[-1] if names else None
                for x, n in [xn for xn in s.stub_members_in_line(outer) if xn[1] == last]:
                    if elem in PRIMS:
                        x.members[n][1] = elem + '[]'
                    else:
                        x.members[n][1] = 'java.util.List<%s>' % elem
                    return True
            return False
        if msg.startswith('primitive patterns are a preview feature') or msg.startswith('patterns in switch'):
            cands = [(x, n) for x, n in s.stub_members_in_line(s.line_text(e)) if x.members[n][1] in ('float', 'double')]
            if cands:
                cands[0][0].members[cands[0][1]][1] = 'int'; return True
            return False
        if msg.startswith('interface expected here') or msg.startswith('no interface expected here'):
            txt = s.line_text(e)
            want = msg.startswith('interface expected')
            mm = re.search(r'\b(implements|extends)\s+([\w.]+)', txt)
            if mm:
                fq = s.resolve(mm.group(2), e['file'])
                if fq in s.stubs and fq not in SEEDED and s.stubs[fq].iface != want:
                    s.stubs[fq].iface = want
                    if want:
                        s.stubs[fq].ext = ''
                    return True
            return False
        m = re.match(r"bad operand types for binary operator '(==|!=)'", msg)
        if m:
            txt = s.line_text(e)
            cands = [(x, n) for x, n in s.stub_members_in_line(txt) if x.members[n][1] in PRIMS and re.search(r'\b%s\b[^=!]*(==|!=)\s*null' % n, txt)]
            if cands:
                cands[0][0].members[cands[0][1]][1] = 'Object'; return True
            return False
        m = re.match(r'type argument ([\w.]+) is not within bounds', msg)
        if m:
            fq = s.resolve(m.group(1), e['file'])
            if fq in s.stubs and not s.stubs[fq].ext:
                s.stubs[fq].ext = 'net.minecraft.world.entity.Mob'; return True
            return False
        m = re.match(r'(?:an enum switch case label|constant expression required|orphaned)', msg)
        return False

    def go(s):
        FORCE.clear(); FORCE.update(s.force)
        STUBS_NOW.clear(); STUBS_NOW.update(s.stubs); s.stubs = STUBS_NOW
        s.copy_client(s.cls)
        s.copy_client('BlockBoxCache')
        if '.' not in s.entity:
            src = open(s.copied['com.magicblocks.client.' + s.cls], encoding='utf-8').read()
            m = re.search(r'^import\s+([\w.]*\.%s)\s*;' % s.entity, src, flags=re.M)
            s.entity = m.group(1) if m else 'com.magicblocks.client.' + s.entity
        s.stub(s.entity)
        for rnd in range(MAX_ROUNDS):
            files = s.write_all()
            out = os.path.join(s.tmp, 'out')
            shutil.rmtree(out, ignore_errors=True)
            r = subprocess.run(['javac', '-nowarn', '-Xmaxerrs', '400', '-d', out] + files, capture_output=True, text=True)
            if r.returncode == 0:
                r = subprocess.run(['java', '-cp', out, 'com.magicblocks.client.Dump'], capture_output=True, text=True)
                if r.returncode:
                    return None, 'execução: ' + r.stderr.strip()[:600]
                return json.loads(r.stdout), None
            errs = parse_errors(r.stderr)
            if os.environ.get('MB_DEBUG'):
                print('rodada', rnd, len(errs), 'erros;', ' || '.join('%s:%d %s %s' % (os.path.basename(x['file']), x['line'], x['msg'], ' '.join(l.strip() for l in x['rest'][1:3])) for x in errs[:3]), flush=True)
            before = s.state()
            changed = False
            for e in errs:
                try:
                    if s.fix(e):
                        changed = True
                except Exception as ex:
                    s.log.append('fix falhou: %s (%s)' % (e['msg'], ex))
            if not changed or s.state() == before:
                first = errs[:4]
                return None, '\n'.join('%s:%d %s %s' % (os.path.basename(x['file']), x['line'], x['msg'], ' | '.join(l.strip() for l in x['rest'][:3])) for x in first)
        return None, 'muitas rodadas'


def main(keys):
    path = os.path.join(SITE, 'modelos_procedurais.json')
    data = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    ok, bad = [], []
    for key in keys:
        tmp = tempfile.mkdtemp(prefix='mb_render_')
        try:
            quads, err = Run(key, TARGETS[key], tmp).go()
        finally:
            if not os.environ.get('MB_KEEP'):
                shutil.rmtree(tmp, ignore_errors=True)
            else:
                print('pasta mantida:', tmp)
        if quads:
            data[key] = quads; ok.append('%s (%d quads)' % (key, len(quads)))
            with open(path + '.tmp', 'w', encoding='utf-8') as f:      # grava a cada mob, sem deixar o arquivo pela metade
                json.dump(data, f, separators=(',', ':'))
            os.replace(path + '.tmp', path)
            print('  ok', key, len(quads), flush=True)
        else:
            bad.append((key, err or 'nenhum quad'))
            print('  PULADO', key, '->', (err or '')[:300], flush=True)
    print('ok:', ', '.join(ok))
    for k, e in bad:
        print('  PULADO', k, '->', e)


if __name__ == '__main__':
    main(sys.argv[1:] or list(TARGETS))
