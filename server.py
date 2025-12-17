import tornado.web
import tornado.ioloop
from pymongo import MongoClient
from bson.objectid import ObjectId

import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


client = MongoClient("mongodb://localhost:27018") #connessione a mongodb

db = client["negozio"] #prendo database cchiamato negozio

collezione_prodotti = db["prodotti"] #scelgo la collezzione chiamata prodotti


class ProdottiPaginaHandler(tornado.web.RequestHandler): #handler per mostrare lista prodotti e fare filtro per categoria

    def get(self): #quando utente apre pagina /prodotti (richiesta get)

        categoria_scelta = self.get_argument("categoria", "Tutte") #leggo il parametro da url, se non c'è metto tutte come valore default

        filtro = {} #filtro vuoto = tutti i prodotti

        if categoria_scelta != "Tutte": #se invece utente non ha scelto tutte filtro per categoria specificata
            filtro["category"] = categoria_scelta

        prodotti_cursor = collezione_prodotti.find(filtro) #chiedo a mongodb prodotti che rispettano filtro

        prodotti = list(prodotti_cursor) #converto in una lista normale di prodotti

        self.render("prodotti.html", prodotti=prodotti, categoria_scelta=categoria_scelta) #mostro pagina html prodotti e passo parametri prodotti e categoria scelta


class NuovoProdottoPaginaHandler(tornado.web.RequestHandler): #salva prodotto nuovo e mostra il form

    def get(self):
        self.render("nuovo_prodotto.html") #questa mosta il form per inserire nuovo prodotto

    def post(self): #questo viene chiamato quando utente invia il form (post), leggiamo dati e li salviamo nel database

        nome = self.get_body_argument("nome")       #leggo i campi dal form
        prezzo_testo = self.get_body_argument("prezzo")
        categoria = self.get_body_argument("categoria")

        disponibile_testo = self.get_body_argument("disponibile", "off") #checkbox se spuntata(on), se non ce come default off

        if not nome or not prezzo_testo or not categoria: #se manca campo obbligatorio non salvo e torno a pagina prodotti
            self.redirect("/prodotti")
            return

        try:
            prezzo = float(prezzo_testo) #converto prezzo da str a float
        except ValueError:
            prezzo = 0.0 #se utente scrive qualcosa di sbagliato metto 0.0

        disponibile = (disponibile_testo == "on") #True se on, indica la checkbox

        nuovo_prodotto = { #creo dizionario del nuovo prodotto
            "name": nome,
            "price": prezzo,
            "category": categoria,
            "available": disponibile
        }

        collezione_prodotti.insert_one(nuovo_prodotto) #inserisco prodotto nel database mongodb

        self.redirect("/prodotti") #torno a pagina prodotti


class EliminaProdottoHandler(tornado.web.RequestHandler): #handler per eliminare prodotto
    def post(self, id_prodotto): #chiamato quando utente clicca su elimina, url continee id del prodotto da cancellare

        try: #converto stringa id prodotto in objectid che è il tipo che usa mongodb
            object_id = ObjectId(id_prodotto)
            collezione_prodotti.delete_one({"_id": object_id}) #cancello un documento che ha quell'id
        except Exception as e: #se ce qualcosa che non va tipo id non valido, diciamo solo errore
            print("errore nella cancellazione prodotto:", e)

        self.redirect("/prodotti") #torno a pagina prodotti


class CambiaDisponibilitaHandler(tornado.web.RequestHandler): #handler per cambiare disponibilità
    def post(self, id_prodotto): #chiamato quando utente clicca su cambia stato bottone, serve per cambiare true o false di disponibile

        try: #cerco id di quel prodotto
            object_id = ObjectId(id_prodotto)
            prodotto = collezione_prodotti.find_one({"_id": object_id})

            if prodotto: #leggo se avabile è true o false, se non ce è faslse di default
                stato_attuale = prodotto.get("available", False)
                nuovo_stato = not stato_attuale #nuovo stato contrario di quello attuale

                collezione_prodotti.update_one( #aggiorno il campo anche nel database
                    {"_id": object_id},
                    {"$set": {"available": nuovo_stato}}
                )

        except Exception as e:
            print("errore nel cambio disponibilità:", e)

        self.redirect("/prodotti")


def make_app(): #creazione app tornado
    return tornado.web.Application(
        [
            (r"/prodotti", ProdottiPaginaHandler),
            (r"/nuovo-prodotto", NuovoProdottoPaginaHandler),
            (r"/elimina-prodotto/([0-9a-fA-F]+)", EliminaProdottoHandler),
            (r"/cambia-disponibilita/([0-9a-fA-F]+)", CambiaDisponibilitaHandler),
        ],
        template_path=os.path.join(BASE_DIR, "templates")
    )


if __name__ == "__main__":

    app = make_app()
    app.listen(8893)

    print("Server attivo su http://localhost:8893/prodotti")

    tornado.ioloop.IOLoop.current().start()
