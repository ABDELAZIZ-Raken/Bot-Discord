import os

import discord
from discord.ext import commands
from dotenv import load_dotenv
import aiohttp
from datetime import date
from horaires import recuperer_horaires

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = int(os.getenv("GUILD_ID"))

intents = discord.Intents.default()

bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"Connecté en tant que {bot.user}")
    guild = discord.Object(id=GUILD_ID)

    bot.tree.copy_global_to(guild=guild)
    await bot.tree.sync(guild=guild)

    print("Commandes synchronisées !")


@bot.tree.command(name="heures_prières", description="Obtenez les horaires de prière pour aujourd'hui")
async def prieres(interaction):

    await interaction.response.defer()
    horaires = await recuperer_horaires()
    
    noms = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]

    texte = "Horaires de prière pour aujourd'hui :\n\n"
    for nom in noms:
        texte += f"{nom} : {horaires[nom]}\n"
        
    print(texte)
    await interaction.followup.send(f"{texte}")



bot.run(TOKEN)