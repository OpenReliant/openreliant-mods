// What the side screens' tiles share (leftscreen.glsl, rightscreen.glsl, righttext.glsl): drawing
// the game's HUD art from the atlas each tile's texture holds (predhd_atlas.glsl, included first),
// the game's font, and the glass. Include predhd_atlas.glsl before this file.
//
// The atlas is read from the tile's own texture with the surface functions' texture helpers
// (`surfaceTexel`, `surfaceTexture`, `surfaceTextureSize`).

// The glass's size in the units the screens are laid out in.
const vec2 predHdGlassSize = vec2(440.0, 250.0);

// The atlas texel at `at`, in linear light where the frame lights in it: the screens mix their
// light there, and `predHdEmit` encodes it again.
vec3 predHdAtlas(ivec2 at) {
    vec3 c = surfaceTexel(at).rgb;
    return frame.settings.w > 0.0 ? decoded(c) : c;
}

// A texel of the atlas within `rect`, `t` from its top left corner, premultiplied by its alpha,
// and clear outside the rectangle. `mirror` reads it flipped left for right. The atlas is opaque,
// its clear parts black (screens.py), so black reads as clear.
vec4 predHdTexel(ivec4 rect, ivec2 t, bool mirror) {
    if (t.x < 0 || t.y < 0 || t.x >= rect.z || t.y >= rect.w) return vec4(0.0);
    if (mirror) t.x = rect.z - 1 - t.x;
    vec3 c = predHdAtlas(rect.xy + t);
    return vec4(c, smoothstep(0.01, 0.05, max(c.r, max(c.g, c.b))));
}

// The atlas rectangle `rect` drawn with its top left corner at `corner`, at the point p, both in
// the game's pixels; fw is how many of them a pixel of the window spans. Pixels stay sharp when
// they are drawn large and blend at their edges, so they don't shimmer as the cockpit moves.
vec4 predHdPiece(ivec4 rect, vec2 corner, bool mirror, vec2 p, vec2 fw) {
    vec2 local = p - corner;
    if (local.x < -1.0 || local.y < -1.0 || local.x > float(rect.z) + 1.0 || local.y > float(rect.w) + 1.0) return vec4(0.0);
    vec2 c = local - 0.5;
    ivec2 t = ivec2(floor(c));
    vec2 f = clamp((fract(c) - 0.5) / max(fw, vec2(1e-3)) + 0.5, 0.0, 1.0);
    vec4 top = mix(predHdTexel(rect, t, mirror), predHdTexel(rect, t + ivec2(1, 0), mirror), f.x);
    vec4 bottom = mix(predHdTexel(rect, t + ivec2(0, 1), mirror), predHdTexel(rect, t + ivec2(1, 1), mirror), f.x);
    return mix(top, bottom, f.y);
}

// Shape `id` (predHdHud, predHdSchematic) drawn at the point `at`, as the game draws it there.
vec4 predHdShape(int id, vec2 at, bool mirror, vec2 p, vec2 fw) {
    if (id < 0 || id >= predHdShapeCount) return vec4(0.0);
    return predHdPiece(predHdShapeRect[id], at + vec2(predHdShapeOrigin[id]), mirror, p, fw);
}

// `src` over `dst`, both premultiplied.
void predHdOver(inout vec4 dst, vec4 src) {
    dst = src + dst * (1.0 - src.a);
}

// The shape a ring's arc draws for a level: the game's `base - level`, its arcs' five shapes each.
// Level 4 is the full arc; the game's level 5 lands on the next arc's smallest shape, so it draws
// the full arc here too. Level 0 draws nothing.
int predHdArc(int base, int level) {
    if (level <= 0) return -1;
    return predHdHud(base - min(level, 4));
}

// Glyph `code` of the font (predHdGlyph) with its top left corner at `corner`.
vec4 predHdGlyphAt(int code, vec2 corner, vec2 p, vec2 fw) {
    ivec3 g = predHdGlyph[code];
    if (g.z <= 0) return vec4(0.0);
    return predHdPiece(ivec4(g.x, g.y, g.z, int(predHdFontHeight)), corner, false, p, fw);
}

// Character i, from 0 to 15, of a line sent as four numbers, four characters to each, six bits
// each from the lowest: its glyph code, or 0 past the line's end.
int predHdCode(vec4 line, int i) {
    int v = int(round(max(line[i / 4], 0.0)));
    return (v >> (6 * (i % 4))) & 63;
}

// The line `line` (predHdCode) in the game's font, its top left corner at `corner` on the glass and
// `scale` glass units to the game's pixel, at the glass point q; q's span is fwq. A line wider than
// `width` is drawn smaller to fit, centred on the same height.
vec4 predHdLine(vec4 line, vec2 corner, float scale, float width, vec2 q, vec2 fwq) {
    float wide = 0.0;
    for (int i = 0; i < 16; i++) {
        int code = predHdCode(line, i);
        if (code == 0) break;
        wide += float(predHdGlyph[code].z);
    }
    if (wide <= 0.0) return vec4(0.0);
    float drawn = min(scale, width / wide);
    corner.y += predHdFontHeight * 0.5 * (scale - drawn);
    vec2 p = (q - corner) / drawn;
    vec2 fw = fwq / drawn;
    if (p.y < -1.0 || p.y > predHdFontHeight + 1.0 || p.x < -1.0 || p.x > wide + 1.0) return vec4(0.0);
    vec4 light = vec4(0.0);
    float x = 0.0;
    for (int i = 0; i < 16; i++) {
        int code = predHdCode(line, i);
        if (code == 0) break;
        float w = float(predHdGlyph[code].z);
        if (p.x > x - 1.0 && p.x < x + w + 1.0) predHdOver(light, predHdGlyphAt(code, vec2(x, 0.0), p, fw));
        x += w;
    }
    return light;
}

// A short line given as up to eight glyph codes, for the shaders' own words.
vec4 predHdWords(ivec4 a, ivec4 b, vec2 corner, float scale, vec2 q, vec2 fwq) {
    vec2 p = (q - corner) / scale;
    vec2 fw = fwq / scale;
    if (p.y < -1.0 || p.y > predHdFontHeight + 1.0 || p.x < -1.0) return vec4(0.0);
    vec4 light = vec4(0.0);
    float x = 0.0;
    for (int i = 0; i < 8; i++) {
        int code = i < 4 ? a[i] : b[i - 4];
        if (code == 0) break;
        float w = float(predHdGlyph[code].z);
        if (p.x > x - 1.0 && p.x < x + w + 1.0) predHdOver(light, predHdGlyphAt(code, vec2(x, 0.0), p, fw));
        x += w;
    }
    return light;
}

// The glyph codes of a whole number from 0 to 999, then `last` (0 for none).
ivec4 predHdDigits(float value, int last) {
    int n = int(clamp(floor(value + 0.5), 0.0, 999.0));
    if (n >= 100) return ivec4(2 + n / 100, 2 + (n / 10) % 10, 2 + n % 10, last);
    if (n >= 10) return ivec4(2 + n / 10, 2 + n % 10, last, 0);
    return ivec4(2 + n, last, 0, 0);
}

float predHdNoise(float x) {
    return fract(sin(x * 12.9898) * 43758.5453);
}

// The dark glass at the glass point q, with a faint grid, tinted.
vec3 predHdGlassBack(vec2 q, vec3 tint) {
    vec2 grid = abs(fract(q / 25.0) - 0.5);
    return max(grid.x, grid.y) > 0.46 ? tint * 2.0 : tint;
}

// The glass's light: what the screen shows over its glass, with rolling scan lines and a flicker
// that grows with `damage`, from 0 to 1. y runs down the glass from 0 to 1.
vec3 predHdGlassLight(vec4 shown, vec3 back, float y, float damage, float time) {
    vec3 light = shown.rgb + back * (1.0 - shown.a);
    light *= 0.85 + 0.15 * sin(y * 90.0 - time * 6.0);
    float flick = predHdNoise(floor(time * 20.0));
    if (damage > 0.0 && flick < damage * 0.5) light *= 0.25 + 0.5 * predHdNoise(floor(time * 37.0));
    return light;
}

// Where the glass lies on the frames' pictures (bezel.py): left, top, right, bottom.
const vec4 predHdGlassOnBezel = vec4(0.07, 0.11, 0.93, 0.89);

// Draws the frame `bezel` (an atlas shape) where the tile's point is on it, as a lit surface, and
// says whether it was: a tile's texture coordinates are fractions of the glass, below 0 or above 1
// over the frame (design.py). Call it first, from every pixel, as it takes derivatives.
bool predHdBezel(inout Surface s, int bezel) {
    ivec4 rect = predHdShapeRect[bezel];
    vec2 size = vec2(surfaceTextureSize());
    vec2 t = predHdGlassOnBezel.xy + s.uv * (predHdGlassOnBezel.zw - predHdGlassOnBezel.xy);
    vec2 at = (vec2(rect.xy) + clamp(t, vec2(0.002), vec2(0.998)) * vec2(rect.zw)) / size;
    // Sampled before the branch, where every pixel of a quad reaches it, as its derivatives need.
    vec3 c = surfaceTexture(at).rgb;
    if (s.uv.x >= 0.0 && s.uv.x <= 1.0 && s.uv.y >= 0.0 && s.uv.y <= 1.0) return false;
    s.color = c;
    s.alpha = 1.0;
    return true;
}

// Sets the surface to give off `light`, read from the atlas as the texture's own colours are, and
// to take no other light.
void predHdEmit(inout Surface s, vec3 light) {
    vec3 c = frame.settings.w > 0.0 ? encoded(light) : light;
    s.color = c;
    s.glow = c;
    s.sunlight = vec3(0.0);
    s.alpha = 1.0;
}
