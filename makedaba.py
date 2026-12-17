"""
makedaba.py (Make Data Base) is a tiny setup script for the Database used by the bot used by the Feratu Server

This Database is enough to make me weep ngl

Anybody who will have to migrate this to Postgres eventually... good luck.

Surah Al-Kahf (18:30)
    "Indeed, those who believe and do righteous deeds — indeed, We will not allow to be lost the reward of anyone who does well in deeds."
"""

import sqlite3

db = sqlite3.connect("users.db")

"""
A bit of info beforehannd, the genres-Table gets sync'ed on every bot restart.

For the user, instead of using an Autoincrementing User_ID we can just use the discord ID I'm pretty sure
"""

db.execute("PRAGMA foreign_keys = ON;")
db.execute("""
CREATE TABLE IF NOT EXISTS genres(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL
);
""") 
db.execute("""
CREATE TABLE IF NOT EXISTS user_genre_rel(
    user_id INTEGER NOT NULL,
    genre_id INTEGER NOT NULL,

    PRIMARY KEY (user_id, genre_id),

    FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON DELETE CASCADE,

    FOREIGN KEY (genre_id)
        REFERENCES genres(id)
        ON DELETE CASCADE
);""") 

db.execute("""
CREATE TABLE IF NOT EXISTS game_genre_rel(
    game_id INTEGER NOT NULL,
    genre_id INTEGER NOT NULL,

    PRIMARY KEY (game_id, genre_id),

    FOREIGN KEY (game_id)
        REFERENCES games(id)
        ON DELETE CASCADE,

    FOREIGN KEY (genre_id)
        REFERENCES genres(id)
        ON DELETE CASCADE
);""") 


db.execute("""
CREATE TABLE IF NOT EXISTS games(
    id INTEGER PRIMARY KEY,
    name TEXT,
    description TEXT,
    slug TEXT NOT NULL,
    release_date INTEGER,
    cover INTEGER
);
""") 

db.execute("""
CREATE TABLE IF NOT EXISTS game_gamemode_rel(
    game_id INTEGER NOT NULL,
    mode_id INTEGER NOT NULL,

    PRIMARY KEY (game_id, mode_id),

    FOREIGN KEY (game_id)
        REFERENCES games(id)
        ON DELETE CASCADE,

    FOREIGN KEY (mode_id)
        REFERENCES gamemodes(id)
        ON DELETE CASCADE
);""") 
db.execute("""

CREATE TABLE IF NOT EXISTS gamemodes(
    id INTEGER PRIMARY KEY,
    name TEXT,
    slug TEXT NOT NULL
);
""") 



db.execute("""

CREATE TABLE IF NOT EXISTS game_engines(
    id INTEGER PRIMARY KEY,
    name TEXT,
    slug TEXT NOT NULL,
    logo INTEGER
);
""")
db.execute("""

CREATE TABLE IF NOT EXISTS companies(
    id INTEGER PRIMARY KEY,
    name TEXT,
    slug TEXT NOT NULL
);
""")
db.execute("""

CREATE TABLE IF NOT EXISTS platforms(
    id INTEGER PRIMARY KEY,
    name TEXT,
    slug TEXT NOT NULL,
    generation INTEGER,
    abbreviation TEXT,
    category INTEGER,
    summary TEXT
);
""")

def junction(table_1, table_2, override_name=None):
    name = override_name or f"{table_1}_{table_2}"
    return f"""
CREATE TABLE IF NOT EXISTS {name}_rel(
    {table_1}_id INTEGER NOT NULL,
    {table_2}_id INTEGER NOT NULL,

    PRIMARY KEY ({table_1}_id, {table_2}_id),

    FOREIGN KEY ({table_1}_id)
        REFERENCES {table_1}(id)
        ON DELETE CASCADE,

    FOREIGN KEY ({table_2}_id)
        REFERENCES {table_2}(id)
        ON DELETE CASCADE
);
""" 
# Release Date is a Unix Timestamp.

db.execute("""

CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY UNIQUE,
    record_consent INTEGER DEFAULT 0 CHECK (record_consent IN (0, 1)),
    psychograph_enabled INTEGER DEFAULT 0 CHECK (psychograph_enabled IN (0, 1))
);
""") 


db.execute("""

CREATE TABLE IF NOT EXISTS confessions(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    body TEXT NOT NULL
);
""") 

db.execute("""

CREATE TABLE IF NOT EXISTS emulators(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    slug TEXT NOT NULL
);
""") 

db.execute("""
CREATE TABLE IF NOT EXISTS discogs_accounts (
    discord_id INTEGER PRIMARY KEY,
    discogs_id INTEGER NOT NULL,
    discogs_username TEXT NOT NULL,
    access_token_encrypted BLOB NOT NULL,
    access_token_secret_encrypted BLOB NOT NULL,
    connected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_synced_at TIMESTAMP
);
""")

db.execute("""
CREATE TABLE IF NOT EXISTS yugiohcards (
    id INTEGER PRIMARY KEY,
    type TEXT NOT NULL,
    race TEXT NOT NULL,
    desc TEXT NOT NULL,
    amazonPrice REAL,
    cardmarketPrice REAL,
    coolstuffincPrice REAL,
    ebayPrice REAL,
    tcgplayerPrice REAL,
    atk INT,
    def INT,
    attribute TEXT,
    level INTEGER DEFAULT 1,
    external_url TEXT,
    name TEXT
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    kind TEXT NOT NULL,
    foreign_id INTEGER NOT NULL,

    FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE
)
""")
"""
A Bit of explanation for the latter thing:

user_id: A Discord Snowflake
kind: A Table to join on. E.G. genres, games etc.
foreign_id: The reference ID.

Why is foreign_id not a FOREIGN KEY? Because I simply haven't figured that out yet.
"""

db.execute("""
CREATE TABLE IF NOT EXISTS collectibles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    external_id TEXT NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL,

    UNIQUE (source, external_id)
    
    );
"""
)

db.execute("""
CREATE TABLE IF NOT EXISTS user_economy (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    bank_account INTEGER,
    wallet INTEGER,

    FOREIGN KEY (user_id) 
        REFERENCES users(id) ON DELETE CASCADE
)

""")

db.execute("""
CREATE TABLE IF NOT EXISTS user_collectibles_rel (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    collectible_id INTEGER NOT NULL,

    condition TEXT,
    has_box INTEGER DEFAULT 0,
    has_manual INTEGER DEFAULT 0,
    purchase_price REAL,
    estimated_value REAL,

    FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE,

    FOREIGN KEY (collectible_id)
        REFERENCES collectibles(id) ON DELETE CASCADE
);
""")
db.execute(junction("games", "game_engines")) # Game to Game Engine
db.execute(junction("game_engines", "companies")) # Game Engine to Company
db.execute(junction("games", "companies")) # Game to Company
db.execute(junction("games", "platforms")) # Game to Platform
db.execute(junction("users", "games")) # User to Games 
db.execute(junction("users", "games", "wishlist")) # User to Games 
db.execute(junction("users", "gamemodes")) # User to Gamemodes (If a user wants to get pinged for a gamemode)
db.execute(junction("users", "platforms"))
db.execute(junction("users", "games", "game_exclusions")) # Games a user doesn't want to get pinged for
db.execute(junction("emulators", "platforms", "emu_platforms"))
db.execute(junction("emulators", "gamemodes", "emu_netplays"))

db.execute("""
CREATE TABLE IF NOT EXISTS giveaway (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id INTEGER,
    valid_until INTEGER,
    winners INTEGER,
    price TEXT NOT NULL,
    description TEXT,
    hosted_by INTEGER NOT NULL,

    FOREIGN KEY (hosted_by)
        REFERENCES users(id) ON DELETE CASCADE
);
""")

db.execute(junction("users", "giveaway"))

"""
Populate the Game modes since these should not change ever

No need to hammer the API here.
"""
modes = [
    (1, "Single Player", "single-player"),
    (2, "Multiplayer", "multiplayer"),
    (3, "Co-Operative", "co-operative"),
    (4, "Split screen", "split-screen"),
    (5, "Massively Multiplayer Online (MMO)", "massively-multiplayer-online-mmo"),
    (6, "Battle Royale", "battle-royale"),
]

for m in modes:
    db.execute("INSERT OR IGNORE INTO gamemodes (id, name, slug) VALUES (?, ?, ?)", m)
db.commit()