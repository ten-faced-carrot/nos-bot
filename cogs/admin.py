

import nextcord
from nextcord.ext import commands
import psutil
from utils import db
import contextlib, io
    
class Admin_cog(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        super().__init__()

    @nextcord.slash_command()
    async def ps(self, inter):
        embed = nextcord.Embed(title="Process & Sys Info")
        embed.add_field(name="Machine", value="NixOS 26.05 \"Yarara\"")
        embed.add_field(name="Server Name", value="EVA-01")
        embed.add_field(name="MOTD", value="2.22 - You can (not) deploy")
        embed.add_field(name="Uptime", value=f"<t:{int(psutil.boot_time())}:R>")
        embed.add_field(name="Memory Usage", value=f"{psutil.virtual_memory().used}/{psutil.virtual_memory().total}")

        await inter.response.send_message(embed=embed, ephemeral = True)

    @commands.command()
    async def healthcheck(self, ctx): # Voice Channel Generator Command
        await ctx.reply("Sent a report to your DMs!")
        await ctx.author.send("https://i.pinimg.com/originals/78/3d/4f/783d4f34998ae3b3b576e400db0d81df.gif")

    @commands.command(name="evil-eval")
    @commands.is_owner()
    async def _eval(self, ctx, *, cmd):
        assembled = ""
        mode = eval
        imports = []
        ign = False
        for i, c in enumerate(cmd.split()):
            if c == "-exec":
                mode = exec
            elif c == "-L":
                mode = exec
                imports.append(cmd.split()[i+1])
                ign = True
            else:
                if ign:
                    ign = False
                else:
                    assembled += c + " "
        try:
            if imports:
                for lib in imports:
                    assembled = f"import {lib}\n" + assembled
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = mode(assembled, globals(), locals())
            stdout = output.getvalue()

            if mode == eval and result is not None:
                stdout += str(result)

            await ctx.reply(f"```\n{stdout or 'No output'}\n```")

        except Exception as e:
            await ctx.reply(f"```py\n{type(e).__name__}: {e}\n```")


def setup(client):
    client.add_cog(Admin_cog(client))