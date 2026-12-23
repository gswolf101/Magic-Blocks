"""Extrai os modelos 3D das armaduras do mod (LayerDefinition em Java) para modelos_armadura.json.

Só precisa rodar de novo quando um modelo de armadura mudar. Precisa do JDK (javac/java).
Compila as funções createOuter/createInner do código descompilado contra versões mínimas (stubs) das classes de
modelo do Minecraft e grava as caixas de cada parte. O gerar_wiki.py lê o JSON e desenha as armaduras no
suporte (armor stand) sem precisar de Java.

Uso: python extrair_modelos_armadura.py [pasta do código java do mod]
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
SRC = next((a for a in sys.argv[1:] if a != 'mobs'), None) or next(
    p for p in (os.path.join(_PARENT, 'src', 'main', 'java'),
                os.path.join(_PARENT, 'Magic&Blocks descompilado', 'src', 'main', 'java')) if os.path.isdir(p))
CLIENT = os.path.join(SRC, 'com', 'magicblocks', 'client')

# nome no json -> classe com createOuter/createInner (None = modelo vanilla de armadura)
MODELS = {
    'vanilla': None,
    'skin': None,
    'mage': 'MageArmorLayers',
    'manilium': 'ManiliumArmorModel',
    'leviathan': 'LeviathanArmorModel',
    'wyvern': 'WyvernArmorModel',
    'solar': 'SolarArmorModel',
    'wolf': 'WolfArmorModel',
    'mithril': 'MithrilArmorModel',
    'infernal': 'InfernalArmorLayers',
    'sorcerer': 'SorcererArmorLayers',
}

STUBS = {
    'net/minecraft/client/model/geom/builders/CubeDeformation.java': '''
package net.minecraft.client.model.geom.builders;
public class CubeDeformation {
  public final float x, y, z;
  public static final CubeDeformation f_171458_ = new CubeDeformation(0.0F);
  public CubeDeformation(float g) { this(g, g, g); }
  public CubeDeformation(float x, float y, float z) { this.x = x; this.y = y; this.z = z; }
  public CubeDeformation m_171469_(float g) { return new CubeDeformation(x + g, y + g, z + g); }
  public CubeDeformation m_171471_(float a, float b, float c) { return new CubeDeformation(x + a, y + b, z + c); }
}''',
    'net/minecraft/client/model/geom/builders/CubeListBuilder.java': '''
package net.minecraft.client.model.geom.builders;
import java.util.ArrayList; import java.util.List;
public class CubeListBuilder {
  public final List<float[]> cubes = new ArrayList<>();
  int u, v; boolean mirror;
  public static CubeListBuilder m_171558_() { return new CubeListBuilder(); }
  public CubeListBuilder m_171514_(int u, int v) { this.u = u; this.v = v; return this; }
  public CubeListBuilder m_171480_() { this.mirror = true; return this; }
  public CubeListBuilder m_171555_(boolean m) { this.mirror = m; return this; }
  CubeListBuilder add(float x, float y, float z, float w, float h, float d, CubeDeformation g) {
    cubes.add(new float[]{u, v, mirror ? 1 : 0, x, y, z, w, h, d, g.x, g.y, g.z}); return this; }
  public CubeListBuilder m_171481_(float x, float y, float z, float w, float h, float d) { return add(x, y, z, w, h, d, CubeDeformation.f_171458_); }
  public CubeListBuilder m_171488_(float x, float y, float z, float w, float h, float d, CubeDeformation g) { return add(x, y, z, w, h, d, g); }
  public CubeListBuilder m_171506_(float x, float y, float z, float w, float h, float d, boolean m) { boolean o = mirror; mirror = m; add(x, y, z, w, h, d, CubeDeformation.f_171458_); mirror = o; return this; }
  public CubeListBuilder m_171496_(float x, float y, float z, float w, float h, float d, CubeDeformation g, float a, float b) { return add(x, y, z, w, h, d, g); }
}''',
    'net/minecraft/client/model/geom/PartPose.java': '''
package net.minecraft.client.model.geom;
public class PartPose {
  public final float x, y, z, rx, ry, rz;
  public static final PartPose f_171404_ = new PartPose(0, 0, 0, 0, 0, 0);
  PartPose(float x, float y, float z, float rx, float ry, float rz) { this.x = x; this.y = y; this.z = z; this.rx = rx; this.ry = ry; this.rz = rz; }
  public static PartPose m_171419_(float x, float y, float z) { return new PartPose(x, y, z, 0, 0, 0); }
  public static PartPose m_171430_(float rx, float ry, float rz) { return new PartPose(0, 0, 0, rx, ry, rz); }
  public static PartPose m_171423_(float x, float y, float z, float rx, float ry, float rz) { return new PartPose(x, y, z, rx, ry, rz); }
}''',
    'net/minecraft/client/model/geom/builders/PartDefinition.java': '''
package net.minecraft.client.model.geom.builders;
import net.minecraft.client.model.geom.PartPose;
import java.util.*;
public class PartDefinition {
  public final List<float[]> cubes; public final PartPose pose;
  public final LinkedHashMap<String, PartDefinition> children = new LinkedHashMap<>();
  public PartDefinition(List<float[]> cubes, PartPose pose) { this.cubes = cubes; this.pose = pose; }
  public PartDefinition m_171599_(String name, CubeListBuilder b, PartPose p) {
    PartDefinition c = new PartDefinition(b.cubes, p); PartDefinition old = children.put(name, c);
    if (old != null) c.children.putAll(old.children); return c; }
  public PartDefinition m_171597_(String name) { return children.get(name); }
  public String json() {
    StringBuilder s = new StringBuilder("{\\"pose\\":[" + pose.x + "," + pose.y + "," + pose.z + "," + pose.rx + "," + pose.ry + "," + pose.rz + "],\\"cubes\\":[");
    for (int i = 0; i < cubes.size(); i++) { if (i > 0) s.append(","); s.append(Arrays.toString(cubes.get(i))); }
    s.append("],\\"children\\":{"); int i = 0;
    for (Map.Entry<String, PartDefinition> e : children.entrySet()) { if (i++ > 0) s.append(","); s.append("\\"" + e.getKey() + "\\":" + e.getValue().json()); }
    return s.append("}}").toString(); }
}''',
    'net/minecraft/client/model/geom/builders/MeshDefinition.java': '''
package net.minecraft.client.model.geom.builders;
import net.minecraft.client.model.geom.PartPose;
public class MeshDefinition {
  final PartDefinition root = new PartDefinition(new java.util.ArrayList<>(), PartPose.f_171404_);
  public PartDefinition m_171576_() { return root; }
}''',
    'net/minecraft/client/model/geom/builders/LayerDefinition.java': '''
package net.minecraft.client.model.geom.builders;
public class LayerDefinition {
  public final MeshDefinition mesh; public final int w, h;
  LayerDefinition(MeshDefinition m, int w, int h) { mesh = m; this.w = w; this.h = h; }
  public static LayerDefinition m_171565_(MeshDefinition m, int w, int h) { return new LayerDefinition(m, w, h); }
  public String json() { return "{\\"tex\\":[" + w + "," + h + "],\\"root\\":" + mesh.m_171576_().json() + "}"; }
}''',
    'net/minecraft/client/model/HumanoidModel.java': '''
package net.minecraft.client.model;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.*;
public class HumanoidModel<T> {
  public static MeshDefinition m_170681_(CubeDeformation g, float y) {
    MeshDefinition mesh = new MeshDefinition(); PartDefinition r = mesh.m_171576_();
    r.m_171599_("head", CubeListBuilder.m_171558_().m_171514_(0, 0).m_171488_(-4, -8, -4, 8, 8, 8, g), PartPose.m_171419_(0, y, 0));
    r.m_171599_("hat", CubeListBuilder.m_171558_().m_171514_(32, 0).m_171488_(-4, -8, -4, 8, 8, 8, g.m_171469_(0.5F)), PartPose.m_171419_(0, y, 0));
    r.m_171599_("body", CubeListBuilder.m_171558_().m_171514_(16, 16).m_171488_(-4, 0, -2, 8, 12, 4, g), PartPose.m_171419_(0, y, 0));
    r.m_171599_("right_arm", CubeListBuilder.m_171558_().m_171514_(40, 16).m_171488_(-3, -2, -2, 4, 12, 4, g), PartPose.m_171419_(-5, 2 + y, 0));
    r.m_171599_("left_arm", CubeListBuilder.m_171558_().m_171514_(40, 16).m_171480_().m_171488_(-1, -2, -2, 4, 12, 4, g), PartPose.m_171419_(5, 2 + y, 0));
    r.m_171599_("right_leg", CubeListBuilder.m_171558_().m_171514_(0, 16).m_171488_(-2, 0, -2, 4, 12, 4, g), PartPose.m_171419_(-1.9F, 12 + y, 0));
    r.m_171599_("left_leg", CubeListBuilder.m_171558_().m_171514_(0, 16).m_171480_().m_171488_(-2, 0, -2, 4, 12, 4, g), PartPose.m_171419_(1.9F, 12 + y, 0));
    return mesh; }
}''',
}

KEEP_TYPES = ('LayerDefinition', 'CubeListBuilder', 'CubeDeformation', 'PartPose', 'PartDefinition')


def members(body):
    """Separa os membros de primeiro nível de uma classe (texto entre as chaves da classe)."""
    out, depth, start, i = [], 0, 0, 0
    while i < len(body):
        c = body[i]
        if c == '"':
            i = body.index('"', i + 1)
        elif c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                out.append(body[start:i + 1]); start = i + 1
        elif c == ';' and depth == 0:
            out.append(body[start:i + 1]); start = i + 1
        i += 1
    return out


def strip_class(name):
    src = open(os.path.join(CLIENT, name + '.java'), encoding='utf-8').read()
    ok = ('builders.CubeDeformation;', 'builders.CubeListBuilder;', 'builders.LayerDefinition;', 'builders.MeshDefinition;',
          'builders.PartDefinition;', 'geom.PartPose;', 'model.HumanoidModel;')
    imports = [l for l in src.splitlines() if l.startswith('import ') and l.endswith(ok)]
    src = re.sub(r'/\*.*?\*/', '', src, flags=re.S)
    src = re.sub(r'^\s*//.*$', '', src, flags=re.M)
    a = src.index('{', src.index('class ' + name))
    b = src.rindex('}')
    keep = []
    for m in members(src[a + 1:b]):
        head = m.strip().split('(')[0].split('=')[0]
        if re.match(r'\s*(private |public |protected )?static final (float|int|double)\s+\w+\s*=', m):
            keep.append(m.strip()); continue      # constantes numéricas usadas nas poses (ex.: QUARTER)
        if '(' not in m or '@' in head or 'class ' in head or ' ' + name + '(' in ' ' + m.strip().split('{')[0]:
            continue
        sig = m.strip().split('{')[0]
        if not re.search(r'\bstatic\b', head) or not any(re.search(r'\b%s\b' % t, sig) for t in KEEP_TYPES[:5]):
            continue
        if re.search(r'\bKind\b', sig):
            continue
        keep.append(m)
    code = '\n'.join(keep)
    code = re.sub(r'\b(private|protected)\s+static', 'public static', code)
    code = re.sub(r'(^|\n)(\s*)static ', r'\1\2public static ', code)
    return ('package com.magicblocks.client;\n%s\npublic final class %s {\n%s\n}\n') % ('\n'.join(imports), name, code)


# mobs: chave -> (classe, expressão que devolve a LayerDefinition)
MOBS = {
    'death': ('DeathClient', 'DeathClient.mesh(CubeDeformation.f_171458_)'),
    'penitent': ('PenitentClient', 'PenitentClient.penitentMesh()'),
    'jailer': ('PenitentClient', 'PenitentClient.jailerMesh()'),
    'ember_boar': ('EmberBoarModel', 'EmberBoarModel.create()'),
    'shadow': ('ShadowModelData', 'ShadowModelData.create()'),
    'dwarf': ('DwarfRenderer', 'DwarfRenderer.create()'),
    'ronin': ('RoninRenderer', 'RoninRenderer.create()'),
    'goblin': ('GoblinRenderers', 'GoblinRenderers.createGoblin()'),
    'goblin_king': ('GoblinRenderers', 'GoblinRenderers.createKing()'),
    'golem': ('GolemBossModel', 'GolemBossModel.createBodyLayer()'),
    'cappyzilla': ('CappyzillaModel', 'CappyzillaModel.create()'),
    'spirit_fire': ('SpiritModelData', 'SpiritModelData.fire()'),
    'spirit_water': ('SpiritModelData', 'SpiritModelData.water()'),
    'spirit_ice': ('SpiritModelData', 'SpiritModelData.ice()'),
    'spirit_thunder': ('SpiritModelData', 'SpiritModelData.thunder()'),
}


def main():
    tmp = tempfile.mkdtemp(prefix='mb_armor_')
    try:
        files = []
        for rel, code in STUBS.items():
            p = os.path.join(tmp, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'w', encoding='utf-8').write(code); files.append(p)
        calls = []
        for key, cls in MODELS.items():
            if cls is None and key == 'skin':
                calls.append('out.add("\\"skin\\":{\\"outer\\":" + LayerDefinition.m_171565_(HumanoidModel.m_170681_(CubeDeformation.f_171458_, 0.0F), 64, 64).json()'
                             ' + ",\\"inner\\":" + LayerDefinition.m_171565_(HumanoidModel.m_170681_(CubeDeformation.f_171458_, 0.0F), 64, 64).json() + "}");')
                continue
            if cls is None:
                calls.append('out.add("\\"%s\\":{\\"outer\\":" + LayerDefinition.m_171565_(HumanoidModel.m_170681_(new CubeDeformation(1.0F), 0.0F), 64, 32).json()'
                             ' + ",\\"inner\\":" + LayerDefinition.m_171565_(HumanoidModel.m_170681_(new CubeDeformation(0.5F), 0.0F), 64, 32).json() + "}");' % key)
                continue
            p = os.path.join(tmp, 'com/magicblocks/client', cls + '.java'); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'w', encoding='utf-8').write(strip_class(cls)); files.append(p)
            calls.append('out.add("\\"%s\\":{\\"outer\\":" + com.magicblocks.client.%s.createOuter().json() + ",\\"inner\\":" + '
                         'com.magicblocks.client.%s.createInner().json() + "}");' % (key, cls, cls))
        main_src = ('import net.minecraft.client.model.HumanoidModel; import net.minecraft.client.model.geom.builders.*;\n'
                    'public class Dump { public static void main(String[] a) { java.util.List<String> out = new java.util.ArrayList<>();\n%s\n'
                    'System.out.println("{" + String.join(",", out) + "}"); } }') % '\n'.join(calls)
        p = os.path.join(tmp, 'Dump.java'); open(p, 'w', encoding='utf-8').write(main_src); files.append(p)
        subprocess.run(['javac', '-nowarn', '-d', os.path.join(tmp, 'out')] + files, check=True)
        res = subprocess.run(['java', '-cp', os.path.join(tmp, 'out'), 'Dump'], check=True, capture_output=True, text=True)
        data = json.loads(res.stdout)
        json.dump(data, open(os.path.join(SITE, 'modelos_armadura.json'), 'w', encoding='utf-8'), separators=(',', ':'))
        print('ok:', ', '.join('%s (%d partes)' % (k, len(v['outer']['root']['children'])) for k, v in data.items()))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def mobs():
    """Modelos 3D dos mobs customizados -> modelos_mobs.json (os que não compilarem são pulados e listados)."""
    tmp = tempfile.mkdtemp(prefix='mb_mobs_')
    try:
        stubs = []
        for rel, code in STUBS.items():
            p = os.path.join(tmp, 'stubs', rel); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'w', encoding='utf-8').write(code); stubs.append(p)
        base = os.path.join(tmp, 'base')
        subprocess.run(['javac', '-nowarn', '-d', base] + stubs, check=True)
        data, failed = {}, []
        for key, (cls, call) in MOBS.items():
            d = os.path.join(tmp, key); os.makedirs(os.path.join(d, 'com/magicblocks/client'))
            open(os.path.join(d, 'com/magicblocks/client', cls + '.java'), 'w', encoding='utf-8').write(strip_class(cls))
            open(os.path.join(d, 'Dump.java'), 'w', encoding='utf-8').write(
                'import net.minecraft.client.model.geom.builders.*; import com.magicblocks.client.*;\n'
                'public class Dump { public static void main(String[] a) { System.out.println(%s.json()); } }' % call)
            r = subprocess.run(['javac', '-nowarn', '-cp', base, '-d', os.path.join(d, 'out'),
                                os.path.join(d, 'com/magicblocks/client', cls + '.java'), os.path.join(d, 'Dump.java')], capture_output=True, text=True)
            if r.returncode:
                failed.append((key, r.stderr.strip().splitlines()[0] if r.stderr else '?')); continue
            r = subprocess.run(['java', '-cp', base + os.pathsep + os.path.join(d, 'out'), 'Dump'], capture_output=True, text=True)
            if r.returncode:
                failed.append((key, r.stderr.strip().splitlines()[0])); continue
            data[key] = json.loads(r.stdout)
        json.dump(data, open(os.path.join(SITE, 'modelos_mobs.json'), 'w', encoding='utf-8'), separators=(',', ':'))
        print('mobs ok:', ', '.join(data))
        for k, e in failed:
            print('  PULADO', k, '->', e)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    mobs() if 'mobs' in sys.argv[1:] else main()
