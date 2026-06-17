"""
Ce fichier centralise tout ce qui concerne l'envoi d'emails.

Pourquoi un fichier séparé ? Parce que si un jour on change de service
d'envoi (Gmail, Brevo, SendGrid...), on ne modifie QUE ce fichier,
sans toucher au reste de l'application. C'est ce qu'on appelle la
"séparation des responsabilités" : chaque fichier a un seul rôle clair.

MODE ACTUEL : SIMULATION.
On n'envoie pas de vrai email pour l'instant (il faudrait des identifiants
de service mail). À la place, on affiche dans la console ce qui AURAIT
été envoyé. Cela permet de développer et tester toute la logique
maintenant, et de "brancher" un vrai envoi plus tard sans rien casser.
"""


def envoyer_email_confirmation_rdv(email_destinataire, nom_destinataire, nom_acheteur,
                                     entreprise_acheteur, date, heure):
    """
    Envoie (ou simule l'envoi) d'un email de confirmation de RDV
    au commercial, quand un acheteur vient de réserver un créneau chez lui.

    Plus tard, pour un vrai envoi, on remplacera juste le contenu de cette
    fonction par un appel à un vrai service d'email (ex: smtplib pour Gmail,
    ou l'API d'un service comme Brevo). Le reste du code de l'application
    n'aura besoin d'aucune modification.
    """
    sujet = f"Nouveau rendez-vous confirmé : {date} à {heure}"
    corps = (
        f"Bonjour {nom_destinataire},\n\n"
        f"Un nouveau rendez-vous vient d'être réservé dans votre agenda.\n\n"
        f"Avec : {nom_acheteur} ({entreprise_acheteur})\n"
        f"Date : {date}\n"
        f"Heure : {heure}\n\n"
        f"Bonne journée,\nL'équipe RDV Commerciaux"
    )

    # --- SIMULATION : on affiche l'email au lieu de l'envoyer réellement ---
    print("=" * 50)
    print(f"[SIMULATION EMAIL] Destinataire : {email_destinataire}")
    print(f"[SIMULATION EMAIL] Sujet : {sujet}")
    print(f"[SIMULATION EMAIL] Corps :\n{corps}")
    print("=" * 50)

    # On retourne True pour dire "l'envoi (simulé) a réussi", au cas où
    # le code appelant veut savoir si ça s'est bien passé.
    return True
