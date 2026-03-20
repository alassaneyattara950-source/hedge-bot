import MetaTrader5 as mt5

SYMBOLE = "EURUSD"
LOT_CIBLE = 0.01  # lot minimum pour le test

def connecter():
    if not mt5.initialize():
        print(f"Erreur connexion : {mt5.last_error()}")
        return False
    return True

def check_terminal_connecte():
    info = mt5.terminal_info()
    if info is None:
        return False, "Terminal info introuvable"
    if not info.connected:
        return False, "Terminal non connecté au broker"
    return True, "Terminal connecté"

def check_trading_autorise():
    compte = mt5.account_info()
    if compte is None:
        return False, "Impossible de lire le compte"
    if not compte.trade_allowed:
        return False, "Trading non autorisé sur ce compte"
    return True, "Trading autorisé"

def check_symbole_disponible(symbole):
    info = mt5.symbol_info(symbole)
    if info is None:
        return False, f"Symbole {symbole} introuvable"
    if not info.visible:
        mt5.symbol_select(symbole, True)
    return True, f"Symbole {symbole} disponible"

def check_pas_de_position_ouverte(symbole):
    positions = mt5.positions_get(symbol=symbole)
    if positions is None:
        return True, "Aucune position ouverte"
    if len(positions) > 0:
        return False, f"{len(positions)} position(s) déjà ouverte(s)"
    return True, "Aucune position ouverte"

def check_marge_suffisante(symbole, lot):
    marge = mt5.order_calc_margin(
        mt5.ORDER_TYPE_BUY,
        symbole,
        lot,
        mt5.symbol_info_tick(symbole).ask
    )
    if marge is None:
        return False, "Impossible de calculer la marge"
    compte = mt5.account_info()
    if compte.margin_free < marge:
        return False, f"Marge insuffisante (besoin: {marge:.2f}, dispo: {compte.margin_free:.2f})"
    return True, f"Marge suffisante (besoin: {marge:.2f}, dispo: {compte.margin_free:.2f})"

def afficher_resultat(nom, ok, message):
    statut = "✅ PASS" if ok else "❌ FAIL"
    print(f"{statut} | {nom} | {message}")
    return ok

def run_precheck(symbole, lot):
    print("=" * 50)
    print("PRECHECK")
    print("=" * 50)

    resultats = []

    ok, msg = check_terminal_connecte()
    resultats.append(afficher_resultat("Terminal connecté", ok, msg))

    ok, msg = check_trading_autorise()
    resultats.append(afficher_resultat("Trading autorisé", ok, msg))

    ok, msg = check_symbole_disponible(symbole)
    resultats.append(afficher_resultat("Symbole disponible", ok, msg))

    ok, msg = check_pas_de_position_ouverte(symbole)
    resultats.append(afficher_resultat("Pas de position", ok, msg))

    ok, msg = check_marge_suffisante(symbole, lot)
    resultats.append(afficher_resultat("Marge suffisante", ok, msg))

    print("=" * 50)
    if all(resultats):
        print("✅ PRECHECK GLOBAL : PASS — Prêt à trader")
    else:
        print("❌ PRECHECK GLOBAL : FAIL — Cycle annulé")
    print("=" * 50)

    return all(resultats)

# Lancement
if __name__ == "__main__":
    if connecter():
         run_precheck(SYMBOLE, LOT_CIBLE)
         mt5.shutdown()