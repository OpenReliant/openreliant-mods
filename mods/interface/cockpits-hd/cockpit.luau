-- Every cockpit the player flies, with five screens added to its frame model (preG_frm.shp,
-- nagg_frm.shp and the others, build.py), and the Predator's with a sharper texture
-- (Pred_cp01.png). The screens are live, drawn by surface functions from the game's own HUD art:
-- - the power screen (powerscreen.glsl on the Predator's console, powertile.glsl under the radar in
--   the other cockpits): the shares of power the player gives the shields, the weapons and the
--   engines, as the game's power window shows them;
-- - the left screen (leftscreen.glsl): the player's ship status, as the game's indicator shows it,
--   with the shields and the hull left;
-- - the right screen: the target display, its picture (rightscreen.glsl) and its lines
--   (righttext.glsl), on three tiles: the name, the pilot, then the range and the speed;
-- - the radar screen on the console (radarscreen.glsl), the game's radar, in 18 columns;
-- - the comms screen under the frame's top left corner (commsscreen.glsl): the radio's face film,
--   which the game draws, moved onto its glass each frame, and the speaker's name;
-- - the multifunction screen under the top right corner (mfdscreen.glsl): one of the game's windows
--   at a time, as the window keys pick it: the gunnery window, the missile window and the wing
--   status window from the game's own shapes, the damage, power, objectives and comms windows as
--   lines;
-- - the status lights' two narrow screens either side of the radar (lightsscreen.glsl): the game's
--   lights, each in its own place, with the ECM's, cloak's and spectral shields' charges.
-- While the player flies one of those ships in the cockpit view, the screens stand in for the game's
-- ship status indicator, target display, radar and windows, and the radar's dark backing is hidden
-- (radarbacking.glsl). This is a player script, so it runs for the whole game.

local camera = require("openreliant.camera")
local hud = require("openreliant.hud")
local self = require("openreliant.self")
local shaders = require("openreliant.shaders")

local charsets = require("predhd_charset")
local schematics = require("predhd_schematics")

-- The surface functions, registered one a frame (`register_next`): each compiles its shader as it's
-- registered, and all of them at once take longer than a script may run. Until a function is
-- registered, what's sent to it is dropped.
local waiting = {}
local surfaces = {}

local function screen(name, shader, texture, bloom)
    table.insert(waiting, {
        name = name,
        shader = shader,
        textures = { texture },
        parameters = { 0, 0, 0, 0 },
        bloom = bloom,
    })
    return name
end

-- Registers the next waiting function, if any; true if it did.
local function register_next()
    local definition = table.remove(waiting, 1)
    if definition == nil then
        return false
    end
    surfaces[definition.name] = shaders.register_surface(definition)
    return true
end

-- Sends parameters to the surface function `name`, once it's registered.
local function set(name, parameters)
    local registered = surfaces[name]
    if registered ~= nil then
        shaders.set_parameters(registered, parameters)
    end
end

local power_screen = screen("power_screen", "powerscreen.glsl", "Pred_cp01", 0.3)
local power_tile = screen("power_tile", "powertile.glsl", "PredHD_pw", 0.3)
local lights_screen = screen("lights_screen", "lightsscreen.glsl", "PredHD_lt", 0.3)
local left_screen = screen("left_screen", "leftscreen.glsl", "PredHD_lg", 0.3)
local right_screen = screen("right_screen", "rightscreen.glsl", "PredHD_rg", 0.3)
local text_lines = {}
for n = 1, 3 do
    text_lines[n] = screen("right_line_" .. n, "righttext.glsl", "PredHD_t" .. n, 0.3)
end

-- The radar screen's columns (RADAR_COLUMNS in screens.py), each a tile with its own texture.
local radar_columns = 18
local radar_tiles = {}
for n = 1, radar_columns do
    radar_tiles[n] = screen("radar_column_" .. n, "radarscreen.glsl", string.format("PredHD_r%02d", n), 0.3)
end
local radar_backing = screen("radar_backing", "radarbacking.glsl", "radaralpha", nil)

-- The top screens: the comms screen, and the multifunction screen's tiles, two across and five
-- down, row by row (MFD_COLUMNS and MFD_ROWS in screens.py).
local comms_screen = screen("comms_screen", "commsscreen.glsl", "PredHD_cm", 0.3)
local mfd_tiles = {}
for n = 1, 10 do
    mfd_tiles[n] = screen("mfd_" .. n, "mfdscreen.glsl", string.format("PredHD_m%02d", n), 0.3)
end

-- Stands in for the game's instruments the screens show, while it's on: the multifunction screen
-- shows the windows, which still open and close with their keys.
local hide_hud = hud.register_display("hide_hud", {
    replaces = {
        "ship_status",
        "target_display",
        "big_target_display",
        "radar",
        "gunnery",
        "missiles",
        "damage",
        "power",
        "objectives",
        "wing_status",
        -- The status lights, which the lights' screens either side of the radar show, and the
        -- readouts across the top of the screen, which the left screen shows.
        "lights",
        "fuel",
        "kills",
        "countermeasures",
    },
    -- The mission's clock stands above the radar, as it does over the game's: raised clear of the
    -- radar screen's frame, which reaches higher than the game's radar.
    layout = { clock = { offset = vector.create(0, -26, 0) } },
    frame = function() end,
})
-- Draws the game's radio window (the speaker's face film, name and emblem) and its comms window
-- (the radio's menu) into panel 1, which the comms screen's glass shows (commsscreen.glsl), while
-- it's on. Both have the same frame, which draws from (15, 16) to (156, 152) of the game's pixels
-- where no layout moves them: moved by that much, it starts at the panel's top left.
local comms_scale = 3.5
local comms_at = vector.create(-15 * comms_scale, -16 * comms_scale, 0)
local comms_face = hud.register_display("comms_face", {
    frame = function() end,
    layout = {
        radio = { panel = 1, scale = comms_scale, offset = comms_at },
        comms = { panel = 1, scale = comms_scale, offset = comms_at },
    },
    -- The radio's red grid is left out: the glass shows the face film alone, with the speaker's
    -- name moved onto its top left corner.
    parts = {
        radio_frame = { hidden = true },
        radio_speaker = { offset = vector.create(15, 16, 0) },
    },
})
local hud_hidden = true
-- Whether a failed update has been reported, once a game.
local warned = false

-- The shares as the power screen shows them, which follow the real ones over a fraction of a second.
local shown = { 0, 0, 0 }
-- How fast the bars move: the share of the gap they close each second.
local follow = 8

-- The ship type a twin stands for: the types from t_predator to t_phoenix, which some missions
-- give the player and the wingmen (Predators with tiger stripes, for one), are the same ships, with
-- the same cockpits, under another skin.
local function untwinned(kind)
    if type(kind) == "string" and string.sub(kind, 1, 2) == "t_" then
        return string.sub(kind, 3)
    end
    return kind
end

-- The ships whose cockpits have the screens: every ship the player flies (build.py adds them to
-- each one's frame model).
local with_screens = {
    predator = true, naginata = true, grendel = true, crusader = true, coyote = true, mirage = true,
    tempest = true, patriot = true, wolverine = true, reaper = true, shroud = true, phoenix = true,
}

-- Whether the player flies one of those ships, or its twin.
local function in_cockpit_with_screens()
    local ok, flying = pcall(function()
        return self ~= nil and with_screens[untwinned(self.type)] == true
    end)
    return ok and flying
end

local function update_power(seconds)
    local power = hud.power
    if power == nil then
        return
    end
    local wanted = { power.shields / 100, power.weapons / 100, power.engines / 100 }
    local step = math.min(1, follow * seconds)
    for n = 1, 3 do
        shown[n] = shown[n] + (wanted[n] - shown[n]) * step
    end
    -- The worst of the shields, weapons and engines, from 0 for sound to 1 for gone.
    local damage = 0
    local wear = hud.damage
    if wear ~= nil then
        damage = 1 - math.min(wear.shields, wear.weapons, wear.engines)
    end
    set(power_screen, { shown[1], shown[2], shown[3], damage })
    set(power_tile, { shown[1], shown[2], shown[3], damage })
end

local quadrants = { "left", "right", "fore", "aft" }

-- An arc's level as the screens draw it, from 0 (none) to 4 (full).
local function level(value)
    return math.clamp(math.floor(value or 0), 0, 4)
end

-- The rings' levels packed for the screens: the shields' as sum(level * 5^i) in the quadrants'
-- order, the armour's from 5^4.
local function pack_rings(shields, armor)
    local packed = 0
    for i, side in quadrants do
        if shields ~= nil then
            packed += level(shields[side]) * 5 ^ (i - 1)
        end
        if armor ~= nil then
            packed += level(armor[side]) * 5 ^ (i + 3)
        end
    end
    return packed
end

-- How long a hit flashes on a schematic, in seconds: the game draws a hit for one frame.
local flash_time = 0.15
local flashes = { player = {}, target = {} }

-- The quadrants hit lately, as bits: 1 left, 2 right, 4 fore, 8 aft.
local function hit_bits(whose, hits, seconds)
    local timers = flashes[whose]
    for _, side in hits or {} do
        timers[side] = flash_time
    end
    local bits = 0
    for i, side in quadrants do
        local left = (timers[side] or 0) - seconds
        timers[side] = left
        if left > 0 then
            bits += 2 ^ (i - 1)
        end
    end
    return bits
end

-- Each status light's bit in the lights' screens' parameters (lightsscreen.glsl), in HudLight's
-- order.
local light_bit = {
    match_speed = 1, blind_fire = 2, smart_targeting = 4, enemy_lock = 8, missile_incoming = 16,
    ecm = 32, cloak = 64, spectral_shields = 128, reverse_thrust = 256,
}

local function update_lights()
    local lit = 0
    for _, light in hud.lights_lit or {} do
        lit += light_bit[light] or 0
    end
    local charges = hud.charges or {}
    local carried, packed = 0, 0
    for i, device in { "ecm", "cloak", "spectral_shields" } do
        local charge = charges[device]
        if charge ~= nil then
            carried += 2 ^ (i - 1)
            packed += math.clamp(math.floor(charge * 255 + 0.5), 0, 255) * 256 ^ (i - 1)
        end
    end
    set(lights_screen, { lit, carried, packed, 0 })
end

local function update_player(seconds)
    local status = hud.ship_status
    if status == nil then
        return
    end
    local ok, hull = pcall(function()
        return self.hull
    end)
    local reserves = level(status.reserve_fore) + 5 * level(status.reserve_aft)
    local hits = hit_bits("player", status.hits, seconds)
    local ok_type, own = pcall(function()
        return untwinned(self.type)
    end)
    local schematic = ok_type and schematics[own] or 127
    -- The readouts: the fuel's seconds, the kills and the countermeasures, packed in one number.
    local fuel = math.clamp(math.floor(hud.fuel or 0), 0, 255)
    local kills = math.clamp(math.floor(hud.kills or 0), 0, 1023)
    local countermeasures = math.clamp(math.floor(hud.countermeasures or 0), 0, 63)
    set(left_screen, {
        pack_rings(status.shields, status.armor),
        reserves + 25 * hits + 400 * schematic,
        ok and hull or 1,
        fuel + 256 * kills + 262144 * countermeasures,
    })
end

-- The characters the screens' text can show (screens.py's CHARSET), each sent as its place.
local charset = charsets.names
local char_code = {}
for n = 1, #charset do
    char_code[string.sub(charset, n, n)] = n
end

-- A line of up to sixteen characters packed for a text tile: four characters to each number, six
-- bits each. Characters the font table lacks show as spaces.
local function pack_line(text)
    local packed = { 0, 0, 0, 0 }
    if text == nil then
        return packed
    end
    for n = 1, math.min(#text, 16) do
        local code = char_code[string.sub(text, n, n)] or 1
        local slot = (n - 1) // 4 + 1
        packed[slot] += code * 64 ^ ((n - 1) % 4)
    end
    return packed
end

-- Each subtarget class's icon, as HUD shape 0x189 + n - 1 (the target display's large form).
local icons = {
    comms_transmitter = 1,
    engine = 2,
    gravity_drive = 3,
    turret = 4,
    laser_turret = 4,
    missile_turret = 5,
    power_core = 6,
    satellite_dish = 7,
    service_door = 8,
    shaft = 9,
    shield_generator = 10,
    surface_building = 11,
    twin_power_cores = 12,
    vent_hatch = 13,
    ion_cannon = 14,
    armored_plate = 15,
    cap_gun = 16,
    warp_projector = 17,
    fuel_pod = 18,
}

local function percent(share)
    if share == nil then
        return 127
    end
    return math.clamp(math.floor(share * 100 + 0.5), 0, 100)
end

local function update_target(seconds)
    local display = hud.target_display
    local target = hud.target
    local object = target and target.object
    if display == nil or object == nil then
        hit_bits("target", nil, seconds)
        set(right_screen, { -1, 0, 0, 0 })
        set(text_lines[1], pack_line(nil))
        set(text_lines[2], pack_line("NO TARGET"))
        set(text_lines[3], { -1, -1, 0, 0 })
        return
    end
    local ok, kind, side = pcall(function()
        return object.type, object.side
    end)
    local schematic = ok and schematics[kind] or 127
    local large = display.form == "large"
    local flags = schematic
    -- The small form turns the schematic and its hits to face the player unless the type is hostile.
    if not large and side ~= "hostile" then
        flags += 128 + 1024
    end
    if large then
        flags += 256
    end
    if display.shields ~= nil then
        flags += 512
    end
    local hits = hit_bits("target", display.hits, seconds)
    local icon = icons[display.subtarget_class] or 0
    set(right_screen, {
        flags,
        pack_rings(display.shields, display.armor),
        hits + 16 * icon,
        percent(display.hull) + 128 * percent(display.subtarget_armor),
    })
    local second = if large then display.subtarget else display.pilot
    set(text_lines[1], pack_line(display.name))
    set(text_lines[2], pack_line(second))
    set(text_lines[3], { math.max(0, math.floor(display.range)), math.max(0, math.floor(display.speed)), 0, 0 })
end

-- The radar: where its columns start, in the game's pixels from its middle, and how wide they are
-- (radarscreen.glsl: the glass is 440 units across, 2 to a game pixel).
local radar_scale = 2.8 -- radarScale in radarscreen.glsl
local radar_left = -220 / radar_scale
local radar_column_width = 440 / 18 / radar_scale
local looks = { other = 1, hostile = 2, speaker = 3, target = 4, nav_point = 5 }
-- Which contacts keep a place when a column has more than four: the target first, then the
-- radio's speaker, the nav point, hostiles, then the rest, the nearest first.
local look_rank = { target = 0, speaker = 1, nav_point = 2, hostile = 3, other = 4 }

local function update_radar()
    local radar = hud.radar
    local columns = {}
    for n = 1, radar_columns do
        columns[n] = {}
    end
    local rings = 0
    if radar ~= nil then
        rings = math.clamp(math.floor(radar.rings * 5 + 0.5), 0, 10)
        local contacts = table.clone(radar.contacts)
        table.sort(contacts, function(a, b)
            local ra, rb = look_rank[a.look] or 5, look_rank[b.look] or 5
            if ra ~= rb then
                return ra < rb
            end
            return vector.magnitude(a.at) < vector.magnitude(b.at)
        end)
        for _, contact in contacts do
            local x = math.floor(contact.at.x + 0.5)
            local y = math.clamp(math.floor(contact.at.y + 0.5), -64, 63)
            local height = math.clamp(contact.height, -64, 63)
            -- A contact draws from a pixel left of its dot (the nav point's cross) to 4 right of
            -- it (its shape), so it reaches into one or two columns.
            local first = math.floor((x - 1 - radar_left) / radar_column_width) + 1
            local last = math.floor((x + 4 - radar_left) / radar_column_width) + 1
            for n = math.max(first, 1), math.min(last, radar_columns) do
                local column = columns[n]
                if #column < 4 then
                    local across = x - math.floor(radar_left + (n - 1) * radar_column_width) + 8
                    if across >= 0 and across <= 31 then
                        table.insert(column, (looks[contact.look] or 1) + 8 * across + 256 * (y + 64) + 32768 * (height + 64))
                    end
                end
            end
        end
    end
    local high = 4194304
    for n = 1, radar_columns do
        local column = columns[n]
        set(radar_tiles[n], {
            (column[1] or 0) + high * (rings % 4),
            (column[2] or 0) + high * (rings // 4),
            column[3] or 0,
            column[4] or 0,
        })
    end
end

-- The multifunction screen ---------------------------------------------------------------------

-- Its lines' characters (screens.py's MFD_CHARSET), each sent as its place.
local mfd_code = {}
for n = 1, #charsets.mfd do
    mfd_code[string.sub(charsets.mfd, n, n)] = n
end

-- What a tile's line looks like (mfdscreen.glsl's parameters.w).
local plain, picked, title = "plain", "picked", "title"
local look_bits = { plain = 0, picked = 1, title = 2 }

-- A tile's parameters: its line in capitals, and its look, or its bar's share from 0 to 1. A line
-- with a bar keeps twelve characters, one without fifteen.
local function tile(text, look)
    local packed = { 0, 0, 0, 0 }
    text = string.upper(text or "")
    local bar = type(look) == "number"
    local more = 0
    for n = 1, math.min(#text, if bar then 12 else 15) do
        local code = mfd_code[string.sub(text, n, n)] or 1
        if n <= 12 then
            local slot = (n - 1) // 4 + 1
            packed[slot] += code * 64 ^ ((n - 1) % 4)
        else
            more += code * 64 ^ (n - 13)
        end
    end
    if bar then
        packed[4] = math.clamp(look, 0, 1)
    else
        packed[4] = -(look_bits[look or plain] + 4 * more) - 1
    end
    return packed
end

-- A name the game gives in lower case with underscores, such as "laser_cannon", as words.
local function words(name)
    local text = string.gsub(tostring(name or ""), "_", " ")
    return string.upper(text)
end

-- The guns' names, shortened where they take more than a tile's fifteen characters.
local short_guns = {
    neutron_particle_gun = "NEUTRON P. GUN",
    gattling_plasma_cannon = "GATTLING PLASMA",
}

local function gun_name(gun)
    return short_guns[gun] or words(gun)
end

-- The page each of the game's keys brings up (on_action): the gunnery window's and the missile
-- window's keys, and those that change the guns or turn the missile ring, the guns' and the
-- missiles'; the wing status window's, the wing's; and each other window's key its own.
local page_of_action = {
    gunnery_window = "guns",
    gunnery_window_locked = "guns",
    full_guns = "guns",
    synchronise_guns = "guns",
    missile_window = "missiles",
    rotate_missiles_clockwise = "missiles",
    rotate_missiles_anticlockwise = "missiles",
    wing_status_window = "wing",
    wing_status_window_locked = "wing",
    damage_window = "damage",
    damage_window_locked = "damage",
    powerball_window = "power",
    powerball_window_locked = "power",
    objectives_window = "objectives",
}
local page = "guns"

-- Each player ship's wire frame and wing icon, as HUD shapes (main.zig's player_ships).
local wire_frames = {
    predator = 0x116, naginata = 0x10E, grendel = 0x108, crusader = 0x107, coyote = 0x106, mirage = 0x10B,
    tempest = 0x11B, patriot = 0x10F, wolverine = 0x11E, reaper = 0x117, shroud = 0x11A, phoenix = 0x112,
}
local wing_icons = {
    predator = 0xFC, naginata = 0xFA, grendel = 0x101, crusader = 0xFF, coyote = 0x102, mirage = 0xFB,
    tempest = 0x100, patriot = 0x103, wolverine = 0xFE, reaper = 0x105, shroud = 0xFD, phoenix = 0x104,
}
-- The missile types in the order of their shapes (mfdscreen.glsl's mfdMissileShapes).
local missile_kinds = {
    screamer = 1, raptor = 2, havoc = 3, jack_hammer = 4, bandit = 5, vagabond = 6, solomon = 7, imp = 8, hawk = 9,
}

-- The parameters of the tiles below the top row while they draw one of the game's windows
-- (mfdscreen.glsl): the window's number and more in w, the rest in x, y and z.
local function graphic(window, x, y, z, more)
    return { x, y, z, 2 + window + 8 * (more or 0) }
end

local function player_type()
    local ok, kind = pcall(function()
        return self.type
    end)
    return if ok then untwinned(kind) else nil
end

-- The gunnery window: the top row names the gun and the group; below it, the wire frame.
local function guns_page()
    local guns = hud.guns
    if guns == nil then
        return { tile("GUNS", title), tile("") }, graphic(1, 0, 0, 0)
    end
    local frame = wire_frames[player_type()] or 0x116
    local name = if guns.all then "FULL GUNS" elseif guns.gun ~= nil then gun_name(guns.gun) else "GUNS"
    local group = if guns.groups > 1 and not guns.all then string.format("GROUP %d/%d", guns.group + 1, guns.groups) else ""
    local lit = if guns.groups > 1 and not guns.all then frame + guns.group + 1 else 0
    local pairing = 0
    if guns.paired and not guns.all then
        pairing = if guns.synchronized then 1 else 2
    end
    local rounds = if guns.rounds ~= nil then guns.rounds + 1 else 0
    return { tile(name, title), tile(group) }, graphic(1, frame, lit, pairing, rounds)
end

-- The missile window: the top row names the armed missile; below it, the ring.
local function missiles_page()
    local missiles = hud.missiles
    local entries = {}
    if missiles ~= nil then
        for _, entry in missiles.ring do
            local kind = missile_kinds[entry.type]
            if kind ~= nil and entry.left > 0 and #entries < 10 then
                table.insert(entries, kind + 16 * math.clamp(entry.place, 0, 9))
            end
        end
    end
    local packed = { 0, 0, 0, 0 }
    for i, entry in entries do
        local slot = (i - 1) // 3 + 1
        packed[slot] += entry * 256 ^ ((i - 1) % 3)
    end
    local armed = missiles and missiles.armed
    local name = if armed ~= nil and armed ~= "none" then words(armed) else "NO MISSILES"
    local left = if missiles ~= nil then missiles.left else 0
    return { tile(name, title), tile("") }, graphic(2, packed[1], packed[2], packed[3], packed[4] + 256 * math.clamp(left, 0, 4095))
end

-- The wing status window: THE 45TH, and each ship of the wing in its place of the grid.
local function wing_page()
    local places = { 0, 0, 0 }
    for _, wingman in hud.wingmen or {} do
        local ok, kind = pcall(function()
            return wingman.object.type
        end)
        local number = wingman.number or 0
        if ok and number >= 1 and number <= 6 then
            local icon = (wing_icons[untwinned(kind)] or 0xFC) - 0xFA + 1
            local lost = 38 - math.floor(math.clamp(wingman.armor or 0, 0, 1) * 38 + 0.5)
            places[(number - 1) // 2 + 1] += (icon + 16 * lost) * 1024 ^ ((number - 1) % 2)
        end
    end
    return { tile("THE 45TH", title), tile("") }, graphic(3, places[1], places[2], places[3])
end

-- The damage window: the top row says DAMAGE; below it, each system's icon, name and bar.
local function damage_page()
    local damage = hud.damage
    if damage == nil then
        return { tile("DAMAGE", title), tile("") }, graphic(4, 1, 1, 1)
    end
    return { tile("DAMAGE", title), tile("") },
        graphic(4, math.clamp(damage.weapons, 0, 1), math.clamp(damage.engines, 0, 1), math.clamp(damage.shields, 0, 1))
end

-- The power setting the ball turns to. Scripts see only the shares it gives, so the setting is
-- found again from them (input/power.zig's shares): each system's reach toward its anchor on a
-- circle of radius 64, as a share of the three. A few steps from the last setting each frame.
local power_anchors = { { 0, 1 }, { math.sqrt(3) / 2, -0.5 }, { -math.sqrt(3) / 2, -0.5 } }
local power_radius = 64
local setting = { 0, 0 }

local function power_shares(point)
    local reaches = {}
    local whole = 0
    for i, anchor in power_anchors do
        local along = anchor[1] * point[1] + anchor[2] * point[2]
        local square = along * along - (point[1] * point[1] + point[2] * point[2] - power_radius * power_radius)
        local reach = if square < 0 then 0 else math.max(math.sqrt(square) + along, 0)
        reaches[i] = reach
        whole += reach
    end
    for i = 1, 3 do
        reaches[i] /= math.max(whole, 1e-6)
    end
    return reaches
end

local function find_setting(wanted)
    for _ = 1, 12 do
        local found = power_shares(setting)
        for axis = 1, 2 do
            local push = 0
            for i, anchor in power_anchors do
                push += (wanted[i] - found[i]) * anchor[axis]
            end
            setting[axis] = math.clamp(setting[axis] + 40 * push, -power_radius, power_radius)
        end
    end
    return setting
end

-- The power window: the top row says POWER; below it, the ball, the bars and the percentages.
local function power_page()
    local power = hud.power
    if power == nil then
        return { tile("POWER", title), tile("") }, graphic(5, 33, 33, 33, 128 + 256 * 128)
    end
    local point = find_setting({ power.shields / 100, power.weapons / 100, power.engines / 100 })
    local packed = math.clamp(math.floor(point[1] + 0.5) + 128, 0, 255) + 256 * math.clamp(math.floor(point[2] + 0.5) + 128, 0, 255)
    return { tile("POWER", title), tile("") }, graphic(5, power.shields, power.weapons, power.engines, packed)
end

-- Text broken at spaces into pieces of at most fifteen characters, a tile's.
local function wrap(text)
    local pieces = {}
    local line = ""
    for word in string.gmatch(string.upper(text), "%S+") do
        while #word > 15 do
            if line ~= "" then
                table.insert(pieces, line)
                line = ""
            end
            table.insert(pieces, string.sub(word, 1, 15))
            word = string.sub(word, 16)
        end
        if line == "" then
            line = word
        elseif #line + 1 + #word <= 15 then
            line ..= " " .. word
        else
            table.insert(pieces, line)
            line = word
        end
    end
    if line ~= "" then
        table.insert(pieces, line)
    end
    return pieces
end

-- The objectives window, as the game lays it out: MISSION OBJECTIVES, the heading of the objective
-- shown (the window's key pages through them), and its name beneath, over the rows left.
local function objectives_page()
    local objectives = hud.objectives
    local rows = { { tile("MISSION", title), tile("OBJECTIVES", title) } }
    local shown = nil
    if objectives ~= nil and objectives.showing ~= nil then
        for _, objective in objectives.list do
            if objective.number == objectives.showing then
                shown = objective
            end
        end
    end
    if shown == nil then
        rows[2] = { tile("NO CURRENT"), tile("OBJECTIVES.") }
        return rows
    end
    if shown.current then
        rows[2] = { tile("CURRENT", picked), tile("OBJECTIVE", picked) }
    else
        rows[2] = { tile("OBJECTIVE", picked), tile("", picked) }
    end
    local pieces = wrap(shown.name or "ERROR: NO MISSION OBJECTIVES DEFINED!")
    for row = 3, 5 do
        local first = (row - 3) * 2 + 1
        if pieces[first] ~= nil then
            rows[row] = { tile(pieces[first]), tile(pieces[first + 1] or "") }
        end
    end
    return rows
end

local text_pages = {
    objectives = objectives_page,
}
local graphic_pages = {
    guns = guns_page,
    missiles = missiles_page,
    wing = wing_page,
    damage = damage_page,
    power = power_page,
}

local function update_mfd()
    if graphic_pages[page] ~= nil then
        local top, below = graphic_pages[page]()
        set(mfd_tiles[1], top[1])
        set(mfd_tiles[2], top[2])
        for n = 3, 10 do
            set(mfd_tiles[n], below)
        end
        return
    end
    local rows = text_pages[page]()
    for row = 1, 5 do
        local line = rows[row] or { tile(""), tile("") }
        set(mfd_tiles[row * 2 - 1], line[1])
        set(mfd_tiles[row * 2], line[2])
    end
end

-- The comms screen ---------------------------------------------------------------------------

-- What the comms screen shows (commsscreen.glsl's w): -1 while the comms window is up, opening
-- or closing, which shows the radio's menu with its frame; -2 while only the radio window is, which
-- shows the speaker's face film over the whole glass; 0 otherwise.
local function comms_shown()
    local ok, shown = pcall(function()
        local radio = false
        for _, window in hud.open_windows or {} do
            if window == "comms" then
                return -1
            elseif window == "radio" then
                radio = true
            end
        end
        return if radio then -2 else 0
    end)
    return if ok then shown else 0
end

local function update_comms()
    set(comms_screen, { 0, 0, 0, comms_shown() })
end

return {
    engine_handlers = {
        on_action = function(action)
            if page_of_action[action] ~= nil then
                page = page_of_action[action]
            end
        end,
        on_frame = function(seconds)
            -- The screens stand in for the game's instruments only where the cockpit's model shows.
            local hide = camera.view == "cockpit" and camera.cockpit_mode == "cockpit" and in_cockpit_with_screens()
            -- A frame that compiles a shader does nothing else, to stay within a script's time.
            if register_next() then
                return
            end
            if hide ~= hud_hidden then
                hud.set_display_enabled(hide_hud, hide)
                hud.set_display_enabled(comms_face, hide)
                hud_hidden = hide
            end
            set(radar_backing, { hud_hidden and 1 or 0, 0, 0, 0 })
            -- The display's fields can be read only while it's shown this frame. A failed update
            -- skips the frame rather than stop the script, which would bring the game's instruments
            -- back over the screens for good.
            if not hud.shown then
                return
            end
            local ok, problem = pcall(function()
                update_power(seconds)
                update_player(seconds)
                update_lights()
                update_target(seconds)
                update_radar()
                update_mfd()
                if hud_hidden then
                    update_comms()
                end
            end)
            if not ok and not warned then
                warned = true
                print("a screen's update failed: " .. tostring(problem))
            end
        end,
    },
}
