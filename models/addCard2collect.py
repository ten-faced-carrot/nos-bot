import nextcord
from utils import db


class AddCard(nextcord.ui.View):
    def __init__(self, card):
        self.card = card
        super().__init__()


    @nextcord.ui.button(label="Add this card to your inventory")
    async def add_card(self, _, interaction: nextcord.Interaction):
        # New and demented Database architecture brought to you by yours truly, Lady Anna Isadora Wizzleby of Whimsyfordshire
        if "card_prices" in self.card:

            prices = self.card["card_prices"][0] 
            for item in ["amazon_price","cardmarket_price","coolstuffinc_price", "ebay_price", "tcgplayer_price"]:
                if item not in prices:
                    prices[item] = 0.0

            # This is a bit of a hack, but we're just filling shit in for now.
        else:
            prices = {"amazon_price": 0.0, "coolstuffinc_price":0.0,"cardmarket_price":0.0, "ebay_price":0, "tcgplayer_price": 0.0}
        await db.raw_execute("INSERT OR IGNORE INTO users (id) VALUES (?)", (interaction.user.id, ))
        cur = await db.raw_execute("""
INSERT INTO yugiohCards (id,type,race,desc,amazonPrice,cardmarketPrice,coolstuffincPrice,ebayPrice,tcgplayerPrice,atk,def,attribute,level,external_url,name)
VALUES (?, ?, ?, ?,?,?,?,?,?,?,?,?,?,?,?)
""",
(self.card["id"], self.card["type"], self.card["race"], self.card["desc"], prices["amazon_price"], prices["cardmarket_price"],prices["coolstuffinc_price"], prices["ebay_price"], prices["tcgplayer_price"], self.card.get("atk",0), self.card.get("def",0),self.card.get("attribute"), self.card.get("level", 1), self.card.get("ygoprodeck_url", ""), self.card["name"]))
        cur = await db.raw_execute_via_cur("INSERT OR IGNORE INTO collectibles (source, external_id, name, category) VALUES (?, ?, ?, ?)", ("ygoprodeck", self.card["id"], self.card["name"], "YGO_CARD"))
        await db.raw_execute("INSERT OR IGNORE INTO user_collectibles_rel (user_id, collectible_id, estimated_value) VALUES (?, ?, ?)", (interaction.user.id, cur.lastrowid, sum(map(float,prices.values())) / len(prices.values()))) # TODO handle literally any edge case at all
         
        await interaction.response.send_message(f"Linked! View with /collection cards or ", ephemeral=True)
