# The many subsystems of NOS-Bot.
### An attempt at documentation of the source code.

# 1. Introduction
## Project history
This Project was brought on by Orangerry, and I, Izzy, started working on the code. Now the scope of the project is so big it wouldn't fit within the margins of this document, however anybody working with the bot should have access to the document either way.

Within the first few weeks, we had implemented a noticeable subset of the Requirements.

## Design Philosophies and Decisions
One central Requirement for writing this project was that not a single line in the codebase should be written by, or assisted by Artificial Intelligence.
By that, I mean:
- No AI-generated source code.
- No AI-assisted source code.
- No AI-generated documentation.
- No AI-assisted development whatsoever.

Another central requirement is safety and confidentiality. Since the bot is storing OAuth Tokens and Secrets provided by Discogs, I have installed several security guardrails to keep them reasonably safe.

## Implemented Requirements
So far, the following features are present:
- Discogs Authentication via a Dashboard
- A local mirror of all Games, Companies, Genres Yadayadayada provided by iGDB
- Game ownership and preferences
- Live matchmaking
- A Music Bot
- A Ticket Subsystem
- Voice Channel clipping (with enforced consent)
- Yu-Gi-Oh! And Pokemon collection trading
- Tracking Discogs wantlists, Markets and inventories
- A machine learning model to recommend games a user might like based on their own games
- Minecraft Status Pings


## Licensing and Ownership
The bot and all its subsystems as implemented by me are licensed under the Gnu Affero GPL 3.0 (as documented in LICENSE.MD).
I ask you to respect it.

# Deployment
## Environment
This bot assumes it's operating inside NixOS 26.05 "Yarara". The Flake handles the python environment (3.14) and packages.

For operating, we require Discogs Credentials

## Manual installation
(Imporantly: this assumes you run NixOS. 
```
$ git clone git@ssh.junimond161.de:itz-nancy161/nos-bot
$ cd nos-bot
$ nix develop
(nix flake) $ pip install -r requirements.txt
(nix flake) $ python setup.py
```

Now the bot should prompt you for a password. We'll get to the purpose of the password soon, but for now choose one. The system requires you to use a strong password.

**It is *IMPERATIVE* that you keep this password safe and sound.**
Without it, the bot will **NOT** be able to start!

Next, on the first run the bot will prompt you for the following values:
- A Discord Bot Token
- An IGDB API Key + Secret
- Discogs Consumer ID + Secret


What's happening here?


## Security Measures
The bot stores NO secrets in Plaintext.

Instead, the keys are stored inside an encrypted file.
The File is encrypted using AESGCM-256.
Discogs Open Authentication Tokens are stored in the database, also encrypted via AESGCM-256.

All encrypted Blobs look like this: [12 byte nonce][Ciphertext]

The AES Keys (named secrets_key and database_key) are encrypted as well, sitting in a vault.json file. When you try to run the bot, first this vault has to be decrypted. I've chosen to use Argon2id (3 rounds, 64MB) for security, since this makes brute-force attacks, even in a Store-now-decrypt-later scenario impractical, because this requires even a fast GPU to allocate 64MB of VRAM *per guess*.

An obvious attack vector here is that secrets may linger in RAM. I've chosen to not combat this, because it's a) highly impractical and b) If a malicious attacker gets Memory Access, many other systems have failed.

## Unused (or deprecated) files
Many files in the codebase are no longer required, but kept for transparency:


- `cryptomigrate.py` used during the Migration process from old simple Fernet encryption to modern cryptographic systems
- `davectl.py` used during development of the nextcord_dave_receive library to find out more about LibDAVE
- `makedaba.py` used to create an empty Skeleton database to be populated.
- `emulist.py` used to populate the database with Emulators and their respective platforms
- `psychotrain.py` used to build the Psychograph (Game recommendation engine) model

## The Subsystems
### The Game Database
Relevant files:
- `cogs/gamemode.py`
- `cogs/multiplayer.py`
- `utils/igdb.py`

This offers a comprehensive database of ALL games, engines, platforms and genres of the Internet Gaming DataBase (IGDB). Via `/game add` you can register that you own a Game, via `/profile configure` you can change Gaming preferences for the multiplayer

(TODO complete)