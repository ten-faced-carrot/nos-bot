import aiohttp
import os
import asyncio
from dotenv import load_dotenv
import json
import time
import os
load_dotenv()


TW_ID = os.environ["TW_ID"]
TW_SECRET = os.environ["TW_SECRET"]

async def get_access_token():
    try:
        with open("tw_access.json") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}
    if data.get("expires_in", 0) + data.get("timestamp", 0) < time.time() + 60: # Skipping a bit into the future, to handle overhead from the fact that this is on an SBC with mediocre WiFi
        print("Cache miss: IGDB Credentials")
        async with aiohttp.ClientSession() as session:
            res = await session.post("https://id.twitch.tv/oauth2/token", params={"client_id": TW_ID, "client_secret": TW_SECRET, "grant_type": "client_credentials"})
            res.raise_for_status()
            resp = await res.json()

        jsonStruct = {
            "expires_in": resp["expires_in"],
            "timestamp": time.time(),
            "access_token": resp["access_token"]
        }

        with open("tw_access.json.tmp", "w+") as f: # Atomic-ish file write
            json.dump(jsonStruct, f)
        os.rename("tw_access.json.tmp", "tw_access.json")
        os.chmod("tw_access.json", 0o600) # TODO(security) immediately open file in 0o600 to prevent TOCTOU-Attacks (Time-of-check to Time-of-Use) 
    else:
        print("Cache hit: IGDB Credentials")
        resp = data
    return resp["access_token"]


# And now... the disaster.


async def get_genres(access_token):
    async with aiohttp.ClientSession() as cs:
        res = await cs.post("https://api.igdb.com/v4/genres", headers={"Client-ID": TW_ID, "Authorization": f"Bearer {access_token}"}, data="fields created_at,name,slug,url;")
        res.raise_for_status()
    return await res.json()

async def _get_500_games(access_token, offset = 0):
    async with aiohttp.ClientSession() as cs:
        query = f"""
                    fields id,first_release_date,name,slug,genres,summary,game_modes, cover,platforms,game_engines;
                    sort id asc;
                    limit 500;
                    offset {offset};
                """
        res = await cs.post("https://api.igdb.com/v4/games", headers={"Client-ID": TW_ID, "Authorization": f"Bearer {access_token}"}, data=query)
        res.raise_for_status()
        intermed = await res.json()
        print(f"{len(intermed)} results", end="\r")
    return intermed

async def get_games(access_token, max_games = float("inf")):
    """
    TODO (@future izzy)
    If this function gets called once, NEVER CALL IT AGAIN!!!
    It takes like 15 minutes to complete and while this should technically comply with IGDB's Rate Limit, it's still not quite something I would consider ethical
    """
    offset = 3
    limit = 500
    all_games = []
    print("Getting Games\n")
    while len(all_games) <= max_games:
        print(f"Batch {offset / limit}", end="")
        games = await _get_500_games(access_token, offset)
        all_games.extend(games)
        offset += limit
        if len(games) < limit: break
        await asyncio.sleep(0.5)
    print(f"All {len(all_games)} Games collected")
    return all_games


async def _get_500_platforms(access_token, offset = 0):
    async with aiohttp.ClientSession() as cs:
        query = f"""
                    fields id,name,slug,platform_type,abbreviation,generation,summary;
                    sort id asc;
                    limit 500;
                    offset {offset};
                """
        res = await cs.post("https://api.igdb.com/v4/platforms", headers={"Client-ID": TW_ID, "Authorization": f"Bearer {access_token}"}, data=query)
        intermed = await res.json()
    return intermed

async def get_platforms(access_token, max_engines = float("inf")):
    offset = 0
    limit = 500
    all_engines = []
    print("Getting Games\n")
    while len(all_engines) <= max_engines:
        print(f"Batch {offset / limit}", end="\r")
        games = await _get_500_platforms(access_token, offset)
        all_engines.extend(games)
        offset += limit
        if len(games) < limit: break
        await asyncio.sleep(0.5)
    print(f"All {len(all_engines)} Platforms collected")
    return all_engines

async def _get_500_companies(access_token, offset = 0):
    async with aiohttp.ClientSession() as cs:
        query = f"""
                    fields id,name,slug;
                    sort id asc;
                    limit 500;
                    offset {offset};
                """
        res = await cs.post("https://api.igdb.com/v4/companies", headers={"Client-ID": TW_ID, "Authorization": f"Bearer {access_token}"}, data=query)
        intermed = await res.json()
    return intermed

async def get_companies(access_token, max_engines = float("inf")):
    offset = 0
    limit = 500
    all_engines = []
    print("Getting Games\n")
    while len(all_engines) <= max_engines:
        print(f"Batch {offset / limit}", end="\r")
        games = await _get_500_companies(access_token, offset)
        all_engines.extend(games)
        offset += limit
        if len(games) < limit: break
        await asyncio.sleep(0.5)
    print(f"All {len(all_engines)} Companies collected")
    return all_engines

async def _get_500_engines(access_token, offset = 0):
    async with aiohttp.ClientSession() as cs:
        query = f"""
                    fields id,name,slug,logo;
                    sort id asc;
                    limit 500;
                    offset {offset};
                """
        res = await cs.post("https://api.igdb.com/v4/game_engines", headers={"Client-ID": TW_ID, "Authorization": f"Bearer {access_token}"}, data=query)
        intermed = await res.json()
    return intermed

async def get_enginess(access_token, max_engines = float("inf")):
    offset = 0
    limit = 500
    all_engines = []
    print("Getting Games\n")
    while len(all_engines) <= max_engines:
        print(f"Batch {offset / limit}", end="\r")
        games = await _get_500_engines(access_token, offset)
        all_engines.extend(games)
        offset += limit
        if len(games) < limit: break
        await asyncio.sleep(0.5)
    print(f"All {len(all_engines)} Engines collected")
    return all_engines