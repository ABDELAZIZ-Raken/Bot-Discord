import os

import discord
from discord.ext import commands
from dotenv import load_dotenv
import aiohttp
from datetime import date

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


async def recuperer_horaires():
    aujourd_hui = date.today().strftime("%d-%m-%Y")

    url = f"https://api.aladhan.com/v1/timingsByCity/{aujourd_hui}"

    params = {
        "city": "Lyon",
        "country": "France",
        "method": 12
    }

    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as response:
            response.raise_for_status()
            resultat = await response.json()

    return resultat["data"]["timings"]


@bot.tree.command(name="heures_prières", description="Obtenez les horaires de prière pour aujourd'hui")
async def prieres(interaction):
    await interaction.response.send_message("Voici les horaires de prière pour aujourd'hui : ...")

bot.run(TOKEN)