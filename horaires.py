import discord
from discord.ext import commands
import aiohttp
from datetime import date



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