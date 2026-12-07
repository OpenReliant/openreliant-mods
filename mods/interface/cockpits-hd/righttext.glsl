// The lines of the right side screen (tiles PredHD_t1 to PredHD_t3, cockpit.luau), beside its
// picture (rightscreen.glsl): the target display's lines, in the game's font, where the game's small
// form puts them. PredHD_t1 shows the type's name, PredHD_t2 the pilot's (or the subtarget's in the
// large form), PredHD_t3 the range and the speed.
// parameters, for PredHD_t1 and PredHD_t2: the line, sixteen characters, four to each number, six
//   bits each from the lowest, each its place in screens.py's CHARSET plus one (0 ends the line).
// parameters, for PredHD_t3: x the range in thousands, y the speed; below 0 for none.

#include "predhd_atlas.glsl"
#include "predhd_draw.glsl"

// The small form's window place on the glass and its scale (rightscreen.glsl), and where the
// rows between the tiles fall.
const vec2 textPlace = vec2(113.1, 220.6);
const float textScale = 2.25;
const vec3 textRows = vec3(102.5, 129.5, 156.5);

// A whole number's glyph codes then up to four more, packed as a line is.
vec4 textNumber(int n, ivec4 suffix) {
    int digits[8];
    int count = 0;
    n = max(n, 0);
    do {
        digits[count] = n % 10;
        count++;
        n /= 10;
    } while (n > 0 && count < 8);
    vec4 line = vec4(0.0);
    int at = 0;
    for (int i = count - 1; i >= 0; i--) {
        line[at / 4] += float((2 + digits[i]) << (6 * (at % 4)));
        at++;
    }
    for (int i = 0; i < 4; i++) {
        if (suffix[i] == 0) break;
        line[at / 4] += float(suffix[i] << (6 * (at % 4)));
        at++;
    }
    return line;
}

void surface(inout Surface s, vec4 parameters, float time) {
    vec2 q = s.uv * predHdGlassSize;
    vec2 fwq = fwidth(q);
    if (predHdBezel(s, predHdBezelRight)) return;
    // The game's lines, from the window place: 67, 55, 43 and 31 pixels up, 55 right.
    float up = q.y < textRows.x ? 67.0 : (q.y < textRows.y ? 55.0 : (q.y < textRows.z ? 43.0 : 31.0));
    vec2 corner = textPlace + vec2(55.0, -up) * textScale;
    vec4 line = parameters;
    if (q.y >= textRows.y) {
        // PredHD_t3: the range, as "%dk", then the speed, as "%d kps".
        float value = q.y < textRows.z ? parameters.x : parameters.y;
        line = value < 0.0 ? vec4(0.0) : (q.y < textRows.z ? textNumber(int(value), ivec4(48, 0, 0, 0)) : textNumber(int(value), ivec4(1, 48, 53, 56)));
    }
    vec4 shown = predHdLine(line, corner, textScale, predHdGlassSize.x - 6.0 - corner.x, q, fwq);
    vec3 light = predHdGlassLight(shown, predHdGlassBack(q, vec3(0.006, 0.003, 0.0012)), s.uv.y, 0.0, time);
    predHdEmit(s, light);
}
