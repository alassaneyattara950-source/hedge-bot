import MetaTrader5 as mt5

SYMBOLE = "EURUSD"
TOLERANCE_PIPS = 0.1

def connecter():
    if not mt5.initialize():
        print(f"Erreur connexion : {mt5.last_error()}")
        return False
    return True

def pips_ecart(valeur_reelle, valeur_cible, symbole):
    info = mt5.symbol_info(symbole)
    valeur_pip = info.point * 10
    ecart = abs(valeur_reelle - valeur_cible)
    ecart_pips = round(ecart / valeur_pip, 2)
    return ecart_pips

def verifier_position(position, tp_cible, sl_cible, symbole, tolerance):
    ticket = position.ticket
    direction = "BUY" if position.type == 0 else "SELL"
    tp_reel = position.tp
    sl_reel = position.sl

    ecart_tp = pips_ecart(tp_reel, tp_cible, symbole)
    ecart_sl = pips_ecart(sl_reel, sl_cible, symbole)

    tp_ok = ecart_tp <= tolerance
    sl_ok = ecart_sl <= tolerance

    statut = "✅ ALIGNED" if (tp_ok and sl_ok) else "❌ MISALIGNED"

    print(f"\nTicket {ticket} — {direction}")
    print(f"  TP réel : {tp_reel} | cible : {tp_cible} | écart : {ecart_tp} pips → {'OK' if tp_ok else 'PROBLÈME'}")
    print(f"  SL réel : {sl_reel} | cible : {sl_cible} | écart : {ecart_sl} pips → {'OK' if sl_ok else 'PROBLÈME'}")
    print(f"  Statut : {statut}")

    return tp_ok and sl_ok

def run_verifier(symbole, magic_mt5, tp_buy, sl_buy, tp_sell, sl_sell, tolerance):
    print("=" * 50)
    print("VERIFIER")
    print("=" * 50)

    positions = mt5.positions_get(symbol=symbole)

    if positions is None or len(positions) == 0:
        print("❌ Aucune position trouvée")
        return False

    # Filtrer par magic number
    positions_cycle = [p for p in positions if p.magic == magic_mt5]

    if len(positions_cycle) == 0:
        print(f"❌ Aucune position avec magic {magic_mt5}")
        return False

    print(f"{len(positions_cycle)} position(s) trouvée(s) pour ce cycle")

    resultats = []

    for position in positions_cycle:
        if position.type == 0:  # BUY
            ok = verifier_position(position, tp_buy, sl_buy, symbole, tolerance)
        else:  # SELL
            ok = verifier_position(position, tp_sell, sl_sell, symbole, tolerance)
        resultats.append(ok)

    print("\n" + "=" * 50)
    if all(resultats):
        print("✅ VERIFIER GLOBAL : ALIGNED — Tous les niveaux sont corrects")
    else:
        print("❌ VERIFIER GLOBAL : MISALIGNED — Intervention humaine requise")
    print("=" * 50)

    return all(resultats)

# Paramètres de test — remplace magic_mt5 par le magic utilisé dans executor.py
if connecter():
    run_verifier(
        symbole="EURUSD",
        magic_mt5=202603180940,  # adapte avec ton magic
        tp_buy=1.15513,
        sl_buy=1.14913,
        tp_sell=1.14913,
        sl_sell=1.15513,
        tolerance=TOLERANCE_PIPS
    )
    mt5.shutdown()
