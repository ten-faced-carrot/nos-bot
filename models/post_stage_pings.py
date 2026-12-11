import nextcord
from nextcord.ext import menus
from utils import db
from utils.psychograph import build_game_index, load_embedding_model, recommend_games, load_index, save_index
import asyncio


class Recommendations(menus.ListPageSource):  # Not to horn my own toot here but this actually doesn't look *that* rancid.
    def __init__(self, entries):
        super().__init__(entries, per_page=5)


    async def format_page(self, menu, games):
        embed = nextcord.Embed(title="You may like...")
        for game in games:
            embed.add_field(
                name=f"{game['name']} ({game['similarity']:.0%})",
                value=(
                    f"Similar to: **{game['matched_game']}**\n"
                    f"Genres: {', '.join(game['genre']) or 'Unknown'}\n"
                    f"{(game['summary'] or 'No summary available')[:300]}"
                ),
                inline=False
            )
        
        embed.set_footer(text=f"Page {menu.current_page + 1}/{self.get_max_pages()}  Run `/recommend` to see more!")
        return embed

class SuggestSimilar(nextcord.ui.View):
    def __init__(self):
        super().__init__()
        self.model = None
        self.build_lock = asyncio.Lock()
        self.index = None

        
    @nextcord.ui.button(label="Recommend other games")
    async def qAddPing(self, _, interaction: nextcord.Interaction):
        
        embed = nextcord.Embed(title="Building Psychograph...", color=nextcord.Color.yellow(), description=f"🔒 Waiting for System Unlock")
        embed.set_footer(text="This can take a while!")
        await interaction.response.send_message(embed=embed, ephemeral=True) # TODO store Psychograph data
        msg = await interaction.original_message()
        async with self.build_lock:
            embed.description=f"🕙 Getting games from database\n🟡Load embedding model\n🟡Build Embeddings\n🟡Recommend Games"
            await msg.edit(embed=embed)

            all_games = await db.raw_execute("SELECT games.id, games.name, genres.display_name, games.description FROM games LEFT JOIN game_genre_rel ON game_genre_rel.game_id = games.id LEFT JOIN genres ON genres.id = game_genre_rel.genre_id")
            user_games = {row[0] for row in await db.raw_execute("SELECT games_id FROM users_games_rel WHERE users_id = ?", (interaction.user.id, ))}
            embed.description = f"✅ Got {len(all_games)} games from database\n🕙 Loading embedding model...\n🟡Build Embeddings\n🟡Recommend Games"
            await msg.edit(embed=embed)
            if not self.model:
                self.model = await load_embedding_model()
            embed.description = f"✅ Got {len(all_games)} games from database\n✅ Loaded embedding model\n🕙 Building Embeddings...\n🟡Recommend Games"
            await msg.edit(embed=embed)
            self.index = await load_index()
            if not self.index:
                self.index = await build_game_index(all_games, self.model)
                await save_index(self.index)
            embed.description = f"✅ Got {len(all_games)} games from database\n✅ Loaded embedding model\n✅ Building Embeddings...\n🕙 Recommending Games..."
            await msg.edit(embed=embed)
            recommended = await asyncio.to_thread(recommend_games,
                                                  self.index["games"], self.index["embeddings"], user_games, 20)
            pages = menus.ButtonMenuPages(
                source=Recommendations(recommended.to_dict(orient="records")),
                clear_buttons_after = True
            )

            await pages.start(interaction=interaction)
            self.stop()

class QueryAddGMode(nextcord.ui.View):
    def __init__(self, mode_id):
        super().__init__()
        self.mode_id = mode_id


    @nextcord.ui.button(label="Yes, add this gamemode!")
    async def qAddPing(self, _, interaction: nextcord.Interaction):
        await db.raw_execute("INSERT OR IGNORE INTO notifications (kind, user_id, foreign_id) VALUES('games', ?, ?)", (interaction.user.id, self.mode_id)) # I have no idea if INSERT OR REPLACE INTO would work, but whatever ¯\_(ツ)_/¯
        await interaction.response.send_message(":white_check_mark: Preference saved.", ephemeral=True, view=SuggestSimilar()) # TODO only show games similar to this game.

    @nextcord.ui.button(label="No, don't")
    async def qIdontWanna(self, _, interaction: nextcord.Interaction):
        self.stop()