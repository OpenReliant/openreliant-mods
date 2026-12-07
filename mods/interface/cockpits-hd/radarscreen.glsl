// The radar screen at the middle of the console (tiles PredHD_r01 to PredHD_r18, cockpit.luau): the
// game's radar drawn as the display draws it, from its own art. The glass is cut into 18 columns,
// one tile each, and each column draws the contacts that reach into it: a contact's line runs
// straight up or down from its dot, so it stays in its column.
// parameters: up to four contacts, one to each number, 22 bits each from the lowest:
//   bits 0 to 2: how it shows, 0 for none, 1 other, 2 hostile, 3 the radio's speaker, 4 the target,
//     5 the nav point;
//   bits 3 to 7: its dot across, from 8 left of the column's left edge, in the game's pixels;
//   bits 8 to 14: its dot down the screen from the radar's middle, plus 64;
//   bits 15 to 21: how far it stands below the rings' plane, plus 64.
// Above the 22 bits, parameters.x and parameters.y hold the rings' shape, from 0 (one ring) to 10
// (three), as x's two bits plus four times y's.

#include "predhd_radar_atlas.glsl"
#include "predhd_draw.glsl"

const float radarColumns = 18.0;
// The radar's middle on the glass, and how many glass units a game pixel takes.
const vec2 radarMiddle = vec2(220.0, 125.0);
const float radarScale = 2.8;

// How much of the game pixel rectangle from `low` to `high` covers the point p.
float radarCover(vec2 low, vec2 high, vec2 p, vec2 fw) {
    vec2 inside = clamp(min(p - low, high - p) / max(fw, vec2(1e-3)) + 0.5, 0.0, 1.0);
    return inside.x * inside.y;
}

// One contact, drawn if it's on the side of the plane `above` asks for.
void radarContact(inout vec4 shown, int code, float left, bool above, vec2 p, vec2 fw) {
    int look = code & 7;
    if (look == 0) return;
    vec2 dot = vec2(left - 8.0 + float((code >> 3) & 31), float((code >> 8) & 127) - 64.0);
    float height = float((code >> 15) & 127) - 64.0;
    bool isAbove = look == 5 || height < 0.0;
    if (isAbove != above) return;
    if (look == 5) {
        // The nav point: a cross of four pixels round its dot.
        float c = radarCover(dot + vec2(0.0, -1.0), dot + vec2(1.0, 0.0), p, fw)
            + radarCover(dot + vec2(0.0, 1.0), dot + vec2(1.0, 2.0), p, fw)
            + radarCover(dot + vec2(-1.0, 0.0), dot + vec2(0.0, 1.0), p, fw)
            + radarCover(dot + vec2(1.0, 0.0), dot + vec2(2.0, 1.0), p, fw);
        predHdOver(shown, vec4(predHdRadarWhite, 1.0) * min(c, 1.0));
        return;
    }
    if (height != 0.0) {
        // The line a pixel right of the dot, to a pixel short of the plane.
        float toward = height > 0.0 ? -1.0 : 1.0;
        float end = dot.y - height - toward;
        vec2 low = vec2(dot.x + 1.0, min(dot.y, end));
        vec2 high = vec2(dot.x + 2.0, max(dot.y, end) + 1.0);
        predHdOver(shown, vec4(predHdRadarLine[look - 1], 1.0) * radarCover(low, high, p, fw));
    }
    int shape = look == 4 ? predHdHud(0x130) : predHdHud(0xE4 + look - 1);
    predHdOver(shown, predHdShape(shape, dot + vec2(2.0, 0.0), false, p, fw));
}

void surface(inout Surface s, vec4 parameters, float time) {
    vec2 q = s.uv * predHdGlassSize;
    vec2 fwq = fwidth(q);
    vec2 p = (q - radarMiddle) / radarScale;
    vec2 fw = fwq / radarScale;
    if (predHdBezel(s, predHdBezelRadar)) return;
    // The column's left edge, in whole game pixels from the radar's middle (cockpit.luau rounds it the same way).
    float column = floor(clamp(s.uv.x, 0.0, 0.9999) * radarColumns);
    float left = floor((column * predHdGlassSize.x / radarColumns - radarMiddle.x) / radarScale);

    ivec4 v = ivec4(round(max(parameters, vec4(0.0))));
    int rings = (v.x >> 22) + 4 * (v.y >> 22);
    ivec4 codes = v & 0x3FFFFF;

    vec4 shown = vec4(0.0);
    for (int i = 0; i < 4; i++) radarContact(shown, codes[i], left, false, p, fw);
    predHdOver(shown, predHdShape(predHdHud(0x161 + clamp(rings, 0, 10)), vec2(-66.0, -32.0), false, p, fw));
    for (int i = 0; i < 4; i++) radarContact(shown, codes[i], left, true, p, fw);

    vec3 light = predHdGlassLight(shown, predHdGlassBack(q, vec3(0.002, 0.004, 0.002)), s.uv.y, 0.0, time);
    predHdEmit(s, light);
}
