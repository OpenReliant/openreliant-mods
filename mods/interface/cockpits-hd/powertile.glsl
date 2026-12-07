// The power screen in the middle of the console, under the radar, in every cockpit but the
// Predator's, whose console texture has its own (powerscreen.glsl): tile PredHD_pw, cockpit.luau.
// Its texture is the frame's picture (bezel.py), drawn round the glass; the tile's texture
// coordinates are fractions of the glass, below 0 or above 1 over the frame (design.py).
// parameters: as powerscreen.glsl's.

#include "predhd_power.glsl"

// Where the glass lies on the frame's picture: left, top, right, bottom.
const vec4 powerGlass = vec4(0.07, 0.11, 0.93, 0.89);

void surface(inout Surface s, vec4 parameters, float time) {
    vec2 t = powerGlass.xy + s.uv * (powerGlass.zw - powerGlass.xy);
    // Sampled before the branch, where every pixel of a quad reaches it, as its derivatives need.
    vec3 frameColor = surfaceTexture(clamp(t, vec2(0.002), vec2(0.998))).rgb;
    if (s.uv.x < 0.0 || s.uv.x > 1.0 || s.uv.y < 0.0 || s.uv.y > 1.0) {
        s.color = frameColor;
        s.alpha = 1.0;
        return;
    }
    vec3 light = predHdPower(s.uv, vec2(190.0, 166.0), parameters, time);
    s.color = light;
    s.glow = light;
    s.sunlight = vec3(0.0);
    s.alpha = 1.0;
}
