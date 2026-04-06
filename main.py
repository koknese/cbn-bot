import discord
import json
from discord import app_commands
from discord.utils import get, format_dt
from discord.ext import commands
from dotenv import load_dotenv
from typing import Literal
import os
from datetime import datetime
intents = discord.Intents.all()
intents.members = True

load_dotenv('.env', override=True)
server_id = os.getenv('SERVER_ID').strip()
token = os.getenv('TOKEN')

bot = commands.Bot(command_prefix="sudo ", intents=intents)
tree = bot.tree

@tree.command(name="load", description="DEBUG: load a cog", guild=discord.Object(id=server_id))
async def load_cog(interaction: discord.Interaction, extension: str):
    if interaction.user.id == 432437043956809738:
        await bot.load_extension(f"cogs.{extension}")
        await interaction.response.send_message(f"Cog '{extension}' loaded.")
        await tree.sync(guild=discord.Object(id=server_id)) 
        print(f"Cog '{extension}' has been loaded.")
    else:
        await interaction.response.send_message(f"Not owner.")

@tree.command(name="ping", description="DEBUG: ping", guild=discord.Object(id=server_id))
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(f"Ponged back @ {bot.latency * 1000}ms", ephemeral=True)
    
@tree.command(name="unload", description="DEBUG: unload a cog", guild=discord.Object(id=server_id))
async def load_cog(interaction: discord.Interaction, extension: str):
    if interaction.user.id == 432437043956809738:
        await bot.unload_extension(f"cogs.{extension}")
        await interaction.response.send_message(f"cog '{extension}' unloaded.")
        await tree.sync(guild=discord.object(id=server_id)) 
        print(f"cog '{extension}' has been unloaded.")
    else:
        await interaction.response.send_message(f"not owner.")

@tree.command(name="force-sync", description="DEBUG: forcesync", guild=discord.Object(id=server_id))
async def forcesync(interaction: discord.Interaction):
    if interaction.user.id == 432437043956809738:
        await interaction.response.send_message("Force sync...")
        print(f"FORCE SYNC.")
    else:
        await interaction.response.send_message(f"not owner.")

@bot.event
async def on_ready():
    print(f"We have logged in as {bot.user}")
    cogs = ["cogs.account", "cogs.organization"]
    async def loadCogs(cogList):
        for cog in cogList:
            await bot.load_extension(cog)
            __import__('pprint').pprint(f"{cog} loaded")
    await loadCogs(cogs)
    await tree.sync(guild=discord.Object(id=server_id))  # Sync the commands after loading the cog
    await bot.change_presence(activity=discord.Activity(type=discord.ActivityType.watching, name=f"the flow of money"))
    print(discord.__version__)

bot.run(token)
