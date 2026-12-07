// The power screen on the Predator's console (cockpit.luau): three bars for the shares of power
// given to the shields, the weapons and the engines, with their percentages, drawn on the green
// screen of the cockpit texture Pred_cp01.
// parameters.x, .y, .z: the shields', weapons' and engines' shares, from 0 to 1.
// parameters.w: how damaged the ship's systems are, from 0 (sound) to 1, which makes the screen flicker.

#include "predhd_power.glsl"

// Where the screen's glass lies on the texture, in texture coordinates: left, top, right, bottom.
const vec4 predHdScreen = vec4(790.0, 794.0, 980.0, 960.0) / 1024.0;

void surface(inout Surface s, vec4 parameters, float time) {
    vec2 p = (s.uv - predHdScreen.xy) / (predHdScreen.zw - predHdScreen.xy);
    if (p.x < 0.0 || p.x > 1.0 || p.y < 0.0 || p.y > 1.0) return;
    vec3 light = predHdPower(p, (predHdScreen.zw - predHdScreen.xy) * 1024.0, parameters, time);
    s.color = light;
    s.glow = light;
    s.sunlight = vec3(0.0);
}
