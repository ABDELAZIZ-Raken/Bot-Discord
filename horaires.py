import discord
from discord.ext import commands
import aiohttp
from datetime import date
from datetime import datetime, timedelta


async def recuperer_horaires(ville, jour):
    aujourd_hui = jour.strftime("%d-%m-%Y")

    url = f"https://api.aladhan.com/v1/timingsByCity/{aujourd_hui}"

    params = {
        "city": ville,
        "country": "France",
        "method": 12,
    }

    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as response:
            response.raise_for_status()
            resultat = await response.json()

    return resultat["data"]["timings"]


async def prochaine_priere(ville):
    """Renvoie le nom et l'heure de la prochaine prière, et les horaires du jour concerné."""
    maintenant = datetime.now()

    for jour in (maintenant.date(), maintenant.date() + timedelta(days=1)):
        horaires = await recuperer_horaires(ville, jour)
        for nom in ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]:
            heure = datetime.combine(jour, datetime.strptime(horaires[nom], "%H:%M").time())
            if heure > maintenant:
                return nom, heure, horaires
