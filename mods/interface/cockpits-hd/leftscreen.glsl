// The left side screen's glass (tile PredHD_lg, cockpit.luau): the player's ship status as the
// game's indicator draws it in mode 0, from the game's own art (the ship's schematic with its hits,
// and the shields' and armour's rings with SHIELD BALANCING's reserves), and beside it the readouts
// the game shows across the top of the screen, which the cockpit hides: the afterburner's fuel, the
// kills and the countermeasures, each under its icon there, here beside it.
// parameters.x: the rings' levels, 0 to 4 each, left, right, fore, aft: the shields' as
//   sum(level * 5^i), the armour's from 5^4.
// parameters.y: the fore reserve, plus 5 times the aft one, plus 25 times the hits (1 left, 2 right,
//   4 fore, 8 aft), plus 400 times the ship's schematic (predHdSchematic, 127 for none).
// parameters.z: the hull left, from 0 to 1, which makes a worn ship's screen flicker.
// parameters.w: the readouts: the fuel's seconds (0 to 255), plus 256 times the kills (0 to 1023),
//   plus 262144 times the countermeasures (0 to 63).

#include "predhd_atlas.glsl"
#include "predhd_draw.glsl"

// Where the indicator's point lies on the glass, and how many glass units a game pixel takes.
const vec2 leftPoint = vec2(118.0, 120.0);
const float leftScale = 2.25;
// How many glass units a game pixel of the readouts' icons takes.
const float leftIconScale = 1.9;

int leftDigit(int packed, int i) {
    int v = packed;
    for (int n = 0; n < i; n++) v /= 5;
    return v % 5;
}

void surface(inout Surface s, vec4 parameters, float time) {
    vec2 q = s.uv * predHdGlassSize;
    vec2 fwq = fwidth(q);
    if (predHdBezel(s, predHdBezelLeft)) return;
    vec2 p = (q - leftPoint) / leftScale;
    vec2 fw = fwq / leftScale;

    int rings = int(round(max(parameters.x, 0.0)));
    int packed = int(round(max(parameters.y, 0.0)));
    int fore = packed % 5;
    int aft = (packed / 5) % 5;
    int hits = (packed / 25) % 16;
    int schematic = packed / 400;
    float hull = clamp(parameters.z, 0.0, 1.0);

    vec4 shown = vec4(0.0);
    if (schematic < predHdSchematicCount) {
        ivec2 entry = predHdSchematic[schematic];
        predHdOver(shown, predHdShape(entry.x, vec2(-34.0, -27.0), false, p, fw));
        if (entry.y >= 5) {
            for (int i = 0; i < 4; i++) {
                if (((hits >> i) & 1) == 1) predHdOver(shown, predHdShape(entry.x + 1 + i, vec2(-34.0, -27.0), false, p, fw));
            }
        }
    }
    // The shields, left, right, fore and aft, then the reserves, then the armour.
    predHdOver(shown, predHdShape(predHdArc(0xAD, leftDigit(rings, 0)), vec2(-45.0, -20.0), false, p, fw));
    predHdOver(shown, predHdShape(predHdArc(0xA3, leftDigit(rings, 1)), vec2(31.0, -20.0), false, p, fw));
    predHdOver(shown, predHdShape(predHdArc(0x9E, leftDigit(rings, 2)), vec2(-23.0, -31.0), false, p, fw));
    predHdOver(shown, predHdShape(predHdArc(0xA8, leftDigit(rings, 3)), vec2(-34.0, 25.0), false, p, fw));
    predHdOver(shown, predHdShape(predHdArc(0xB2, fore), vec2(-26.0, -36.0), false, p, fw));
    predHdOver(shown, predHdShape(predHdArc(0xB7, aft), vec2(-38.0, 29.0), false, p, fw));
    predHdOver(shown, predHdShape(predHdArc(0x99, leftDigit(rings, 4)), vec2(-39.0, -18.0), false, p, fw));
    predHdOver(shown, predHdShape(predHdArc(0x8F, leftDigit(rings, 5)), vec2(27.0, -18.0), false, p, fw));
    predHdOver(shown, predHdShape(predHdArc(0x8A, leftDigit(rings, 6)), vec2(-21.0, -28.0), false, p, fw));
    predHdOver(shown, predHdShape(predHdArc(0x94, leftDigit(rings, 7)), vec2(-29.0, 22.0), false, p, fw));

    // The readouts, one to a row: the icon, then its number in the game's font.
    int readouts = int(round(max(parameters.w, 0.0)));
    int values[3] = int[3](readouts % 256, (readouts / 256) % 1024, readouts / 262144);
    int icons[3] = int[3](0xCD, 0xD0, 0xCF);
    for (int i = 0; i < 3; i++) {
        float row = 45.0 + 80.0 * float(i);
        vec2 corner = vec2(262.0, row - 33.0);
        predHdOver(shown, predHdShape(predHdHud(icons[i]), vec2(0.0), false, (q - corner) / leftIconScale, fwq / leftIconScale));
        predHdOver(shown, predHdWords(predHdDigits(float(values[i]), 0), ivec4(0), vec2(330.0, row - 17.0), 2.0, q, fwq));
    }

    // A worn ship's screen flickers.
    vec3 light = predHdGlassLight(shown, predHdGlassBack(q, vec3(0.0015, 0.004, 0.006)), s.uv.y, clamp(1.0 - hull * 1.5, 0.0, 1.0), time);
    predHdEmit(s, light);
}
