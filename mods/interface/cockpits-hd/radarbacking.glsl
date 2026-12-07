// The game's radar backing, the dark disc it draws over the console under the radar (texture
// radaralpha): hidden while the radar screen stands in for the radar (cockpit.luau).
// parameters.x: 1 to hide it, 0 to leave it.

void surface(inout Surface s, vec4 parameters, float time) {
    s.alpha *= 1.0 - clamp(parameters.x, 0.0, 1.0);
}
