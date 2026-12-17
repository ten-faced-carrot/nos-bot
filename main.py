import random
import nextcord
from models.giveaway import EnterGA
import secrets
from nextcord.ext import commands, tasks
import os
from dotenv import load_dotenv
import config
from models.create_lobby import CreateLobby
from models.manage_vc import ManageVoiceChannel
from models.post_stage_pings import QueryAddGMode
from utils import igdb, sessiondata, db as db_util
import aiosqlite
import datetime

load_dotenv()
if not nextcord.opus.is_loaded():
    nextcord.opus.load_opus("libopus.so")
intents = nextcord.Intents.all()

@tasks.loop(seconds=30)
async def update_presence():
    presences = [
        f'over {len(vc_controller.vc_sessions.keys())} Channels',
        '😐 Denn das is alles nur geklaut (eh-oh, eh-oh) 😐',
        'izzy is silly',
        'Nett hier',
        f'{len(await db_util.raw_execute("SELECT * FROM games;"))} games'
    ]
    await client.change_presence(activity=nextcord.Activity(type=nextcord.ActivityType.watching, name=secrets.choice(presences)))
    for channel in nextcord.utils.get(client.get_guild(config.GUILD_ID).categories, id=config.VC_CATEGORY_ID).voice_channels:
        if channel.name.startswith("Lobby") and not channel.members:
            print(f"  Pruning {channel.name}")
            await channel.delete()
    entries = await db_util.raw_execute("SELECT id, message_id, valid_until, winners, price FROM giveaway")
    for gid, mid, v_until, wCount, prize in entries:
        if v_until < datetime.datetime.now().timestamp():
            users = await db_util.raw_execute("SELECT users_id FROM users_giveaway_rel WHERE giveaway_id = ?", (gid, ))
            winners = random.choices(users, k=min(len(users), wCount))
            if not winners:
                continue
            await db_util.raw_execute("DELETE FROM giveaway WHERE id = ?", (gid, ))
            message = await (client.get_channel(config.GIVEAWAY_CHANNEL)).fetch_message(mid)
            description = f":tada: Congratulations! "
            for w in winners:
                description += f"<@{w[0]}>, "
            description = description.removesuffix(", ") + " won " + prize
            await message.reply(description)
            await message.edit(content=":warning: This giveaway has ended", view=None)
                

class VCSessionController:
    def __init__(self):
        self.vc_sessions = {}

    def add(self, vc_id, member):
        if str(vc_id) not in self.vc_sessions:
            self.vc_sessions[str(vc_id)] = []
        self.vc_sessions[str(vc_id)].append(member.id)

    def popstack(self, vc_id):
        self.vc_sessions[str(vc_id)].pop(0)
        print(len(self.vc_sessions[str(vc_id)]))
        if len(self.vc_sessions[str(vc_id)]) == 0: self.vc_sessions.pop(str(vc_id))
        return vc_id

    def get_by_member(self, member):
        return nextcord.utils.find(lambda m: self.vc_sessions[m][0] == member.id, self.vc_sessions.keys()) or 0

client = commands.Bot(command_prefix="nos ", intents=intents)
vc_controller = VCSessionController()
multiplayer_ctl = VCSessionController()
client.vc_controller = vc_controller

candidates_for_recommendation = {}
token = os.environ.get("TOKEN", "")
if not token:
    raise LookupError("No Bot token found")

@client.event
async def on_message(message: nextcord.Message):
    if message.author.bot: return
    
    if isinstance(message.channel, nextcord.channel.DMChannel):
        if channel_id := vc_controller.get_by_member(message.author):       
            print(channel_id)     
            await (client.get_channel(int(channel_id))).edit(name="VC • "+(message.content or ""))
            await message.reply(":white_check_mark: VC name changed!")

    await client.process_commands(message)

@client.event
async def on_application_command(interaction):
    print(f"Command received: {interaction.application_command.name}")
@client.event
async def on_ready():
    print("loaded  lmao")
    
    
    
    tok = await igdb.get_access_token()
    sessiondata.twitch_token = tok
    print(list(i.name for i in client.get_all_application_commands()))
    print(client.cogs.keys())

    give_aways = await db_util.raw_execute("SELECT id FROM giveaway")
    for g in give_aways:
        client.add_view(EnterGA(int(g[0])))

    return await update_presence.start()
    # TODO(refactor) move this out of on_ready into a dedicated setup program
    sessiondata.genres = await igdb.get_genres(tok)

    sessiondata.games = await igdb.get_games(tok) # Did you know there's 378654 Games on IGDB?
    sessiondata.engines = await igdb.get_enginess(tok) # Did you know there's 1572 Game Engines on IGDB?
    sessiondata.companies = await igdb.get_companies(tok) # Did you... okay I'll stop. There's 76000 Companies.
    platforms = await igdb.get_platforms(tok) # Surprisingly, there's only 220 Platforms
    async with aiosqlite.connect("users.db") as db_obj:
        for genre in sessiondata.genres:
            await db_obj.execute("INSERT INTO genres (slug, display_name) VALUES (?, ?) ON CONFLICT (slug) DO UPDATE SET display_name = excluded.display_name;", (genre["slug"], genre["name"]))
            await db_obj.commit()
    
    print("Populating COMPANIES...")
    for i, company in enumerate(sessiondata.companies):
        try:
            print(f"{i+1}/{len(sessiondata.companies)} ({round(100*(i / len(sessiondata.companies)))}%)", end="\r")
            async with aiosqlite.connect("users.db") as db_obj:
                await db_obj.execute("INSERT INTO companies (id, name, slug) VALUES (?, ?, ?) ON CONFLICT (id) DO UPDATE SET name = excluded.name;", (
                    company["id"], 
                    company["name"], 
                    company["slug"]
                ))
                await db_obj.commit()
        except KeyError as e:
            print(company)
            raise e
    print("\n\nPopulating ENGINES...")
    
    for i, engine in enumerate(sessiondata.engines):
        try:
            print(f"{i+1}/{len(sessiondata.engines)} ({round(100*(i / len(sessiondata.engines)))}%)", end="\r")
            async with aiosqlite.connect("users.db") as db_obj:
                await db_obj.execute("INSERT INTO game_engines (id, name, slug, logo) VALUES (?, ?, ?, ?) ON CONFLICT (id) DO UPDATE SET name = excluded.name;", (
                    engine["id"], 
                    engine["name"], 
                    engine["slug"], 
                    engine.get("logo", -1)
                ))
                await db_util.generic_junction_insert(("game_engines", "companies"), engine["id"], engine.get("companies", []), db=db_obj)
                await db_obj.commit()
        except KeyError as e:
            print(engine)
            raise e
    
    print("\n\nPopulating PLATFORMS...")
    

    for i, platform in enumerate(platforms):
        try:
            print(f"{i+1}/{len(platforms)} ({round(100*(i / len(platforms)))}%)", end="\r")
            async with aiosqlite.connect("users.db") as db_obj:
                await db_obj.execute("INSERT OR IGNORE INTO platforms (id, name, slug, generation, abbreviation, category, summary) VALUES (?, ?, ?, ?, ?, ?, ?);", ( # idc about upserts rn
                    platform["id"], 
                    platform["name"], 
                    platform["slug"],
                    platform.get("generation", 1), # whatevers
                    platform.get("abbreviation", ""),
                    platform.get("category", 6),
                    platform.get("summary", "- No Summary Provided -")
                ))
                await db_obj.commit()
                
        except KeyError as e:
            print(platform)
            raise e
        
    print("\n\nPopulating GAMES...")


    async with aiosqlite.connect("users.db") as db_obj:
        for i, game in enumerate(sessiondata.games):
            try:
                print(f"{i+1}/{len(sessiondata.games)} ({round(100*(i / len(sessiondata.games)))}%)", end="\r")
                await db_obj.execute("INSERT INTO games (id, name, description, slug, release_date) VALUES (?, ?, ?, ?, ?) ON CONFLICT (id) DO UPDATE SET name = excluded.name;", (
                    game["id"], 
                    game["name"], 
                    game.get("summary", "- No Summary Provided -"), 
                    game["slug"],
                    game.get("first_release_date", 0)) # TODO handle an event where a Game has no specified first_release
                )
                await db_obj.commit()
                # im so lost in this tangled database bullshit
                if "game_engines" in game:
                    await db_util.generic_junction_insert(("games", "game_engines"), game["id"], game["game_engines"], db_obj)
                if "platforms" in game:
                    await db_util.generic_junction_insert(("games", "platforms"), game["id"], game["platforms"], db_obj)
                await db_obj.commit()
                await db_util.add_game_genres(game["id"], game.get("genres", []))
                await db_util.add_game_gamemodes(game["id"], game.get("game_modes", []))
            except KeyError as e:
                print(game)
                raise e
    print("\n\npopulated the database, beep boop")
    await update_presence.start()

@client.slash_command()
async def panel(ctx):
    channel_id = int(vc_controller.get_by_member(ctx.user))
    if channel_id == 0:
        return await ctx.response.send_message(":x: You're not a Host!", ephemeral  = True)
    channel =  client.get_channel(channel_id)
    if channel:
        await ctx.response.send_message(embed=nextcord.Embed(title="Control Panel", description="Bring this up anytime via `/panel`"), view=ManageVoiceChannel(ctx.user, client, vc_controller), ephemeral = True)

@client.event
async def on_voice_state_update(member: nextcord.Member, before: nextcord.VoiceState, after: nextcord.VoiceState):
    if not after.channel and before.channel and isinstance(before.channel, nextcord.StageChannel):
        if " • " in before.channel.name: 
            game_name, mode_name = before.channel.name.split(" • ", maxsplit=1)
            try:
                cur = await db_util.raw_execute("SELECT gamemodes.id FROM gamemodes WHERE name LIKE ?", (mode_name, ))
                mode_id = cur[0][0] # this is safe because that entry must be populated either way.
                has_game = (await db_util.raw_execute("SELECT games.id FROM users INNER JOIN users_games_rel ON users_games_rel.users_id = users.id INNER JOIN games ON games.id = users_games_rel.games_id INNER JOIN notifications ON notifications.user_id = users.id WHERE users.id = ? AND games.name = ? AND EXISTS ( SELECT 1 FROM notifications WHERE notifications.user_id = users.id AND ( ( notifications.kind = 'gamemodes' AND notifications.foreign_id = ? ) OR ( notifications.kind = 'games' AND notifications.foreign_id = games.id ) ) );", (member.id, game_name, mode_id)))
                if not has_game:
                    await member.send("Do you want to receive Pings for this game in the future?", view=QueryAddGMode(has_game[0][0]))
            except aiosqlite.DatabaseError as e:
                pass # Some shenanigan going on that is unrelated, most likely
    if after.channel:
        print(after.channel.id, vc_controller.vc_sessions)
    if before.channel == after.channel:
        return
    if after.channel is None or (before.channel and before.channel != after.channel and str(before.channel.id) in vc_controller.vc_sessions):
        if before.channel:
            if vc_controller.vc_sessions[str(before.channel.id)][0] == member.id:
                vc_controller.popstack(str(before.channel.id))
                if str(before.channel.id) in vc_controller.vc_sessions:
                    member_temp = member.guild.get_member(vc_controller.vc_sessions[str(before.channel.id)][0])
                    print(f"Faithfully transferring ownership from {member.display_name} (id {member.id}) to {member_temp.display_name} ({member_temp.id})")
                    await member_temp.send(embed=nextcord.Embed(title="Control Panel", description="Bring this up anytime via `/panel`"), view=ManageVoiceChannel(member_temp, client, vc_controller))
                else:
                    print(f"No ownership to transfer, deleting channel (Hosted by {member.id}) instead")
                    await before.channel.delete()


    elif after.channel.id == config.VC_ID:
        inv_embed = nextcord.Embed(title="Create a multiplayer lobby?", description="Do you want to create a Multiplayer lobby or a plain Voice Channel?")
        inv_embed.set_image(url=config.BANNER_URL)

        await member.send(embed=inv_embed, view=CreateLobby(member, client, vc_controller, multiplayer_ctl))
        print("Sent invitation")
    elif str(after.channel.id) in vc_controller.vc_sessions:
        if after.channel.id == int(vc_controller.get_by_member(member)):
            await member.send(embed=nextcord.Embed(title="Control Panel", description="Bring this up anytime via `/panel`"), view=ManageVoiceChannel(member, client, vc_controller, multiplayer_ctl))
        else:
            if not member.bot:
                vc_controller.add(str(after.channel.id), member)

for ext in os.listdir("cogs"):
    if ext.endswith(".py"):
        print(f"Loading Cog {ext[:-3]}")
        client.load_extension(f"cogs.{ext[:-3]}")

client.run(token)