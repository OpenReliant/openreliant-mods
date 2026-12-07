// The comms screen under the frame's top left corner (tile PredHD_cm, cockpit.luau). The game's
// radio window, with the speaker's face film, name and emblem, and its comms window, the radio's
// menu, are drawn into panel 1 by cockpit.luau, and shown here on the glass itself, so they tilt
// and move with the cockpit. The radio's red grid is left out (the radio_frame part is hidden):
// while the radio alone is up, its face film fills the glass, with the speaker's name over it.
// While neither window is up, the glass shows COMMS over a faint noise.
// parameters: w is -1 while the comms window is up, -2 while only the radio window is, 0 otherwise.

#include "predhd_panel_atlas.glsl"
#include "predhd_draw.glsl"

// The glass in the units this screen is laid out in: 6 by 5, as the face films.
const vec2 commsGlass = vec2(300.0, 250.0);
// The windows' frame in panel 1: 141 by 136 of the game's pixels, 3.5 times (cockpit.luau's
// comms_scale), from the panel's top left, as a share of the panel's 512 pixels.
const vec2 commsInPanel = vec2(141.0, 136.0) * 3.5 / 512.0;
// Where the windows show on the glass, in its units: as tall as the glass less a margin, as wide
// as their shape makes them, in the middle.
const float commsMargin = 7.5;
const vec2 commsOnGlass = vec2((commsGlass.y - 2.0 * commsMargin) * 141.0 / 136.0, commsGlass.y - 2.0 * commsMargin);
const vec2 commsCorner = (commsGlass - commsOnGlass) * 0.5;
// The face film in panel 1: 120 by 100 of the game's pixels, 3.5 times, from (49.5, 66), as a
// share of the panel. It has the glass's shape, so it fills it.
const vec2 filmCorner = vec2(49.5, 66.0) / 512.0;
const vec2 filmSize = vec2(120.0, 100.0) * 3.5 / 512.0;

void surface(inout Surface s, vec4 parameters, float time) {
    vec2 q = s.uv * commsGlass;
    vec2 fwq = fwidth(q);
    // Sampled before any branch, where every pixel of a quad reaches it, as its filtering needs.
    bool film = parameters.w < -1.5;
    vec2 inWindow = film ? s.uv : (q - commsCorner) / commsOnGlass;
    vec2 at = film ? filmCorner + s.uv * filmSize : inWindow * commsInPanel;
    vec4 panel = surfacePanel(1, at);
    if (predHdBezel(s, predHdBezelComms)) return;
    vec3 tint = vec3(0.001, 0.003, 0.0035);
    vec4 shown = vec4(0.0);
    if (parameters.w >= 0.0) {
        // COMMS, dim, over a slow noise.
        tint = vec3(0.0015, 0.004, 0.0045);
        shown = predHdWords(ivec4(14, 26, 24, 24), ivec4(30, 0, 0, 0), vec2(96.0, 108.0), 2.0, q, fwq) * 0.35;
        float n = predHdNoise(floor(q.x / 3.0) * 7.0 + floor(q.y / 3.0) * 131.0 + floor(time * 12.0));
        tint += vec3(0.004) * n;
    }
    vec3 light = predHdGlassLight(shown, predHdGlassBack(q, tint), s.uv.y, 0.0, time);
    // The windows, as the display drew them: encoded and weighted by their alpha, laid over the
    // glass's light in linear light, as the screens mix their light.
    if (all(greaterThanEqual(inWindow, vec2(0.0))) && all(lessThanEqual(inWindow, vec2(1.0)))) {
        vec3 drawn = frame.settings.w > 0.0 ? decoded(panel.rgb) : panel.rgb;
        light = light * (1.0 - panel.a) + drawn;
    }
    predHdEmit(s, light);
}
