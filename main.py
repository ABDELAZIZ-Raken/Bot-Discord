import asyncio
import os
from pydoc import text

import discord
from discord.ext import commands
from dotenv import load_dotenv
import aiohttp
from horaires import recuperer_horaires
from aide import charger_emojis, creer_page
from datetime import datetime
from datetime import date, timedelta
from discord.ext import tasks
from base import creer_table_programmation, sauvegarder_utilisateurs, charger_utilisateurs

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = int(os.getenv("GUILD_ID"))

intents = discord.Intents.default()

bot = commands.Bot(command_prefix="!", intents=intents)


programmation = {
    "ville": None,
    "salon": None,
    "dernière": None,
}

programmation_heure = {
    "jour": None,
    "horaires": None,
}


@tasks.loop(seconds=10.0)
async def verifier_programmation():
    horloge_heure = datetime.now().strftime("%H:%M") # récupère l'heure actuelle toutes les 10 secondes

    if programmation["ville"] is None or programmation["salon"] is None:
        return
    else:
        print(programmation["ville"], horloge_heure)

    
    jour = date.today()

    if programmation_heure["jour"] != jour :
        try :
            horaires = await recuperer_horaires(programmation["ville"], jour)
        except aiohttp.ClientError: # Problème de connexion ou de réponse de l'API a cause d'une ville non trouvée (erreur inscrite dans le terminal avant cette correction : ClientResponseError: 503 )
            print(f"Erreur lors de la récupération des horaires : Ville introuvable ou API indisponible, réessaie plus tard.")
            return
        
        programmation_heure["horaires"] = horaires
        programmation_heure["jour"] = jour


    print(programmation_heure["horaires"])


    

    noms = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]

    for nom in noms:
        if programmation_heure["horaires"][nom] == horloge_heure and programmation["dernière"] != nom:

            programmation["dernière"] = nom
            print(f"Il est l'heure de la prière {nom} à {programmation['ville']} !")

            try:
                await programmation["salon"].send(f"Il est l'heure de la prière de {nom} !")
            except discord.HTTPException:
                print(f"Message non envoyé pour {nom} : vérifie que le bot peut écrire dans le salon")

            if programmation["salon"].guild.voice_client is not None:
                print("Bot déja en vocal adhan sauté")
                await programmation["salon"].send("Je suis déjà en vocal, Adhan sauté.")
                return
        
            vocal = await programmation["salon"].connect()


            vocal.play(discord.FFmpegPCMAudio('audio/Mohammed-Ramadan-Mecque.mp3'))

            while vocal.is_playing():
                await asyncio.sleep(1)
            await vocal.disconnect()
            print("Déconnexion du canal vocal réussie !")
            
            
        
@bot.event
async def on_ready():
    print(f"Connecté en tant que {bot.user}")
    guild = discord.Object(id=GUILD_ID)

    bot.tree.copy_global_to(guild=guild)
    await bot.tree.sync(guild=guild)

    print("Commandes synchronisées !")

    ligne = charger_utilisateurs(GUILD_ID)

    if ligne is not None:
        programmation["ville"] = ligne[0]
        programmation["salon"] = bot.get_channel(ligne[1])

    if verifier_programmation.is_running() == False:
            verifier_programmation.start()

    await charger_emojis(bot)


@bot.tree.command(name="heures_prières", description="Obtenez les horaires de prière pour aujourd'hui")
async def prieres(interaction, ville: str):

    await interaction.response.defer()

    jour = date.today()

    try :
        horaires = await recuperer_horaires(ville, jour)
    except aiohttp.ClientError: # Problème de connexion ou de réponse de l'API a cause d'une ville non trouvée (erreur inscrite dans le terminal avant cette correction : ClientResponseError: 503 )
        await interaction.followup.send(f"Erreur lors de la récupération des horaires : Ville introuvable ou API indisponible, réessaie plus tard.")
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

    jour = date.today()
    demain = jour + timedelta(days=1)

    try :
        horaires = await recuperer_horaires(ville, jour)
    except aiohttp.ClientError: # Problème de connexion ou de réponse de l'API a cause d'une ville non trouvée (erreur inscrite dans le terminal avant cette correction : ClientResponseError: 503 )
        await interaction.followup.send(f"Erreur lors de la récupération des horaires : Ville introuvable ou API indisponible, réessaie plus tard.")
        return 

    noms = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]

    texte = f"Temps restant avant la prochaine prière à {ville} : \n\n"
    
    maintenant = datetime.now().replace(microsecond=0) # Corrige le problème des décimales dans le temps restant en supprimeant les microsecondes (exemple : Dhuhr : 4:02:51.814059 -> après Dhuhr : 4:02:51)
    
   # maintenant = datetime(2026, 12, 11, 23, 0) # Me permet de tester le bot a une date et une heure précise 
   

    for nom in noms :
        heures_utiles = datetime.strptime(horaires[nom], "%H:%M").time()
        heure_prière = datetime.combine(maintenant.date(), heures_utiles)

        if heure_prière < maintenant:
            texte += f"{nom} : Déjà passée\n"
        else: 
            temps_restant = heure_prière - maintenant
            texte += f"{nom} : {temps_restant}\n"
            break
    else:
        try :
            horaires = await recuperer_horaires(ville, demain)
        except aiohttp.ClientError:
            await interaction.followup.send(f"Erreur lors de la récupération des horaires pour demain : Ville introuvable ou API indisponible, réessaie plus tard.")
            return

        heures_utiles = datetime.strptime(horaires["Fajr"], "%H:%M").time()
        heure_prière = datetime.combine(demain, heures_utiles)
        temps_restant = heure_prière - maintenant

        texte += f"\nToutes les prières sont passées pour aujourd'hui. Prochaine prière :\n"
        texte += f"Fajr (demain) : {temps_restant}\n"

    await interaction.followup.send(f"{texte}")

        
@bot.tree.command(name="adhan", description="Obtenez l'appel à la prière (adhan) + connexion vocale")
async def adhan_voc(interaction):

    if(interaction.user.voice is None):
        await interaction.response.send_message("Vous n'êtes pas connecté à un canal vocal.")
    else:
        await interaction.response.defer()

        if interaction.guild.voice_client is not None : 
            await interaction.followup.send("Bot déja en vocal")
            return
        vocal = await interaction.user.voice.channel.connect() # me permet de me connecter au canal vocal de l'utilisateur qui a utilisé la commande
        vocal.play(discord.FFmpegPCMAudio('audio/Mohammed-Ramadan-Mecque.mp3')) # cette ligne me permet de jouer le fichier audio Adhan.mp3 dans le canal vocal souhaité


        await interaction.followup.send("Connexion au canal vocal réussie !")

        while vocal.is_playing():
            await asyncio.sleep(1)
        await vocal.disconnect()
        print("Déconnexion du canal vocal réussie !") # coté console, me permet de vérifier si le bot s'est bien déconnecté du canal vocal après la lecture de l'audio
        await interaction.followup.send("Déconnexion du canal vocal réussie !") # s'affiche dans le chat du serveur discord pour informer l'utilisateur que le bot s'est déconnecté du vocal


@bot.tree.command(name="stop", description="Arrêter la lecture de l'adhan")
async def adhan_stop(interaction):
    vocal = interaction.guild.voice_client
    if(vocal is None):
            await interaction.response.send_message("Le bot n'est pas en vocal.")
    else:
        if vocal.is_playing():
            vocal.stop()
            await interaction.response.send_message("Lecture de l'adhan arrêtée.")
        else:
            await interaction.response.send_message("Aucune lecture en cours.")
        
@bot.tree.command(name="adhan_programme", description="Programmer une prière")
async def adhan_programme(interaction, ville: str, salon: discord.VoiceChannel):
    await interaction.response.defer()
    
    jour = date.today()
    
    try :
        horaires = await recuperer_horaires(ville, jour)
    except aiohttp.ClientError: # Problème de connexion ou de réponse de l'API a cause d'une ville non trouvée (erreur inscrite dans le terminal avant cette correction : ClientResponseError: 503 )
        await interaction.followup.send(f"Erreur lors de la récupération des horaires : Ville introuvable ou API indisponible, réessaie plus tard.")
        return

    programmation_heure["jour"] = jour
    programmation_heure["horaires"] = horaires

    programmation["ville"] = ville
    programmation["salon"] = salon

    sauvegarder_utilisateurs(interaction.guild.id,ville,salon.id)

    await interaction.followup.send(f"Programmation de l'adhan pour la ville {ville} dans le salon vocal {salon.name}.")
    print(programmation)



    
@bot.tree.command(name="help", description="Afficher les commandes du bot")
async def aide(interaction):
    await interaction.response.defer(ephemeral=True) # ephemeral : seul celui qui tape la commande voit l'aide

    commandes = await bot.tree.fetch_commands(guild=interaction.guild) # Discord donne l'identifiant de chaque commande, nécessaire pour les rendre cliquables
    mentions = {commande.name: commande.mention for commande in commandes}

    page = await creer_page("Accueil", mentions, bot.user.display_avatar.url, programmation)
    await interaction.followup.send(view=page, file=page.fichier, ephemeral=True)


creer_table_programmation()
bot.run(TOKEN)

