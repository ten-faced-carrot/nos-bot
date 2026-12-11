import nextcord
from nextcord.ext import commands
import asyncio

from nextcord.utils import MISSING
from nextcord.http import Route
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

def build_notifications_payload(ephemeral: bool = True) -> dict:
    """
    Build a raw Components V2 object because nextcord hasn't integrated those yet.
    """
    # 32768 (1 << 15) = IS_COMPONENTS_V2 | 64 (1 << 6) = EPHEMERAL
    flags = (1 << 15) | (1 << 6) if ephemeral else (1 << 15)

    return {
        "flags": flags,
        "components": [
            {
                "type": 17,  # Container (acts like the embed box)
                "accent_color": 0x5865F2,  # Left border color (Blurple/Purple)
                "components": [
                    {
                        "type": 10,  # Text Display (Markdown supported)
                        "content": (
                            "### 🔔 Notifications\n"
                            "You get game pings when your Discord status is one of the ones picked below."
                        ),
                    },
                    {
                        "type": 1,  # Action Row 1 (Select Menu inside the container)
                        "components": [
                            {
                                "type": 3,  # String Select
                                "custom_id": "status_select",
                                "placeholder": "Pick allowed statuses...",
                                "min_values": 1,
                                "max_values": 4,
                                "options": [
                                    {"label": "Online", "value": "0", "emoji": {"name": "🟢"}, "default": True},
                                    {"label": "Idle", "value": "1", "emoji": {"name": "🌙"}, "default": True},
                                    {"label": "Do Not Disturb", "2": "dnd", "emoji": {"name": "⛔"}},
                                    {"label": "Offline / Invisible", "value": "3", "emoji": {"name": "⚫"}},
                                ],
                            }
                        ],
                    },
                    {
                        "type": 1,  # Action Row 2 (Buttons inside the container)
                        "components": [
                            {
                                "type": 2,  # Button
                                "style": 1,  # Primary (Blurple)
                                "custom_id": "edit_schedule_btn",
                                "label": "Edit weekly schedule",
                                "emoji": {"name": "📅"},
                            },
                            {
                                "type": 2,
                                "style": 2,  # Secondary (Gray)
                                "custom_id": "toggle_vc_btn",
                                "label": "Don't ping me while I'm in a VC: OFF",
                                "emoji": {"name": "🎧"},
                            },
                        ],
                    },
                ],
            }
        ],
    }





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



class MultiplayerSetup(nextcord.ui.View):
    def __init__(self, member: nextcord.Member, client: commands.AutoShardedBot):
        super().__init__()
        self.member = member
        self.client = client
        @self.client.event
        async def on_interaction(interaction: nextcord.Interaction):
            # Only intercept component interactions (type 3)
            if interaction.type != nextcord.InteractionType.component:
                return

            data = interaction.data or {}
            custom_id = data.get("custom_id")

            if custom_id == "status_select":
                selected_values = data.get("values", [])
                for value in data.get("options", selected_values):
                    cur = await db.raw_execute(f"SELECT 1 FROM notifications WHERE user_id = ? AND kind = 'presence' AND foreign_id = ?", (interaction.user.id, int(value["value"]))) # TODO(db) rename notifications to preferences
                    if cur and value["value"] not in selected_values:
                        await db.raw_execute(f"DELETE FROM notifications WHERE user_id = ? AND kind = 'presence' AND foreign_id = ?", (interaction.user.id, int(value["value"])))
                    elif value["value"] in selected_values and not cur:
                        await db.raw_execute(f"INSERT INTO notifications(user_id, kind, foreign_id) VALUES(?, 'presence', ?)", (interaction.user.id, int(value["value"])))
                    
                await interaction.response.send_message(
                    f"You will be pinged when your Status is either of the following: **{', '.join(selected_values)}**",
                    ephemeral=True,
                )

            elif custom_id == "edit_schedule_btn":
                await interaction.response.send_message("Opening schedule editor...", ephemeral=True)

            elif custom_id == "toggle_vc_btn":
                await interaction.response.send_message("Toggled VC ping setting!", ephemeral=True)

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



    @nextcord.ui.button(label="Edit notification Preferences")
    async def notCFG(self, _, interaction: nextcord.Interaction):
        try:
            route = Route(
                "POST",
                "/interactions/{interaction_id}/{interaction_token}/callback",
                interaction_id=interaction.id,
                interaction_token=interaction.token,
            )
            payload = {
                "type": 4,  # CHANNEL_MESSAGE_WITH_SOURCE
                "data": build_notifications_payload(ephemeral=True),
            }
            await self.client.http.request(route, json=payload)

        except Exception as e:
            await interaction.response.send_message(":x:", ephemeral = True)
            raise e


