<p align="center">
  <img src="images/accueil.gif" alt="Bot Adhan : horaires et appel à la prière" width="100%" />
</p>

# Bot Adhan

Un bot Discord qui donne les horaires de prière d'une ville et lance l'Adhan dans un salon vocal, tout seul, à l'heure de chaque prière.

J'ai développé ce projet en Python pour apprendre à utiliser une API, à gérer des tâches de fond et à enregistrer des données.

## Commandes

| Commande | Ce qu'elle fait |
| --- | --- |
| `/heures_prières ville` | Affiche les 5 horaires du jour |
| `/prochaines_prieres ville` | Affiche le temps restant avant la prochaine prière |
| `/adhan` | Lance l'Adhan dans ton salon vocal |
| `/stop` | Arrête la lecture en cours |
| `/adhan_programme ville salon salon_texte` | Lance l'Adhan automatiquement à chaque prière, avec un rappel 10 minutes avant |
| `/ecouter_voix voix` | Envoie l'Adhan choisi en privé, pour l'écouter avant de choisir |
| `/choix_voix voix` | Choisit la voix de l'Adhan : La Mecque, Médine, Al-Aqsa, Égypte ou Maroc |
| `/help` | Ouvre l'aide, avec des pages et des boutons |

## Aperçu

<p align="center">
  <img src="images/capture-help.png" alt="Page d'accueil de /help avec la prochaine prière" width="600" />
</p>

| `/heures_prières` | `/prochaines_prieres` |
| --- | --- |
| ![Les 5 horaires du jour à Lyon](images/capture-horaires.png) | ![Temps restant avant Fajr à Paris](images/capture-prochaine.png) |

## Comment ça marche

1. Avec `/adhan_programme`, on choisit une ville, un salon vocal et un salon textuel pour les messages. Le choix est enregistré dans une base SQLite, donc il est gardé après un redémarrage.
2. Le bot demande les horaires à l'API [Aladhan](https://aladhan.com/prayer-times-api) une fois par jour, puis les garde en mémoire.
3. Une tâche de fond compare l'heure actuelle aux horaires toutes les 10 secondes.
4. Dix minutes avant chaque prière, le bot envoie un rappel dans le salon textuel.
5. À l'heure de la prière, il envoie un message, rejoint le salon, joue l'Adhan, puis repart. La voix choisie avec `/choix_voix` est aussi gardée après un redémarrage.

## Organisation du code

| Fichier | Rôle |
| --- | --- |
| `main.py` | Lance le bot, contient les commandes et la tâche de fond |
| `horaires.py` | Récupère les horaires auprès de l'API |
| `base.py` | Enregistre et relit la ville, les salons et la voix dans SQLite |
| `aide.py` | Construit les pages et les boutons de `/help` |
| `cartes.py` | Met en forme les réponses du bot en cartes colorées |

**Technologies :** Python, discord.py, aiohttp, SQLite, FFmpeg

## Installation

Il faut Python 3.10 ou plus, [FFmpeg](https://ffmpeg.org/download.html) installé et accessible dans le `PATH`, et un bot créé sur le [portail développeur Discord](https://discord.com/developers/applications).

**1. Inviter le bot** sur ton serveur avec les scopes `bot` et `applications.commands`, et les permissions Voir les salons, Envoyer des messages, Se connecter et Parler.

**2. Récupérer le projet**

```bash
git clone https://github.com/ABDELAZIZ-Raken/Bot-Discord.git
cd Bot-Discord
python -m venv .venv
```

**3. Activer l'environnement**

```bash
.venv\Scripts\activate       # Windows
source .venv/bin/activate    # Linux ou macOS
```

**4. Installer les dépendances**

```bash
pip install -r requirements.txt
```

**5. Créer un fichier `.env`** à la racine du projet :

```env
DISCORD_TOKEN=le_token_de_ton_bot
GUILD_ID=l_identifiant_de_ton_serveur
```

Le token donne le contrôle total du bot : il ne faut jamais le publier. Le fichier `.env` est déjà ignoré par Git.

**6. Ajouter les Adhans**

Les fichiers audio ne sont pas dans le dépôt, car je n'en ai pas les droits. Crée un dossier `audio` à la racine du projet, puis mets-y ces cinq fichiers en respectant leur nom :

| Fichier | Adhan à télécharger |
| --- | --- |
| `MRM.mp3` | Mohammed Ramadan Saad (3:39), [La Mecque](https://fr.assabile.com/adhan-call-prayer/makkah) |
| `ABM.mp3` | Assim Boukhari (4:41), [Médine](https://fr.assabile.com/adhan-call-prayer/madinah) |
| `NKA.mp3` | Naji Kazaz (3:46), [Al-Aqsa](https://fr.assabile.com/adhan-call-prayer/al-aqsa) |
| `AAE.mp3` | Abdelbasset Abdessamad (3:20, Le Caire), [Égypte](https://fr.assabile.com/adhan-call-prayer/egypt) |
| `OKM.mp3` | Omar Al-Kazabri (3:57), [Maroc](https://fr.assabile.com/adhan-call-prayer/morocco) |

**7. Lancer le bot**

```bash
python main.py
```

## Hébergement

Le bot est hébergé sur [FadeHost](https://fadehost.com/discord-bot-hosting/), donc il fonctionne même quand mon PC est éteint. En plus de `DISCORD_TOKEN` et `GUILD_ID`, deux variables d'environnement sont nécessaires :

| Variable | Valeur | Rôle |
| --- | --- | --- |
| `TZ` | `Europe/Paris` | Met le serveur à l'heure française |
| `CHEMIN_BASE` | `/data/base_adhan.db` | Range la base dans un dossier gardé à chaque mise à jour |

Sans `CHEMIN_BASE`, la base est créée dans le dossier du projet. Les fichiers audio ne sont pas sur GitHub : il faut les envoyer à l'hébergeur avec le code.

## Ce que j'ai appris

- **Faire communiquer une commande et une tâche de fond** : la tâche de fond ne reçoit rien de l'utilisateur, elle lit donc les réglages enregistrés par la commande.
- **Garder les données après un redémarrage** : enregistrer la ville dans SQLite ne suffisait pas, il fallait aussi la relire au lancement du bot.
- **Éviter qu'une erreur arrête tout** : une connexion au vocal ratée ou un message refusé stoppait la tâche de fond, donc tous les Adhans suivants. Chaque étape à risque est maintenant protégée.

## Limites actuelles

- Le bot doit rester lancé en permanence, sinon l'Adhan ne part pas.
- La recherche se fait seulement parmi les villes de France.
- Le bot gère un seul serveur à la fois.
- L'heure utilisée est celle de la machine : elle doit être réglée sur l'heure française.

## Auteur

**Abdelaziz Raken**, étudiant en BTS SIO option SLAM · [Mon profil GitHub](https://github.com/ABDELAZIZ-Raken)
