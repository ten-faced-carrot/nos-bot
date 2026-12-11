"""
Basic Ticketing System


Honi soit qui mal y pense
"""


import nextcord
from utils import db
import config
import os
from datetime import datetime

class OpenTicket(nextcord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)


    @nextcord.ui.button(label="Create a ticket", style=nextcord.ButtonStyle.blurple, custom_id="ticket_button")
    async def ticketBtn(self, button, interaction: nextcord.Interaction):
        ticket = nextcord.utils.get(interaction.guild.text_channels, name=f"ticket-{interaction.user.name}")
        if ticket is not None: return await interaction.response.send_message(f"You already have a ticket open at {ticket.mention}", ephemeral=True)
        admin_role = interaction.guild.get_role(config.TICKET_ROLE)
        overrides = {
            interaction.guild.default_role: nextcord.PermissionOverwrite(view_channel = False),
            interaction.user: nextcord.PermissionOverwrite(view_channel = True, send_messages = True, attach_files = True, embed_links = True),
            admin_role: nextcord.PermissionOverwrite(view_channel = True, send_messages = True, attach_files = True, embed_links = True, read_message_history = True),
            interaction.guild.me: nextcord.PermissionOverwrite(view_channel = True, send_messages = True, attach_files = True, embed_links = True, read_message_history = True),
        }
        channel = await interaction.guild.create_text_channel(name=f"ticket-{interaction.user.name}", overwrites=overrides, reason=f"Ticket for {interaction.user}")
        await channel.send(f"> {admin_role.mention}, {interaction.user.mention} created a ticket!", view=CloseTicket())
        await interaction.response.send_message(f'Created a ticket at {channel.mention}', ephemeral=True)


class ConfirmClose(nextcord.ui.View):
    def __init__(self, *, auto_defer = True, prevent_update = True):
        super().__init__(timeout=None, auto_defer=auto_defer, prevent_update=prevent_update)

    @nextcord.ui.button(label="Confirm", style=nextcord.ButtonStyle.red, custom_id="confirm_close")
    async def confirm_close(self, button, interaction):
        try:
            await interaction.channel.delete()
        except: await interaction.response.send_message("Channel deletion failed - do I have `manage_channels` permissions?", ephemeral = True)

class CloseTicket(nextcord.ui.View):
    def __init__(self, *, timeout = 180, auto_defer = True, prevent_update = True):
        super().__init__(timeout=None, auto_defer=auto_defer, prevent_update=prevent_update)

    @nextcord.ui.button(label="Close Ticket", style= nextcord.ButtonStyle.danger, custom_id="close")
    async def close_ticket(self, button, interaction: nextcord.Interaction):
        embed = nextcord.Embed(title="Are you sure you want to close this ticket?", color=nextcord.Colour.blurple())
        await interaction.response.send_message(embed=embed, view=ConfirmClose())

    @nextcord.ui.button(label="Transcribe Ticket", style= nextcord.ButtonStyle.blurple, custom_id="transcript")
    async def transcribe_ticket(self, button, interaction: nextcord.Interaction):
        await interaction.response.defer()
        try:
            fd = os.open(f"{interaction.channel_id}.md", os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(f"# Transcript of {interaction.channel.name}:\n\n")
                async for message in interaction.channel.history(oldest_first=True, limit=None):
                    created = datetime.strftime(message.created_at, "%m/%d/%Y at %H:%M:%S")
                    if message.edited_at:
                        edited = datetime.strftime(message.edited_at, "%m/%d/%Y at %H:%M:%S")
                        f.write(f"{message.author} on {created}: {message.clean_content} (Edited at {edited})  \n")
                    else:
                        f.write(f"{message.author} on {created}: {message.clean_content}  \n")
                generated = datetime.now().strftime("%m/%d/%Y at %H:%M:%S")
                f.write(f"\n*Generated at {generated} by {interaction.user}*\n*Date format: MM/DD/YYYY - Time Zone: UTC*")
            fd = os.open(f"{interaction.channel_id}.md", os.O_RDONLY, 0o600)
            with os.fdopen(fd, "rb") as f:
                await interaction.followup.send(file=nextcord.File(f, f"{interaction.channel.name}.md"))
        except FileExistsError:
            return await interaction.followup.send("A transcript is already being written!", ephemeral=True)
        try:
            os.remove(f"{interaction.channel_id}.md")
        except FileNotFoundError:
            pass