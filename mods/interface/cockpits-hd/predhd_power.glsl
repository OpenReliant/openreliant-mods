// The power screen's picture, shared by the Predator console's screen (powerscreen.glsl) and the
// other cockpits' power screen (powertile.glsl): three bars for the shares of power given to the
// shields, the weapons and the engines, with their percentages.
// p: the point on the glass, from 0 to 1 each way. size: the glass's size in units in which the
// font's pixels are square, 190 by 166 on the Predator's console.
// parameters.x, .y, .z: the shares, from 0 to 1. parameters.w: the damage, from 0 to 1.

#include "predhd_font.glsl"

vec3 predHdPower(vec2 p, vec2 size, vec4 parameters, float time) {
    vec3 shares = clamp(parameters.xyz, 0.0, 1.0);
    vec3 colors[3] = vec3[3](vec3(0.25, 0.65, 1.0), vec3(1.0, 0.35, 0.15), vec3(0.35, 1.0, 0.35));
    ivec4 letters[3] = ivec4[3](ivec4(83, 0, 0, 0), ivec4(87, 0, 0, 0), ivec4(69, 0, 0, 0));

    // The dark glass, with a faint grid.
    vec3 light = vec3(0.01, 0.04, 0.02);
    vec2 grid = abs(fract(p * vec2(6.0, 5.0)) - 0.5);
    if (max(grid.x, grid.y) > 0.47) light += vec3(0.0, 0.05, 0.02);

    // Three columns: a letter at the top, a bar of ten segments, and the percentage under it, laid
    // out in units of `size` so that the font's pixels stay square.
    int column = min(int(floor(p.x * 3.0)), 2);
    float width = size.x / 3.0;
    vec2 q = vec2(fract(p.x * 3.0) * width, p.y * size.y);
    vec3 color = colors[column];
    float share = column == 0 ? shares.x : (column == 1 ? shares.y : shares.z);

    // The letter: S, W, E.
    if (predHdText(letters[column], q, vec2(width * 0.5, 14.0), 16.0)) light = color;

    // The bar, filling from the bottom.
    float top = size.y * 0.25;
    float bottom = size.y * 0.77;
    if (q.x > width * 0.24 && q.x < width * 0.76 && q.y > top && q.y < bottom) {
        float up = (bottom - q.y) / (bottom - top);
        bool gap = fract(up * 10.0) < 0.14;
        if (up <= share && !gap) light = color;
        else if (!gap) light += color * 0.08;
    }

    // The percentage.
    if (predHdNumber(share * 100.0, q, vec2(width * 0.5, size.y * 0.89), 17.0)) light = color;

    return predHdScreenLight(light, p.y, clamp(parameters.w, 0.0, 1.0), time);
}
