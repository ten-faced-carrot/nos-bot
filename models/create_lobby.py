from models.manage_vc import ManageVoiceChannel
import nextcord
from nextcord.ext import commands
import config
from utils import db, matchmake
import nextcord
from nextcord.ext import commands

class JoinChannelView(nextcord.ui.View):
    def __init__(self, channel: nextcord.StageChannel):
        super().__init__()
        self.channel = channel
        self.add_item(nextcord.ui.Button(url=self.channel.jump_url, label="Join Channel"))

class SelectView(nextcord.ui.View):
    def __init__(self, options, page=0, member=None, client: commands.AutoShardedBot=None, controller = None):
        assert controller is not None
        super().__init__(timeout=180)
        self.member: nextcord.Member = member
        self.client = client
        self.options = options
        self.page = page
        self.max_pages = (len(options) - 1) // 25
        self.controller = controller

        self.update_select()

    def update_select(self):
        self.clear_items()

        start = self.page * 25
        page_options = self.options[start:start + 25]

        select = nextcord.ui.Select(
            placeholder=f"Select an option (Page {self.page + 1})",
            custom_id="gameSelect",
            options=[
                nextcord.SelectOption(label=option[0], value=option[1])
                for option in page_options
            ]
        )
        select.callback = self.select_callback
        self.add_item(select)

        if self.page > 0:
            self.add_item(PreviousButton(self))

        if self.page < self.max_pages:
            self.add_item(NextButton(self))

    async def select_callback(self, interaction: nextcord.Interaction):
        selected = interaction.data["values"][0]
        gid,gmid,gname,gmname = selected.split("@", maxsplit=3)
        guild = self.client.get_guild(config.GUILD_ID)
        category: nextcord.CategoryChannel = nextcord.utils.get(guild.categories, id=config.VC_CATEGORY_ID)
        if not self.member.voice:
            return await interaction.response.send_message(":x: You must be in a voice channel!") 
        chnl = await category.create_stage_channel(name=f"{gmname} • {gname}", topic=gmname)
        await chnl.edit(topic=f'{self.member.display_name} is hosting!') 

        if not self.member.voice:
            return await interaction.response.send_message(":x: You must be in a voice channel!") 
        await self.member.move_to(chnl) # BLATANTLY ignoring the TOCTOU Error. Acceptable for now, because if it happened, this coroutine would crash, the user tries again, works.
        await self.member.edit(suppress=False)
        self.controller.add(str(chnl.id), self.member)

        await interaction.response.send_message(
            f"Lobby created - Searching for matches...",
            ephemeral=True
        )
        matches = await matchmake.find_matches(gid, gmid, interaction.user.id)
        if not matches:
            return await interaction.followup.send(":x: No matches found")
        matchmembers = list(map(lambda m: self.member.guild.get_member(m), matches))
        for match in matchmembers:
            await match.send(f'{self.member} is hosting a {gmname} session of {gname} - Do you want to join?', view=JoinChannelView(channel=chnl)) # TODO(ui/ux) make this message prettier bomboclat wallahi
        await interaction.followup.send(f"The following players will be invited to your session: " + ",".join(map(lambda m: m.mention, matchmembers)), ephemeral=True)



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

class CreateLobby(nextcord.ui.View):
    def __init__(self, member: nextcord.Member, client: commands.AutoShardedBot, controller, mp_controller):
        super().__init__()
        self.member = member
        self.client = client
        self.controller = controller

        self.mp_controller = mp_controller
        self.channel = None

    @nextcord.ui.button(label="Create a Voice channel", style=nextcord.ButtonStyle.blurple)
    async def mkVoice(self, button: nextcord.Button, interaction: nextcord.Interaction):
        await interaction.response.send_message("Voice channel created!")
        guild = self.client.get_guild(config.GUILD_ID)
        category = nextcord.utils.get(guild.categories, id=config.VC_CATEGORY_ID)
        lobby_counter = 1
        for vc in category.voice_channels:
            if vc.name.startswith("Lobby"): lobby_counter += 1
        self.channel = await category.create_voice_channel(name=f"Lobby {lobby_counter}")

        if self.member.voice:
            await self.member.move_to(self.channel)

            self.controller.add(str(self.channel.id), self.member)
            await self.channel.edit(name = "VC • "+ self.member.name)
            await interaction.channel.send(embed=nextcord.Embed(title="Control Panel", description="Bring this up anytime via `/panel`"), view=ManageVoiceChannel(self.member, self.client, self.controller))



    @nextcord.ui.button(label="Create a Multiplayer Lobby", style=nextcord.ButtonStyle.blurple)
    async def mkStage(self, button: nextcord.Button, interaction: nextcord.Interaction):
        await interaction.response.send_message("Let's create a multiplayer lobby together!")
        guild = self.client.get_guild(config.GUILD_ID)
        category = nextcord.utils.get(guild.categories, id=config.VC_CATEGORY_ID)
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
                AND (gamemodes.id > 1) 
                """, (interaction.user.id,))
        if not cur:
            return await interaction.followup.send(f":x: Multiplayer is not set up - run `/multiplayer configure` first!")
        await interaction.followup.send(view=SelectView(list((f"{i[0]} ({i[3]})", f'{i[1]}@{i[2]}@{i[3]}@{i[0]}') for i in cur), 0, self.member, self.client, self.controller)) # this is remarkably hacky, but unlike with autocompletes, the values never get shown

    
    @nextcord.ui.button(label="Abort", style=nextcord.ButtonStyle.danger)
    async def no_create_channel(self, button: nextcord.Button, interaction: nextcord.Interaction):
        await interaction.response.send_message("Aborted")
        if self.channel:
            await self.channel.delete()
        await self.stop()

        