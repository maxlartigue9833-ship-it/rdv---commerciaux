"""
Ce fichier s'occupe de tout ce qui concerne la base de données :
- créer les tableaux (tables) au démarrage
- se connecter à la base pour lire/écrire des données

Pense à une base de données comme un classeur avec plusieurs feuilles Excel.
Ici on a (pour l'instant) une feuille "commerciaux" et une feuille "creneaux".
"""

import sqlite3

NOM_FICHIER_BASE = "rdv.db"  # le nom du fichier qui va stocker toutes les données


def get_connexion():
    """
    Ouvre une connexion vers le fichier de base de données.
    On l'appelle chaque fois qu'on veut lire ou écrire quelque chose.
    """
    connexion = sqlite3.connect(NOM_FICHIER_BASE)
    # Cette ligne permet de récupérer les résultats sous forme de dictionnaires
    # (avec des noms de colonnes) plutôt que de simples listes sans nom.
    connexion.row_factory = sqlite3.Row
    return connexion


def initialiser_base():
    """
    Crée les tableaux (tables) s'ils n'existent pas encore.
    On peut lancer cette fonction plusieurs fois sans danger :
    "CREATE TABLE IF NOT EXISTS" veut dire "ne fais rien si la table existe déjà".
    """
    connexion = get_connexion()
    curseur = connexion.cursor()

    # Table des commerciaux : chaque ligne = un commercial inscrit
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS commerciaux (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            secteur TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            mot_de_passe_hash TEXT NOT NULL
        )
    """)

    # Table des créneaux : chaque ligne = un créneau de disponibilité
    # proposé par un commercial (lié via commercial_id)
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS creneaux (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            commercial_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            heure TEXT NOT NULL,
            reserve INTEGER NOT NULL DEFAULT 0,
            acheteur_id INTEGER,
            FOREIGN KEY (commercial_id) REFERENCES commerciaux (id),
            FOREIGN KEY (acheteur_id) REFERENCES acheteurs (id)
        )
    """)

    # Table des acheteurs : chaque ligne = une personne qui réserve des RDV
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS acheteurs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            entreprise TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            mot_de_passe_hash TEXT NOT NULL
        )
    """)

    connexion.commit()  # on valide les changements
    connexion.close()   # on referme la connexion
    print("Base de données initialisée avec succès.")


if __name__ == "__main__":
    # Ce bloc s'exécute seulement si on lance "python database.py" directement
    initialiser_base()
