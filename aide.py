import asyncio
from pathlib import Path

import aiohttp
import discord
from discord import ui

from horaires import prochaine_priere

# Une entrée = une page de l'aide et un bouton
# Commandes : nom -> (icône, texte)
PAGES = {
    "Accueil": {
        "icone": "accueil",
        "couleur": 0xF2C26B,
        "image": "accueil.gif",
        "intro": "Salam ! Je donne les horaires de prière et je lance l'Adhan en vocal.",
        "commandes": {},
    },
    "Prières": {
        "icone": "prieres",
        "couleur": 0x2FA58F,
        "image": "prieres.gif",
        "intro": "Indique ta ville, je m'occupe du reste.",
        "commandes": {
            "heures_prières": ("horaires", "Les 5 horaires du jour"),
            "prochaines_prieres": ("temps", "Le temps restant avant la prochaine prière"),
        },
    },
    "Adhan": {
        "icone": "adhan",
        "couleur": 0x6D84EE,
        "image": "adhan.gif",
        "intro": "Je lance l'Adhan tout seul à chaque prière, ou quand tu le demandes.",
        "commandes": {
            "adhan": ("adhan", "Lance l'Adhan tout de suite dans ton salon vocal"),
            "stop": ("stop", "Arrête la lecture en cours"),
            "adhan_programme": ("programme", "Choisis la ville, le salon vocal et le salon des messages : l'Adhan se lance tout seul à chaque prière, avec un rappel 10 minutes avant"),
            "ecouter_voix": ("adhan", "Écoute une voix avant de la choisir"),
            "choix_voix": ("adhan", "Choisis la voix de l'Adhan"),
        },
    },
}

# Emojis standards, remplacés par ceux de images/emojis une fois chargés
EMOJIS = {
    "accueil": "🏠",
    "prieres": "🕌",
    "adhan": "🔊",
    "horaires": "📅",
    "temps": "⏳",
    "stop": "⏹️",
    "programme": "🔔",
    "prochaine": "🌙",
}


async def charger_emojis(bot):
    """Envoie les icônes à Discord la première fois, puis réutilise celles déjà envoyées."""
    # Pour changer une icône déjà envoyée : la supprimer d'abord sur le Developer Portal (page Emojis)
    try:
        existants = {emoji.name: emoji for emoji in await bot.fetch_application_emojis()}
        for nom in EMOJIS:
            nom_discord = f"aide_{nom}"
            if nom_discord not in existants:
                image = Path(f"images/emojis/{nom}.png").read_bytes()
                existants[nom_discord] = await bot.create_application_emoji(name=nom_discord, image=image)
            EMOJIS[nom] = str(existants[nom_discord])
    except (discord.HTTPException, OSError) as erreur:
        print(f"Icônes de l'aide non chargées, emojis standards utilisés : {erreur}")


async def texte_prochaine_priere(ville, mentions):
    icone = EMOJIS["prochaine"]
    if ville is None:
        commande = mentions.get("adhan_programme", "/adhan_programme")
        return f"### {icone} Prochaine prière\nAucune ville programmée. Choisis la tienne avec {commande}."

    try:
        prochaine, heure, horaires = await prochaine_priere(ville)
    except (aiohttp.ClientError, asyncio.TimeoutError):
        return f"### {icone} Prochaine prière\nHoraires de {ville.title()} indisponibles pour le moment."

    ligne = " · ".join(
        f"**{nom} {horaires[nom]}**" if nom == prochaine else f"{nom} {horaires[nom]}"
        for nom in ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]
    )
    # <t:...:R> : Discord affiche « dans 2 heures » et le met à jour tout seul
    return f"### {icone} Prochaine Prière à {ville.title()}\n# {prochaine} · {horaires[prochaine]}\n<t:{int(heure.timestamp())}:R>\n-# {ligne}"


async def creer_page(nom, mentions, avatar, programmation):
    if nom == "Accueil":
        contenu = await texte_prochaine_priere(programmation["ville"], mentions)
    else:
        # mentions : {"adhan": "</adhan:123>"}, un lien cliquable vers la commande
        contenu = "\n".join(
            f"### {EMOJIS[icone]} {mentions.get(commande, '/' + commande)}\n{texte}"
            for commande, (icone, texte) in PAGES[nom]["commandes"].items()
        )
    return PageAide(nom, contenu, mentions, avatar, programmation)


class BoutonPage(ui.Button):
    def __init__(self, nom, page_actuelle):
        actif = nom == page_actuelle
        super().__init__(
            label=nom,
            emoji=EMOJIS[PAGES[nom]["icone"]],
            style=discord.ButtonStyle.primary if actif else discord.ButtonStyle.secondary,
            disabled=actif,
        )
        self.nom = nom

    async def callback(self, interaction):
        await interaction.response.defer()
        page = await creer_page(self.nom, self.view.mentions, self.view.avatar, self.view.programmation)
        await interaction.edit_original_response(view=page, attachments=[page.fichier])


class PageAide(ui.LayoutView):
    def __init__(self, nom, contenu, mentions, avatar, programmation):
        super().__init__(timeout=None)  # les boutons restent actifs jusqu'à l'arrêt du bot
        self.mentions = mentions
        self.avatar = avatar
        self.programmation = programmation
        page = PAGES[nom]
        self.fichier = discord.File(f"images/{page['image']}")

        self.add_item(ui.Container(
            ui.MediaGallery(discord.MediaGalleryItem(self.fichier)),
            ui.Section(f"## {EMOJIS[page['icone']]} {nom}\n{page['intro']}", accessory=ui.Thumbnail(avatar)),
            ui.Separator(spacing=discord.SeparatorSpacing.large),
            ui.TextDisplay(contenu),
            ui.Separator(spacing=discord.SeparatorSpacing.large),
            ui.ActionRow(*[BoutonPage(n, nom) for n in PAGES]),
            ui.TextDisplay("-# Horaires fournis par Aladhan"),
            accent_color=page["couleur"],
        ))
