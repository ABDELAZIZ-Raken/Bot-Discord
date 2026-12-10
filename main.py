import os
from pydoc import text

import discord
from discord.ext import commands
from dotenv import load_dotenv
import aiohttp
from datetime import date
from horaires import recuperer_horaires
from datetime import datetime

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
async def prieres(interaction, ville: str):

    await interaction.response.defer()

    try :
        horaires = await recuperer_horaires(ville)
    except aiohttp.ClientResponseError: # Problème de connexion ou de réponse de l'API a cause d'une ville non trouvée (erreur inscrite dans le terminal avant cette correction : ClientResponseError: 503 )
        await interaction.followup.send(f"Erreur lors de la récupération des horaires : Ville non trouvée")
        return

    noms = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]

    texte = f"Horaires de prière à {ville} : \n\n"
    for nom in noms:
        texte += f"{nom} : {horaires[nom]}\n"
        
    print(texte)
    await interaction.followup.send(f"{texte}")

@bot.tree.command(name="prochaines_prieres", description="Obtenez le temps restant avant la prochaine prière")
async def temps_restant(interaction, ville: str):

    await interaction.response.defer()
 
    try :
        horaires = await recuperer_horaires(ville)
    except aiohttp.ClientResponseError: # Problème de connexion ou de réponse de l'API a cause d'une ville non trouvée (erreur inscrite dans le terminal avant cette correction : ClientResponseError: 503 )
        await interaction.followup.send(f"Erreur lors de la récupération des horaires : Ville non trouvée")
        return 

    noms = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]

    texte = f"Temps restant avant la prochaine prière à {ville} : \n\n"

    maintenant = datetime.now()

    print(texte)

    for nom in noms :
        heures_utiles = datetime.strptime(horaires[nom], "%H:%M").time()
        heure_prière = datetime.combine(maintenant.date(), heures_utiles)
        print(heure_prière)



bot.run(TOKEN)