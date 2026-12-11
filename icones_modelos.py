"""
Ícones dos itens com modelo 3D (armas, blocos com elementos) desenhados a partir dos próprios modelos JSON do mod,
para os itens que ainda não têm ícone exportado do jogo (img/game_icons). Usado pelo gerar_wiki.py.

render(model_id) -> Image 64x64 ou None se o modelo não tiver elementos.
"""
import io
import json
import math
import os

import numpy as np
from PIL import Image

SIZE = 64
SS = 4  # supersampling


class Models:
    def __init__(self, mod_assets, jar):
        self.assets = mod_assets          # .../assets
        self.jar = jar                    # zipfile do Minecraft (ou None)
        self._tex = {}

    # ------------------------------------------------------------------ arquivos
    def _read(self, ns, rel):
        if ns == 'magicblocks':
            path = os.path.join(self.assets, 'magicblocks', rel)
            return open(path, 'rb').read() if os.path.exists(path) else None
        if self.jar is not None:
            try:
                return self.jar.read('assets/%s/%s' % (ns, rel))
            except KeyError:
                return None
        return None

    def model(self, ref):
        ns, p = ref.split(':', 1) if ':' in ref else ('minecraft', ref)
        data = self._read(ns, 'models/%s.json' % p)
        return json.loads(data) if data else None

    def texture(self, ref):
        if ref in self._tex:
            return self._tex[ref]
        ns, p = ref.split(':', 1) if ':' in ref else ('minecraft', ref)
        data = self._read(ns, 'textures/%s.png' % p)
        img = None
        if data:
            img = Image.open(io.BytesIO(data)).convert('RGBA')
            if img.height > img.width:  # textura animada: primeiro quadro
                img = img.crop((0, 0, img.width, img.width))
            img = np.asarray(img).astype(np.float32)
        self._tex[ref] = img
        return img

    def resolved(self, ref):
        """Junta elementos, texturas e display seguindo a cadeia de parents."""
        elements, textures, display, chain = None, {}, {}, []
        cur = self.model(ref)
        while cur is not None:
            chain.append(cur)
            if elements is None and cur.get('elements'):
                elements = cur['elements']
            for k, v in (cur.get('textures') or {}).items():
                textures.setdefault(k, v)
            for k, v in (cur.get('display') or {}).items():
                display.setdefault(k, v)
            par = cur.get('parent')
            if not par or par.startswith('builtin/') or par.endswith('builtin/entity'):
                break
            cur = self.model(par)
        return elements, textures, display, chain

    def tex_of(self, textures, key):
        seen = 0
        while key.startswith('#') and seen < 10:
            key = textures.get(key[1:], '')
            seen += 1
        return self.texture(key) if key else None


def _rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if axis == 'x':
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == 'y':
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


FACES = {  # cantos (em frações de from/to) na ordem: canto de uv (u0,v0), (u1,v0), (u1,v1), (u0,v1)
    'north': ((1, 1, 0), (0, 1, 0), (0, 0, 0), (1, 0, 0)),
    'south': ((0, 1, 1), (1, 1, 1), (1, 0, 1), (0, 0, 1)),
    'east': ((1, 1, 1), (1, 1, 0), (1, 0, 0), (1, 0, 1)),
    'west': ((0, 1, 0), (0, 1, 1), (0, 0, 1), (0, 0, 0)),
    'up': ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)),
    'down': ((0, 0, 1), (1, 0, 1), (1, 0, 0), (0, 0, 0)),
}
SHADE = {'up': 1.0, 'down': 0.5, 'north': 0.8, 'south': 0.8, 'east': 0.6, 'west': 0.6}


def _auto_uv(face, f, t):
    if face in ('north', 'south'):
        return [f[0], 16 - t[1], t[0], 16 - f[1]]
    if face in ('east', 'west'):
        return [f[2], 16 - t[1], t[2], 16 - f[1]]
    return [f[0], f[2], t[0], t[2]]


def render(models, ref, parts=None, display_ref=None):
    """Desenha o modelo `ref` (ou as `parts`, com o display de `display_ref`) como no inventário."""
    parts = parts or [ref]
    _, _, display, _ = models.resolved(display_ref or ref)
    gui = display.get('gui') or {'rotation': [30, 225, 0], 'translation': [0, 0, 0], 'scale': [0.625] * 3}
    rx, ry, rz = gui.get('rotation', [0, 0, 0])
    R = _rot('x', rx) @ _rot('y', ry) @ _rot('z', rz)
    scale = np.array(gui.get('scale', [1, 1, 1]), float)
    trans = np.array(gui.get('translation', [0, 0, 0]), float)
    quads = []
    for part in parts:
        elements, textures, _, _ = models.resolved(part)
        if not elements:
            continue
        for el in elements:
            f, t = np.array(el['from'], float), np.array(el['to'], float)
            r = el.get('rotation')
            for face, spec in (el.get('faces') or {}).items():
                tex = models.tex_of(textures, spec.get('texture', ''))
                if tex is None:
                    continue
                uv = spec.get('uv') or _auto_uv(face, f, t)
                cs = np.array([f + (t - f) * np.array(c) for c in FACES[face]])
                if r:
                    o = np.array(r['origin'], float)
                    cs = (_rot(r['axis'], r['angle']) @ (cs - o).T).T + o
                rot = spec.get('rotation', 0) // 90
                uvc = [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])]
                uvc = uvc[rot:] + uvc[:rot]
                quads.append((cs, uvc, tex, SHADE[face]))
    if not quads:
        return None
    S = SIZE * SS
    zb = np.full((S, S), np.inf)
    col = np.zeros((S, S, 4), np.float32)
    k = S / 16.0
    for cs, uvc, tex, shade in quads:
        v = cs - 8.0
        v = (R @ (v * scale).T).T + trans
        sx = S / 2 + v[:, 0] * k
        sy = S / 2 - v[:, 1] * k
        z = -v[:, 2]                     # câmera olhando para -z: menor = mais perto
        e1x, e1y = sx[1] - sx[0], sy[1] - sy[0]
        e2x, e2y = sx[3] - sx[0], sy[3] - sy[0]
        det = e1x * e2y - e2x * e1y
        if abs(det) < 1e-6:
            continue
        x0, x1 = max(0, int(sx.min())), min(S - 1, int(math.ceil(sx.max())))
        y0, y1 = max(0, int(sy.min())), min(S - 1, int(math.ceil(sy.max())))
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
        iu = np.clip((u / 16.0 * tw).astype(int), 0, tw - 1)
        iv = np.clip((w / 16.0 * th).astype(int), 0, th - 1)
        px = tex[iv, iu]
        m &= px[..., 3] > 25
        zs = zb[y0:y1 + 1, x0:x1 + 1]
        m &= zz < zs
        if not m.any():
            continue
        zs[m] = zz[m]
        c = px.copy()
        c[..., :3] *= shade
        c[..., 3] = 255
        col[y0:y1 + 1, x0:x1 + 1][m] = c[m]
    img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), 'RGBA')
    return img.resize((SIZE, SIZE), Image.LANCZOS)
