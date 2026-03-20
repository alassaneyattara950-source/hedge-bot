import MetaTrader5 as mt5
import time
from executor import envoyer_ordre
from spread_monitor import lire_spread

def run_worker(compte, queue_cmd, queue_res):
    id_compte = compte["id"]
    direction = compte["direction"]

    if not mt5.initialize(path=compte["chemin"],
                          login=compte["login"],
                          password=compte["password"],
                          server=compte["serveur"]):
        queue_res.put({
            "id": id_compte,
            "statut": "CONNEXION_FAILED",
            "erreur": str(mt5.last_error())
        })
        return

    print(f"  [{id_compte}] Connecté")

    while True:
        if not queue_cmd.empty():
            message = queue_cmd.get()
            commande = message.get("commande")
            

            if commande == "GET_SPREAD":
                spread = lire_spread(message["symbole"])
                queue_res.put({
                    "id": id_compte,
                    "commande": "SPREAD",
                    "spread": spread
                })

            elif commande == "GET_PRIX":
                tick = mt5.symbol_info_tick(message["symbole"])
                compte_info = mt5.account_info()
                queue_res.put({
                    "id": id_compte,
                    "commande": "PRIX",
                    "prix": (tick.ask + tick.bid) / 2 if tick else None,
                    "balance": compte_info.balance if compte_info else None
                })

            elif commande == "GO":
                symbole = message["symbole"]
                lot = message["lot"]
                tp = message["tp"]
                sl = message["sl"]
                magic = message["magic"]

                resultat, msg = envoyer_ordre(symbole, direction, lot, tp, sl, magic)

                if resultat:
                    queue_res.put({
                        "id": id_compte,
                        "commande": "GO",
                        "statut": "FILLED",
                        "ticket": resultat.order,
                        "prix_entree": resultat.price,
                        "lot_reel": resultat.volume,
                        "tp_reel": tp,
                        "sl_reel": sl
                    })
                else:
                    queue_res.put({
                        "id": id_compte,
                        "commande": "GO",
                        "statut": "FAILED",
                        "erreur": msg
                    })

            elif commande == "GET_STATUS":
                symbole = message["symbole"]
                magic = message["magic"]
                positions = mt5.positions_get(symbol=symbole)
                if positions:
                    positions_cycle = [p for p in positions if p.magic == magic]
                    ouvertes = len(positions_cycle)
                else:
                    ouvertes = 0
                queue_res.put({
                    "id": id_compte,
                    "commande": "STATUS",
                    "positions_ouvertes": ouvertes
                })

            elif commande == "VERIFY":
                symbole = message["symbole"]
                magic = message["magic"]
                tolerance = message["tolerance"]

                if direction == "BUY":
                    tp_cible = message["tp_buy"]
                    sl_cible = message["sl_buy"]
                else:
                    tp_cible = message["tp_sell"]
                    sl_cible = message["sl_sell"]

                positions = mt5.positions_get(symbol=symbole)
                aligned = True
                if positions:
                    for p in positions:
                        if p.magic == magic:
                            pip = mt5.symbol_info(symbole).point * 10
                            ecart_tp = abs(p.tp - tp_cible) / pip
                            ecart_sl = abs(p.sl - sl_cible) / pip
                            if ecart_tp > tolerance or ecart_sl > tolerance:
                                aligned = False

                queue_res.put({
                    "id": id_compte,
                    "commande": "VERIFY",
                    "aligned": aligned
                })

            elif commande == "CLOSE_ALL":
                symbole = message["symbole"]
                magic   = message["magic"]
                positions = mt5.positions_get(symbol=symbole)
                fermes = 0
                if positions:
                    for p in positions:
                        if p.magic == magic:
                            direction_close = mt5.ORDER_TYPE_SELL if p.type == 0 else mt5.ORDER_TYPE_BUY
                            tick = mt5.symbol_info_tick(symbole)
                            prix = tick.bid if p.type == 0 else tick.ask
                            requete = {
                                "action": mt5.TRADE_ACTION_DEAL,
                                "symbol": symbole,
                                "volume": p.volume,
                                "type": direction_close,
                                "position": p.ticket,
                                "price": prix,
                                "deviation": 20,
                                "magic": magic,
                                "type_time": mt5.ORDER_TIME_GTC,
                                "type_filling": mt5.ORDER_FILLING_FOK,
                            }
                            resultat = mt5.order_send(requete)
                            if resultat and resultat.retcode == mt5.TRADE_RETCODE_DONE:
                                fermes += 1

                queue_res.put({
                    "id": id_compte,
                    "commande": "CLOSE_ALL",
                    "positions_fermees": fermes
                })    

            elif commande == "REMOVE_SLTP":
                symbole = message["symbole"]
                magic   = message["magic"]
                positions = mt5.positions_get(symbol=symbole)
                if positions:
                    for p in positions:
                        if p.magic == magic:
                            requete = {
                                "action":   mt5.TRADE_ACTION_SLTP,
                                "symbol":   symbole,
                                "position": p.ticket,
                                "sl":       0.0,
                                "tp":       0.0,
                            }
                            mt5.order_send(requete)
                queue_res.put({
                    "id":      id_compte,
                    "commande": "REMOVE_SLTP",
                    "statut":  "OK"
                })

            elif commande == "SET_SLTP":
                symbole  = message["symbole"]
                magic    = message["magic"]
                tp       = message["tp"]
                sl       = message["sl"]
                positions = mt5.positions_get(symbol=symbole)
                if positions:
                    for p in positions:
                        if p.magic == magic:
                            requete = {
                                "action":   mt5.TRADE_ACTION_SLTP,
                                "symbol":   symbole,
                                "position": p.ticket,
                                "sl":       sl,
                                "tp":       tp,
                            }
                            mt5.order_send(requete)
                queue_res.put({
                    "id":      id_compte,
                    "commande": "SET_SLTP",
                    "statut":  "OK"
                })

            elif commande == "STOP":
                print(f"  [{id_compte}] Arrêt")
                break

        time.sleep(0.05)

    mt5.shutdown()