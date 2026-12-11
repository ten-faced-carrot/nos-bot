import nextcord
from nextcord.ext import commands
from nextcord.utils import MISSING
from profanity import profanity
import traceback

class MemLimit(nextcord.ui.Modal):
    def __init__(self, vc: nextcord.VoiceChannel):
        self.vc = vc
        super().__init__("Set Member limit", timeout=300)
        self.new_limit = nextcord.ui.TextInput(label="New Member limit", placeholder="e.g. 4", min_length=1, max_length=2, required=True)
        self.add_item(self.new_limit)
    async def callback(self, interaction):
        new_limit = self.new_limit.value
        if not new_limit.isdigit():
            await interaction.response.send_message(
                "❌ Invalid input! Please enter numbers only.", ephemeral=True
            )
            return
        await self.vc.edit(user_limit=int(new_limit))
        await interaction.response.send_message(f":white_check_mark: Set new Member limit to {new_limit}", ephemeral=True)


class RenameChannel(nextcord.ui.Modal):
    def __init__(self, vc: nextcord.VoiceChannel):
        self.vc = vc
        super().__init__("Set Channel Name", timeout=300)
        self.new_limit = nextcord.ui.TextInput(label="New Name", placeholder="My rad discord party!", default_value=f"VC", max_length=100, required=False)
        self.add_item(self.new_limit)
    async def callback(self, interaction):
        new_name = self.new_limit.value
        
        if not new_name:
            new_name = f"{interaction.user.name}"
        new_name = profanity.censor(new_name)
        await self.vc.edit(name="VC • " + new_name)
        await interaction.response.send_message(f":white_check_mark: Set new name to {new_name}", ephemeral=True)


    

class ManageVoiceChannel(nextcord.ui.View):
    def __init__(self, member: nextcord.Member, client: commands.AutoShardedBot, controller):
        super().__init__()
        self.member = member
        self.client = client
        self.controller = controller
        self.voice_channel: nextcord.VoiceChannel = client.get_channel(int(controller.get_by_member(member)))

    async def on_error(self, error, item, interaction):
        if isinstance(error, nextcord.errors.NotFound):
            return await interaction.response.send_message(":warning: The channel has been closed by the host", ephemeral=True)
        else:
            print(f"Error: {error} / Item: {item}")
            print(f'Acting member: {self.member}')
            print(f'Controller state: {self.controller}')
            traceback.print_exception(error)
            return await interaction.response.send_message(":warning: An unhandled Error has occured. This incident has been reported.", ephemeral=True)

    @nextcord.ui.button(label="🔒 LOCK", style=nextcord.ButtonStyle.red)
    async def lock(self, button: nextcord.Button, interaction: nextcord.Interaction):
        if interaction.user.id != self.member.id:
            return await interaction.response.send_message(":x: Only the owner can lock the channel!", ephemeral=True)
        print("Finna lock")
        overwrite = self.voice_channel.overwrites_for(self.member.guild.default_role)
        overwrite.connect = False # HURR DURR WHO CARES ABOUT ROLES RAAAAAAAH
        await self.voice_channel.set_permissions(self.member.guild.default_role, overwrite=overwrite, reason="Channel locked by owner")
        await interaction.response.send_message(":white_check_mark: Locked!", ephemeral=True)

    @nextcord.ui.button(label="🔓 UNLOCK", style=nextcord.ButtonStyle.green)
    async def unlock(self, button: nextcord.Button, interaction: nextcord.Interaction):
        if interaction.user.id != self.member.id:
            return await interaction.response.send_message(":x: Only the owner can unlock the channel!", ephemeral=True)
        print("Finna unlock")
        overwrite = self.voice_channel.overwrites_for(self.member.guild.default_role)
        overwrite.connect = True
        await self.voice_channel.set_permissions(self.member.guild.default_role, overwrite=overwrite, reason="Channel unlocked by owner")
        await interaction.response.send_message(":white_check_mark: Unlocked!", ephemeral=True)

    
    @nextcord.ui.button(label="🖆 RENAME", style=nextcord.ButtonStyle.blurple)
    async def rename(self, button: nextcord.Button, interaction: nextcord.Interaction):
        if interaction.user.id != self.member.id:
            return await interaction.response.send_message(":x: Only the owner can rename the channel!", ephemeral=True)
        print("Name change called")
        await interaction.response.send_modal(RenameChannel(self.voice_channel))

    
    @nextcord.ui.button(label="🛑 LIMIT", style=nextcord.ButtonStyle.blurple)
    async def setlimit(self, button: nextcord.Button, interaction: nextcord.Interaction):
        if interaction.user.id != self.member.id:
            return await interaction.response.send_message(":x: Only the owner can edit the Member Limit!", ephemeral=True)
        print("Set Member Limit called")
        await interaction.response.send_modal(MemLimit(self.voice_channel))

    
    @nextcord.ui.button(label="🔰 RESET", style=nextcord.ButtonStyle.blurple)
    async def resetlimit(self, button: nextcord.Button, interaction: nextcord.Interaction):
        if interaction.user.id != self.member.id:
            return await interaction.response.send_message(":x: Only the owner can edit the Member Limit!")
        print("Reset Member Limit called")
        await self.voice_channel.edit(user_limit=0)
        await interaction.response.send_message(":white_check_mark: Member limit cleared", ephemeral=True)
        