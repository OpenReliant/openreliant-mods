// The multifunction screen under the frame's top right corner (tiles PredHD_m01 to PredHD_m10,
// cockpit.luau): one page at a time, as the game's window keys pick it. Its glass is cut into two
// columns and five rows, one tile each, and each tile shows one line, in the game's font, with a
// bar after it where it has one. The top row is the page's title.
// parameters.xyz: the line's first twelve characters, four to each number, six bits each from the
//   lowest, each its place in screens.py's MFD_CHARSET plus one (0 ends the line).
// parameters.w: from 0 to 1, a plain line with a bar that full after it. Below 0, a line without a
//   bar: v = -w - 1 holds its look in its two lowest bits (0 plain, 1 picked out, as the objective
//   the window shows, 2 the title) and three more characters above them, six bits each.
// From 2 up, parameters.w says the tile draws one of the game's windows on the glass below the top
// row, as the window draws it, from its own shapes: g = w - 2 holds the window in its three lowest
// bits and more above them, and parameters.xyz the rest (cockpit.luau's graphic tiles):
//   1, the gunnery window: x its wire frame's shape, y the shape of the group lit (0 for none),
//     z how a pair fires (0 not shown, 1 together, 2 in turn); above g's bits, the rounds plus one
//     (0 for none shown).
//   2, the missile window: ten entries of the ring, eight bits each, three to each of x, y and z
//     and the tenth in g's next eight bits: the type, from 1 (the Screamer) to 9 (the Hawk), 0 for
//     none, then four bits up its place round the ring; above them in g, the armed one's count.
//   3, the wing status window: the six places of its grid, ten bits each, two to each of x, y
//     and z: the icon, from 1 for shape 0xFA, 0 for no ship there, then six bits up the rows its bar
//     has lost.
//   4, the damage window: x, y and z how well the weapons, the engines and the shields work, 0 to 1.
//   5, the power window: x, y and z the shields', the guns' and the engines' whole percentages;
//     above g's bits, the power setting, the point the ball turns to: its x plus 128 in eight bits,
//     then its y plus 128.

#include "predhd_panel_atlas.glsl"
#include "predhd_draw.glsl"

const vec2 mfdTile = vec2(220.0, 50.0);
const float mfdScale = 1.7;
const float mfdTitleScale = 1.9;

const int mfdLength = 15;

// Character i of the line: its glyph, or 0 past its end. `more` holds characters 12 to 14.
int mfdCode(vec3 line, int more, int i) {
    if (i >= 12) return predHdMfdGlyph[(more >> (6 * (i - 12))) & 63];
    int v = int(round(max(line[i / 4], 0.0)));
    return predHdMfdGlyph[(v >> (6 * (i % 4))) & 63];
}

// The line at its corner, drawn smaller to fit `width`; `wide` gives back how far it reaches on the
// glass.
vec4 mfdLine(vec3 line, int more, vec2 corner, float scale, float width, vec2 q, vec2 fwq, out float wide) {
    float w = 0.0;
    for (int i = 0; i < mfdLength; i++) {
        int code = mfdCode(line, more, i);
        if (code == 0) break;
        w += float(predHdGlyph[code].z);
    }
    wide = 0.0;
    if (w <= 0.0) return vec4(0.0);
    float drawn = min(scale, width / w);
    wide = w * drawn;
    corner.y += predHdFontHeight * 0.5 * (scale - drawn);
    vec2 p = (q - corner) / drawn;
    vec2 fw = fwq / drawn;
    if (p.y < -1.0 || p.y > predHdFontHeight + 1.0 || p.x < -1.0 || p.x > w + 1.0) return vec4(0.0);
    vec4 light = vec4(0.0);
    float x = 0.0;
    for (int i = 0; i < mfdLength; i++) {
        int code = mfdCode(line, more, i);
        if (code == 0) break;
        float gw = float(predHdGlyph[code].z);
        if (p.x > x - 1.0 && p.x < x + gw + 1.0) predHdOver(light, predHdGlyphAt(code, vec2(x, 0.0), p, fw));
        x += gw;
    }
    return light;
}

// A bar of segments from `left` to `right` on the tile's middle, lit to `value`, in the colours the
// game's damage window uses for whole, worn and failing.
vec4 mfdBar(float value, float left, float right, vec2 local, vec2 fwq) {
    float top = mfdTile.y * 0.5 - 8.0;
    float bottom = mfdTile.y * 0.5 + 8.0;
    if (local.x < left - 1.0 || local.x > right + 1.0 || local.y < top - 1.0 || local.y > bottom + 1.0) return vec4(0.0);
    float segment = 9.0;
    float x = local.x - left;
    float inSegment = clamp((min(fract(x / segment) * segment, segment - 2.0 - fract(x / segment) * segment)) / max(fwq.x, 1e-3) + 0.5, 0.0, 1.0);
    float inside = clamp(min(local.y - top, bottom - local.y) / max(fwq.y, 1e-3) + 0.5, 0.0, 1.0)
        * clamp(min(local.x - left, right - local.x) / max(fwq.x, 1e-3) + 0.5, 0.0, 1.0);
    float lit = step(x, value * (right - left));
    vec3 colour = value > 0.6 ? vec3(0.25, 0.85, 0.3) : (value > 0.3 ? vec3(0.95, 0.7, 0.15) : vec3(0.95, 0.2, 0.12));
    vec3 c = lit > 0.5 ? colour : colour * 0.12;
    return vec4(c, 1.0) * inside * inSegment;
}

// Where a window's own pixels stand on the glass: `at` on the glass for the window's point `from`,
// `scale` glass units to its pixel. Each window keeps its own layout, larger.
vec2 mfdWindow(vec2 q, vec2 at, vec2 from, float scale) {
    return (q - at) / scale + from;
}

// A whole number in the game's font, its top centre at `top` in a window's pixels, drawn `size`
// times the font.
vec4 mfdNumber(int n, vec2 top, float size, vec2 p, vec2 fw) {
    int digits[6];
    int count = 0;
    n = max(n, 0);
    do {
        digits[count] = n % 10;
        count++;
        n /= 10;
    } while (n > 0 && count < 6);
    float wide = 0.0;
    for (int i = 0; i < count; i++) wide += float(predHdGlyph[2 + digits[i]].z);
    vec2 local = (p - top) / size + vec2(wide * 0.5, 0.0);
    vec2 lfw = fw / size;
    vec4 light = vec4(0.0);
    float x = 0.0;
    for (int i = count - 1; i >= 0; i--) {
        int code = 2 + digits[i];
        predHdOver(light, predHdGlyphAt(code, vec2(x, 0.0), local, lfw));
        x += float(predHdGlyph[code].z);
    }
    return light;
}

// The gunnery window (gunnery.zig): the wire frame, the group lit, how a pair fires, the rounds.
vec4 mfdGunnery(vec4 parameters, int more, vec2 q, vec2 fwq) {
    const float scale = 1.4;
    vec2 p = mfdWindow(q, vec2(145.0, 52.0), vec2(0.0, -140.0), scale);
    vec2 fw = fwq / scale;
    vec4 shown = vec4(0.0);
    int frame = int(round(parameters.x));
    int lit = int(round(parameters.y));
    int pairing = int(round(parameters.z));
    predHdOver(shown, predHdShape(predHdHud(frame), vec2(11.0, -134.0), false, p, fw));
    if (lit > 0) predHdOver(shown, predHdShape(predHdHud(lit), vec2(11.0, -134.0), false, p, fw));
    if (pairing > 0) predHdOver(shown, predHdShape(predHdHud(pairing == 1 ? 0xF0 : 0xF1), vec2(1.0, -139.0), false, p, fw));
    if (more > 0) {
        predHdOver(shown, predHdShape(predHdHud(0xEE), vec2(4.0, -17.0), false, p, fw));
        // The game writes the rounds left aligned from (21, -19); this centres them a little right.
        predHdOver(shown, mfdNumber(more - 1, vec2(44.0, -21.0), 0.8, p, fw));
    }
    return shown;
}

// The missile window (missile_display.zig): each entry's shape for its place round the ring, and
// the armed one's count in the middle.
const int mfdMissileShapes[9] = int[](0x56, 0x4C, 0x24, 0x42, 0x1A, 0x6A, 0x60, 0x38, 0x2E);

vec4 mfdMissiles(vec4 parameters, int more, vec2 q, vec2 fwq) {
    const float scale = 1.5;
    vec2 p = mfdWindow(q, vec2(220.0, 150.0), vec2(0.0, 71.0), scale);
    vec2 fw = fwq / scale;
    vec4 shown = vec4(0.0);
    for (int i = 0; i < 10; i++) {
        int entry = i < 9 ? (int(round(parameters[i / 3])) >> (8 * (i % 3))) & 255 : more & 255;
        int kind = entry & 15;
        if (kind < 1 || kind > 9) continue;
        int place = entry >> 4;
        predHdOver(shown, predHdShape(predHdHud(mfdMissileShapes[kind - 1] + place), vec2(0.0, 71.0), false, p, fw));
    }
    int count = more >> 8;
    if (count > 0) predHdOver(shown, mfdNumber(count, vec2(-1.0, 63.0), 1.0, p, fw));
    return shown;
}

// The wing status window (wing_status.zig): for each ship, its bar, lit below the rows lost, its
// type's icon, and its number.
const vec2 mfdWingBars[6] = vec2[](vec2(-135.0, -54.0), vec2(-88.0, -54.0), vec2(-41.0, -54.0), vec2(-135.0, -8.0), vec2(-88.0, -8.0), vec2(-41.0, -8.0));

vec4 mfdWing(vec4 parameters, vec2 q, vec2 fwq) {
    const float scale = 1.9;
    vec2 p = mfdWindow(q, vec2(220.0, 152.0), vec2(-65.0, -12.0), scale);
    vec2 fw = fwq / scale;
    vec4 shown = vec4(0.0);
    for (int i = 0; i < 6; i++) {
        int place = (int(round(parameters[i / 2])) >> (10 * (i % 2))) & 1023;
        int icon = place & 15;
        if (icon == 0) continue;
        float lost = float(place >> 4);
        vec2 at = mfdWingBars[i];
        vec2 shapes = at + vec2(-1.0, 1.0);
        float y = p.y - at.y;
        if (p.x >= shapes.x && p.x < shapes.x + 3.0) {
            if (y >= lost && y < 38.0) predHdOver(shown, predHdShape(predHdHud(0xF3), shapes, false, p, fw));
            else if (y >= 0.0 && y < lost) predHdOver(shown, predHdShape(predHdHud(0xF2), shapes, false, p, fw));
        }
        predHdOver(shown, predHdShape(predHdHud(0xFA + icon - 1), at + vec2(6.0, 1.0), false, p, fw));
        predHdOver(shown, mfdNumber(i + 1, at + vec2(10.0, -9.0), 0.55, p, fw));
    }
    return shown;
}

// Shape `id` drawn at `at`, shown only inside `pane` (left, top, right and bottom, inclusive), as the
// game's shapeIn draws part of a bar.
vec4 mfdShapeIn(int id, vec2 at, vec4 pane, vec2 p, vec2 fw) {
    if (p.x < pane.x || p.y < pane.y || p.x >= pane.z + 1.0 || p.y >= pane.w + 1.0) return vec4(0.0);
    return predHdShape(id, at, false, p, fw);
}

// Up to eight glyph codes (predHdGlyph) from their top left corner `corner`, in a window's pixels.
vec4 mfdWords(ivec4 a, ivec4 b, vec2 corner, vec2 p, vec2 fw) {
    vec4 light = vec4(0.0);
    vec2 local = p - corner;
    if (local.y < -1.0 || local.y > predHdFontHeight + 1.0) return light;
    float x = 0.0;
    for (int i = 0; i < 8; i++) {
        int code = i < 4 ? a[i] : b[i - 4];
        if (code == 0) break;
        predHdOver(light, predHdGlyphAt(code, vec2(x, 0.0), local, fw));
        x += float(predHdGlyph[code].z);
    }
    return light;
}

// A whole percentage as the power window writes it, "{d}%", from its top left corner.
vec4 mfdPercent(int n, vec2 corner, vec2 p, vec2 fw) {
    n = clamp(n, 0, 100);
    ivec4 a = ivec4(0);
    int count = 0;
    if (n >= 100) { a[count] = 2 + 1; count++; }
    if (n >= 10) { a[count] = 2 + (n / 10) % 10; count++; }
    a[count] = 2 + n % 10;
    count++;
    // The percent sign, EXTRA's first glyph (screens.py).
    if (count < 4) a[count] = 64;
    return mfdWords(a, ivec4(count < 4 ? 0 : 64, 0, 0, 0), corner, p, fw);
}

// The damage window (damage.zig): for each system, its icon, its name, the rule under them, and
// its bar, orange where it still works and red past that.
const int mfdDamageIcons[3] = int[](0xC1, 0xBD, 0xBE);
const vec2 mfdDamageIconAt[3] = vec2[](vec2(-136.0, 23.0), vec2(-134.0, 59.0), vec2(-135.0, 97.0));
const vec2 mfdDamageNameAt[3] = vec2[](vec2(-102.0, 24.0), vec2(-102.0, 62.0), vec2(-102.0, 101.0));
const vec2 mfdDamageRuleAt[3] = vec2[](vec2(-132.0, 42.0), vec2(-132.0, 80.0), vec2(-132.0, 119.0));
const vec2 mfdDamageBarAt[3] = vec2[](vec2(-98.0, 45.0), vec2(-98.0, 83.0), vec2(-98.0, 122.0));

vec4 mfdDamage(vec4 parameters, vec2 q, vec2 fwq) {
    const float scale = 1.7;
    vec2 p = mfdWindow(q, vec2(220.0, 150.0), vec2(-78.0, 75.0), scale);
    vec2 fw = fwq / scale;
    vec4 shown = vec4(0.0);
    for (int i = 0; i < 3; i++) {
        predHdOver(shown, predHdShape(predHdHud(mfdDamageIcons[i]), mfdDamageIconAt[i], false, p, fw));
        // WEAPONS, ENGINES and SHIELDS (strings 0x285 to 0x287), in glyph codes.
        ivec4 a = i == 0 ? ivec4(34, 16, 12, 27) : (i == 1 ? ivec4(16, 25, 18, 20) : ivec4(30, 19, 20, 16));
        ivec4 b = i == 0 ? ivec4(26, 25, 30, 0) : (i == 1 ? ivec4(25, 16, 30, 0) : ivec4(23, 15, 30, 0));
        predHdOver(shown, mfdWords(a, b, mfdDamageNameAt[i], p, fw));
        predHdOver(shown, predHdShape(predHdHud(0x160), mfdDamageRuleAt[i], false, p, fw));
        vec2 at = mfdDamageBarAt[i];
        float level = clamp(parameters[i], 0.0, 1.0);
        float left = at.x + round(level * 77.0) - 1.0;
        predHdOver(shown, mfdShapeIn(predHdHud(0xDF), at, vec4(left, at.y - 1.0, left + 77.0, at.y + 5.0), p, fw));
        predHdOver(shown, predHdShape(predHdHud(0xE0), at, false, p, fw));
    }
    return shown;
}

// The power ball (power.zig's Ball.render): powerball.tga mapped onto a sphere 62 pixels across,
// scrolled by half the setting, lit from the front and above, in the game's orange.
vec4 mfdBall(vec2 setting, vec2 corner, vec2 p) {
    vec2 c = p - corner - vec2(31.0);
    const float step = 1.0 / 31.0;
    vec2 xy = c * step;
    float squared = dot(xy, xy);
    if (squared > 1.0) return vec4(0.0);
    // Where the texture shows on the sphere.
    float z = sqrt(2.0 - squared);
    float across = asin(xy.x / z) / 3.14159265 * 138.0;
    float down = asin(xy.y / z) / 3.14159265 * 138.0;
    ivec2 texel = ivec2(int(128.0 + across + setting.x * 0.5), int(128.0 + down + setting.y * 0.5)) & 255;
    ivec4 rect = predHdShapeRect[predHdPowerBall];
    float level = floor(predHdAtlas(rect.xy + texel).r * 255.0 / 8.0);
    // How brightly the point is lit, from the point up and to the left of it.
    vec2 shifted = xy + vec2(0.3);
    float shifted_squared = dot(shifted, shifted);
    if (shifted_squared > 1.0) {
        shifted /= shifted_squared;
        shifted_squared = 1.0;
    }
    vec3 point = vec3(shifted, sqrt(max(1.0 - shifted_squared, 0.0)));
    vec3 towards = vec3(0.0, 0.0, 8.0) - point;
    float lit = clamp(floor(dot(towards, point) * 64.0 / length(towards)), 0.0, 63.0);
    float t = lit / 63.0;
    float brightness = t * t + 0.25;
    float highlight = 0.0;
    if (brightness > 1.0) {
        highlight = (brightness - 1.0) * 255.0;
        brightness = 1.0;
    }
    float value = level * step * brightness;
    vec3 colour = clamp(vec3(value * 184.0 + highlight, value * 67.0 + highlight, highlight), 0.0, 255.0) / 255.0;
    return vec4(colour, 1.0);
}

// The power window (power.zig): the title stays in the top row; the ball, the three shares as
// percentages and bars, and the systems' icons.
vec4 mfdPower(vec4 parameters, int more, vec2 q, vec2 fwq) {
    const float scale = 1.7;
    vec2 p = mfdWindow(q, vec2(220.0, 148.0), vec2(60.0, -12.0), scale);
    vec2 fw = fwq / scale;
    vec4 shown = vec4(0.0);
    vec2 setting = vec2(float(more & 255) - 128.0, float((more >> 8) & 255) - 128.0);
    predHdOver(shown, mfdBall(setting, vec2(37.0, -32.0), p));
    // Shields across the top, guns down the left, engines down the right.
    float shields = parameters.x / 100.0;
    float guns = parameters.y / 100.0;
    float engines = parameters.z / 100.0;
    predHdOver(shown, predHdShape(predHdHud(0x83), vec2(41.0, -32.0), false, p, fw));
    predHdOver(shown, mfdShapeIn(predHdHud(0x80), vec2(41.0, -32.0), vec4(40.0 + round(54.0 - shields * 54.0), -33.0, 94.0, -17.0), p, fw));
    predHdOver(shown, predHdShape(predHdHud(0x84), vec2(34.0, -13.0), false, p, fw));
    predHdOver(shown, mfdShapeIn(predHdHud(0x81), vec2(34.0, -13.0), vec4(33.0, -14.0 + round(48.0 - guns * 48.0), 64.0, 34.0), p, fw));
    predHdOver(shown, predHdShape(predHdHud(0x85), vec2(70.0, -13.0), false, p, fw));
    predHdOver(shown, mfdShapeIn(predHdHud(0x82), vec2(70.0, -13.0), vec4(69.0, -14.0, 100.0, -14.0 + round(engines * 48.0)), p, fw));
    predHdOver(shown, mfdPercent(int(round(parameters.x)), vec2(86.0, -43.0), p, fw));
    predHdOver(shown, mfdPercent(int(round(parameters.y)), vec2(18.0, 30.0), p, fw));
    predHdOver(shown, mfdPercent(int(round(parameters.z)), vec2(86.0, 30.0), p, fw));
    predHdOver(shown, predHdShape(predHdHud(0xBE), vec2(53.0, -67.0), false, p, fw));
    predHdOver(shown, predHdShape(predHdHud(0xBD), vec2(103.0, 1.0), false, p, fw));
    predHdOver(shown, predHdShape(predHdHud(0xC1), vec2(2.0, 4.0), false, p, fw));
    return shown;
}

void surface(inout Surface s, vec4 parameters, float time) {
    vec2 q = s.uv * predHdGlassSize;
    vec2 fwq = fwidth(q);
    if (predHdBezel(s, predHdBezelMfd)) return;
    if (parameters.w >= 2.0) {
        int g = int(round(parameters.w)) - 2;
        int window = g & 7;
        int more = g >> 3;
        vec4 drawn = vec4(0.0);
        if (window == 1) drawn = mfdGunnery(parameters, more, q, fwq);
        else if (window == 2) drawn = mfdMissiles(parameters, more, q, fwq);
        else if (window == 3) drawn = mfdWing(parameters, q, fwq);
        else if (window == 4) drawn = mfdDamage(parameters, q, fwq);
        else if (window == 5) drawn = mfdPower(parameters, more, q, fwq);
        vec3 glow = predHdGlassLight(drawn, predHdGlassBack(q, vec3(0.005, 0.0035, 0.001)), s.uv.y, 0.0, time);
        predHdEmit(s, glow);
        return;
    }
    vec2 cell = clamp(floor(q / mfdTile), vec2(0.0), vec2(1.0, 4.0));
    vec2 origin = cell * mfdTile;
    vec2 local = q - origin;
    bool bar = parameters.w >= 0.0;
    int v = bar ? 0 : int(round(-parameters.w)) - 1;
    int look = v & 3;
    int more = v >> 2;
    bool title = look == 2;
    bool picked = look == 1;

    vec4 shown = vec4(0.0);
    float scale = title ? mfdTitleScale : mfdScale;
    float textTop = (mfdTile.y - predHdFontHeight * scale) * 0.5;
    float wide;
    vec4 text = mfdLine(parameters.xyz, more, origin + vec2(12.0, textTop), scale, mfdTile.x - 24.0, q, fwq, wide);
    if (picked) {
        // The picked line stands out: a dim band behind it and a marker before it.
        if (local.y > 6.0 && local.y < mfdTile.y - 6.0) shown = vec4(vec3(0.06, 0.04, 0.0), 1.0);
        if (local.x > 3.0 && local.x < 8.0 && abs(local.y - mfdTile.y * 0.5) < 6.0) shown = vec4(1.0, 0.75, 0.2, 1.0);
        text.rgb *= 1.4;
    }
    if (title && local.y > mfdTile.y - 4.0 && local.y < mfdTile.y - 2.0) shown = vec4(vec3(0.35, 0.25, 0.05), 1.0);
    if (bar) {
        float left = wide > 0.0 ? 12.0 + wide + 10.0 : 12.0;
        predHdOver(shown, mfdBar(clamp(parameters.w, 0.0, 1.0), left, mfdTile.x - 12.0, local, fwq));
    }
    predHdOver(shown, text);

    vec3 light = predHdGlassLight(shown, predHdGlassBack(q, vec3(0.005, 0.0035, 0.001)), s.uv.y, 0.0, time);
    predHdEmit(s, light);
}
