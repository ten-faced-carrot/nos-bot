import random

import nextcord
from nextcord.ext import commands, menus
import psutil
from utils import db
import contextlib, io

class Econ(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        super().__init__()

    async def open_account(self, user: nextcord.User):
        await db.raw_execute("INSERT OR IGNORE INTO users (id) VALUES (?)", (user.id, ))
        await db.raw_execute("INSERT OR IGNORE INTO user_economy (user_id, bank_account, wallet) VALUES (?, 0, 0)", (user.id, ))
    
    async def get_bank(self, user: nextcord.User):
        await self.open_account(user)
        return (await db.raw_execute("SELECT bank_account, wallet FROM user_economy WHERE user_id = ?", (user.id, )))[0]

    @nextcord.slash_command()
    async def balance(self, interaction: nextcord.Interaction):
        bank, wallet = await self.get_bank(interaction.user)
        embed = nextcord.Embed(title=f'{interaction.user.name}\'s balance', color=nextcord.Color.gold())
        embed.add_field(name="🏦️ Bank Account", value=f'F$ {bank}')
        embed.add_field(name="👛️ Wallet", value=f'F$ {wallet}')
        return await interaction.response.send_message(embed=embed, ephemeral=True)

    @nextcord.slash_command()
    async def deposit(self, interaction: nextcord.Interaction, value: int = nextcord.SlashOption(required=True, description="How much money you want to send")):
        """Send money to your bank account"""
        bank_data, wallet_data = await self.get_bank(interaction.user)
        if wallet_data < value:
            return await interaction.response.send_message(":x: You don't have that much money in your Wallet!", ephemeral=True)
        await db.raw_execute("UPDATE user_economy SET bank_account = ?, wallet = ? WHERE user_id = ?", (bank_data + value, wallet_data - value, interaction.user.id))
        await interaction.response.send_message(f"🏦️ Deposited F$ {value} to your Bank account", ephemeral=True)
    @nextcord.slash_command()
    async def withdraw(self, interaction: nextcord.Interaction, value: int = nextcord.SlashOption(required=True, description="How much money you want to send")):
        """Withdraw money from your bank account"""
        bank_data, wallet_data = await self.get_bank(interaction.user)
        if bank_data < value:
            return await interaction.response.send_message(":x: You don't have that much money in your Account!", ephemeral=True)
        await db.raw_execute("UPDATE user_economy SET bank_account = ?, wallet = ? WHERE user_id = ?", (bank_data - value, wallet_data + value, interaction.user.id))
        await interaction.response.send_message(f"👛️ Withdrew F$ {value} from your Bank account", ephemeral=True)

    @nextcord.slash_command()
    async def search(self, interaction: nextcord.Interaction):
        """Search the server for spare change"""
        bank_data, wallet_data = await self.get_bank(interaction.user)

        amount = random.randint(1, 20)
        await db.raw_execute("UPDATE user_economy SET wallet = ? WHERE user_id = ?", (wallet_data + amount, interaction.user.id))
        await interaction.response.send_message(f"While searching around, you found F$ {amount}")

    @nextcord.slash_command()
    async def rob(self, interaction: nextcord.Interaction, user: nextcord.Member):
        """Rob a person, if they have money."""
        bank_data, wallet_data = await self.get_bank(interaction.user)
        _, other_wallet_data = await self.get_bank(user)
        if not other_wallet_data:
            return await interaction.response.send_message(f":x: {user.display_name} has no money in their Wallet")
        _20percent = round(other_wallet_data * 0.2)
        failure = (random.randint(1, 5) == 1)
        amount = random.randint(0, _20percent)
        if failure: amount = 0
        if amount == 0:
            scenarios = [f"You try to rob {user.display_name}... but they ran away!", f"As you try to grab their Wallet, you slip on a conveniently placed banana peel and lose the wallet"]
        else:
            scenarios = [f"You sneak up on {user.display_name}, catch their Wallet and flee!"]
        await db.raw_execute("UPDATE user_economy SET wallet = ? WHERE user_id = ?", (wallet_data + amount, interaction.user.id))
        await db.raw_execute("UPDATE user_economy SET wallet = ? WHERE user_id = ?", (other_wallet_data - amount, user.id))
        
        return await interaction.response.send_message(random.choice(scenarios) + f"\n> Received F$ {amount}")


    @nextcord.slash_command()
    async def send(self, interaction: nextcord.Interaction, user: nextcord.Member, amount: int):
        """Send a person money from your bank account"""
        bank_data, wallet_data = await self.get_bank(interaction.user)

        if bank_data < amount:
            return await interaction.response.send_message(":x: You don't have that much money in your Account!", ephemeral=True)
        other_bank_data, _ = await self.get_bank(user)
        await db.raw_execute("UPDATE user_economy SET bank_account = ? WHERE user_id = ?", (bank_data - amount, interaction.user.id))
        await db.raw_execute("UPDATE user_economy SET bank_account = ? WHERE user_id = ?", (other_bank_data + amount, user.id))
        
        return await interaction.response.send_message(f"💸 Successfully transferred F$ {amount} to {user.mention}")
    @nextcord.slash_command()
    async def donate(self, interaction: nextcord.Interaction, user: nextcord.Member, amount: int):
        """Donate money from your wallet"""
        bank_data, wallet_data = await self.get_bank(interaction.user)

        if wallet_data < amount:
            return await interaction.response.send_message(":x: You don't have that much money in your Wallet!", ephemeral=True)
        _, other_wallet_data = await self.get_bank(user)
        await db.raw_execute("UPDATE user_economy SET wallet = ? WHERE user_id = ?", (wallet_data - amount, interaction.user.id))
        await db.raw_execute("UPDATE user_economy SET wallet = ? WHERE user_id = ?", (other_wallet_data + amount, user.id))
        
        return await interaction.response.send_message(f"🪙 Successfully donated F$ {amount} to {user.mention}")




def setup(client):
    client.add_cog(Econ(client))