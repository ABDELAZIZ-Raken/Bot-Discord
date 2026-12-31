import sqlite3

def creer_table_programmation():
    connexion = sqlite3.connect("base_adhan.db")   # ouvre le fichier (le crée s'il n'existe pas)
    connexion.execute("""
        CREATE TABLE IF NOT EXISTS utilisateurs (
            serveur_id INTEGER PRIMARY KEY,
            ville TEXT,
            salon_id INTEGER,
            voix TEXT
        )
    """)

    connexion.commit()
    connexion.close()


def sauvegarder_utilisateurs(serveur_id, ville, salon_id, voix):
    connexion = sqlite3.connect("base_adhan.db")
    connexion.execute(
        "INSERT OR REPLACE INTO utilisateurs (serveur_id, ville, salon_id, voix) VALUES (?, ?, ?, ?)",
        (serveur_id, ville, salon_id, voix),
    )

    connexion.commit()                          # enregistre
    connexion.close()                           # ferme

def charger_utilisateurs(serveur_id):
    connexion = sqlite3.connect("base_adhan.db")
    ligne = connexion.execute(
        "SELECT ville, salon_id, voix FROM utilisateurs WHERE serveur_id = ?",
        (serveur_id,),
    ).fetchone()
    connexion.close()
    return ligne
