

import nextcord
from nextcord.ext import commands
from dataclasses import dataclass
import config
import time

@dataclass(frozen=True)
class TagResult:
    user_id: int
    tag: str
    guild_id: int
    is_enabled: bool
    

class AutoTag(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        self.cache = {}
        self.cache_timeout = 60
        super().__init__()

    async def get_clantag(self, target: nextcord.User):
        raw_user = await self.client.http.get_user(target.id)
        
        primary_guild = raw_user.get("primary_guild")

        if primary_guild and primary_guild.get("tag"):
            tag = primary_guild["tag"]

            guild_id = primary_guild.get("identity_guild_id")
            is_enabled = primary_guild.get("identity_enabled")
            return TagResult(target.id, tag, guild_id, is_enabled)
        return None

    async def get_clantag_cached(self, target: nextcord.User): # Cache invalidation is HELLISH here, but better than 429...? There's a neat little TOCTOU "Error" here where you can actually change your clan tag quickly twice in a row, and get the role... until the next on_member_update occurs, but honestly?= I could care SO much less.
        if target.id in self.cache:
            if self.cache[target.id]["timestamp"] + self.cache_timeout < time.monotonic():
                self.cache[target.id] = {"tag": await self.get_clantag(target), "timestamp": time.monotonic()}
        else:
            self.cache[target.id] = {"tag": await self.get_clantag(target), "timestamp": time.monotonic()}
        return self.cache[target.id]["tag"]    

    @nextcord.slash_command()
    @commands.has_permissions(manage_roles = True)
    async def clantag(self, interaction: nextcord.Interaction, user: nextcord.Member = None):
        """Helper command to retrieve a user's clan tag"""
        target = user or interaction.user


        raw_user = await self.client.http.get_user(target.id)

        primary_guild = raw_user.get("primary_guild")

        if primary_guild and primary_guild.get("tag"):
            tag = primary_guild["tag"]

            guild_id = primary_guild.get("identity_guild_id")
            is_enabled = primary_guild.get("identity_enabled")
            
            if is_enabled:
                await interaction.response.send_message(f"**{target.name}** has Clan-Tag: `[{tag}]` (Guild ID: `{guild_id}`)")
            else:
                await interaction.response.send_message(f"**{target.name}** has Clan-Tag (`[{tag}]`), but isn't showing it (meanie!).")
        else:
            await interaction.response.send_message(f"**{target.name}** has no Clan Tag equipped")

    @commands.Cog.listener("on_member_update")
    async def on_member_update(self, before: nextcord.Member, after: nextcord.Member):
        if tag := await self.get_clantag_cached(after):
            if tag.tag == "8BIT":
                
                await after.add_roles(*list(filter(lambda r: r.id in config.REWARD_ROLES_FOR_8BIT and r not in (after.roles or []), after.guild.roles) or []))
            else:
                await after.remove_roles(*list(filter(lambda r: r.id in config.REWARD_ROLES_FOR_8BIT and r in (after.roles or []), after.guild.roles) or []))
                
        else:
            await after.remove_roles(*list(filter(lambda r: r.id in config.REWARD_ROLES_FOR_8BIT and r in (after.roles or []), after.guild.roles) or []))

def setup(client):
    client.add_cog(AutoTag(client))