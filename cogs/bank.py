# bank.py  
## money printer heh
import discord
import json
import os
import sqlite3
import time
import datetime
import requests
from discord import app_commands, Embed, ui
from misc.rover import Rover
from discord.utils import get, format_dt
from discord.ext import commands
from discord.ext.commands import GroupCog
from discord.app_commands import Group, command
from dotenv import load_dotenv
from ast import literal_eval
from typing import Literal

server_id = int(os.getenv("SERVER_ID"))

class Bank(GroupCog, group_name="bank", group_description="Bank management"):
    def __init__(self, bot):
        self.bot = bot

    @command(
        name="set-money-pa",
        description="Send money to a PA"
    )
    @app_commands.guilds(discord.Object(id=server_id))
    @commands.has_any_role('Chairman of the Board')
    async def addMoneyPa(self, interaction:discord.Interaction, beneficiary:discord.Member, amount:int):
        conn = sqlite3.connect('personalAccounts.db')
        cursor = conn.cursor()
        cursor.execute(f"UPDATE accounts SET balance = {amount} WHERE userId = {beneficiary.id}")
        await interaction.response.send_message("Acknowledged")
        conn.commit()
        conn.close()

    @command(
        name="set-money-org",
        description="Send money to an org"
    )
    @app_commands.guilds(discord.Object(id=server_id))
    @commands.has_any_role('Chairman of the Board')
    async def addMoneyOrg(self, interaction:discord.Interaction, beneficiary:str, amount:int):
        conn = sqlite3.connect('organizations.db')
        cursor = conn.cursor()
        cursor.execute(f"UPDATE organizations SET balance = {amount} WHERE id = '{beneficiary}'")
        await interaction.response.send_message("Acknowledged")
        conn.commit()
        conn.close()

async def setup(bot: commands.Bot):
    await bot.add_cog(Bank(bot), guild=discord.Object(id=server_id))
