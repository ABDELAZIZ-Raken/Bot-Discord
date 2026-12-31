import os
import sqlite3

chemin = os.getenv("CHEMIN_BASE", "base_adhan.db") # chez l'hébergeur : /data/base_adhan.db, gardé à chaque mise à jour

def creer_table_programmation():
    connexion = sqlite3.connect(chemin)   # ouvre le fichier (le crée s'il n'existe pas)
    connexion.execute("""
        CREATE TABLE IF NOT EXISTS utilisateurs (
            serveur_id INTEGER PRIMARY KEY,
            ville TEXT,
            salon_id INTEGER,
            voix TEXT,
            salon_texte_id INTEGER
        )
    """)

    connexion.commit()
    connexion.close()


def sauvegarder_utilisateurs(serveur_id, ville, salon_id, voix, salon_texte_id):
    connexion = sqlite3.connect(chemin)
    connexion.execute(
        "INSERT OR REPLACE INTO utilisateurs (serveur_id, ville, salon_id, voix, salon_texte_id) VALUES (?, ?, ?, ?, ?)",
        (serveur_id, ville, salon_id, voix, salon_texte_id),
    )

    connexion.commit()                          # enregistre
    connexion.close()                           # ferme

def charger_utilisateurs(serveur_id):
    connexion = sqlite3.connect(chemin)
    ligne = connexion.execute(
        "SELECT ville, salon_id, voix, salon_texte_id FROM utilisateurs WHERE serveur_id = ?",
        (serveur_id,),
    ).fetchone()
    connexion.close()
    return ligne
