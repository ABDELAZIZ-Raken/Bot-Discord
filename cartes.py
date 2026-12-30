import discord
from discord import ui

from aide import EMOJIS

OR = 0xF2C26B
VERT = 0x2FA58F
BLEU = 0x6D84EE
ROUGE = 0xEA6A5E


def creer_carte(icone, titre, texte, couleur):
    """Un bloc coloré avec un titre et un texte, à envoyer avec view=..."""
    carte = ui.LayoutView()
    carte.add_item(ui.Container(
        ui.TextDisplay(f"### {EMOJIS[icone]} {titre}"),
        ui.Separator(),
        ui.TextDisplay(texte),
        accent_color=couleur,
    ))
    return carte


def carte_erreur(texte):
    return creer_carte("stop", "Impossible", texte, ROUGE)


def carte_ville_introuvable(ville):
    return carte_erreur(f"Pas d'horaires pour **{discord.utils.escape_markdown(ville.title())}**.\n-# Ville introuvable ou API indisponible, réessaie plus tard.")
