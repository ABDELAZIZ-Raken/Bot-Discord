import asyncio
import os
from pydoc import text

import discord
from discord.ext import commands
from dotenv import load_dotenv
import aiohttp
from horaires import recuperer_horaires
from aide import charger_emojis, creer_page
from cartes import BLEU, OR, VERT, carte_erreur, carte_ville_introuvable, creer_carte
from datetime import datetime
from datetime import date, timedelta
from discord.ext import tasks
from base import creer_table_programmation, sauvegarder_utilisateurs, charger_utilisateurs
from typing import Literal

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = int(os.getenv("GUILD_ID"))

intents = discord.Intents.default()

bot = commands.Bot(command_prefix="!", intents=intents)


programmation = {
    "ville": None,
    "salon": None,
    "salon_texte": None, # salon où partent les messages
    "dernière": None,
    "dernier_rappel": None,
    "voix": "Mohammed Ramadan, Mecque", # adhan par défaut
}

programmation_heure = {
    "jour": None,
    "horaires": None,
}

prière_choix = {

    "Mohammed Ramadan, Mecque": "audio/MRM.mp3",
    "Assim Boukhari, Médine": "audio/ABM.mp3",
    "Naji Kazaz, Al-Aqsa": "audio/NKA.mp3",
    "Abdelbasset Abdessamad, Égypte": "audio/AAE.mp3",
    "Omar Al-Kazabri, Maroc": "audio/OKM.mp3",
}
    



@tasks.loop(seconds=10.0)
async def verifier_programmation():
    horloge_heure = datetime.now().strftime("%H:%M") # récupère l'heure actuelle toutes les 10 secondes
    heure_10 = datetime.now() + timedelta(minutes=10)
    heure_10 = heure_10.strftime("%H:%M")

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
        if programmation_heure["horaires"][nom] == heure_10 and programmation["dernier_rappel"] != nom:
            programmation["dernier_rappel"] = nom

            try:
                await programmation["salon_texte"].send(view=creer_carte("temps", "Rappel", f"{nom} dans 10 minutes", BLEU))
            except discord.HTTPException:
                print(f"Rappel non envoyé pour {nom} : vérifie que le bot peut écrire dans le salon")


        if programmation_heure["horaires"][nom] == horloge_heure and programmation["dernière"] != nom:

            programmation["dernière"] = nom
            print(f"Il est l'heure de la prière {nom} à {programmation['ville']} !")

            try:
                await programmation["salon_texte"].send(view=creer_carte("prochaine", f"C'est l'heure de {nom}", f"## {programmation['ville'].title()}\n`{horloge_heure}`", OR))
            except discord.HTTPException:
                print(f"Message non envoyé pour {nom} : vérifie que le bot peut écrire dans le salon")

            if programmation["salon"].guild.voice_client is not None:
                print("Bot déja en vocal adhan sauté")
                try:
                    await programmation["salon_texte"].send(view=carte_erreur("Je suis déjà en vocal, Adhan sauté."))
                except discord.HTTPException:
                    print("Message non envoyé : vérifie que le bot peut écrire dans le salon")
                return
        
            try:
                vocal = await programmation["salon"].connect()
            except discord.DiscordException:
                print(f"Connexion impossible pour {nom} : vérifie que le salon vocal existe toujours")
                return

            try:
                vocal.play(discord.FFmpegPCMAudio(prière_choix[programmation["voix"]]))
                

            except discord.DiscordException:
                print(f"L'adhan ne peut pas se lancer. Peut-être un problème avec ffmpeg")
                await vocal.disconnect()


                try:
                    await programmation["salon_texte"].send(view=carte_erreur("L'Adhan n'a pas pu se lancer, problème technique."))
                except discord.HTTPException:
                    print("Message non envoyé : vérifie que le bot peut écrire dans le salon")
                return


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
        programmation["voix"] = ligne[2]
        programmation["salon_texte"] = bot.get_channel(ligne[3])

        if programmation["salon_texte"] is None: # salon supprimé : les messages partent dans le chat du vocal
            programmation["salon_texte"] = programmation["salon"]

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
        await interaction.followup.send(view=carte_ville_introuvable(ville))
        return

    noms = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]

    texte = f"## {ville.title()}\nAujourd'hui\n\n"
    for nom in noms:
        texte += f"`{horaires[nom]}`  {nom}\n"
        
    print(texte)
    await interaction.followup.send(view=creer_carte("horaires", "Horaires de Prière", texte, VERT))


@bot.tree.command(name="prochaines_prieres", description="Obtenez le temps restant avant la prochaine prière")
async def temps_restant(interaction, ville: str):

    await interaction.response.defer()

    jour = date.today()
    demain = jour + timedelta(days=1)

    try :
        horaires = await recuperer_horaires(ville, jour)
    except aiohttp.ClientError: # Problème de connexion ou de réponse de l'API a cause d'une ville non trouvée (erreur inscrite dans le terminal avant cette correction : ClientResponseError: 503 )
        await interaction.followup.send(view=carte_ville_introuvable(ville))
        return 

    noms = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]

    texte = f"## {ville.title()}\nProchaine Prière\n\n"
    
    maintenant = datetime.now().replace(microsecond=0) # Corrige le problème des décimales dans le temps restant en supprimeant les microsecondes (exemple : Dhuhr : 4:02:51.814059 -> après Dhuhr : 4:02:51)
    
   # maintenant = datetime(2026, 12, 11, 23, 0) # Me permet de tester le bot a une date et une heure précise 
   

    for nom in noms :
        heures_utiles = datetime.strptime(horaires[nom], "%H:%M").time()
        heure_prière = datetime.combine(maintenant.date(), heures_utiles)

        if heure_prière < maintenant:
            texte += f"-# {nom} : Déjà passée\n"
        else: 
            temps_restant = heure_prière - maintenant
            texte += f"**{nom}** : dans `{temps_restant}`\n"
            break
    else:
        try :
            horaires = await recuperer_horaires(ville, demain)
        except aiohttp.ClientError:
            await interaction.followup.send(view=carte_ville_introuvable(ville))
            return

        heures_utiles = datetime.strptime(horaires["Fajr"], "%H:%M").time()
        heure_prière = datetime.combine(demain, heures_utiles)
        temps_restant = heure_prière - maintenant

        texte += f"\nToutes les prières sont passées pour aujourd'hui. Prochaine prière :\n"
        texte += f"**Fajr (demain)** : dans `{temps_restant}`\n"

    await interaction.followup.send(view=creer_carte("temps", "Temps Restant", texte, OR))

        
@bot.tree.command(name="adhan", description="Obtenez l'appel à la prière (adhan) + connexion vocale")
async def adhan_voc(interaction):

    if(interaction.user.voice is None):
        await interaction.response.send_message(view=carte_erreur("Rejoins d'abord un salon vocal."), ephemeral=True)
    else:
        await interaction.response.defer()

        if interaction.guild.voice_client is not None : 
            await interaction.followup.send(view=carte_erreur("Je suis déjà en vocal."))
            return
        vocal = await interaction.user.voice.channel.connect() # me permet de me connecter au canal vocal de l'utilisateur qui a utilisé la commande

        try:
            vocal.play(discord.FFmpegPCMAudio(prière_choix[programmation["voix"]]))
                        
        except discord.DiscordException:
            print(f"L'adhan ne peut pas se lancer. Peut-être un problème avec ffmpeg")
            await interaction.followup.send(view=carte_erreur("L'Adhan n'a pas pu se lancer, problème technique."))
            await vocal.disconnect()
            return

        await interaction.followup.send(view=creer_carte("adhan", "Adhan en Cours", f"Dans {vocal.channel.mention}\n-# Pour l'arrêter : /stop", BLEU))

        while vocal.is_playing():
            await asyncio.sleep(1)
        await vocal.disconnect()
        print("Déconnexion du canal vocal réussie !") # coté console, me permet de vérifier si le bot s'est bien déconnecté du canal vocal après la lecture de l'audio
        await interaction.followup.send(view=creer_carte("adhan", "Adhan Terminé", "J'ai quitté le salon vocal.", VERT)) # s'affiche dans le chat du serveur discord pour informer l'utilisateur que le bot s'est déconnecté du vocal


@bot.tree.command(name="stop", description="Arrêter la lecture de l'adhan")
async def adhan_stop(interaction):
    vocal = interaction.guild.voice_client
    if(vocal is None):
            await interaction.response.send_message(view=carte_erreur("Je ne suis pas en vocal."), ephemeral=True)
    else:
        if vocal.is_playing():
            vocal.stop()
            await interaction.response.send_message(view=creer_carte("stop", "Adhan Arrêté", "La lecture est coupée.", VERT))
        else:
            await interaction.response.send_message(view=carte_erreur("Aucun Adhan en cours."), ephemeral=True)

        
@bot.tree.command(name="adhan_programme", description="Programmer une prière")
@discord.app_commands.default_permissions(manage_guild=True) # réservé à ceux qui gèrent le serveur
async def adhan_programme(interaction, ville: str, salon: discord.VoiceChannel, salon_texte: discord.TextChannel):
    await interaction.response.defer()
    
    jour = date.today()
    
    try :
        horaires = await recuperer_horaires(ville, jour)
    except aiohttp.ClientError: # Problème de connexion ou de réponse de l'API a cause d'une ville non trouvée (erreur inscrite dans le terminal avant cette correction : ClientResponseError: 503 )
        await interaction.followup.send(view=carte_ville_introuvable(ville))
        return

    programmation_heure["jour"] = jour
    programmation_heure["horaires"] = horaires

    programmation["ville"] = ville
    programmation["salon"] = salon
    programmation["salon_texte"] = salon_texte

    sauvegarder_utilisateurs(interaction.guild.id,ville,salon.id,programmation["voix"],salon_texte.id)

    await interaction.followup.send(view=creer_carte("programme", "Adhan Programmé", f"## {ville.title()}\nDans {salon.mention}\nMessages dans {salon_texte.mention}\n-# L'Adhan se lancera tout seul à chaque prière.", VERT))
    print(programmation)

@bot.tree.command(name="choix_voix", description="Choisir l'adhan que vous préférez")
@discord.app_commands.default_permissions(manage_guild=True) # réservé à ceux qui gèrent le serveur
async def voix_choix(interaction, voix: Literal["Mohammed Ramadan, Mecque", "Assim Boukhari, Médine", "Naji Kazaz, Al-Aqsa", "Abdelbasset Abdessamad, Égypte", "Omar Al-Kazabri, Maroc"]):
    programmation["voix"] = voix
    await interaction.response.send_message(view=creer_carte("adhan", "Voix Choisie", f"Tu as choisi : {voix}", VERT))

    if programmation["salon"] is not None:
        sauvegarder_utilisateurs(serveur_id=interaction.guild.id,ville=programmation["ville"], salon_id=programmation["salon"].id, voix=programmation["voix"], salon_texte_id=programmation["salon_texte"].id)


@bot.tree.command(name="ecouter_voix", description="Permet d'écouter une voix avant de la choisir")
async def ecoute_voix(interaction, voix: Literal["Mohammed Ramadan, Mecque", "Assim Boukhari, Médine", "Naji Kazaz, Al-Aqsa", "Abdelbasset Abdessamad, Égypte", "Omar Al-Kazabri, Maroc"]):
    await interaction.response.defer(ephemeral=True)

    await interaction.followup.send(view=creer_carte("adhan", "Écoute", f"Voici : {voix}", BLEU))
    await interaction.followup.send(file=discord.File(prière_choix[voix]), ephemeral=True)
    

    
@bot.tree.command(name="help", description="Afficher les commandes du bot")
async def aide(interaction):
    await interaction.response.defer(ephemeral=True) # ephemeral : seul celui qui tape la commande voit l'aide

    commandes = await bot.tree.fetch_commands(guild=interaction.guild) # Discord donne l'identifiant de chaque commande, nécessaire pour les rendre cliquables
    mentions = {commande.name: commande.mention for commande in commandes}

    page = await creer_page("Accueil", mentions, bot.user.display_avatar.url, programmation)
    await interaction.followup.send(view=page, file=page.fichier, ephemeral=True)


creer_table_programmation()
bot.run(TOKEN)

