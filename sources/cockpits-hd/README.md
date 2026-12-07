# Cockpits HD

An OpenReliant mod: live screens in all twelve player cockpits, showing the game's own instruments
drawn from the game's own art, and the cockpits' textures four times sharper. Each screen is fixed
to a piece of its cockpit: a strut, a console or the frame's corner.

- Status screen: your ship with its shields and armour, your booster fuel, kills and countermeasures.
- Target screen: the target, its shields, hull and range, or its picture for a big ship.
- Radar screen on the console, with the mission clock above it, and a screen of status lights on
  each side of it: the lock and missile warnings, blind fire, smart targeting, match speed, the
  ECM, cloak and spectral shields with their charges, and reverse thrust.
- Comms screen: the radio's face films, the speaker's name and the comms menu.
- Multifunction screen: one of the game's windows at a time, picked by its key: guns, missiles,
  wing status, damage, power, objectives.
- Power screen at the centre of the yoke: the split between shields, weapons and engines.

In the cockpit view, the screens replace the matching parts of the HUD.

It needs an OpenReliant with `camera.cockpit_mode`, the surface functions' texture reads and
panels, the windows' frames as parts and up to 256 runs of faces in a model
(OpenReliant/openreliant#1739 to #1743).

## Building

No game art is kept with these sources. `build.py` makes the mod from the player's own game files:

    py build.py <game>/StarLancer <openreliant source> [<mod folder>]

It needs Python 3 with Pillow and NumPy, and `sltool` built in the OpenReliant source tree. The
cockpits' upscaled textures, `inputs/Pred_cp01.png`, `inputs/Nag_cpit.png` and the others by their
materials' names, are made from the game's (`build/cockpit-textures`) with Real-ESRGAN
(realesrgan-x4plus).

## Files

- `mod/`: the scripts and shaders, copied as they are. Without it, the build leaves the mod
  folder's own scripts and shaders in place.
- `cockpits.py`: the twelve cockpits, their models and textures, and where a model's points show.
- `surfaces.py` and `placing.py`: what of a cockpit the eye sees at each pixel, and where a screen
  can be fixed to it.
- `bezel.py`: draws the screens' frames.
- `screens.py`: builds the atlases of HUD art and their GLSL tables.
- `design.py`: places each cockpit's screens and writes its panels; `shp_add_panels.py` adds them
  to the cockpit's model.
