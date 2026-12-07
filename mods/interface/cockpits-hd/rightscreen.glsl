// The right side screen's picture (tile PredHD_rg, cockpit.luau), the left part of its glass: what
// the target display shows of the target, from the game's own art. The small form draws the target's
// ship status as the game's indicator does in mode 1 (its schematic with its hits, and its rings
// mirrored across); the large form draws the type's picture, the hull's bar, and the subtarget's
// icon and armour bar where they stand in the game's window. The text tiles (righttext.glsl) show
// the lines beside it.
// parameters.x: -1 for no target; else the schematic (predHdSchematic, 127 for none), plus 128 for a
//   schematic mirrored across, 256 for the large form, 512 for a target with rings, 1024 for hits
//   mirrored across.
// parameters.y: the rings' levels, 0 to 4 each, left, right, fore, aft: the shields' as
//   sum(level * 5^i), the armour's from 5^4.
// parameters.z: the hits (1 left, 2 right, 4 fore, 8 aft), plus 16 times the subtarget's icon
//   (0 for none, n for HUD shape 0x189 + n - 1).
// parameters.w: the hull left in percent (127 for no bar), plus 128 times the subtarget's armour
//   left in percent (127 for no bar).

#include "predhd_atlas.glsl"
#include "predhd_draw.glsl"

// Where the small form's window place lies on the glass, and how many glass units a game pixel
// takes; the text tiles use the same, so the lines stand where the game puts them.
const vec2 smallPlace = vec2(113.1, 220.6);
const float smallScale = 2.25;
// The same for the large form, whose picture, bars and icon fill this tile.
const vec2 largePlace = vec2(222.2, 192.0);
const float largeScale = 1.03;

int rightDigit(int packed, int i) {
    int v = packed;
    for (int n = 0; n < i; n++) v /= 5;
    return v % 5;
}

// A bar (`lit`) drawn at `at`, darkened by shape 0xDB over the rows from `first` down, `rows` of them.
void rightBar(inout vec4 shown, int lit, vec2 at, float first, float rows, vec2 p, vec2 fw) {
    predHdOver(shown, predHdShape(lit, at, false, p, fw));
    int dark = predHdHud(0xDB);
    float y = p.y - at.y - float(predHdShapeOrigin[dark].y);
    if (y >= first && y < first + rows) predHdOver(shown, predHdShape(dark, at, false, p, fw));
}

void surface(inout Surface s, vec4 parameters, float time) {
    vec2 q = s.uv * predHdGlassSize;
    vec2 fwq = fwidth(q);
    if (predHdBezel(s, predHdBezelRight)) return;
    vec4 shown = vec4(0.0);

    if (parameters.x >= 0.0) {
        int flags = int(round(parameters.x));
        int schematic = flags & 127;
        bool mirrored = ((flags >> 7) & 1) == 1;
        bool large = ((flags >> 8) & 1) == 1;
        bool rings = ((flags >> 9) & 1) == 1;
        bool hitsMirrored = ((flags >> 10) & 1) == 1;
        int levels = int(round(max(parameters.y, 0.0)));
        int marks = int(round(max(parameters.z, 0.0)));
        int hits = marks & 15;
        int icon = marks >> 4;
        int bars = int(round(max(parameters.w, 0.0)));
        int hull = bars & 127;
        int part = bars >> 7;

        if (!large) {
            vec2 p = (q - smallPlace) / smallScale - vec2(-4.0, -44.0);
            vec2 fw = fwq / smallScale;
            if (schematic < predHdSchematicCount) {
                ivec2 entry = predHdSchematic[schematic];
                predHdOver(shown, predHdShape(entry.x, vec2(-28.0, -26.0), mirrored, p, fw));
                if (entry.y >= 5) {
                    for (int i = 0; i < 4; i++) {
                        if (((hits >> i) & 1) == 1) predHdOver(shown, predHdShape(entry.x + 1 + i, vec2(-30.0, -27.0), hitsMirrored, p, fw));
                    }
                }
            }
            if (rings) {
                predHdOver(shown, predHdShape(predHdArc(0xA3, rightDigit(levels, 0)), vec2(-38.0, -20.0), true, p, fw));
                predHdOver(shown, predHdShape(predHdArc(0xAD, rightDigit(levels, 1)), vec2(35.0, -20.0), true, p, fw));
                predHdOver(shown, predHdShape(predHdArc(0x9E, rightDigit(levels, 2)), vec2(-24.0, -31.0), true, p, fw));
                predHdOver(shown, predHdShape(predHdArc(0xA8, rightDigit(levels, 3)), vec2(-19.0, 25.0), true, p, fw));
                predHdOver(shown, predHdShape(predHdArc(0x8F, rightDigit(levels, 4)), vec2(-32.0, -18.0), true, p, fw));
                predHdOver(shown, predHdShape(predHdArc(0x99, rightDigit(levels, 5)), vec2(31.0, -18.0), true, p, fw));
                predHdOver(shown, predHdShape(predHdArc(0x8A, rightDigit(levels, 6)), vec2(-21.0, -28.0), true, p, fw));
                predHdOver(shown, predHdShape(predHdArc(0x94, rightDigit(levels, 7)), vec2(-15.0, 22.0), true, p, fw));
            }
        } else {
            vec2 p = (q - largePlace) / largeScale;
            vec2 fw = fwq / largeScale;
            if (schematic < predHdSchematicCount) {
                predHdOver(shown, predHdShape(predHdSchematic[schematic].x, vec2(-208.0, -128.0), false, p, fw));
            }
            // The hull's bar, 98 rows lit from the foot; the darkening starts 9 rows down.
            if (hull <= 100) rightBar(shown, predHdHud(0xDC), vec2(-6.0, -126.0), 9.0, floor(float(100 - hull) * 0.98 + 0.5), p, fw);
            if (icon > 0) {
                predHdOver(shown, predHdShape(predHdHud(0x189 + icon - 1), vec2(-186.0, -52.0), false, p, fw));
                // The subtarget's armour bar, 38 rows.
                if (part <= 100) rightBar(shown, predHdHud(0xDE), vec2(-198.0, -50.0), 0.0, floor(float(100 - part) * 0.38 + 0.5), p, fw);
            }
        }
    }

    vec3 light = predHdGlassLight(shown, predHdGlassBack(q, vec3(0.006, 0.003, 0.0012)), s.uv.y, 0.0, time);
    predHdEmit(s, light);
}
