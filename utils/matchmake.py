import config
import nextcord
from utils import db, best

async def find_matches(gid, mode, user_id, client: nextcord.Client):
    cur = await db.raw_execute("""
    SELECT DISTINCT 
        users.id, games.name, games.id, notifications.kind, notifications.foreign_id FROM users 

    INNER JOIN users_games_rel 
        ON users.id = users_games_rel.users_id 
    INNER JOIN games 
        ON games.id = users_games_rel.games_id 
    INNER JOIN notifications
        ON notifications.user_id = users.id
    WHERE 
        games.id = ? 
    """, (int(gid), )) # we no longer need to filter out the user because the matchmakemastermonstrosity does that already
    game_genres = {
        row[0]
        for row in await db.get_game_genres(int(gid))
    }
    if not cur:
        return []


    rules = { # TODO this is a small and potentially inaccurate Tree.
        "operator": "AND",
        "conditions": [
            {
                "operator": "PREDICATE",
                "name": "owns_game",
            },
            {
                "operator": "PREDICATE",
                "name": "presence_matches"
            },
            {
                "operator": "NOT",
                "condition": {
                    "operator": "PREDICATE",
                    "name": "excluded",
                },
            },
            {
                "operator": "OR",
                "conditions": [
                    {
                        "operator": "PREDICATE",
                        "name": "likes_game",
                    },
                    {
                        "operator": "PREDICATE",
                        "name": "likes_genre",
                    },
                    {
                        "operator": "PREDICATE",
                        "name": "likes_gamemode",
                    },
                ],
            },
            {
                "operator": "NOT",
                "condition": {
                    "operator": "PREDICATE",
                    "name": "user_excluded"
                }
            }
        ],
    }
    context = {}
    presences = ["online", "idle", "dnd", "offline"]
    for (user, game_name, game_id, foreign_kind, foreign_id) in cur:
        if user not in context: # Jesus fucking christ this is miserable
            context[user] = {
    "owns_game": True,
    "excluded": False,
    "likes_genre": False,
    "likes_game": False,
    "likes_gamemode": False,
    "user_excluded": [],
    "presence_matches": False
}
        user_object: nextcord.Member = client.get_guild(config.GUILD_ID).get_member(user)
        context[user]["excluded"] |= (
            foreign_kind == "game_exclusions"
            and game_id == foreign_id
        )

        context[user]["presence_matches"] |= (
            foreign_kind == "presence"
            and str(user_object.status) == presences[foreign_id]
        )
        if foreign_kind == "exclude_user":
            context[user]["user_excluded"].append(foreign_id)

        context[user]["likes_genre"] |= (
            foreign_kind == "genres"
            and foreign_id in game_genres
        )

        context[user]["likes_game"] |= (
            foreign_kind == "games"
            and foreign_id == game_id
        )

        context[user]["likes_gamemode"] |= (
            foreign_kind == "gamemodes"
            and foreign_id == int(mode)
        )
    matches = []
    for user, userctx in context.items():
        print(userctx)
        if best.evaluate(rules, userctx):
            if user_id not in userctx["user_excluded"] and user not in context[user_id]["user_excluded"] and user != user_id:
                print("Found match")
                matches.append(user)
    return matches