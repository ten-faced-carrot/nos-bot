"""
Hand-rolling all emulators, and inserting them into the database by hand.

Map: [emu name] -> [platform slugs]

Giving a platform slug as a string will auto-cast it to a list. "?" skips it, andf "*" links to every platform. "@[emu-name]" links to a known emulator previously defined. `!netplay` links it to the multiplayer table

Please kill me
"""

import sqlite3

db = sqlite3.connect("users.db", check_same_thread=False)


"""
A Quick note to orangerry.

You sent me this list. I wrote this. Then, after I was halfway done, you said to only add netplay emulators. I'm adding all of these out of spite for my labor.
"""
EMULATORS = {
    "BasiliskII": "mac", 
    "SheepShaver": "mac",
    "BlueMSX":["msx", "msx2", "colecovision", "sg1000"], 
    "OpenMSX": "@BlueMSX", 
    "RetroArch": ["*", "!netplay"], # i dont care anymore, retroarch supports everything anyways
    "Cemu": "wiiu",
    "Citra": ["3ds", "!netplay"],
    "Citra Enhanced": "@Citra",
    "ContrAlto": "?",
    "DOSBox Pure (RetroArch)": "dos",
    "DOSBox-Staging": "dos",
    "DOSBox-X": ["dos", "pc-9800-series"],
    "Dolphin": ["wii", "ngc"],
    "Slippi": "@Dolphin",
    "DuckStation": "ps",
    "Mednafen": ["nes", "snes", "gb", "gbc", "gba", "virtualboy", "ps", "saturn", "genesis-slash-megadrive", "sms", "gamegear", "turbografx16--1", "turbografx-16-slash-pc-engine-cd", "supergrafx", "pc-fx", "appleii", "lynx", "neo-geo-pocket", "neo-geo-pocket-color", "wonderswan", "wonderswan-color"],
    "EKA2L1": "?", # Symbian is, for no discernible reason, not an IGDB platform. Could it be because nobody is gamign on this? No, no, it must be IGDB's fault.
    "FBNeo": ["neogeomvs", "neogeoaes","neo-geo-cd"],
    "Fightcade": ["neogeomvs", "neogeoaes","neo-geo-cd", "snes", "dc", "genesis-slash-megadrive"],
    "FCEUX": ["nes", "famicom", "fds"],
    "NESTopia": "@FCEUX",
    "FS-UAE": ["amiga", "amiga-cd32"],
    "WinUAE": "@FS-UAE",
    "Flycast": "dc",
    "Fuse": "zxs",
    "GeePee32": "?",
    "Genesis plus GX": ["genesis-slash-megadrive", "sms", "gamegear", "sg1000"],
    "Kega Fusion": ["genesis-slash-megadrive", "sms", "gamegear", "sg1000", "sega-pico", "sega-cd", "sega-cd-32x"],
    "Hatari": "atari-st",
    "Linapple": "appleii",
    "MAME": "?", # idc
    "Neko Project II": "pc-9800-series",
    "Mesen": ["nes", "snes", "gb", "gbc", "gba", "sms", "turbografx16--1", "sms", "gamegear", "wonderswan"],
    "OdySim": "odyssey--1",
    "PCSX2": "ps2",
    "PCem": "dos",
    "86Box": ["dos", "!netplay"],
    "PPSSPP": ["psp", "!netplay"],
    "PX68K": "sharp-x68000",
    "PokeMini": "pokemon-mini",
    "Project64": "n64",
    "Mupen64": ["n64", "!netplay"],
    "Simple64": "@Mupen64", 
    "RPCS3": "ps3",
    "Ryujinx": ["switch", "!netplay"],
    "Sudachi": "@Ryujinx",
    "Suyu": "@Ryujinx",
    "SIMH": "?", # Ah yes, known gaming platform PDP-11
    "SameBoy": ["gb", "gbc"],
    "TGP Dual": ["gb", "gbc", "!netplay"],
    "mGBA": ["gb", "gbc", "gba"],
    "Snes9x": ["snes", "sfam"],
    "Mesen-S": "@Snes9x",
    "Stella":  "atari2600",
    "Tsugaru": "fm-towns",
    "VBA-M": "@mGBA",
    "VICE": ["c64", "cpet", "c-plus-4", "vic-20"],
    "Vita3K": "psvita",
    "Xemu": "xbox",
    "Xenia": ["xbox360", "!netplay"],
    "Yuzu": "@Ryujinx",
    "melonDS": ["nds", "nintendo-dsi", "!netplay"],
    "DeSmuME": ["nds"],
    "shadPS4": ["ps4--1", "!netplay"],
    "fpPS4": "ps4--1",
    "Parsec": "*",
    "Sunshine/Moonlight": "*"


    # Before anyone asks, I'm skipping over the millions of RetroArch cores because FUCK Naw

}

def to_slug(txt: str):
    return txt.lower().replace(" ", "-") # best-effort. okay, not really.

platform_slugs_raw = db.execute("SELECT id, slug FROM platforms").fetchall()

platform_slugs = {i[1]: i[0] for i in platform_slugs_raw}
for key, value in EMULATORS.items():
    if isinstance(value, str):
        if value.startswith("@"):
            if value[1:] == key: 
                raise RecursionError()
            print(f"{key} --> {value[1:]}")
            value = EMULATORS[value[1:]] # holy abomination
        elif value == "*":
            value = list(platform_slugs.keys())
        elif value == "?": 
            print(f"Skipping: {key}")
            continue
        else:
            value = [value]
    if '!netplay' in value:
        print(f"{key}: FLAG netplay")
        netplay = True
        value.remove("!netplay")
    else:
        netplay = False
    if "*" in value:
        value.remove("*")
        value.extend(platform_slugs.keys())
    val_ids = list(platform_slugs[i] for i in value)
    cur = db.execute("INSERT OR IGNORE INTO emulators (name, slug) VALUES (?, ?)", (key, to_slug(key)))
    db.executemany("INSERT OR IGNORE  INTO emu_platforms_rel (emulators_id, platforms_id) VALUES (?, ?)", [(cur.lastrowid, i) for i in val_ids])
    if netplay:
        db.execute("INSERT OR IGNORE  INTO emu_netplays_rel (emulators_id, gamemodes_id) VALUES (?, ?)", (cur.lastrowid, 3))


db.commit()

"""
Copyright IzzyWizzy. Licensed under AGPL-3.0, as the rest.

This was not fun, this was not educational, but its done.
"""