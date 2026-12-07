// The status lights, on two small screens either side of the radar (tile PredHD_lt, cockpit.luau),
// in place of the game's grid of lights at the top of the screen. Each light keeps its own place,
// dark while it's out, in the game's own icons: on the left screen the combat ones (the lock
// warning, the missile warning, blind fire, smart targeting, match speed), on the right one the
// devices (the ECM, the cloak, the spectral shields, each with its charge as a bar under it) and
// reverse thrust. The tile's texture coordinates are fractions of the glass, below 0 or above 1
// over the frame, and 2 more across on the right screen (design.py).
// parameters.x: the lights lit this frame, a bit each in HudLight's order: match speed, blind
//   fire, smart targeting, lock, missile, ECM, cloak, spectral shields, reverse thrust.
// parameters.y: the devices the ship carries: 1 the ECM, 2 the cloak, 4 the spectral shields.
// parameters.z: their charges, each from 0 to 255: the ECM's, plus 256 times the cloak's, plus
//   65536 times the spectral shields'.

#include "predhd_atlas.glsl"
#include "predhd_draw.glsl"

// The glass in the units it's laid out in, and the cells of its grid: two across, three down on
// the left screen, two down on the right one.
const vec2 lightsGlass = vec2(100.0, 126.0);

// A light's icon centred at `centre` of the glass, `scale` glass units to a game pixel: lit in its
// own colours, or dark and grey while it's out, darker still on a ship without the device.
vec4 lightsIcon(int shape, vec2 centre, float scale, float shade, bool on, vec2 q, vec2 fwq) {
    int id = predHdHud(shape);
    if (id < 0) return vec4(0.0);
    ivec4 rect = predHdShapeRect[id];
    vec4 c = predHdPiece(rect, -0.5 * vec2(rect.zw), false, (q - centre) / scale, fwq / scale);
    if (!on) c.rgb = vec3(dot(c.rgb, vec3(0.3, 0.59, 0.11))) * shade;
    return c;
}

// The faint frame of the grid's cell from `corner`, `size`.
vec4 lightsCell(vec2 corner, vec2 size, bool on, vec2 q) {
    vec2 d = min(q - corner, corner + size - q);
    if (min(d.x, d.y) < 0.0) return vec4(0.0);
    if (min(d.x, d.y) < 1.2) return vec4(vec3(on ? 0.05 : 0.02), 1.0);
    return vec4(0.0);
}

void surface(inout Surface s, vec4 parameters, float time) {
    bool right = s.uv.x > 1.5;
    if (right) s.uv.x -= 2.0;
    vec2 q = s.uv * lightsGlass;
    vec2 fwq = fwidth(q);
    if (predHdBezel(s, predHdBezelLeft)) return;

    int lit = int(round(max(parameters.x, 0.0)));
    int carried = int(round(max(parameters.y, 0.0)));
    int charges = int(round(max(parameters.z, 0.0)));
    vec4 shown = vec4(0.0);
    if (!right) {
        // The warnings on the top row, then blind fire and smart targeting, then match speed.
        int shapes[5] = int[5](0xC3, 0xC4, 0xCB, 0xC5, 0xCC);
        int bits[5] = int[5](3, 4, 1, 2, 0);
        vec2 cell = lightsGlass / vec2(2.0, 3.0);
        for (int i = 0; i < 5; i++) {
            bool on = ((lit >> bits[i]) & 1) == 1;
            vec2 corner = cell * vec2(float(i % 2), float(i / 2));
            predHdOver(shown, lightsIcon(shapes[i], corner + cell * 0.5, 1.0, 0.16, on, q, fwq));
            predHdOver(shown, lightsCell(corner, cell, on, q));
        }
    } else {
        // The three devices, each with its charge's bar under it, then reverse thrust.
        int shapes[4] = int[4](0xC6, 0xC7, 0xCA, 0xC8);
        int bits[4] = int[4](5, 6, 7, 8);
        vec2 cell = lightsGlass / vec2(2.0, 2.0);
        for (int i = 0; i < 4; i++) {
            bool on = ((lit >> bits[i]) & 1) == 1;
            bool has = i == 3 || ((carried >> i) & 1) == 1;
            vec2 corner = cell * vec2(float(i % 2), float(i / 2));
            predHdOver(shown, lightsIcon(shapes[i], corner + vec2(cell.x * 0.5, 27.0), 1.0, has ? 0.16 : 0.05, on, q, fwq));
            predHdOver(shown, lightsCell(corner, cell, on, q));
            if (i < 3 && has) {
                float charge = float((charges >> (8 * i)) & 255) / 255.0;
                vec2 b = (q - corner - vec2(8.0, 50.0)) / vec2(cell.x - 16.0, 6.0);
                if (b.x >= 0.0 && b.x <= 1.0 && b.y >= 0.0 && b.y <= 1.0) {
                    vec3 bar = b.x <= charge ? vec3(0.25, 0.75, 1.0) : vec3(0.03, 0.06, 0.08);
                    predHdOver(shown, vec4(bar, 1.0));
                }
            }
        }
    }
    vec3 light = predHdGlassLight(shown, predHdGlassBack(q, vec3(0.002, 0.003, 0.004)), s.uv.y, 0.0, time);
    predHdEmit(s, light);
}
