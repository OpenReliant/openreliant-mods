// A 3 by 5 pixel font for the cockpit's screens, shared by their surface functions.

// The glyph of the character with ASCII code c: one bit for each pixel, from the top left corner,
// row by row. Characters it lacks are blank.
int predHdGlyph(int c) {
    if (c == 48) return 31599; // 0
    if (c == 49) return 11415;
    if (c == 50) return 29671;
    if (c == 51) return 29647;
    if (c == 52) return 23497;
    if (c == 53) return 31183;
    if (c == 54) return 31215;
    if (c == 55) return 29257;
    if (c == 56) return 31727;
    if (c == 57) return 31695; // 9
    if (c == 47) return 4772;  // /
    if (c == 65) return 31725; // A
    if (c == 66) return 27566; // B
    if (c == 67) return 31015; // C
    if (c == 68) return 27502; // D
    if (c == 69) return 31207; // E
    if (c == 70) return 31140; // F
    if (c == 71) return 31087; // G
    if (c == 72) return 23533; // H
    if (c == 73) return 29847; // I
    if (c == 75) return 23469; // K
    if (c == 76) return 18724; // L
    if (c == 77) return 24557; // M
    if (c == 78) return 31597; // N
    if (c == 79) return 31599; // O
    if (c == 80) return 31716; // P
    if (c == 82) return 27565; // R
    if (c == 83) return 31183; // S
    if (c == 84) return 29842; // T
    if (c == 85) return 23407; // U
    if (c == 87) return 23421; // W
    if (c == 74) return 4719;  // J
    if (c == 81) return 31609; // Q
    if (c == 86) return 23402; // V
    if (c == 88) return 23213; // X
    if (c == 89) return 23186; // Y
    if (c == 90) return 29351; // Z
    if (c == 45) return 448;   // -
    if (c == 46) return 2;     // .
    return 0;
}

// Whether the point p, in glyph cells (3 by 5 for one glyph), lights a pixel of character c.
bool predHdLit(int c, vec2 p) {
    if (p.x < 0.0 || p.y < 0.0 || p.x >= 3.0 || p.y >= 5.0) return false;
    int bit = 14 - (int(p.y) * 3 + int(p.x));
    return ((predHdGlyph(c) >> bit) & 1) == 1;
}

// Whether up to four characters (ASCII codes, 0 for none), written centred on `centre` with
// glyphs `height` tall, light the point p. p, centre and height are in the same units.
bool predHdText(ivec4 text, vec2 p, vec2 centre, float height) {
    int count = text.w != 0 ? 4 : (text.z != 0 ? 3 : (text.y != 0 ? 2 : 1));
    float cell = height / 5.0;
    float width = (float(count) * 4.0 - 1.0) * cell;
    vec2 q = (p - vec2(centre.x - width * 0.5, centre.y - height * 0.5)) / cell;
    int index = int(floor(q.x / 4.0));
    if (index < 0 || index >= count) return false;
    int c = index == 0 ? text.x : (index == 1 ? text.y : (index == 2 ? text.z : text.w));
    return predHdLit(c, vec2(q.x - float(index) * 4.0, q.y));
}

// Whether a whole number from 0 to 9999, written centred on `centre`, lights the point p.
bool predHdNumber(float value, vec2 p, vec2 centre, float height) {
    int n = int(clamp(floor(value + 0.5), 0.0, 9999.0));
    ivec4 text = ivec4(0);
    if (n >= 1000) text = ivec4(48 + n / 1000, 48 + (n / 100) % 10, 48 + (n / 10) % 10, 48 + n % 10);
    else if (n >= 100) text = ivec4(48 + n / 100, 48 + (n / 10) % 10, 48 + n % 10, 0);
    else if (n >= 10) text = ivec4(48 + n / 10, 48 + n % 10, 0, 0);
    else text = ivec4(48 + n, 0, 0, 0);
    return predHdText(text, p, centre, height);
}

float predHdNoise(float x) {
    return fract(sin(x * 12.9898) * 43758.5453);
}

// The screen's glow: rolling scan lines, and a flicker that grows with `damage`, from 0 to 1.
vec3 predHdScreenLight(vec3 light, float y, float damage, float time) {
    light *= 0.85 + 0.15 * sin(y * 90.0 - time * 6.0);
    float flick = predHdNoise(floor(time * 20.0));
    if (damage > 0.0 && flick < damage * 0.5) light *= 0.25 + 0.5 * predHdNoise(floor(time * 37.0));
    return light;
}
