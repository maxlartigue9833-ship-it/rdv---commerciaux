"""
Fichier principal de notre application web.
C'est ici qu'on définit les "routes" : c'est-à-dire les adresses du site
(ex: /inscription, /mes-creneaux) et ce qui doit se passer quand quelqu'un
visite chacune de ces adresses.
"""

from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_connexion, initialiser_base
from email_service import envoyer_email_confirmation_rdv
import os

app = Flask(__name__)
# La clé secrète sert à protéger/signer les cookies de session.
# os.environ.get(...) lit une "variable d'environnement" : une valeur de
# configuration définie sur le serveur, PAS écrite dans le code. C'est ce
# qui permet de garder nos vrais secrets hors du code source (donc hors
# de GitHub). Si la variable n'existe pas (ex: en local sur ton ordinateur),
# on utilise une valeur de secours pour que ça fonctionne quand même.
app.secret_key = os.environ.get("SECRET_KEY", "cle-secrete-temporaire-dev-local")

# On s'assure que la base de données existe dès le démarrage du site
initialiser_base()


@app.route("/")
def accueil():
    """
    Page d'accueil du site (adresse "/").
    Pour l'instant elle affiche juste un message de bienvenue.
    """
    return render_template("accueil.html")


@app.route("/inscription", methods=["GET", "POST"])
def inscription():
    """
    Cette page gère DEUX cas, selon comment elle est appelée :
    - GET  : on affiche simplement le formulaire d'inscription
    - POST : on reçoit les données du formulaire rempli, et on les enregistre
    """
    if request.method == "POST":
        # request.form contient les données envoyées par le formulaire HTML
        nom = request.form["nom"]
        secteur = request.form["secteur"]
        email = request.form["email"]
        mot_de_passe = request.form["mot_de_passe"]

        # On transforme le mot de passe en une empreinte illisible.
        # generate_password_hash fait ça automatiquement avec un algorithme sûr.
        mot_de_passe_hash = generate_password_hash(mot_de_passe)

        connexion = get_connexion()
        curseur = connexion.execute(
            "INSERT INTO commerciaux (nom, secteur, email, mot_de_passe_hash) VALUES (?, ?, ?, ?)",
            (nom, secteur, email, mot_de_passe_hash)
        )
        connexion.commit()
        # curseur.lastrowid contient l'id que la base vient d'attribuer
        # automatiquement à ce nouveau commercial (ex: 1, 2, 3...)
        id_nouveau_commercial = curseur.lastrowid
        connexion.close()

        # On connecte automatiquement le commercial après son inscription :
        # on stocke son id dans la session (le "badge" qui prouve qui il est).
        session["commercial_id"] = id_nouveau_commercial

        return redirect(url_for("mes_creneaux", commercial_id=id_nouveau_commercial))

    # Si on arrive ici, c'est une simple visite (GET) : on affiche le formulaire
    return render_template("inscription.html")


@app.route("/connexion", methods=["GET", "POST"])
def connexion():
    """
    Page de connexion pour un commercial déjà inscrit.
    On vérifie l'email + mot de passe, et si c'est correct,
    on crée la session (on le "connecte").
    """
    erreur = None

    if request.method == "POST":
        email = request.form["email"]
        mot_de_passe = request.form["mot_de_passe"]

        connexion_bd = get_connexion()
        commercial = connexion_bd.execute(
            "SELECT * FROM commerciaux WHERE email = ?", (email,)
        ).fetchone()
        connexion_bd.close()

        # check_password_hash compare le mot de passe tapé (en clair)
        # avec le hash stocké en base, sans jamais "dé-hacher" quoi que ce soit.
        if commercial is not None and check_password_hash(commercial["mot_de_passe_hash"], mot_de_passe):
            session["commercial_id"] = commercial["id"]
            return redirect(url_for("mes_creneaux", commercial_id=commercial["id"]))
        else:
            erreur = "Email ou mot de passe incorrect."

    return render_template("connexion.html", erreur=erreur)


@app.route("/deconnexion")
def deconnexion():
    """Supprime l'identifiant du commercial de la session : il est déconnecté."""
    session.pop("commercial_id", None)
    return redirect(url_for("accueil"))


@app.route("/inscription-acheteur", methods=["GET", "POST"])
def inscription_acheteur():
    """
    Inscription pour un acheteur (l'entreprise qui veut réserver un RDV
    avec un commercial). Même logique que pour les commerciaux, mais avec
    "entreprise" à la place de "secteur", et une clé de session différente.
    """
    if request.method == "POST":
        nom = request.form["nom"]
        entreprise = request.form["entreprise"]
        email = request.form["email"]
        mot_de_passe = request.form["mot_de_passe"]

        mot_de_passe_hash = generate_password_hash(mot_de_passe)

        connexion_bd = get_connexion()
        curseur = connexion_bd.execute(
            "INSERT INTO acheteurs (nom, entreprise, email, mot_de_passe_hash) VALUES (?, ?, ?, ?)",
            (nom, entreprise, email, mot_de_passe_hash)
        )
        connexion_bd.commit()
        id_nouvel_acheteur = curseur.lastrowid
        connexion_bd.close()

        # "acheteur_id" est une clé DIFFÉRENTE de "commercial_id" dans la session.
        # Cela permet, en théorie, de distinguer les deux types de comptes,
        # même si une personne ne devrait avoir qu'un rôle à la fois ici.
        session["acheteur_id"] = id_nouvel_acheteur

        return redirect(url_for("annuaire"))

    return render_template("inscription_acheteur.html")


@app.route("/connexion-acheteur", methods=["GET", "POST"])
def connexion_acheteur():
    """Connexion pour un acheteur déjà inscrit."""
    erreur = None

    if request.method == "POST":
        email = request.form["email"]
        mot_de_passe = request.form["mot_de_passe"]

        connexion_bd = get_connexion()
        acheteur = connexion_bd.execute(
            "SELECT * FROM acheteurs WHERE email = ?", (email,)
        ).fetchone()
        connexion_bd.close()

        if acheteur is not None and check_password_hash(acheteur["mot_de_passe_hash"], mot_de_passe):
            session["acheteur_id"] = acheteur["id"]
            return redirect(url_for("annuaire"))
        else:
            erreur = "Email ou mot de passe incorrect."

    return render_template("connexion_acheteur.html", erreur=erreur)


@app.route("/deconnexion-acheteur")
def deconnexion_acheteur():
    """Déconnecte l'acheteur en supprimant son id de la session."""
    session.pop("acheteur_id", None)
    return redirect(url_for("accueil"))


@app.route("/mes-rdv")
def mes_rdv():
    """
    Historique des rendez-vous réservés par l'acheteur actuellement connecté.
    On rejoint la table creneaux avec la table commerciaux pour pouvoir
    afficher le nom du commercial, pas juste son id.
    """
    acheteur_id = session.get("acheteur_id")
    if acheteur_id is None:
        return redirect(url_for("connexion_acheteur"))

    connexion_bd = get_connexion()

    # JOIN : on combine deux tables en une seule requête.
    # Ici, pour chaque créneau réservé par cet acheteur, on récupère
    # aussi le nom et le secteur du commercial concerné.
    rdvs = connexion_bd.execute("""
        SELECT creneaux.date, creneaux.heure, commerciaux.nom AS nom_commercial,
               commerciaux.secteur AS secteur_commercial
        FROM creneaux
        JOIN commerciaux ON creneaux.commercial_id = commerciaux.id
        WHERE creneaux.acheteur_id = ?
        ORDER BY creneaux.date, creneaux.heure
    """, (acheteur_id,)).fetchall()

    connexion_bd.close()

    return render_template("mes_rdv.html", rdvs=rdvs)


@app.route("/commercial/<int:commercial_id>/creneaux", methods=["GET", "POST"])
def mes_creneaux(commercial_id):
    """
    Cette page affiche l'agenda d'un commercial précis, identifié par
    son commercial_id dans l'adresse (ex: /commercial/1/creneaux).

    <int:commercial_id> dans l'adresse veut dire : "récupère ce qui est écrit
    ici, et convertis-le automatiquement en nombre entier (int)".
    """
    # Protection : on vérifie qu'un commercial est connecté (session)
    # ET que c'est bien LUI (pas un autre commercial qui changerait l'id dans l'adresse).
    if session.get("commercial_id") != commercial_id:
        return redirect(url_for("connexion"))

    connexion = get_connexion()

    if request.method == "POST":
        # Le commercial vient de remplir le formulaire "ajouter un créneau"
        date = request.form["date"]
        heure = request.form["heure"]

        connexion.execute(
            "INSERT INTO creneaux (commercial_id, date, heure) VALUES (?, ?, ?)",
            (commercial_id, date, heure)
        )
        connexion.commit()
        # On redirige vers la même page pour voir le créneau nouvellement ajouté
        return redirect(url_for("mes_creneaux", commercial_id=commercial_id))

    # On récupère les infos du commercial, pour afficher son nom en haut de page
    commercial = connexion.execute(
        "SELECT * FROM commerciaux WHERE id = ?", (commercial_id,)
    ).fetchone()

    # On récupère tous ses créneaux, triés par date puis par heure
    creneaux = connexion.execute(
        "SELECT * FROM creneaux WHERE commercial_id = ? ORDER BY date, heure",
        (commercial_id,)
    ).fetchall()

    connexion.close()

    return render_template(
        "mes_creneaux.html",
        commercial=commercial,
        creneaux=creneaux
    )


@app.route("/annuaire")
def annuaire():
    """
    Page publique listant tous les commerciaux, avec un filtre optionnel
    par secteur. Le secteur recherché arrive via un "query parameter",
    c'est-à-dire un bout d'adresse du type /annuaire?secteur=assurance.
    """
    connexion = get_connexion()

    # request.args.get(...) lit les paramètres après le "?" dans l'adresse.
    # Le second argument ("") est la valeur par défaut si rien n'est précisé.
    secteur_recherche = request.args.get("secteur", "").strip()

    if secteur_recherche:
        # Le "%" dans le LIKE veut dire "n'importe quoi avant/après" :
        # on cherche le secteur recherché même s'il est écrit en partie.
        commerciaux = connexion.execute(
            "SELECT * FROM commerciaux WHERE secteur LIKE ? ORDER BY nom",
            (f"%{secteur_recherche}%",)
        ).fetchall()
    else:
        commerciaux = connexion.execute(
            "SELECT * FROM commerciaux ORDER BY nom"
        ).fetchall()

    connexion.close()

    return render_template(
        "annuaire.html",
        commerciaux=commerciaux,
        secteur_recherche=secteur_recherche
    )


@app.route("/commercial/<int:commercial_id>")
def fiche_commercial(commercial_id):
    """
    Page publique d'un commercial : ce que voit un acheteur.
    Elle affiche uniquement les créneaux encore LIBRES (reserve = 0),
    contrairement à la page "mes_creneaux" qui montre tout au commercial lui-même.
    """
    connexion = get_connexion()

    commercial = connexion.execute(
        "SELECT * FROM commerciaux WHERE id = ?", (commercial_id,)
    ).fetchone()

    creneaux_libres = connexion.execute(
        "SELECT * FROM creneaux WHERE commercial_id = ? AND reserve = 0 ORDER BY date, heure",
        (commercial_id,)
    ).fetchall()

    connexion.close()

    return render_template(
        "fiche_commercial.html",
        commercial=commercial,
        creneaux=creneaux_libres
    )


@app.route("/reserver/<int:creneau_id>", methods=["POST"])
def reserver(creneau_id):
    """
    Action déclenchée quand un acheteur clique sur "Réserver ce créneau".
    On exige maintenant que l'acheteur soit connecté, et on enregistre
    QUI a réservé (acheteur_id), pas seulement QUE c'est réservé.
    """
    acheteur_id = session.get("acheteur_id")
    if acheteur_id is None:
        # Pas connecté : on l'envoie se connecter avant de pouvoir réserver
        return redirect(url_for("connexion_acheteur"))

    connexion = get_connexion()

    creneau = connexion.execute(
        "SELECT * FROM creneaux WHERE id = ?", (creneau_id,)
    ).fetchone()

    if creneau is not None and creneau["reserve"] == 0:
        # On ne réserve que si le créneau existe ET qu'il est encore libre.
        # Cela évite qu'un créneau déjà pris soit réservé une seconde fois.
        connexion.execute(
            "UPDATE creneaux SET reserve = 1, acheteur_id = ? WHERE id = ?",
            (acheteur_id, creneau_id)
        )
        connexion.commit()

        # La réservation a réussi : on récupère les infos du commercial
        # et de l'acheteur pour pouvoir envoyer l'email de confirmation.
        commercial = connexion.execute(
            "SELECT * FROM commerciaux WHERE id = ?", (creneau["commercial_id"],)
        ).fetchone()
        acheteur = connexion.execute(
            "SELECT * FROM acheteurs WHERE id = ?", (acheteur_id,)
        ).fetchone()

        envoyer_email_confirmation_rdv(
            email_destinataire=commercial["email"],
            nom_destinataire=commercial["nom"],
            nom_acheteur=acheteur["nom"],
            entreprise_acheteur=acheteur["entreprise"],
            date=creneau["date"],
            heure=creneau["heure"]
        )

    commercial_id = creneau["commercial_id"] if creneau is not None else None
    connexion.close()

    return redirect(url_for("fiche_commercial", commercial_id=commercial_id))


if __name__ == "__main__":
    # debug=True n'est activé que si la variable d'environnement FLASK_DEBUG
    # vaut "1". En production (sur Railway), elle ne sera pas définie,
    # donc debug sera automatiquement désactivé : c'est plus sûr,
    # car le mode debug peut révéler des informations sensibles.
    mode_debug = os.environ.get("FLASK_DEBUG") == "1"
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=mode_debug, host="0.0.0.0", port=port)
