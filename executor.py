import MetaTrader5 as mt5
from datetime import datetime

SYMBOLE = "EURUSD"
DEVIATION_MAX = 20

def connecter():
    if not mt5.initialize():
        print(f"Erreur connexion : {mt5.last_error()}")
        return False
    return True

def generer_magic():
    now = datetime.now()
    magic_affichage = now.strftime("%Y/%m/%d_%H:%M")
    magic_mt5 = int(now.strftime("%Y%m%d%H%M"))
    return magic_affichage, magic_mt5

def envoyer_ordre(symbole, direction, lot, tp, sl, magic):
    tick = mt5.symbol_info_tick(symbole)
    if tick is None:
        return None, "Impossible de lire le tick"

    if direction == "BUY":
        type_ordre = mt5.ORDER_TYPE_BUY
        prix = tick.ask
    elif direction == "SELL":
        type_ordre = mt5.ORDER_TYPE_SELL
        prix = tick.bid

    requete = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": symbole,
        "volume": lot,
        "type": type_ordre,
        "price": prix,
        "tp": tp,
        "sl": sl,
        "deviation": DEVIATION_MAX,
        "magic": magic,
        "comment": f"hedge_{magic}",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_FOK,
    }

    resultat = mt5.order_send(requete)

    if resultat is None:
        return None, f"Erreur envoi : {mt5.last_error()}"

    if resultat.retcode != mt5.TRADE_RETCODE_DONE:
        return None, f"Ordre refusé : {resultat.retcode} — {resultat.comment}"

    return resultat, "OK"

def run_executor(symbole, lot, tp_buy, sl_buy, tp_sell, sl_sell):
    print("=" * 50)
    print("EXECUTOR")
    print("=" * 50)

    magic_affichage, magic_mt5 = generer_magic()
    print(f"Cycle ID : {magic_affichage}")

    # Envoi BUY
    print(f"\nEnvoi BUY — lot {lot} — TP {tp_buy} — SL {sl_buy}")
    res_buy, msg_buy = envoyer_ordre(symbole, "BUY", lot, tp_buy, sl_buy, magic_mt5)
    if res_buy:
        print(f"✅ BUY FILLED — ticket : {res_buy.order} — prix : {res_buy.price}")
    else:
        print(f"❌ BUY FAILED — {msg_buy}")

    # Envoi SELL
    print(f"\nEnvoi SELL — lot {lot} — TP {tp_sell} — SL {sl_sell}")
    res_sell, msg_sell = envoyer_ordre(symbole, "SELL", lot, tp_sell, sl_sell, magic_mt5)
    if res_sell:
        print(f"✅ SELL FILLED — ticket : {res_sell.order} — prix : {res_sell.price}")
    else:
        print(f"❌ SELL FAILED — {msg_sell}")

    print("=" * 50)

# Paramètres de test — on utilise les valeurs du Risk Engine
if __name__ == "__main__":
    if connecter():
        run_executor(
            symbole="EURUSD",
            lot=0.01,
            tp_buy=1.15513,
            sl_buy=1.14913,
            tp_sell=1.14913,
            sl_sell=1.15513
        )
        mt5.shutdown()