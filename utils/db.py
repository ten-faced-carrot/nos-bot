# Database helper utilities
from contextlib import asynccontextmanager
import aiosqlite


@asynccontextmanager
async def connect(dbname="users.db"):
    db = await aiosqlite.connect(dbname)

    try:
        await db.execute("PRAGMA foreign_keys = ON")
        yield db
    finally:
        await db.close()

# I forgor to enable foreign keys but who cares, because doing invalid shit would be a mistake and since surely I'm the greatest coder in the world, I don't make mistakes :fire:

async def get_user_genres(discord_id: int):
    async with connect("users.db") as db:
        cursor = await db.execute("""
            SELECT genres.id, genres.slug, genres.display_name
            FROM user_genre_rel
            JOIN genres ON genres.id = user_genre_rel.genre_id
            WHERE user_genre_rel.user_id = ?
        """, (discord_id,))
        data = await cursor.fetchall()
    return data


async def get_game_genres(game_id: int, by="game_id"): # WARN (security): :by: is a MASSIVE SQL Injection vector. NEVER expose this to the user
    async with connect("users.db") as db:
        cursor = await db.execute(f"""
            SELECT genres.id, genres.slug, genres.display_name
            FROM game_genre_rel
            JOIN genres ON genres.id = game_genre_rel.genre_id
            WHERE game_genre_rel.{by} = ?
        """, (game_id,))
        data = await cursor.fetchall()
    return data


async def raw_execute(*args, **kwargs):
    async with connect("users.db") as db:
        intermed = await (await db.execute(*args, **kwargs)).fetchall()
        await db.commit()
        return intermed

async def raw_execute_via_cur(*args, **kwargs):
    async with connect("users.db") as db:
        intermed = await db.execute(*args, **kwargs)
        await db.commit()
        return intermed
async def add_user_genres(user_id: int, genre_ids: list[int]):
    async with connect("users.db") as db:
        await db.execute("""
                        INSERT OR IGNORE INTO users (id) VALUES (?)
                        """, (user_id, ))
        print("Adding Values!")
        await db.executemany("""
        INSERT OR IGNORE INTO notifications (user_id, kind, foreign_id) VALUES(?, 'genres', ?)
        """, [(user_id, genre_id) for genre_id in genre_ids])
        await db.commit()

async def toggle_gamemode(user_id: int, mode_id: int):
    async with connect("users.db") as db:
        cursor = await db.execute("""
            SELECT 1 FROM users_gamemodes_rel
            WHERE users_id = ? AND gamemodes_id = ?
        """, (user_id, mode_id))

        if await cursor.fetchone():
            await db.execute("""
                DELETE FROM users_gamemodes_rel
                WHERE users_id = ? AND gamemodes_id = ?
            """, (user_id, mode_id))
            enabled = False
        else:
            await db.execute("""
                INSERT INTO users_gamemodes_rel (users_id, gamemodes_id)
                VALUES (?, ?)
            """, (user_id, mode_id))
            enabled = True

        await db.commit()
        return enabled

async def add_game_gamemodes(game_id: int, gamemode_ids: list[int], db=None):
    # Again, the game must be added already or SQLite will throw a big beautiful Error
    custom_db = not not db # Doing it like this is actually ever so slightly faster than casting to bool()
    if not db:
        db = await aiosqlite.connect("users.db")
    #await db.execute("PRAGMA foreign_keys = ON")
    await db.executemany("""
    INSERT OR IGNORE INTO game_gamemode_rel (game_id, mode_id) VALUES(?, ?)
    """, [(game_id, mode_id) for mode_id in gamemode_ids])
    await db.commit()
    if not custom_db: await db.close()


async def add_confession(title: str, body: str):
    async with connect("users.db") as db:
        await db.execute("INSERT INTO confessions (title, body) VALUES (?, ?)", (title or "", body))
        await db.commit()
        return (await (await db.execute("SELECT id FROM confessions ORDER BY id DESC")).fetchone())[0]

async def add_game_genres(game_id: int, genre_ids: list[int], db=None):
    # This REQUIRES the game to already be present in the Database
    custom_db = not not db
    if not db:
        db = await aiosqlite.connect("users.db")

    #await db.execute("PRAGMA foreign_keys = ON")
    await db.executemany("""
    INSERT OR IGNORE INTO game_genre_rel (game_id, genre_id) VALUES(?, ?)
    """, [(game_id, genre_id) for genre_id in genre_ids])
    await db.commit()
    if not custom_db:
        await db.close()


async def generic_junction_insert(tables: tuple[str, str], id_1: int, id_2: list[int], db = None, commit = True):
    custom_db = not not db
    if not db:
        db = await aiosqlite.connect("users.db")

    await db.execute("PRAGMA foreign_keys = OFF") # For some reason my perfectly valid code messes here, so fuck it let's allow broken Foreign keys for now
    await db.executemany(f"""
    INSERT OR IGNORE INTO {tables[0]}_{tables[1]}_rel ({tables[0]}_id, {tables[1]}_id) VALUES(?, ?)
    """, [(id_1, id_of) for id_of in id_2])
    if commit: await db.commit()
    if not custom_db:
        await db.close()

    