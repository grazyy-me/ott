"""Draws original poster (500x750, with title) and backdrop (1280x720, no text) art for each demo title."""
import math, random, sys, os, io
import cairocffi as cairo
from PIL import Image, ImageFilter
from catalog import T

OUT = sys.argv[1]
os.makedirs(f'{OUT}/posters', exist_ok=True); os.makedirs(f'{OUT}/backdrops', exist_ok=True)

def hx(c, a=1.0):
    c = c.lstrip('#'); return (int(c[0:2], 16) / 255, int(c[2:4], 16) / 255, int(c[4:6], 16) / 255, a)

def mix(a, b, t):
    a, b = hx(a), hx(b); return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))

def sky(cx, w, h, top, bot, horizon):
    g = cairo.LinearGradient(0, 0, 0, h * horizon)
    g.add_color_stop_rgb(0, *hx(top)[:3]); g.add_color_stop_rgb(1, *hx(bot)[:3])
    cx.set_source(g); cx.rectangle(0, 0, w, h); cx.fill()

def glow(cx, x, y, r, col, a=0.6):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *hx(col, a)); g.add_color_stop_rgba(1, *hx(col, 0))
    cx.set_source(g); cx.arc(x, y, r, 0, 2 * math.pi); cx.fill()

def ridge(cx, w, h, base, amp, col, rnd, rough=6, alpha=1.0):
    cx.move_to(0, h); x = 0; pts = []
    n = rough
    ys = [base - rnd.random() * amp for _ in range(n + 1)]
    cx.line_to(0, ys[0])
    for i in range(1, n + 1):
        cx.curve_to(w * (i - .5) / n, ys[i - 1], w * (i - .5) / n, ys[i], w * i / n, ys[i])
    cx.line_to(w, h); cx.close_path(); cx.set_source_rgba(*hx(col, alpha)); cx.fill()

def peaks(cx, w, h, base, amp, col, rnd, n=5, alpha=1.0, snow=None):
    xs = sorted(rnd.random() * w for _ in range(n)); cx.move_to(-20, h); cx.line_to(-20, base)
    tops = []
    for x in xs:
        y = base - amp * (0.5 + rnd.random() * .5); cx.line_to(x - amp * .15, base - amp * .2); cx.line_to(x, y); tops.append((x, y)); cx.line_to(x + amp * .2, base - amp * .25)
    cx.line_to(w + 20, base); cx.line_to(w + 20, h); cx.close_path(); cx.set_source_rgba(*hx(col, alpha)); cx.fill()
    if snow:
        for x, y in tops:
            cx.move_to(x, y); cx.line_to(x - amp * .08, y + amp * .14); cx.line_to(x + amp * .1, y + amp * .16); cx.close_path()
            cx.set_source_rgba(*hx(snow, .9)); cx.fill()

def skyline(cx, w, h, base, col, rnd, lit=None, tall=1.0):
    x = -10
    while x < w:
        bw = 20 + rnd.random() * w * .06; bh = (40 + rnd.random() * h * .3) * tall
        cx.rectangle(x, base - bh, bw, h); cx.set_source_rgba(*hx(col)); cx.fill()
        if lit:
            for wy in range(int(base - bh + 8), int(base), 12):
                for wx in range(int(x + 5), int(x + bw - 6), 9):
                    if rnd.random() < .28:
                        cx.rectangle(wx, wy, 4, 5); cx.set_source_rgba(*hx(lit, .55 + rnd.random() * .45)); cx.fill()
        x += bw + rnd.random() * 6

def draw_scene(cx, w, h, t, rnd):
    top, bot, acc, ground = t['pal']; m = t['motif']
    horizon = .68
    sky(cx, w, h, top, bot, horizon)
    s = min(w, h)
    if m in ('sun', 'fields', 'kites', 'hills'):
        glow(cx, w * .62, h * .5, s * .7, acc, .55)
        cx.set_source_rgba(*hx(acc, .95)); cx.arc(w * .62, h * .52, s * .16, 0, 2 * math.pi); cx.fill()
        ridge(cx, w, h, h * .66, h * .08, mix(ground, bot, .45) and ('#%02x%02x%02x' % tuple(int(v * 255) for v in mix(ground, bot, .45))), rnd, 5)
        ridge(cx, w, h, h * .74, h * .07, ground, rnd, 4)
        if m == 'kites':
            for i in range(5):
                kx, ky, ks = w * (.15 + rnd.random() * .7), h * (.12 + rnd.random() * .35), s * (.04 + rnd.random() * .04)
                cx.save(); cx.translate(kx, ky); cx.rotate(rnd.random() - .5)
                cx.move_to(0, -ks); cx.line_to(ks * .7, 0); cx.line_to(0, ks * 1.2); cx.line_to(-ks * .7, 0); cx.close_path()
                cx.set_source_rgba(*hx(['#ff5d73', '#ffd166', '#06d6a0', '#ffffff', '#ef476f'][i], .95)); cx.fill()
                cx.move_to(0, ks * 1.2); cx.curve_to(ks, ks * 3, -ks, ks * 4, ks * .5, h); cx.set_source_rgba(1, 1, 1, .35); cx.set_line_width(1); cx.stroke(); cx.restore()
        if m == 'fields':
            for i in range(40):
                y = h * .74 + i * h * .008
                cx.move_to(0, y); cx.line_to(w, y + rnd.random() * 4); cx.set_source_rgba(*hx(acc, .08)); cx.set_line_width(2); cx.stroke()
    elif m in ('moon',):
        glow(cx, w * .5, h * .3, s * .5, acc, .35)
        cx.set_source_rgba(*hx('#f4fbf7', .95)); cx.arc(w * .5, h * .3, s * .11, 0, 2 * math.pi); cx.fill()
        cx.rectangle(0, h * .62, w, h); cx.set_source_rgba(*hx(ground)); cx.fill()
        for i in range(30):
            y = h * .63 + i * i * .35
            cx.rectangle(w * .5 - s * (.02 + i * .006), y, s * (.04 + i * .012), 2); cx.set_source_rgba(*hx(acc, .45 - i * .012)); cx.fill()
        peaks(cx, w, h, h * .63, h * .12, '#000000', rnd, 6, .9)
        # dock
        cx.rectangle(w * .2, h * .8, w * .35, h * .02); cx.set_source_rgba(0, 0, 0, 1); cx.fill()
    elif m in ('rings', 'planet'):
        for i in range(220):
            cx.set_source_rgba(1, 1, 1, rnd.random() * .8); cx.arc(rnd.random() * w, rnd.random() * h, rnd.random() * 1.3, 0, 2 * math.pi); cx.fill()
        px, py, pr = w * .7, h * .45, s * .3
        glow(cx, px, py, pr * 1.6, acc, .35)
        g = cairo.RadialGradient(px - pr * .4, py - pr * .4, pr * .1, px, py, pr)
        g.add_color_stop_rgb(0, *mix(acc, '#ffffff', .3)); g.add_color_stop_rgb(1, *mix(bot, '#000000', .3))
        cx.set_source(g); cx.arc(px, py, pr, 0, 2 * math.pi); cx.fill()
        cx.save(); cx.translate(px, py); cx.scale(1, .28)
        for k in range(3):
            cx.arc(0, 0, pr * (1.35 + k * .18), 0, 2 * math.pi); cx.set_source_rgba(*hx(acc, .5 - k * .12)); cx.set_line_width(5 - k); cx.stroke()
        cx.restore()
        if m == 'rings':
            for k in range(6):
                cx.arc(w * .25, h * .95, s * (.1 + k * .12), math.pi, 2 * math.pi); cx.set_source_rgba(*hx(acc, .25)); cx.set_line_width(2); cx.stroke()
            cx.move_to(w * .25, h * .95); cx.line_to(w * .2, h); cx.line_to(w * .3, h); cx.close_path(); cx.set_source_rgba(0, 0, 0, 1); cx.fill()
            cx.arc(w * .25, h * .9, s * .07, math.pi, 2 * math.pi); cx.set_source_rgba(.85, .9, 1, 1); cx.fill()
    elif m in ('city', 'grid', 'stage', 'track'):
        glow(cx, w * .5, h * .62, s * .9, acc, .3)
        if m == 'grid' or m == 'track':
            hz = h * .58
            cx.rectangle(0, hz, w, h); cx.set_source_rgba(*hx(ground)); cx.fill()
            for i in range(-14, 15):
                cx.move_to(w / 2 + i * w * .02, hz); cx.line_to(w / 2 + i * w * .22, h); cx.set_source_rgba(*hx(acc, .55)); cx.set_line_width(1.5); cx.stroke()
            y = hz; d = 4
            while y < h:
                cx.move_to(0, y); cx.line_to(w, y); cx.set_source_rgba(*hx(acc, .5)); cx.stroke(); y += d; d *= 1.35
            if m == 'track':
                cx.move_to(w * .44, hz); cx.line_to(w * .1, h); cx.line_to(w * .9, h); cx.line_to(w * .56, hz); cx.close_path(); cx.set_source_rgba(.08, .08, .08, 1); cx.fill()
                for k in range(8):
                    yy = hz + (h - hz) * (k / 8) ** 1.6
                    cx.rectangle(w / 2 - 2 - k, yy, 4 + 2 * k, 6 + k * 3); cx.set_source_rgba(*hx(acc, 1)); cx.fill()
            else:
                cx.set_source_rgba(*hx(acc, .9)); cx.arc(w * .5, hz, s * .17, math.pi, 2 * math.pi); cx.fill()
                for k in range(6):
                    cx.rectangle(w * .3, hz - s * .03 * (k + 1) - k * 4, w * .4, s * .012); cx.set_source_rgba(*hx(bot, 1)); cx.fill()
        elif m == 'stage':
            for k in range(5):
                x0 = w * (.1 + k * .2)
                cx.move_to(x0, 0); cx.line_to(x0 - w * .12, h * .8); cx.line_to(x0 + w * .12, h * .8); cx.close_path()
                cx.set_source_rgba(*hx(acc, .16)); cx.fill()
            cx.rectangle(0, h * .78, w, h); cx.set_source_rgba(*hx(ground)); cx.fill()
            for k in range(7):
                fx = w * (.15 + k * .12); fh = h * (.18 + rnd.random() * .08)
                cx.arc(fx, h * .78 - fh, s * .025, 0, 2 * math.pi); cx.set_source_rgba(0, 0, 0, 1); cx.fill()
                cx.move_to(fx, h * .78 - fh); cx.line_to(fx + (rnd.random() - .5) * 40, h * .78); cx.set_line_width(s * .02); cx.stroke()
                cx.move_to(fx, h * .78 - fh * .8); cx.line_to(fx + (rnd.random() - .5) * 70, h * .78 - fh * (1.1 + rnd.random() * .3)); cx.set_line_width(s * .012); cx.stroke()
        else:
            skyline(cx, w, h, h * .78, mix(bot, '#000000', .55) and '#%02x%02x%02x' % tuple(int(v * 255) for v in mix(bot, '#000000', .55)), rnd, None, 1.3)
            skyline(cx, w, h, h * .86, ground, rnd, acc, 1.0)
            cx.rectangle(0, h * .86, w, h); cx.set_source_rgba(*hx(ground)); cx.fill()
    elif m in ('mountains',):
        glow(cx, w * .3, h * .2, s * .6, acc, .35)
        peaks(cx, w, h, h * .7, h * .45, '#7d93b0', rnd, 4, 1, '#ffffff')
        peaks(cx, w, h, h * .82, h * .28, '#4a5d78', rnd, 6, 1, '#dde6f2')
        cx.rectangle(0, h * .86, w, h); cx.set_source_rgba(*hx(ground)); cx.fill()
    elif m in ('waves',):
        glow(cx, w * .5, h * .4, s * .6, acc, .4)
        for k in range(14):
            y = h * .55 + k * h * .035
            cx.move_to(0, y)
            for x in range(0, w + 40, 40):
                cx.line_to(x, y + math.sin(x * .02 + k) * (4 + k))
            cx.line_to(w, h); cx.line_to(0, h); cx.close_path()
            c = mix(bot, ground, k / 14); cx.set_source_rgba(*c, .85); cx.fill()
        if t['title'].startswith('Glass'):
            cx.move_to(w * .55, h * .58); cx.line_to(w * .75, h * .58); cx.line_to(w * .7, h * .62); cx.line_to(w * .58, h * .62); cx.close_path(); cx.set_source_rgba(0, 0, 0, .9); cx.fill()
            cx.rectangle(w * .64, h * .45, 3, h * .13); cx.fill()
    elif m in ('rain',):
        skyline(cx, w, h, h * .8, '#0b1622', rnd, acc, 1.1)
        glow(cx, w * .5, h * .75, s * .5, acc, .3)
        for i in range(500):
            x, y = rnd.random() * w, rnd.random() * h
            cx.move_to(x, y); cx.line_to(x - 3, y + 14); cx.set_source_rgba(.8, .9, 1, .25); cx.set_line_width(1); cx.stroke()
        cx.rectangle(0, h * .8, w, h); cx.set_source_rgba(*hx(ground)); cx.fill()
        for i in range(25):
            cx.rectangle(rnd.random() * w, h * .82 + rnd.random() * h * .18, rnd.random() * 60, 2); cx.set_source_rgba(*hx(acc, .4)); cx.fill()
    elif m in ('temple',):
        glow(cx, w * .5, h * .55, s * .8, acc, .45)
        cx.set_source_rgba(*hx(acc, .9)); cx.arc(w * .5, h * .6, s * .13, 0, 2 * math.pi); cx.fill()
        base = h * .72; col = ground
        def tower(x, tw, th):
            levels = 6
            for k in range(levels):
                lw = tw * (1 - k / levels * .8); lh = th / levels
                cx.rectangle(x - lw / 2, base - (k + 1) * lh, lw, lh + 1)
            cx.move_to(x - tw * .1, base - th); cx.line_to(x, base - th * 1.12); cx.line_to(x + tw * .1, base - th); cx.close_path()
            cx.set_source_rgba(*hx(col)); cx.fill()
        tower(w * .5, s * .32, h * .36); tower(w * .2, s * .2, h * .24); tower(w * .8, s * .2, h * .22)
        cx.rectangle(0, base, w, h); cx.set_source_rgba(*hx(col)); cx.fill()
        for k in range(8):
            cx.rectangle(0, base + k * h * .03, w, 2); cx.set_source_rgba(*hx(acc, .18)); cx.fill()
    elif m in ('forest',):
        glow(cx, w * .5, h * .35, s * .6, acc, .3)
        for layer in range(4):
            col = mix(bot, ground, layer / 3)
            for i in range(26):
                x = rnd.random() * w; th = h * (.3 + layer * .12 + rnd.random() * .1); base = h * (.75 + layer * .07)
                cx.move_to(x, base - th); cx.line_to(x - th * .18, base); cx.line_to(x + th * .18, base); cx.close_path()
                cx.set_source_rgba(*col, 1); cx.fill()
        cx.rectangle(0, h * .94, w, h); cx.set_source_rgba(*hx(ground)); cx.fill()
    elif m in ('ships',):
        glow(cx, w * .5, h * .58, s * .7, acc, .5)
        cx.set_source_rgba(*hx(acc, .9)); cx.arc(w * .5, h * .62, s * .12, math.pi, 2 * math.pi); cx.fill()
        cx.rectangle(0, h * .62, w, h); cx.set_source_rgba(*hx(ground)); cx.fill()
        for k in range(10):
            cx.rectangle(w * .5 - s * (.12 - k * .01), h * .63 + k * 7, s * (.24 - k * .02), 2); cx.set_source_rgba(*hx(acc, .5)); cx.fill()
        for (sx, sc) in ((.25, 1), (.72, .7)):
            x0, y0, k = w * sx, h * .61, s * .25 * sc
            cx.move_to(x0 - k * .5, y0 - k * .1); cx.line_to(x0 + k * .5, y0 - k * .1); cx.line_to(x0 + k * .4, y0); cx.line_to(x0 - k * .4, y0); cx.close_path()
            for mx in (-.2, .1):
                cx.rectangle(x0 + k * mx, y0 - k * .9, 3, k * .8)
                cx.move_to(x0 + k * mx + 3, y0 - k * .85); cx.line_to(x0 + k * (mx + .25), y0 - k * .5); cx.line_to(x0 + k * mx + 3, y0 - k * .2); cx.close_path()
            cx.set_source_rgba(*hx('#0d0603')); cx.fill()
    elif m in ('flames',):
        glow(cx, w * .5, h * .8, s * .8, acc, .5)
        for i in range(60):
            x = w * (.2 + rnd.random() * .6); fh = h * (.15 + rnd.random() * .35); fw = s * (.03 + rnd.random() * .05)
            cx.move_to(x - fw, h * .82); cx.curve_to(x - fw, h * .82 - fh * .5, x + fw * .4, h * .82 - fh * .6, x, h * .82 - fh)
            cx.curve_to(x + fw * .4, h * .82 - fh * .5, x + fw, h * .82 - fh * .3, x + fw, h * .82); cx.close_path()
            cx.set_source_rgba(*hx(rnd.choice([acc, '#ff7a2a', '#ffb347', '#ffe9a6']), .25)); cx.fill()
        cx.rectangle(0, h * .82, w, h); cx.set_source_rgba(*hx(ground)); cx.fill()
        cx.rectangle(w * .3, h * .82, w * .4, h * .02); cx.set_source_rgba(.2, .2, .22, 1); cx.fill()
    elif m in ('tent',):
        ridge(cx, w, h, h * .7, h * .06, '#a9c99a', rnd, 4)
        cx.rectangle(0, h * .76, w, h); cx.set_source_rgba(*hx('#7fae6e')); cx.fill()
        x0, y0, tw, th = w * .5, h * .78, s * .7, h * .38
        cx.move_to(x0 - tw / 2, y0); cx.line_to(x0 - tw * .35, y0 - th * .6); cx.line_to(x0, y0 - th); cx.line_to(x0 + tw * .35, y0 - th * .6); cx.line_to(x0 + tw / 2, y0); cx.close_path()
        cx.set_source_rgba(1, 1, 1, 1); cx.fill()
        for k in range(-3, 4):
            cx.move_to(x0 + k * tw * .07, y0); cx.line_to(x0, y0 - th); cx.line_to(x0 + (k + .5) * tw * .07, y0); cx.close_path(); cx.set_source_rgba(*hx(acc, .55)); cx.fill()
        cx.rectangle(x0 - tw * .06, y0 - th * .25, tw * .12, th * .25); cx.set_source_rgba(.25, .12, .1, 1); cx.fill()
    else:
        glow(cx, w * .5, h * .5, s * .6, acc, .5)

def finish(cx, w, h, rnd):
    # film grain + vignette
    g = cairo.RadialGradient(w / 2, h / 2, min(w, h) * .3, w / 2, h / 2, max(w, h) * .75)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .55)
    cx.set_source(g); cx.rectangle(0, 0, w, h); cx.fill()

def fit_text(cx, text, maxw, size, font):
    cx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    while size > 18:
        cx.set_font_size(size); ext = cx.text_extents(text)
        if ext[2] <= maxw: return size, ext
        size -= 2
    cx.set_font_size(size); return size, cx.text_extents(text)

def wrap(title):
    words = title.upper().split()
    if len(title) <= 12 or len(words) == 1: return [title.upper()]
    best = None
    for i in range(1, len(words)):
        a, b = ' '.join(words[:i]), ' '.join(words[i:]); score = max(len(a), len(b))
        if best is None or score < best[0]: best = (score, [a, b])
    return best[1]

def save(surf, path, w, h, q):
    buf = io.BytesIO(); surf.write_to_png(buf); buf.seek(0)
    im = Image.open(buf).convert('RGB')
    noise = Image.effect_noise((w, h), 18).convert('RGB')
    im = Image.blend(im, noise, .045)
    im.save(path, quality=q, optimize=False, progressive=True)

for i, t in enumerate(T):
    slug = t['slug']
    # backdrop
    w, h = 1280, 720; rnd = random.Random(i * 7 + 1)
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h); cx = cairo.Context(s)
    draw_scene(cx, w, h, t, rnd); finish(cx, w, h, rnd)
    save(s, f'{OUT}/backdrops/{slug}.jpg', w, h, 80)
    # poster
    w, h = 500, 750; rnd = random.Random(i * 7 + 1)
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h); cx = cairo.Context(s)
    cx.save(); cx.translate(0, -h * .08); draw_scene(cx, w, h * 1.08, t, rnd); cx.restore(); finish(cx, w, h, rnd)
    g = cairo.LinearGradient(0, h * .55, 0, h); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .85)
    cx.set_source(g); cx.rectangle(0, 0, w, h); cx.fill()
    lines = wrap(t['title']); y = h - 70 - (len(lines) - 1) * 0
    font = 'Anton' if t['type'] != 'reality' else 'Archivo Black'
    sizes = [fit_text(cx, ln, w - 60, 96, font) for ln in lines]
    size = min(sz for sz, _ in sizes); cx.set_font_size(size)
    lh = size * 1.02; y0 = h - 72 - lh * (len(lines) - 1)
    cx.select_font_face('Montserrat', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cx.set_font_size(13)
    tag = 'S T R E A M L Y   O R I G I N A L' if t['type'] != 'movie' else 'S T R E A M L Y   F I L M'
    e = cx.text_extents(tag); cx.move_to((w - e[2]) / 2, y0 - size - 14); cx.set_source_rgba(*hx(t['pal'][2], .95)); cx.show_text(tag)
    cx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); cx.set_font_size(size)
    for k, ln in enumerate(lines):
        e = cx.text_extents(ln); cx.move_to((w - e[2]) / 2 - e[0], y0 + k * lh)
        cx.set_source_rgba(1, 1, 1, 1); cx.show_text(ln)
    cx.select_font_face('Montserrat', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); cx.set_font_size(15)
    e = cx.text_extents(t['tagline']);
    if e[2] > w - 40: cx.set_font_size(15 * (w - 40) / e[2]); e = cx.text_extents(t['tagline'])
    cx.move_to((w - e[2]) / 2, h - 34); cx.set_source_rgba(1, 1, 1, .8); cx.show_text(t['tagline'])
    save(s, f'{OUT}/posters/{slug}.jpg', w, h, 82)
print('ok', len(T))
