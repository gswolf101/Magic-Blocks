"""Desenha um conjunto de armadura vestido num suporte de armadura (armor stand), para a página de Sets da wiki.

Os modelos 3D vêm de modelos_armadura.json (extraído do código do mod por extrair_modelos_armadura.py):
'outer' é usado pelo capacete, peitoral e botas (texturas layer_1) e 'inner' pelas calças (layer_2).
Camadas extras (overlay, acento, borda, brilho) usam o mesmo modelo, por cima da base.
"""
import math

import numpy as np
from PIL import Image

SS = 4                     # supersampling
W, H = 300, 400            # tamanho final da imagem

VISIBLE = {                # partes que cada peça mostra (como no HumanoidArmorLayer)
    'helmet': ('outer', ('head', 'hat')),
    'chestplate': ('outer', ('body', 'right_arm', 'left_arm')),
    'leggings': ('inner', ('body', 'right_leg', 'left_leg')),
    'boots': ('outer', ('right_leg', 'left_leg')),
    'skin': ('skin', ('head', 'hat', 'body', 'right_arm', 'left_arm', 'right_leg', 'left_leg')),   # corpo de quem veste (se o modelo tiver 'skin')
}
STAND_POSE = {             # pose padrão do armor stand (graus)
    'right_arm': (-15, 0, 10), 'left_arm': (-10, 0, -10), 'right_leg': (1, 0, 1), 'left_leg': (-1, 0, -1),
}
FLIP = np.array([1.0, -1.0, -1.0])   # espaço do modelo (y para baixo, frente em -z) <-> espaço da cena (y para cima, frente em +z)
SHADE = {'front': 0.95, 'back': 0.7, 'right': 0.8, 'left': 0.62, 'top': 1.0, 'bottom': 0.5}


def _faces(f, t, uv, size, mirror):
    """Os 6 lados de uma caixa (no espaço da cena), cada um com 4 cantos e o uv dos cantos (em pixels da textura)."""
    (x0, y0, z0), (x1, y1, z1) = f, t
    u, v = uv
    w, h, d = size
    rects = {
        'front': ((u + d, v + d), (u + d + w, v + d + h)),
        'back': ((u + 2 * d + w, v + d), (u + 2 * d + 2 * w, v + d + h)),
        'right': ((u, v + d), (u + d, v + d + h)),
        'left': ((u + d + w, v + d), (u + 2 * d + w, v + d + h)),
        'top': ((u + d, v), (u + d + w, v + d)),
        'bottom': ((u + d + w, v), (u + d + 2 * w, v + d)),
    }
    corners = {
        'front': [(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)],
        'back': [(x1, y1, z0), (x0, y1, z0), (x0, y0, z0), (x1, y0, z0)],
        'right': [(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)],
        'left': [(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)],
        'top': [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
        'bottom': [(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)],
    }
    cx = (x0 + x1) / 2
    for name, cs in corners.items():
        cs = np.array(cs, float)
        if mirror:                       # espelha no eixo x: troca os lados e inverte o u
            cs[:, 0] = 2 * cx - cs[:, 0]
        (a, b), (c, e) = rects[name]
        yield cs, [(a, b), (c, b), (c, e), (a, e)], name


def _rot(rx, ry, rz):
    """Rotação de ModelPart (rotationZYX: z, depois y, depois x), em radianos."""
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def _cube_quads(cube):
    """Quads de um cubo no espaço local do modelo (y para baixo)."""
    u, v, mirror, x, y, z, w, h, d, gx, gy, gz = cube
    lo = (x - gx, -(y + h + gy), -(z + d + gz))      # caixa já virada para o espaço da cena
    hi = (x + w + gx, -(y - gy), -(z - gz))
    for cs, uvc, face in _faces(lo, hi, (u, v), (w, h, d), bool(mirror)):
        yield cs * FLIP, uvc, face                      # de volta ao espaço do modelo para aplicar as poses


def _walk(part, M, T, out, extra_rot=None):
    """Percorre a árvore de partes acumulando a transformação (M, T) no espaço do modelo."""
    x, y, z, rx, ry, rz = part['pose']
    if extra_rot:
        rx, ry, rz = rx + extra_rot[0], ry + extra_rot[1], rz + extra_rot[2]
    T2 = T + M @ np.array([x, y, z])
    M2 = M @ _rot(rx, ry, rz)
    for cube in part['cubes']:
        for cs, uvc, face in _cube_quads(cube):
            out.append(((M2 @ cs.T).T + T2, uvc, face))
    for child in part['children'].values():
        _walk(child, M2, T2, out)


def model_quads(layer_def, parts):
    out = []
    root = layer_def['root']['children']
    for name in parts:
        if name in root:
            pose = STAND_POSE.get(name)
            _walk(root[name], np.eye(3), np.zeros(3), out, [math.radians(a) for a in pose] if pose else None)
    return [((cs * FLIP) + np.array([0, 24.0, 0]), uvc, face) for cs, uvc, face in out]


def _tex(img, tint=None):
    t = np.asarray(img.convert('RGBA'), np.float32).copy()
    if tint is not None:
        t[..., :3] *= np.array([(tint >> 16) & 255, (tint >> 8) & 255, tint & 255], np.float32) / 255.0
    return t


def stand_quads(model):
    """Suporte de madeira: base, pernas, quadril, tronco, ombros e pescoço (UVs do armor stand vanilla)."""
    pieces = [((-6, -1, -6), (6, 0, 6), (0, 32), (12, 1, 12), False),
              ((-3, 0, -1), (-1, 11, 1), (8, 0), (2, 11, 2), False),
              ((1, 0, -1), (3, 11, 1), (40, 16), (2, 11, 2), True),
              ((-4, 11, -1), (4, 13, 1), (0, 48), (8, 2, 2), False),
              ((-3, 13, -1), (-1, 20, 1), (16, 0), (2, 7, 2), False),
              ((1, 13, -1), (3, 20, 1), (48, 16), (2, 7, 2), False),
              ((-6, 20, -1.5), (6, 23, 1.5), (0, 26), (12, 3, 3), False),
              ((-1, 23, -1), (1, 25, 1), (0, 0), (2, 2, 2), False)]
    out = []
    for lo, hi, uv, size, mirror in pieces:
        out.extend(_faces(lo, hi, uv, size, mirror))
    return out


def render(models, model_key, layers, stand=None, yaw=-30, pitch=12):
    """Uma imagem, de um ângulo só."""
    return render_frames(models, model_key, layers, stand, [yaw], pitch)[0]


def render_frames(models, model_key, layers, stand=None, yaws=(-30,), pitch=12):
    """models: o json; model_key: 'manilium', 'vanilla'...
    layers: lista de (peça ou 'outer'/'inner', imagem, cor de tingimento ou None, brilha?) na ordem de desenho.
    Uma camada 'outer' vale para capacete, peitoral e botas; 'inner' para as calças."""
    md = models[model_key]
    quads = []                                         # (cantos, uv em pixels, textura, sombra, ordem da camada)
    for order, (piece, img, tint, glow) in enumerate(layers):
        if img is None:
            continue
        pieces = [p for p, (lay, _) in VISIBLE.items() if lay == piece] if piece in ('outer', 'inner') else [piece]
        t = _tex(img, tint)
        for p in pieces:
            lay, parts = VISIBLE[p]
            ld = md[lay]
            s = t.shape[1] / float(ld['tex'][0])          # textura em resolução maior que a do modelo
            for cs, uvc, face in model_quads(ld, parts):
                quads.append((cs, [(a * s, b * s) for a, b in uvc], t, 1.0 if glow else SHADE[face], order))
    if stand is not None:
        t = _tex(stand)
        s = t.shape[1] / 64.0
        for cs, uvc, face in stand_quads(None):
            quads.append((cs, [(a * s, b * s) for a, b in uvc], t, SHADE[face], -1))

    c, s_ = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    Rx = np.array([[1, 0, 0], [0, c, -s_], [0, s_, c]])
    rots = []
    for yaw in yaws:
        c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        rots.append(Rx @ np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]]))
    allpts = np.concatenate([q[0] for q in quads])
    proj = np.concatenate([(R @ allpts.T).T for R in rots])   # mesmo enquadramento em todos os ângulos
    minx, maxx, miny, maxy = proj[:, 0].min(), proj[:, 0].max(), proj[:, 1].min(), proj[:, 1].max()
    Ws, Hs = W * SS, H * SS
    k = min(Ws * 0.9 / (maxx - minx), Hs * 0.94 / (maxy - miny))
    ox, oy = (minx + maxx) / 2, (miny + maxy) / 2
    return [_raster(quads, R, k, ox, oy) for R in rots]


TRANSLUCENT = False     # True: texels semitransparentes (alpha < 250) são misturados por cima, de trás pra frente


def _raster(quads, R, k, ox, oy):
    Ws, Hs = W * SS, H * SS
    zb = np.full((Hs, Ws), np.inf)
    col = np.zeros((Hs, Ws, 4), np.float32)
    passes = [(q, False) for q in quads]
    if TRANSLUCENT:
        far = sorted(quads, key=lambda q: -float((-(R @ q[0].T).T[:, 2]).mean()))
        passes += [(q, True) for q in far]
    for (cs, uvc, tex, shade, order), blend in passes:
        v = (R @ cs.T).T
        sx = Ws / 2 + (v[:, 0] - ox) * k
        sy = Hs / 2 - (v[:, 1] - oy) * k
        z = -v[:, 2] - order * 0.01                       # camadas de cima ganham das de baixo na mesma superfície
        e1x, e1y = sx[1] - sx[0], sy[1] - sy[0]
        e2x, e2y = sx[3] - sx[0], sy[3] - sy[0]
        det = e1x * e2y - e2x * e1y
        if abs(det) < 1e-6:
            continue
        x0, x1 = max(0, int(sx.min())), min(Ws - 1, int(math.ceil(sx.max())))
        y0, y1 = max(0, int(sy.min())), min(Hs - 1, int(math.ceil(sy.max())))
        if x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        dx, dy = gx - sx[0], gy - sy[0]
        a = (dx * e2y - e2x * dy) / det
        b = (e1x * dy - dx * e1y) / det
        m = (a >= 0) & (a <= 1) & (b >= 0) & (b <= 1)
        if not m.any():
            continue
        zz = z[0] + a * (z[1] - z[0]) + b * (z[3] - z[0])
        u = uvc[0][0] + a * (uvc[1][0] - uvc[0][0]) + b * (uvc[3][0] - uvc[0][0])
        w = uvc[0][1] + a * (uvc[1][1] - uvc[0][1]) + b * (uvc[3][1] - uvc[0][1])
        th, tw = tex.shape[0], tex.shape[1]
        iu = np.clip(np.floor(u).astype(int), 0, tw - 1)
        iv = np.clip(np.floor(w).astype(int), 0, th - 1)
        px = tex[iv, iu]
        m &= px[..., 3] > 25
        if TRANSLUCENT:
            m &= (px[..., 3] < 250) if blend else (px[..., 3] >= 250)
        zs = zb[y0:y1 + 1, x0:x1 + 1]
        m &= zz < zs
        if not m.any():
            continue
        cc = px.copy()
        cc[..., :3] *= shade
        if blend:
            al = (cc[..., 3:4] / 255.0)[m]
            dst = col[y0:y1 + 1, x0:x1 + 1]
            empty = dst[m, 3:4] == 0
            dst[m, :3] = np.where(empty, cc[m, :3], dst[m, :3] * (1 - al) + cc[m, :3] * al)
            dst[m, 3] = np.maximum(dst[m, 3], cc[m, 3])
            continue
        zs[m] = zz[m]
        cc[..., 3] = 255
        col[y0:y1 + 1, x0:x1 + 1][m] = cc[m]
    img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), 'RGBA')
    return img.resize((W, H), Image.LANCZOS)


def render_entity_frames(layer_def, layers, yaws=(-30,), pitch=10, stand=None, parts=None, rest_pose=False):
    """Mob inteiro (todas as partes do modelo). layers: [(imagem, cor ou None, brilha?)] por cima umas das outras."""
    quads = []
    root = layer_def['root']['children']
    for order, (img, tint, glow) in enumerate(layers):
        if img is None:
            continue
        t = _tex(img, tint)
        sc = t.shape[1] / float(layer_def['tex'][0])
        out = []
        for name in (parts or root.keys()):
            if name in root:
                _walk(root[name], np.eye(3), np.zeros(3), out)
        for cs, uvc, face in out:
            quads.append(((cs * FLIP) + np.array([0, 24.0, 0]), [(a * sc, b * sc) for a, b in uvc], t, 1.0 if glow else SHADE[face], order))
    if not quads:
        return None
    rots = []
    c, s_ = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    Rx = np.array([[1, 0, 0], [0, c, -s_], [0, s_, c]])
    for yaw in yaws:
        c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        rots.append(Rx @ np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]]))
    allpts = np.concatenate([q[0] for q in quads])
    proj = np.concatenate([(R @ allpts.T).T for R in rots])
    minx, maxx, miny, maxy = proj[:, 0].min(), proj[:, 0].max(), proj[:, 1].min(), proj[:, 1].max()
    Ws, Hs = W * SS, H * SS
    k = min(Ws * 0.9 / (maxx - minx), Hs * 0.94 / (maxy - miny))
    return [_raster(quads, R, k, (minx + maxx) / 2, (miny + maxy) / 2) for R in rots]


def render_captured_frames(captured, textures, yaws=(-30,), pitch=10):
    """Mob desenhado por código: `captured` = quads capturados (posição em 1/16 de bloco, y para cima, uv 0..1, cor).
    textures: caminho da textura (como no jogo) -> imagem."""
    cache = {}
    quads = []
    for q in captured:
        img = textures.get(q['tex'])
        if img is None:
            continue
        v = np.array([p[:3] for p in q['v']], float) * 16.0
        r, g, b = q['v'][0][5:8]
        key = (q['tex'], int(r), int(g), int(b))
        if key not in cache:
            cache[key] = _tex(img, (int(r) << 16) | (int(g) << 8) | int(b))
        t = cache[key]
        th, tw = t.shape[0], t.shape[1]
        uvc = [(p[3] * tw, p[4] * th) for p in q['v']]
        n = np.cross(v[1] - v[0], v[3] - v[0])
        ln = np.linalg.norm(n)
        if ln < 1e-9:
            continue
        n = n / ln
        shade = 1.0 if n[1] > 0.7 else 0.5 if n[1] < -0.7 else (0.6 if abs(n[0]) > abs(n[2]) else 0.8)
        if q['v'][0][3] < 0.01 and q['v'][0][4] < 0.01:     # quads "brilhantes" (olhos): sem sombra
            shade = 1.0
        quads.append((v, uvc, t, shade, 0))
    if not quads:
        return None
    rots = []
    c, s_ = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    Rx = np.array([[1, 0, 0], [0, c, -s_], [0, s_, c]])
    for yaw in yaws:
        c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        rots.append(Rx @ np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]]))
    allpts = np.concatenate([q[0] for q in quads])
    proj = np.concatenate([(R @ allpts.T).T for R in rots])
    minx, maxx, miny, maxy = proj[:, 0].min(), proj[:, 0].max(), proj[:, 1].min(), proj[:, 1].max()
    Ws, Hs = W * SS, H * SS
    k = min(Ws * 0.9 / (maxx - minx), Hs * 0.94 / (maxy - miny))
    return [_raster(quads, R, k, (minx + maxx) / 2, (miny + maxy) / 2) for R in rots]
