import nextcord
from nextcord.ext import commands, menus
from utils import db
from itertools import islice
import json

def take(n, iterable):
    """Return the first n items of the iterable as a list."""
    return list(islice(iterable, n))

class EmbedPageSource(menus.ListPageSource):
    def __init__(self, entries):
        super().__init__(entries, per_page=5)

    
    async def format_page(self, menu, entries):
        embed = nextcord.Embed(title="Your Games")
        for entry in entries:
            desc_string = f"""
{entry[3]}

Genres:
""" 
            for g in json.loads(entry[4]):
                desc_string += f"\n🔺 {g['name']}"

            desc_string += "\n\n**Gamemodes**"
            for m in json.loads(entry[5]):
                print(m)
                desc_string += f"\n🔺 {m['name']}"
            
            desc_string += "\n\n**Game Engines**"
            if engines := json.loads(entry[6]):
                for m in engines:
                    desc_string += f"\n🔺 {m['name']}"
            else:
                desc_string += "\n🔺Not found"
            desc_string += "\n\n**Platforms**"
            if engines := json.loads(entry[7]):
                print(engines)
                for m in list({tuple(sorted(d.items())): d for d in engines}.values()): # Such a pain because somehow SELECT DISTINCT doesnt care
                    desc_string += f"\n🔺 {m['name']}"
            else:
                desc_string += "\n🔺Not found"
            desc_string += f"\n\n[Find this game on IGDB](https://www.igdb.com/games/{entry[1]})"
            embed.add_field(name=entry[2], value=desc_string[:1024], inline=True)
        embed.set_footer(text=f"Page {menu.current_page + 1}/{self.get_max_pages()}")
        return embed

categories = [None, 'Console', 'Arcade', 'Platform', 'Operating System', 'Portable Console', 'Computer']

class PlatformCollection(menus.ListPageSource):
    def __init__(self, entries):
        super().__init__(entries, per_page=5)

    
    async def format_page(self, menu, entries):
        embed = nextcord.Embed(title="Your Platforms")
        for entry in entries:
            desc_string = f"""
{entry[2]} {(('('+entry[4]+')') if entry[4] != entry[2] else '')}
{categories[entry[3]]} (Generation {entry[5]})
""" 
            desc_string += f"\n\n[Read more IGDB](https://www.igdb.com/platforms/{entry[1]})"
            embed.add_field(name=entry[2], value=desc_string[:1024], inline=True)
        embed.set_footer(text=f"Page {menu.current_page + 1}/{self.get_max_pages()}")
        return embed

class GameMode(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        super().__init__()

    @nextcord.slash_command()
    async def collection(self, ctx):
        pass

    @collection.subcommand()
    async def cards(self, interaction: nextcord.Interaction):
        pass

    
    @collection.subcommand()
    async def platforms(self, interaction: nextcord.Interaction):
        msg = await interaction.response.send_message("Querying Database...", ephemeral=True)

        pf = await db.raw_execute("""
SELECT platforms.id, platforms.slug, platforms.name, platforms.category, platforms.abbreviation, platforms.generation, platforms.summary
FROM users_platforms_rel

JOIN platforms
    ON platforms.id = users_platforms_rel.platforms_id

WHERE users_platforms_rel.users_id = ?;
""", (interaction.user.id, ))
        pages = menus.ButtonMenuPages(
            source=PlatformCollection(pf),
            clear_buttons_after = True
        )

        await msg.edit(content="Displaying Pages:")
        await pages.start(interaction=interaction)



    @collection.subcommand()
    async def games(self, interaction: nextcord.Interaction):
        msg = await interaction.response.send_message("Querying Database...", ephemeral=True)

        # Abandon hope all ye who enter here
        games = await db.raw_execute("""
SELECT DISTINCT
    games.id,
    games.slug,
    games.name,
    games.description,

    (
        SELECT json_group_array(
            json_object(
                'id', genres.id,
                'slug', genres.slug,
                'name', genres.display_name
            )
        )
        FROM game_genre_rel
        JOIN genres
            ON genres.id = game_genre_rel.genre_id
        WHERE game_genre_rel.game_id = games.id
    ) AS genres,
    (
        SELECT json_group_array(
            json_object(
                'id', gamemodes.id,
                'slug', gamemodes.slug,
                'name', gamemodes.name
            )
        )
        FROM game_gamemode_rel
        JOIN gamemodes
            ON gamemodes.id = game_gamemode_rel.mode_id
        WHERE game_gamemode_rel.game_id = games.id
    ) AS gamemodes,

    (
        SELECT json_group_array(
            json_object(
                'id', game_engines.id,
                'slug', game_engines.slug,
                'name', game_engines.name
            )
        )
        FROM games_game_engines_rel
        JOIN game_engines
            ON game_engines.id = games_game_engines_rel.game_engines_id
        WHERE games_game_engines_rel.games_id = games.id
    ) AS engines,
    (
            SELECT DISTINCT json_group_array(
                json_object(
                    'id', platforms.id,
                    'slug', platforms.slug,
                    'name', platforms.name
                )
            )
            FROM games_platforms_rel
            JOIN platforms
                ON platforms.id = games_platforms_rel.platforms_id
            INNER JOIN users_platforms_rel
                ON users_platforms_rel.users_id = users_games_rel.users_id
            WHERE games_platforms_rel.games_id = games.id
        ) AS platforms

FROM users_games_rel

JOIN games
    ON games.id = users_games_rel.games_id

WHERE users_games_rel.users_id = ?;
        """, (interaction.user.id,))
        pages = menus.ButtonMenuPages(
            source=EmbedPageSource(games),
            clear_buttons_after = True
        )

        await msg.edit(content="Displaying Pages:")
        await pages.start(interaction=interaction)


def setup(client):


    async def add_platform_autocomplete(interaction: nextcord.Interaction, platform: str):
        cur = await db.raw_execute("SELECT name, id FROM platforms WHERE name LIKE ? LIMIT 25", (f"%{platform}%", ))
        print(cur)
        choices = {}
        for row in cur:
            choices[row[0]] = str(row[1])
        return await interaction.response.send_autocomplete(choices)

    @client.slash_command()
    async def add_platform(interaction: nextcord.Interaction, platform = nextcord.SlashOption("platform", description="A Platform to add to your account", autocomplete=True, autocomplete_callback=add_platform_autocomplete)):
        await db.raw_execute("INSERT OR IGNORE INTO users (id) VALUES (?)", (interaction.user.id, ))
        await db.generic_junction_insert(("users", "platforms"), interaction.user.id, [int(platform)], commit=True)

        await interaction.response.send_message(f"Linked! View with /collection platforms", ephemeral=True)


    async def add_game_autocomplete(interaction: nextcord.Interaction, game: str):
        cur = await db.raw_execute("SELECT name, id FROM games WHERE name LIKE ? LIMIT 25", (f"%{game}%", ))
        print(cur)
        choices = {}
        for row in cur:
            choices[row[0]] = str(row[1])
        return await interaction.response.send_autocomplete(choices)

    @client.slash_command()
    async def add_game(interaction: nextcord.Interaction, game = nextcord.SlashOption("game", description="A Game to add to your account", autocomplete=True, autocomplete_callback=add_game_autocomplete)):
        await db.raw_execute("INSERT OR IGNORE INTO users (id) VALUES (?)", (interaction.user.id, ))
        await db.generic_junction_insert(("users", "games"), interaction.user.id, [int(game)], commit=True)

        await interaction.response.send_message(f"Linked! View with /collection games", ephemeral=True)

    client.add_cog(GameMode(client))