import nextcord
from nextcord.ext import commands
from models.multisetup_ui import MultiplayerSetup
from utils import best, db # best = Boolean Expression Satisfiability-check tool

ALLOWED_KINDS = frozenset({
    "games",
    "genres",
    "gamemodes",
    # TODO times, etc.
})

def validate_kind(kind: str) -> str:
    if not isinstance(kind, str):
        raise ValueError("Invalid table name")

    if kind not in ALLOWED_KINDS:
        raise ValueError("Invalid table name")

    return kind

class MultiplayerCog(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        super().__init__()

    @nextcord.slash_command(description="Set up the multiplayer")
    async def multiplayer(self, interaction : nextcord.Interaction):
        pass
    @multiplayer.subcommand()
    async def configure(self, interaction : nextcord.Interaction):
        await interaction.response.send_message("Configure Multiplayer", view=(await MultiplayerSetup.create(interaction.user, self.client)), ephemeral=True)

    @multiplayer.subcommand(description="View your current Multiplayer")
    async def view(self, interaction : nextcord.Interaction):
        genres = await db.get_user_genres(interaction.user.id)
        gmodes_enabled = await db.raw_execute("""
        SELECT gamemodes.*
                FROM gamemodes
                JOIN users_gamemodes_rel
                    ON gamemodes.id = users_gamemodes_rel.gamemodes_id
                WHERE users_gamemodes_rel.users_id = ?
        """, (interaction.user.id, ))
        embed = nextcord.Embed(title="Your Multiplayer")
        genString = "\n".join([f"{g[2]}" for g in genres])
        gModes = "\n".join([f"{g[1]}" for g in gmodes_enabled])
        embed.add_field(name="Selected Genres", value=genString)
        embed.add_field(name="Selected Gamemodes", value=gModes)
        embed.set_footer(text="Edit these values with `/multiplayer configure`")
        await interaction.response.send_message(embed=embed, ephemeral=True)


    async def add_game_autocomplete(self, interaction: nextcord.Interaction, game: str):
        cur = await db.raw_execute("""
        SELECT DISTINCT 
            games.name, games.id, gamemodes.id, gamemodes.name FROM games 
        INNER JOIN users_games_rel 
            ON games.id = users_games_rel.games_id 
        INNER JOIN game_gamemode_rel 
            ON games.id = game_gamemode_rel.game_id
        INNER JOIN gamemodes 
            ON game_gamemode_rel.mode_id = gamemodes.id 
        WHERE 
            (users_games_rel.users_id = ?) 
            AND (games.name LIKE ?) 
            AND (gamemodes.id > 1) 
        LIMIT 25;""", (interaction.user.id, f"%{game}%" ))
        print(cur)
        choices = {}
        for row in cur:
            choices[f"{row[0]} ({row[3]})"] = str(row[1]) + "@" + str(row[2])
        return await interaction.response.send_autocomplete(choices)

    async def add_game_autocomplete_no_gm(self, interaction: nextcord.Interaction, game: str, ):
        cur = await db.raw_execute("""
        SELECT DISTINCT 
            games.name, games.id FROM games 
        INNER JOIN users_games_rel 
            ON games.id = users_games_rel.games_id 
        INNER JOIN game_gamemode_rel 
            ON games.id = game_gamemode_rel.game_id
        INNER JOIN gamemodes 
            ON game_gamemode_rel.mode_id = gamemodes.id 
        WHERE 
            (users_games_rel.users_id = ?) 
            AND (games.name LIKE ?) 
            AND (gamemodes.id > 1) 
        LIMIT 25;""", (interaction.user.id, f"%{game}%" ))
        print(cur)
        choices = {}
        for row in cur:
            choices[row[0]] = str(row[1])
        return await interaction.response.send_autocomplete(choices)

    @multiplayer.subcommand()
    async def ping(_, __): pass

    @ping.subcommand()
    async def game(self, interaction: nextcord.Interaction, game = nextcord.SlashOption("game", description="A Game to add to your account", autocomplete=True, autocomplete_callback=add_game_autocomplete_no_gm)):
        # This is VERY MUCH a hack, but it works so well I'm keeping it
        cur = await db.raw_execute("""
        INSERT INTO notifications (user_id, kind, foreign_id)
        VALUES (?, ?, ?)
        """, (interaction.user.id, "games", int(game) )) # Keeping it close to home, this is, once as well, a query I rawdogged out of the schema. Who even needs E-R-Diagrams, it's just six tables in one query.
        await interaction.response.send_message(":white_check_mark:", ephemeral=True)

    @multiplayer.subcommand()
    async def exclude_user(self, interaction: nextcord.Interaction, user: nextcord.Member):
        await db.raw_execute("""
        INSERT INTO notifications (user_id, kind, foreign_id)
        VALUES (?, ?, ?)
        """, (interaction.user.id, "exclude_user", int(user.id) )) # what even is polymorphism
        await interaction.response.send_message(":white_check_mark:", ephemeral=True)


    @multiplayer.subcommand()
    async def matchmake(self, interaction: nextcord.Interaction, game = nextcord.SlashOption("game", description="A Game to add to your account", autocomplete=True, autocomplete_callback=add_game_autocomplete)):
        gid, mode = game.split("@")
        await interaction.response.send_message(":warning: `/multiplayer matchmake` is deprecated and will be replaced by `/multiplayer matchmake2` soon")
        cur = await db.raw_execute("""
        SELECT DISTINCT 
            users.id, games.name FROM users 
        INNER JOIN users_games_rel 
            ON users.id = users_games_rel.users_id 
        INNER JOIN games 
            ON games.id = users_games_rel.games_id 
        INNER JOIN users_gamemodes_rel
            ON users.id = users_gamemodes_rel.users_id
        INNER JOIN game_gamemode_rel 
            ON games.id = game_gamemode_rel.game_id
        INNER JOIN gamemodes 
            ON game_gamemode_rel.mode_id = gamemodes.id 
        WHERE 
            (users.id != ?) 
            AND (games.id = ?) 
            AND (gamemodes.id = ?) 
            AND (users_gamemodes_rel.gamemodes_id = gamemodes.id)
        """, (interaction.user.id, int(gid), int(mode) )) # Keeping it close to home, this is, once as well, a query I rawdogged out of the schema. Who even needs E-R-Diagrams, it's just six tables in one query.
        # TODO(database) Rewrite this query above to work with polymorphic notifications table. I have no idea hwo.
        print(cur)
        if not cur:
            return await interaction.followup.send(f'No matches found :c', ephemeral=True)
            
        await interaction.followup.send(f'The following members will be invited to your `{cur[0][1]}` session: ' + ",".join(map(lambda i: f"<@{i[0]}>", cur)), ephemeral=True)
        for m in cur:
            member = interaction.guild.get_member(m[0])
            await member.send(f"{interaction.user.mention} wants to play {m[1]} with you.")
   
    @multiplayer.subcommand()
    async def matchmake2(self, interaction: nextcord.Interaction, game = nextcord.SlashOption("game", description="A Game to add to your account", autocomplete=True, autocomplete_callback=add_game_autocomplete)):
        gid, mode = game.split("@")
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
            -- AND users.id != ? (TODO remove when works)
        """, (int(gid), )) 
        game_genres = {
            row[0]
            for row in await db.get_game_genres(int(gid))
        }
        print(cur)
        if not cur:
            return await interaction.response.send_message(f'No matches found :c', ephemeral=True)


        rules = { # TODO this is a small and potentially inaccurate Tree.
            "operator": "AND",
            "conditions": [
                {
                    "operator": "PREDICATE",
                    "name": "owns_game",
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
        for (user, game_name, game_id, foreign_kind, foreign_id) in cur:
            print((user, game_name, game_id, foreign_kind, foreign_id))
            if user not in context: # Jesus fucking christ this is miserable
                context[user] = {
        "owns_game": True,
        "excluded": False,
        "likes_genre": False,
        "likes_game": False,
        "likes_gamemode": False,
        "user_excluded": []
    }
            context[user]["excluded"] |= (
                foreign_kind == "game_exclusions"
                and game_id == foreign_id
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
                if interaction.user.id not in userctx["user_excluded"] and user not in context[interaction.user.id]["user_excluded"] and user != interaction.user.id:
                    print("Found match")
                    matches.append(user)
        if matches:
            await interaction.response.send_message(f'The following members will be invited to your `{cur[0][1]}` session: ' + ",".join(map(lambda i: f"<@{i}>", matches)), ephemeral=True)
            for m in matches:
                member = interaction.guild.get_member(m)
                await member.send(f"{interaction.user.mention} wants to play {cur[0][1]} with you.")
        else:
            await interaction.response.send_message(":x: No matches found")
def setup(client):
    client.add_cog(MultiplayerCog(client))