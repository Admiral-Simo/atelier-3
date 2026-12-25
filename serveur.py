import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

concerts = {
    "c1": {"nom": "Orchestre de Casablanca", "places": 20},
    "c2": {"nom": "Festival Gnaoua", "places": 5},
}

reservations = []  # accepted reservations
deja_traitees = {}  # id_requete -> (body of the response, code)
verrou = threading.Lock()


@app.get("/concerts")
def lister_concerts():
    with verrou:
        return jsonify([{"id": cid, **c} for cid, c in concerts.items()])


@app.get("/concerts/<cid>")
def lire_concert(cid):
    with verrou:
        if cid not in concerts:
            return jsonify(erreur="concert inconnu"), 404
        return jsonify({"id": cid, **concerts[cid]})


@app.post("/concerts/<cid>/reservations")
def reserver(cid):
    donnees = request.get_json(silent=True) or {}
    nb = donnees.get("places")
    id_requete = donnees.get("id_requete")
    with verrou:
        # 1. Request already processed: we will send the same response as before
        if id_requete is not None and id_requete in deja_traitees:
            corps, code = deja_traitees[id_requete]
            return jsonify(corps), code

        # 2. Verification of concert
        if cid not in concerts:
            return jsonify(erreur="concert inconnu"), 404
        if not isinstance(nb, int) or isinstance(nb, bool) or nb < 1:
            return jsonify(erreur="nombre de places invalide"), 400
        if concerts[cid]["places"] < nb:
            return jsonify(erreur="places insuffisantes"), 409

        # 3. Reservation accepted
        concerts[cid]["places"] -= nb
        corps = {"numero": len(reservations) + 1, "concert": cid, "places": nb}
        reservations.append(corps)
        if id_requete is not None:
            deja_traitees[id_requete] = (corps, 201)
        return jsonify(corps), 201


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, threaded=True)
