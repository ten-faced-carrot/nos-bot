import nextcord
from nextcord.ext import commands
import asyncio

from nextcord.utils import MISSING
from utils import sessiondata, db

class GenreAddUI(nextcord.ui.View):
    def __init__(self, member: nextcord.Member, client: commands.AutoShardedBot):
        super().__init__()
        self.member = member

    @classmethod
    async def create(cls, member, client):
        c = cls(member, client)
        await c.init()
        return c
    
    async def init(self):
        genreOptions = []
        print("Initializinh...")
        for item in await db.raw_execute("SELECT display_name,slug FROM genres;"): 
            print(item)
            genreOptions.append(
                nextcord.SelectOption(
                    label=item[0],
                    value=item[1],
                )
            )
        self.genres = nextcord.ui.StringSelect(placeholder="Select Genres you enjoy", options=genreOptions, max_values=len(genreOptions), custom_id="genres")
        self.genres.callback = self.genres_callback
        self.add_item(self.genres)

                
    async def get_genre_id(self, db, slug: str):
        print(slug)
        return (await db.raw_execute("SELECT id FROM genres WHERE slug = ?", (slug, )))[0][0]



    async def genres_callback(self, interaction: nextcord.Interaction, defer = True):
        if defer:
            await interaction.response.defer()
        await db.add_user_genres(interaction.user.id, [await self.get_genre_id(db, slug) for slug in self.genres.values])
        if defer:
            await interaction.followup.send(":white_check_mark:", ephemeral=True)
        self.stop()

class GamemodeAddUI(nextcord.ui.View):
    def __init__(self, member: nextcord.Member, client: commands.AutoShardedBot):
        super().__init__(timeout=180)
        self.member = member

    @classmethod
    async def create(cls, member, client):
        c = cls(member, client)
        await c.init()
        return c
    
    async def init(self):
        mpOptions = []
        gmodes_enabled = await db.raw_execute("""
SELECT gamemodes.*
        FROM gamemodes
        JOIN users_gamemodes_rel
            ON gamemodes.id = users_gamemodes_rel.gamemodes_id
        WHERE users_gamemodes_rel.users_id = ?
""", (self.member.id, ))
        print(gmodes_enabled)
        for (id, slug, name) in await db.raw_execute("SELECT id, slug, name FROM gamemodes WHERE slug != 'single-player'"): 
            
            mpOptions.append(
                nextcord.SelectOption(
                    label=name,
                    value=id,
                    
                    default=bool((id, name, slug) in gmodes_enabled)
                )
            )
        
        self.mPings = nextcord.ui.StringSelect(placeholder="Select the vibe", options=mpOptions, max_values=len(mpOptions), custom_id="gamemodes")
        self.mPings.callback = self.mPings_callback

        self.add_item(self.mPings)
                

    async def mPings_callback(self, interaction: nextcord.Interaction, defer = True):
        if defer:
            await interaction.response.defer()
        for item in self.mPings.options:
            cur = await db.raw_execute(f"SELECT 1 FROM notifications WHERE user_id = ? AND kind = 'gamemodes' AND foreign_id = ?", (interaction.user.id, int(item.value))) # TODO(db) rename notifications to preferences
            if cur and str(item.value) not in self.mPings.values:
                await db.raw_execute(f"DELETE FROM notifications WHERE user_id = ? AND kind = 'gamemodes' AND foreign_id = ?", (interaction.user.id, int(item.value)))
            elif str(item.value) in self.mPings.values and not cur:
                await db.raw_execute(f"INSERT INTO notifications(user_id, kind, foreign_id) VALUES(?, 'gamemodes', ?)", (interaction.user.id, int(item.value)))
        if defer:
            await interaction.followup.send(":white_check_mark:", ephemeral=True)


class GameSelectView(nextcord.ui.View):
    def __init__(self, options, page=0, member=None, client: commands.AutoShardedBot=None):
        super().__init__(timeout=180)
        self.member: nextcord.Member = member
        self.client = client
        self.options = options
        self.page = page
        self.max_pages = (len(options) - 1) // 25

        self.update_select()

    def update_select(self):
        self.clear_items()

        start = self.page * 25
        page_options = self.options[start:start + 25]

        self.select = nextcord.ui.Select(
            placeholder=f"Select an option (Page {self.page + 1})",
            custom_id="gameSelect",
            options=[
                nextcord.SelectOption(label=option[0], value=option[1])
                for option in page_options
            ],
            max_values=len(page_options)
        )
        self.select.callback = self.select_callback
        self.add_item(self.select)

        if self.page > 0:
            self.add_item(PreviousButton(self))

        if self.page < self.max_pages:
            self.add_item(NextButton(self))

    async def select_callback(self, interaction: nextcord.Interaction):
        await interaction.response.defer()
        for item in self.select.options:
            cur = await db.raw_execute(f"SELECT 1 FROM notifications WHERE user_id = ? AND kind = 'games' AND foreign_id = ?", (interaction.user.id, int(item.value))) # TODO(db) rename notifications to preferences
            if cur and str(item.value) not in self.select.values:
                await db.raw_execute(f"DELETE FROM notifications WHERE user_id = ? AND kind = 'games' AND foreign_id = ?", (interaction.user.id, int(item.value)))
            elif str(item.value) in self.select.values and not cur:
                await db.raw_execute(f"INSERT INTO notifications(user_id, kind, foreign_id) VALUES(?, 'games', ?)", (interaction.user.id, int(item.value)))
        await interaction.followup.send(":white_check_mark:", ephemeral=True)

class AvailSelect(nextcord.ui.View):
    def __init__(self, *, options, page=0, member=None, client: commands.AutoShardedBot=None):
        super().__init__(timeout=None)

    


class NextButton(nextcord.ui.Button):
    def __init__(self, view):
        super().__init__(label="Next", style=nextcord.ButtonStyle.primary)
        self.parent_view = view

    async def callback(self, interaction: nextcord.Interaction):
        self.parent_view.page += 1
        self.parent_view.update_select()
        await interaction.response.edit_message(view=self.parent_view)


class PreviousButton(nextcord.ui.Button):
    def __init__(self, view):
        super().__init__(label="Previous", style=nextcord.ButtonStyle.secondary)
        self.parent_view = view

    async def callback(self, interaction: nextcord.Interaction):
        self.parent_view.page -= 1
        self.parent_view.update_select()
        await interaction.response.edit_message(view=self.parent_view)



class ExcludePlayers(nextcord.ui.View):
    def __init__(self, member: nextcord.Member, client: commands.AutoShardedBot):
        super().__init__()
        self.member = member
        self.client = client


class MultiplayerSetup(nextcord.ui.View):
    def __init__(self, member: nextcord.Member, client: commands.AutoShardedBot):
        super().__init__()
        self.member = member
        self.client = client

    @classmethod
    async def create(cls, member, client):
        c = cls(member, client)
        return c


    @nextcord.ui.button(label="Select a Genre")
    async def gSelect(self, _, interaction: nextcord.Interaction):
        try:
            await interaction.response.send_message("What genres do you want to be pinged for?", view=await GenreAddUI.create(self.member, self.client), ephemeral=True)
        except Exception as e:
            await interaction.response.send(":x:", ephemeral = True)
            raise e



    @nextcord.ui.button(label="Select a Game")
    async def gameSelect(self, _, interaction: nextcord.Interaction):
        try:
            await interaction.response.send_message("Querying Databse, this can take a second...", ephemeral=True)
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
                    AND (gamemodes.id > 1) 
                    """, (interaction.user.id,))
            if not cur:
                return await interaction.followup.send(f":x: You don't own any multiplayer video games!")
            await interaction.followup.send(view=GameSelectView(list((f"{i[0]}",str(i[1])) for i in cur), 0, self.member, self.client), ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(":x:", ephemeral = True)
            raise e



    @nextcord.ui.button(label="Select a Gamemode")
    async def gmSelect(self, _, interaction: nextcord.Interaction):
        try:
            await interaction.response.send_message("What's the vibe for today?", view=await GamemodeAddUI.create(self.member, self.client), ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(":x:", ephemeral = True)
            raise e


