

import nextcord
from nextcord.ext import commands, menus
import psutil
from utils import db
import contextlib, io

class EmuDisplay(menus.ListPageSource):  # Not to horn my own toot here but this actually doesn't look *that* rancid.
    def __init__(self, entries):
        super().__init__(entries, per_page=10)

    async def format_page(self, menu, entries):
        embed = nextcord.Embed(title="Emulators")
        for entry in entries:
            desc_str = f":globe_with_meridians: Netplay? {entry[2]}\n:video_game: Platforms: " # Casting bool to str because python is chill like that
            for i, platform in enumerate(entry[1]):

                desc_str += f"{platform}, "
                if i > 10:
                    desc_str += "And many more!"
                    break
            embed.add_field(name=entry[0], value=desc_str)
            
        embed.set_footer(text=f"Page {menu.current_page + 1}/{self.get_max_pages()}")
        return embed
    
class Emulators(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        super().__init__()

    async def platform_list(self, interaction: nextcord.Interaction, platform):
        cur = await db.raw_execute("""
        SELECT DISTINCT 
            name, id FROM platforms 
        WHERE 
        (name like ?) OR
        (slug like ?) 
        LIMIT 25;""", ( f"%{platform}%", f"%{platform}%"))
        choices = {}
        for row in cur:
            choices[f"{row[0]}"] = str(row[1])
        return await interaction.response.send_autocomplete(choices)

    @nextcord.slash_command()
    async def emulator(self, _):
        pass

    @emulator.subcommand()
    @commands.has_permissions(manage_guild = True)
    async def add(self, interaction, emu_name, platform: str = nextcord.SlashOption(autocomplete=True, autocomplete_callback=platform_list), has_netplay: bool = False):
        async with db.connect() as d:
            print(platform)
            row = await (await d.execute(f"SELECT id FROM emulators WHERE name LIKE ?", (emu_name, ))).fetchone()
            cur = row[0] if row else None
            if not cur:
                cur = (await db.raw_execute_via_cur(f"INSERT INTO emulators(name, slug) VALUES(?, ?)", (emu_name, emu_name.lower().replace(" ","-")))).lastrowid # Probably one of my worse pieces ngl
            await d.execute("INSERT OR IGNORE INTO emu_platforms_rel (emulators_id, platforms_id) VALUES (?, ?)", (cur, int(platform)))
            if has_netplay:
                await d.execute(f"""
                INSERT OR IGNORE INTO emu_netplays_rel (emulators_id, gamemodes_id) VALUES(?, ?)
                """, (cur, 3))
            await d.commit()
        if row:
            await interaction.response.send_message(f"Added Platform with ID {platform} to Emulator {emu_name}\n-# Remember: Add more platforms via `/emulator add {emu_name} <platform>` and follow the autocorrect") # todo rewrite
        else:
            await interaction.response.send_message(f"Added Emulator {emu_name} for Platform with ID {platform}\n-# Add more platforms via `/emulator add {emu_name} <platform>` and follow the autocorrect") # todo rewrite

    @emulator.subcommand()
    #@commands.has_permissions(manage_guild = True)
    async def ls(self, interaction):
        cur = await db.raw_execute("""
        SELECT DISTINCT emulators.name, platforms.name, emu_netplays_rel.gamemodes_id 
        FROM emulators
        LEFT JOIN emu_platforms_rel
            ON emu_platforms_rel.emulators_id = emulators.id
        LEFT JOIN platforms
            ON platforms.id = emu_platforms_rel.platforms_id
        LEFT JOIN emu_netplays_rel
            ON emu_netplays_rel.emulators_id = emulators.id
        """)
        emu_map = {}
        for emulator, platform, netplay in cur:
            if emulator not in emu_map:
                emu_map[emulator] = {
                    "platforms": [],
                    "netplay": netplay == 3
                }
            emu_map[emulator]["platforms"].append(platform)
        emu_list = [(i, emu_map[i]["platforms"], emu_map[i]["netplay"]) for i in emu_map.keys()]
        print(emu_list, emu_map)
        pages = menus.ButtonMenuPages(
            source=EmuDisplay(emu_list),
            clear_buttons_after = True
        )

        await pages.start(interaction=interaction)


def setup(client):
    client.add_cog(Emulators(client))