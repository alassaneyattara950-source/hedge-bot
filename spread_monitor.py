import MetaTrader5 as mt5
import time

SYMBOLE = "EURUSD"
SPREAD_MAX = 2.0
LECTURES_REQUISES = 3
INTERVALLE = 0.1

def connecter():
    if not mt5.initialize():
        print(f"Erreur connexion : {mt5.last_error()}")
        return False
    return True

def lire_spread(symbole):
    tick = mt5.symbol_info_tick(symbole)
    if tick is None:
        return None
    spread_pips = (tick.ask - tick.bid) / mt5.symbol_info(symbole).point / 10
    return round(spread_pips, 2)

def run_spread_monitor(symbole, spread_max):
    print("Spread Monitor démarré — Ctrl+C pour arrêter")
    print("=" * 50)

    lectures_ok = 0

    while True:
        spread = lire_spread(symbole)

        if spread is None:
            print("Erreur lecture spread")
            lectures_ok = 0
            time.sleep(INTERVALLE)
            continue

        if spread <= spread_max:
            lectures_ok += 1
            print(f"✅ Spread : {spread} pips ({lectures_ok}/{LECTURES_REQUISES} lectures OK)")
        else:
            lectures_ok = 0
            print(f"⏳ Spread : {spread} pips — trop élevé, on attend")

        if lectures_ok >= LECTURES_REQUISES:
            print("=" * 50)
            print("🚀 GO — Spread validé sur 3 lectures consécutives")
            print("=" * 50)
            break

        time.sleep(INTERVALLE)

if __name__ == "__main__":
    if connecter():
       run_spread_monitor(SYMBOLE, SPREAD_MAX)
       mt5.shutdown()