#!/usr/bin/env python3
"""Mocha OS — sfondi generati sulla GPU (shader GLSL), nitidi in 4K.

Ogni stile e' uno shader in sfondi_shader/<nome>.frag che riceve:
  uRes (risoluzione totale), uOff (origine del tassello), uSeed
Si disegna a 2x (7680x4320) per tasselli e si riduce a 3840x2160 con Lanczos:
bordi lisci, niente bande nei gradienti.

  sfondi_gpu.py                 -> tutti gli stili, con e senza logo
  sfondi_gpu.py seta dune       -> solo quelli
  sfondi_gpu.py --anteprima     -> versioni piccole (960x540) per guardarle in fretta
"""
import os, subprocess, sys, tempfile
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (QGuiApplication, QOffscreenSurface, QOpenGLContext, QSurfaceFormat, QImage,
                           QPainter, QColor, QFont, QFontDatabase)
from PySide6.QtOpenGL import QOpenGLShaderProgram, QOpenGLShader, QOpenGLFramebufferObject, QOpenGLFramebufferObjectFormat, QOpenGLVertexArrayObject

QUI = os.path.dirname(os.path.abspath(__file__))
SHADER = os.path.join(QUI, "sfondi_shader")
OUT = os.path.expanduser("~/.local/share/mochaglass-sfondi")
LOGO = os.path.join(QUI, "mocha-os-logo.png")
W, H = 3840, 2160
SS = 2              # supercampionamento
TILE = 1920

# nome file, titolo, dove mettere il logo (x, y relativi), colore del marchio
STILI = {
    "seta":     ("Seta",      (0.5, 0.86)),
    "dune":     ("Dune",      (0.5, 0.80)),
    "vetro":    ("Vetro",     (0.5, 0.86)),
    "vette":    ("Vette",     (0.5, 0.84)),
    "marmo":    ("Marmo",     (0.5, 0.86)),
    "scia":     ("Scia",      (0.5, 0.86)),
    "nebulosa": ("Nebulosa",  (0.5, 0.86)),
}

VERT = """#version 330 core
const vec2 P[3] = vec2[3](vec2(-1.0,-1.0), vec2(3.0,-1.0), vec2(-1.0,3.0));
void main() { gl_Position = vec4(P[gl_VertexID], 0.0, 1.0); }
"""

COMUNE = """#version 330 core
uniform vec2 uRes; uniform vec2 uOff; uniform float uSeed;
out vec4 fragColor;
// --- rumore e utilita' condivise ---
float hash12(vec2 p){ vec3 p3=fract(vec3(p.xyx)*.1031); p3+=dot(p3,p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
vec2 hash22(vec2 p){ vec3 p3=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); p3+=dot(p3,p3.yzx+33.33); return fract((p3.xx+p3.yz)*p3.zy); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); vec2 u=f*f*f*(f*(f*6.-15.)+10.);
  return mix(mix(hash12(i),hash12(i+vec2(1,0)),u.x), mix(hash12(i+vec2(0,1)),hash12(i+vec2(1,1)),u.x), u.y); }
float fbm(vec2 p){ float a=.5, s=0.; mat2 r=mat2(.8,.6,-.6,.8); for(int i=0;i<7;i++){ s+=a*noise(p); p=r*p*2.02+17.1; a*=.5; } return s; }
vec3 srgb(vec3 c){ return pow(clamp(c,0.,1.), vec3(1./2.2)); }
vec3 lin(vec3 c){ return pow(c, vec3(2.2)); }
vec3 hex(int h){ return lin(vec3(float((h>>16)&255),float((h>>8)&255),float(h&255))/255.); }
// palette Catppuccin Mocha
#define BASE   hex(0x1e1e2e)
#define CRUST  hex(0x11111b)
#define MAUVE  hex(0xcba6f7)
#define PINK   hex(0xf5c2e7)
#define PEACH  hex(0xfab387)
#define LAV    hex(0xb4befe)
#define BLUE   hex(0x89b4fa)
#define TEAL   hex(0x94e2d5)
#define SAPH   hex(0x74c7ec)
#define ROSE   hex(0xf38ba8)
vec3 aces(vec3 x){ return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
vec3 scena(vec2 uv, vec2 px);   // definita da ogni stile: uv 0..1 (y in alto), px in pixel
void main(){
  vec2 px = gl_FragCoord.xy + uOff;
  vec2 uv = px / uRes;
  vec3 c = scena(uv, px);
  float g = hash12(px*1.37 + uSeed) - .5;         // grana fine + dithering contro le bande
  c = srgb(c) + g*(2.2/255.);
  fragColor = vec4(c, 1.);
}
"""


def _ctx():
    fmt = QSurfaceFormat(); fmt.setVersion(3, 3); fmt.setProfile(QSurfaceFormat.CoreProfile)
    ctx = QOpenGLContext(); ctx.setFormat(fmt); ctx.create()
    surf = QOffscreenSurface(); surf.setFormat(fmt); surf.create()
    ctx.makeCurrent(surf)
    return ctx, surf


def render(nome, w, h, seed=7.0):
    src = open(os.path.join(SHADER, nome + ".frag")).read()
    prog = QOpenGLShaderProgram()
    if not prog.addShaderFromSourceCode(QOpenGLShader.Vertex, VERT):
        raise SystemExit(prog.log())
    if not prog.addShaderFromSourceCode(QOpenGLShader.Fragment, COMUNE + src):
        raise SystemExit(nome + ":\n" + prog.log())
    if not prog.link():
        raise SystemExit(prog.log())
    vao = QOpenGLVertexArrayObject(); vao.create(); vao.bind()
    f = QOpenGLContext.currentContext().extraFunctions()
    img = QImage(w, h, QImage.Format_RGB32)
    p = QPainter(img)
    t = min(TILE, w)
    for ty in range(0, h, t):
        for tx in range(0, w, t):
            tw, th = min(t, w - tx), min(t, h - ty)
            fbo = QOpenGLFramebufferObject(tw, th)
            fbo.bind(); f.glViewport(0, 0, tw, th)
            prog.bind()
            prog.setUniformValue("uRes", float(w), float(h))
            prog.setUniformValue("uOff", float(tx), float(ty))
            prog.setUniformValue1f("uSeed", seed)
            f.glDrawArrays(0x0004, 0, 3)   # GL_TRIANGLES
            f.glFinish()
            tile = fbo.toImage()          # gia' raddrizzata (origine in alto)
            fbo.release()
            p.drawImage(tx, h - ty - th, tile)
    p.end()
    return img


def marchio(path_in, path_out, pos):
    """Logo in un vetro discreto + scritta Mocha OS, sopra lo sfondo finito."""
    img = QImage(path_in)
    p = QPainter(img); p.setRenderHint(QPainter.Antialiasing); p.setRenderHint(QPainter.SmoothPixmapTransform)
    cx, cy = pos[0] * W, pos[1] * H
    logo = QImage(LOGO)
    L = 150
    lx, ly = cx - L / 2, cy - L / 2 - 40
    # alone morbido dietro al logo
    for i in range(24, 0, -1):
        p.setPen(Qt.NoPen); p.setBrush(QColor(255, 255, 255, int(3 * (25 - i) / 24)))
        r = L / 2 + i * 6
        p.drawEllipse(QPointF(cx, ly + L / 2), r, r)
    p.drawImage(QRectF(lx, ly, L, L), logo)
    fam = "Inter" if "Inter" in QFontDatabase.families() else QFontDatabase.systemFont(QFontDatabase.GeneralFont).family()
    fnt = QFont(fam); fnt.setPixelSize(56); fnt.setWeight(QFont.DemiBold); fnt.setLetterSpacing(QFont.AbsoluteSpacing, 14)
    p.setFont(fnt); p.setPen(QColor(255, 255, 255, 215))
    p.drawText(QRectF(cx - 700, ly + L + 34, 1400, 80), Qt.AlignHCenter | Qt.AlignTop, "MOCHA OS")
    p.end()
    img.save(path_out, "JPG", 95)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    anteprima = "--anteprima" in sys.argv
    nomi = args or list(STILI)
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    ctx, surf = _ctx()
    os.makedirs(OUT, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="mocha-sfondi-", dir=os.environ.get("MOCHA_TMP"))
    for n in nomi:
        titolo, pos = STILI[n]
        if anteprima:
            img = render(n, 960, 540)
            dest = os.path.join(tmp, n + ".png"); img.save(dest)
            print(dest); continue
        big = os.path.join(tmp, n + "-2x.png")
        render(n, W * SS, H * SS).save(big)
        base = os.path.join(OUT, "Mocha OS - %s.jpg" % titolo)
        # riduzione di qualita': Lanczos in luce lineare, poi un filo di nitidezza
        subprocess.run(["magick", big, "-colorspace", "RGB", "-filter", "Lanczos", "-resize", "%dx%d" % (W, H),
                        "-colorspace", "sRGB", "-unsharp", "0x0.6+0.4+0", "-quality", "95",
                        "-sampling-factor", "4:4:4", base], check=True)
        os.remove(big)
        marchio(base, os.path.join(OUT, "Mocha OS - %s (logo).jpg" % titolo), pos)
        print("fatto:", titolo)


if __name__ == "__main__":
    main()
