"""Extrai os mobs desenhados por código (sem arquivo de modelo) para modelos_procedurais.json.

Roda o código real do mod (o método render de cada classe) contra versões mínimas das classes do Minecraft
(PoseStack, VertexConsumer, joml...) e grava os quads que ele desenha: posição, uv, cor e textura.
Precisa do JDK. Só roda de novo quando um desses modelos mudar.

Uso: python extrair_modelos_procedurais.py [pasta do código java do mod]
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

SITE = os.path.dirname(os.path.abspath(__file__))
_PARENT = os.path.dirname(SITE)
SRC = next((a for a in sys.argv[1:]), None) or next(
    p for p in (os.path.join(_PARENT, 'src', 'main', 'java'),
                os.path.join(_PARENT, 'Magic&Blocks descompilado', 'src', 'main', 'java')) if os.path.isdir(p))
CLIENT = os.path.join(SRC, 'com', 'magicblocks', 'client')

STUBS = {
    'org/joml/Matrix4f.java': '''
package org.joml;
public class Matrix4f { public double[] m = new double[16]; public Matrix4f() { m[0]=m[5]=m[10]=m[15]=1; } }''',
    'org/joml/Matrix3f.java': 'package org.joml;\npublic class Matrix3f { }',
    'org/joml/Quaternionf.java': '''
package org.joml;
public class Quaternionf { public final double x, y, z, deg; public Quaternionf(double x, double y, double z, double deg) { this.x=x; this.y=y; this.z=z; this.deg=deg; } }''',
    'com/mojang/math/Axis.java': '''
package com.mojang.math;
import org.joml.Quaternionf;
public class Axis {
  public static final Axis f_252529_ = new Axis(1, 0, 0), f_252436_ = new Axis(0, 1, 0), f_252403_ = new Axis(0, 0, 1);
  final double x, y, z; Axis(double x, double y, double z) { this.x=x; this.y=y; this.z=z; }
  public Quaternionf m_252977_(float deg) { return new Quaternionf(x, y, z, deg); }
}''',
    'net/minecraft/resources/ResourceLocation.java': '''
package net.minecraft.resources;
public class ResourceLocation { public final String ns, path; public ResourceLocation(String ns, String path) { this.ns=ns; this.path=path; } public ResourceLocation(String p) { this("minecraft", p); } }''',
    'net/minecraft/client/renderer/RenderType.java': '''
package net.minecraft.client.renderer;
import net.minecraft.resources.ResourceLocation;
public class RenderType { public final ResourceLocation tex; RenderType(ResourceLocation t) { tex = t; }
  public static RenderType m_110458_(ResourceLocation t) { return new RenderType(t); }
  public static RenderType m_110473_(ResourceLocation t) { return new RenderType(t); }
  public static RenderType m_110431_(ResourceLocation t) { return new RenderType(t); } }''',
    'net/minecraft/client/renderer/texture/OverlayTexture.java': 'package net.minecraft.client.renderer.texture;\npublic class OverlayTexture { public static final int f_118083_ = 0; public static int m_118090_(float a, boolean b) { return 0; } }',
    'net/minecraft/util/Mth.java': '''
package net.minecraft.util;
public class Mth { public static float m_14179_(float d, float a, float b) { return a + d * (b - a); }
  public static float m_14036_(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
  public static float m_14116_(float a) { return (float) Math.sqrt(a); } public static float m_14189_(float d, float a, float b) { return a + d * (b - a); }
  public static float m_14031_(float a) { return (float) Math.sin(a); } public static float m_14089_(float a) { return (float) Math.cos(a); } }''',
    'net/minecraft/world/item/ItemStack.java': 'package net.minecraft.world.item;\npublic class ItemStack { public static final ItemStack f_41583_ = new ItemStack(); public boolean m_41619_() { return true; } }',
    'net/minecraft/world/entity/LivingEntity.java': '''
package net.minecraft.world.entity;
public class LivingEntity { public int f_19797_, f_20916_, f_20919_; public float f_20884_, f_20883_;
  public boolean m_20096_() { return true; } public int m_19879_() { return 0; } public net.minecraft.world.phys.Vec3 m_20184_() { return new net.minecraft.world.phys.Vec3(); }
  public net.minecraft.world.item.ItemStack m_21205_() { return net.minecraft.world.item.ItemStack.f_41583_; } }''',
    'net/minecraft/world/entity/Mob.java': 'package net.minecraft.world.entity;\npublic class Mob extends LivingEntity { }',
    'net/minecraft/world/phys/Vec3.java': 'package net.minecraft.world.phys;\npublic class Vec3 { public double f_82479_, f_82480_, f_82481_; }',
    'net/minecraft/client/renderer/entity/EntityRendererProvider.java': 'package net.minecraft.client.renderer.entity;\npublic class EntityRendererProvider { public static class Context { } }',
    'net/minecraft/client/renderer/entity/EntityRenderer.java': '''
package net.minecraft.client.renderer.entity;
import com.mojang.blaze3d.vertex.PoseStack; import net.minecraft.client.renderer.MultiBufferSource;
public class EntityRenderer<T> { protected float f_114477_; public EntityRenderer(EntityRendererProvider.Context c) { }
  public void m_7392_(T e, float y, float p, PoseStack ps, MultiBufferSource b, int l) { } }''',
    'com/magicblocks/slime/BlueSlimeEntity.java': '''
package com.magicblocks.slime;
public class BlueSlimeEntity extends net.minecraft.world.entity.Mob { public int landTick = -1000; public int state() { return 0; } public int stateAge() { return 0; } }''',
    'com/magicblocks/slime/SlimeKingEntity.java': '''
package com.magicblocks.slime;
public class SlimeKingEntity extends net.minecraft.world.entity.Mob { public int landTick = -1000; public int state() { return 0; } public int stateAge() { return 0; }
  public float growScale(float p) { return 1f; } public boolean enraged() { return false; } public boolean growing() { return false; } }''',
    'com/mojang/blaze3d/vertex/VertexConsumer.java': '''
package com.mojang.blaze3d.vertex;
import org.joml.*;
public interface VertexConsumer {
  VertexConsumer m_252986_(Matrix4f m, float x, float y, float z);
  VertexConsumer m_6122_(int r, int g, int b, int a);
  VertexConsumer m_7421_(float u, float v);
  VertexConsumer m_85950_(float r, float g, float b, float a);
  VertexConsumer m_86008_(int o);
  VertexConsumer m_85969_(int l);
  VertexConsumer m_252939_(Matrix3f n, float x, float y, float z);
  void m_5752_();
}''',
    'com/mojang/blaze3d/vertex/PoseStack.java': '''
package com.mojang.blaze3d.vertex;
import org.joml.*;
import java.util.*;
public class PoseStack {
  public static class Pose { final Matrix4f p; Pose(Matrix4f p) { this.p = p; } public Matrix4f m_252922_() { return p; } public Matrix3f m_252943_() { return new Matrix3f(); } }
  final Deque<double[]> st = new ArrayDeque<>();
  public PoseStack() { st.push(new Matrix4f().m); }
  static double[] mul(double[] a, double[] b) { double[] r = new double[16];
    for (int c = 0; c < 4; c++) for (int rr = 0; rr < 4; rr++) { double s = 0; for (int k = 0; k < 4; k++) s += a[k*4+rr] * b[c*4+k]; r[c*4+rr] = s; } return r; }
  void apply(double[] t) { double[] cur = st.pop(); st.push(mul(cur, t)); }
  public void m_85837_(double x, double y, double z) { m_252880_((float) x, (float) y, (float) z); }
  public void m_85836_() { st.push(st.peek().clone()); }
  public void m_85849_() { st.pop(); }
  public void m_252880_(float x, float y, float z) { double[] t = new Matrix4f().m; t[12]=x; t[13]=y; t[14]=z; apply(t); }
  public void m_85841_(float x, float y, float z) { double[] t = new Matrix4f().m; t[0]=x; t[5]=y; t[10]=z; apply(t); }
  public void m_252781_(Quaternionf q) { double a = Math.toRadians(q.deg), c = Math.cos(a), s = Math.sin(a), x = q.x, y = q.y, z = q.z, o = 1 - c;
    double[] t = new Matrix4f().m;
    t[0]=c+x*x*o; t[1]=y*x*o+z*s; t[2]=z*x*o-y*s; t[4]=x*y*o-z*s; t[5]=c+y*y*o; t[6]=z*y*o+x*s; t[8]=x*z*o+y*s; t[9]=y*z*o-x*s; t[10]=c+z*z*o; apply(t); }
  public Pose m_85850_() { Matrix4f m = new Matrix4f(); m.m = st.peek(); return new Pose(m); }
}''',
    'net/minecraft/client/renderer/MultiBufferSource.java': '''
package net.minecraft.client.renderer;
import com.mojang.blaze3d.vertex.VertexConsumer;
public interface MultiBufferSource { VertexConsumer m_6299_(RenderType t); }''',
    'Capture.java': '''
import com.mojang.blaze3d.vertex.*; import net.minecraft.client.renderer.*; import org.joml.*; import java.util.*;
public class Capture implements MultiBufferSource {
  public final List<String> quads = new ArrayList<>();
  public VertexConsumer m_6299_(RenderType t) { return new VC(t.tex.path); }
  class VC implements VertexConsumer {
    final String tex; final List<double[]> v = new ArrayList<>(); double x, y, z, u, w; int r = 255, g = 255, b = 255;
    VC(String tex) { this.tex = tex; }
    public VertexConsumer m_252986_(Matrix4f m, float px, float py, float pz) { double[] a = m.m;
      x = a[0]*px + a[4]*py + a[8]*pz + a[12]; y = a[1]*px + a[5]*py + a[9]*pz + a[13]; z = a[2]*px + a[6]*py + a[10]*pz + a[14]; return this; }
    public VertexConsumer m_6122_(int r, int g, int b, int a) { this.r = r; this.g = g; this.b = b; return this; }
    public VertexConsumer m_85950_(float r, float g, float b, float a) { this.r = (int) (r * 255); this.g = (int) (g * 255); this.b = (int) (b * 255); return this; }
    public VertexConsumer m_7421_(float u, float w) { this.u = u; this.w = w; return this; }
    public VertexConsumer m_86008_(int o) { return this; }
    public VertexConsumer m_85969_(int l) { return this; }
    public VertexConsumer m_252939_(Matrix3f n, float a, float b, float c) { return this; }
    public void m_5752_() { v.add(new double[]{x, y, z, u, w, r, g, b});
      if (v.size() == 4) { StringBuilder s = new StringBuilder("{\\"tex\\":\\"" + tex + "\\",\\"v\\":[");
        for (int i = 0; i < 4; i++) { if (i > 0) s.append(","); s.append(Arrays.toString(v.get(i))); }
        quads.add(s.append("]}").toString()); v.clear(); } }
  }
}''',
}

def solar_stub():
    """SolarGearRenderer.box/face reais (cubos coloridos), sem o resto da classe."""
    src = open(os.path.join(CLIENT, 'SolarGearRenderer.java'), encoding='utf-8').read()
    out = []
    for sig in ('public static void box(', 'private static void face('):
        a = src.index(sig)
        out.append(src[a:block_end(src, src.index('{', a)) + 1])
    return ('package com.magicblocks.client;\nimport com.mojang.blaze3d.vertex.*; import net.minecraft.resources.ResourceLocation;\n'
            'import net.minecraft.client.renderer.texture.OverlayTexture; import org.joml.*;\n'
            'public class SolarGearRenderer { public static final ResourceLocation WHITE = new ResourceLocation("minecraft", "textures/misc/white.png");\n'
            + '\n'.join(out) + '\n}')


# mobs: chave ->  (classe, código que desenha; usa `p` (a Pose) e `c` (Capture))
PROC = {
    'werewolf': ('WerewolfModel', 'WerewolfModel.Pose p = new WerewolfModel.Pose();',
                 'WerewolfModel.render(new PoseStack(), c, 15728880, p);'),
    'alpha_werewolf': ('WerewolfModel', 'WerewolfModel.Pose p = new WerewolfModel.Pose(); p.alpha = true;',
                       'WerewolfModel.render(new PoseStack(), c, 15728880, p);'),
}

# renderers de caixas: classe -> métodos de jogo a remover (sobra só o desenho, o `model`)
BOXES = {
    'MimicRenderer': ['MimicRenderer', 'm_5478_', 'dummy', 'm_7392_', 'renderMimic', 'pose'],
}
ENTITY_RENDERERS = {'BlueSlimeRenderer': ['SkinBox']}
for k, ent in (('blue_slime', 'BlueSlimeEntity'), ('slime_king', 'SlimeKingEntity')):
    PROC[k] = ('BlueSlimeRenderer', 'BlueSlimeRenderer<net.minecraft.world.entity.Mob> r = new BlueSlimeRenderer<>(null); com.magicblocks.slime.%s e = new com.magicblocks.slime.%s();' % (ent, ent),
               'r.m_7392_(e, 0f, 0f, new PoseStack(), c, 15728880);')
MIMIC_POSE = ('float[] arr = new float[16]; arr[0]=20; arr[1]=12; arr[3]=-8; arr[5]=0.08f; arr[6]=-12; arr[7]=-12; arr[8]=10; arr[9]=10; arr[10]=-20; arr[11]=-20;')
BOXES['OrkRenderer'] = ['OrkRenderer', 'm_5478_', 'pose', 'm_6512_']
ORK_POSE = ('float[] arr = new float[15]; arr[1]=-10; arr[2]=8; arr[3]=-6; arr[4]=6; arr[5]=6; arr[6]=10; arr[7]=10; arr[8]=18; arr[9]=18;')
PROC['ork'] = ('OrkRenderer', 'OrkRenderer m = new OrkRenderer(); ' + ORK_POSE, 'm.draw(new PoseStack(), c, 15728880, arr, 0f);')
PROC['mimic'] = ('MimicRenderer', 'MimicRenderer m = new MimicRenderer(); ' + MIMIC_POSE, 'm.draw(new PoseStack(), c, arr, 0f);')

# harpias (Magic Update): o mesmo HarpyModel da forma do jogador, na pose de descanso, sem o colar
HARPY_SETUP = ('HarpyModel.Pose q = new HarpyModel.Pose(); HarpyModel.Anim an = new HarpyModel.Anim(); HarpyModel.animate(q, an); '
               'q.necklace = false; ')
for k, extra in (('harpy', ''), ('harpy_queen', 'q.royal = true; q.crown = true; q.scale = 1.3F; '),
                 ('traveler_harpy', 'q.traveler = true; '), ('renegade_harpy', 'q.renegade = true; ')):
    PROC[k] = ('HarpyModel', HARPY_SETUP + extra, 'HarpyModel.render(new PoseStack(), c, 15728880, q);')


def block_end(src, i):
    """Índice do '}' que fecha o '{' em src[i]."""
    depth, n = 0, i
    while n < len(src):
        ch = src[n]
        if ch == '"':
            n = src.index('"', n + 1)
        elif ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return n
        n += 1
    raise ValueError('chave sem par')


def ork_draw(src):
    """Transforma o m_7392_ do Ork em draw(): sem entidade, item na mão, pedra, vida e animação (pose de descanso)."""
    a = src.index('   public void m_7392_(')
    b = block_end(src, src.index('{', a))
    body = src[src.index('{', a) + 1:b]
    for start in ('if (side > 0 && !e.m_21205_()', 'if (e.holdingBoulder(', 'if (e.f_20919_ > 0)'):
        i = body.index(start); j = block_end(body, body.index('{', i))
        body = body[:i] + body[j + 1:]
    body = re.sub(r'^\s*this\.hurt = .*$|^\s*float age = .*$|^\s*float\[\] c = this\.pose.*$|^\s*super\.m_7392_.*$', '', body, flags=re.M)
    body = body.replace('this.light = packedLight;', 'this.light = packedLight; this.hurt = 0f;')
    body = re.sub(r'180\.0F - Mth\.m_14189_\([^)]*\)', '180.0F', body)
    new = ('   public void draw(PoseStack pose, MultiBufferSource buffer, int packedLight, float[] c, float age) {' + body + '}')
    return src[:a] + new + src[b + 1:]


def prepare(cls):
    """Copia a classe do mod sem o que depende do jogo inteiro (itens na mão, primeira pessoa)."""
    src = open(os.path.join(CLIENT, cls + '.java'), encoding='utf-8').read()
    if cls in ENTITY_RENDERERS:
        src = re.sub(r'^@EventBusSubscriber\((?:.|\n)*?^\)\s*$', '', src, flags=re.M)
        src = re.sub(r'^import (net\.minecraft\.world\.entity\.EntityType|net\.minecraftforge|com\.magicblocks\.slime\.ModSlimes).*$', '', src, flags=re.M)
        src = re.sub(r'^   @SubscribeEvent\s*$', '', src, flags=re.M)
        a = src.index('   public static void registerSlimeRenderers(')
        return src[:a] + src[block_end(src, src.index('{', a)) + 1:]
    if cls in BOXES:
        src = re.sub(r'^import (?!(com\.mojang|org\.joml|java\.util|net\.minecraft\.(util\.Mth|resources|client\.renderer\.(MultiBufferSource|RenderType|texture)))).*$', '', src, flags=re.M)
        src = re.sub(r'\bextends EntityRenderer<\w+>', '', src)
        src = re.sub(r'^.*\bDUMMIES\b.*$', '', src, count=1, flags=re.M)
        if cls == 'OrkRenderer':
            src = ork_draw(src)
        for name in BOXES[cls]:
            m = re.search(r'\n   (?:public |private |protected )[^\n;{=]*\b%s\(' % name, src)
            if m:
                a = m.start()
                src = src[:a] + src[block_end(src, src.index('{', a)) + 1:]
        if cls == 'OrkRenderer':
            return src
        src = src.rstrip()[:-1] + (
            '\n public void draw(PoseStack ps, MultiBufferSource b, float[] c, float age) { this.ps = ps; '
            'this.vc = b.m_6299_(RenderType.m_110458_(SolarGearRenderer.WHITE)); this.light = 15728880; model(c, age); }\n}')
        return src
    for sig in ('private static void held(', 'public static void firstPersonArm('):
        a = src.find(sig)
        if a >= 0:
            src = src[:a] + src[block_end(src, src.index('{', a)) + 1:]
    src = re.sub(r'^\s*held\([^;]*\);\s*$', '', src, flags=re.M)
    src = re.sub(r'^import net\.minecraft\.client\.Minecraft;\s*$', '', src, flags=re.M)
    src = re.sub(r'^import net\.minecraft\.world\.item\.ItemDisplayContext;\s*$', '', src, flags=re.M)
    return src


def main():
    tmp = tempfile.mkdtemp(prefix='mb_proc_')
    try:
        files = []
        for rel, code in STUBS.items():
            p = os.path.join(tmp, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'w', encoding='utf-8').write(code); files.append(p)
        p = os.path.join(tmp, 'com/magicblocks/client/SolarGearRenderer.java'); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8').write(solar_stub()); files.append(p)
        data, failed = {}, []
        for key, (cls, setup, call) in PROC.items():
            d = os.path.join(tmp, key, 'src'); os.makedirs(os.path.join(d, 'com/magicblocks/client'))
            cp = os.path.join(d, 'com/magicblocks/client', cls + '.java')
            extra = []
            for ex in ENTITY_RENDERERS.get(cls, []):
                ep = os.path.join(d, 'com/magicblocks/client', ex + '.java')
                t = open(os.path.join(CLIENT, ex + '.java'), encoding='utf-8').read()
                a = t.index('   static int overlay(')
                t = t[:a] + t[block_end(t, t.index('{', a)) + 1:]
                t = re.sub(r'^import net\.minecraft\.world\.entity\.LivingEntity;\s*$', '', t, flags=re.M)
                open(ep, 'w', encoding='utf-8').write(t); extra.append(ep)
            open(cp, 'w', encoding='utf-8').write(prepare(cls))
            open(os.path.join(d, 'Dump.java'), 'w', encoding='utf-8').write(
                'import com.mojang.blaze3d.vertex.*; import com.magicblocks.client.*;\n'
                'public class Dump { public static void main(String[] a) { Capture c = new Capture(); %s %s\n'
                'System.out.println("[" + String.join(",", c.quads) + "]"); } }' % (setup, call))
            out = os.path.join(tmp, key, 'out')
            r = subprocess.run(['javac', '-nowarn', '-d', out] + files + [cp] + extra + [os.path.join(d, 'Dump.java')], capture_output=True, text=True)
            if r.returncode:
                failed.append((key, '\n'.join(r.stderr.strip().splitlines()[:6]))); continue
            r = subprocess.run(['java', '-cp', out, 'Dump'], capture_output=True, text=True)
            if r.returncode:
                failed.append((key, r.stderr.strip()[:400])); continue
            data[key] = json.loads(r.stdout)
        json.dump(data, open(os.path.join(SITE, 'modelos_procedurais.json'), 'w', encoding='utf-8'), separators=(',', ':'))
        print('procedurais ok:', ', '.join('%s (%d quads)' % (k, len(v)) for k, v in data.items()))
        for k, e in failed:
            print('  PULADO', k, '->', e)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
