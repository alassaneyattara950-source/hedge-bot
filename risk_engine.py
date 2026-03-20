import random

# ═══════════════════════════════════════
# RISK ENGINE V2 — ASYMÉTRIQUE + RECOVER
# ═══════════════════════════════════════

MODES = {
    "1:1.5": {
        "ratio_tp_sl":    1.5,
        "risque_jambe":   0.0058 / 1.5,  # ~0.387% pour que gain = 0.58%
        "risque_recover": 0.0017,         # 0.17R
    },
    "1:2": {
        "ratio_tp_sl":    2.0,
        "risque_jambe":   0.0058 / 2.0,  # 0.29%
        "risque_recover": 0.0025,         # 0.25R
    },
    "SYM": {
        "ratio_tp_sl":    1.0,
        "risque_jambe":   0.0058,
        "risque_recover": 0.0,
    }
}

def tirer_pips_aleatoire(pips_min, pips_max):
    return random.randint(pips_min, pips_max)

def tirer_heure_aleatoire(heure_min_str, heure_max_str):
    from datetime import datetime, timedelta
    import random
    h_min = datetime.strptime(heure_min_str, "%H:%M")
    h_max = datetime.strptime(heure_max_str, "%H:%M")
    delta = int((h_max - h_min).total_seconds() / 60)
    minutes_random = random.randint(0, delta)
    heure_cible = h_min + timedelta(minutes=minutes_random)
    return heure_cible.strftime("%H:%M")

def calculer_niveaux(prix_ref, pips, setup_mode, direction):
    """
    Calcule TP et SL pour une jambe initiale selon le mode asymétrique.
    En mode asymétrique : SL = pips, TP = pips * ratio
    Toujours superposés et inversés entre BUY et SELL.
    """
    mode = MODES.get(setup_mode, MODES["SYM"])
    ratio = mode["ratio_tp_sl"]
    pip = 0.0001

    sl_distance = pips * pip
    tp_distance = pips * ratio * pip

    if direction == "BUY":
        tp = round(prix_ref + tp_distance, 5)
        sl = round(prix_ref - sl_distance, 5)
    else:  # SELL
        tp = round(prix_ref - tp_distance, 5)
        sl = round(prix_ref + sl_distance, 5)

    return tp, sl

def calculer_niveaux_recover(prix_entree_perdant, direction_perdant, prix_entree_gagnant, pips, setup_mode):
    """
    Calcule TP et SL du trade recover.
    Direction recover = opposée à la jambe perdante.
    TP recover = BE de la jambe gagnante = prix d'entrée de la jambe gagnante.
    SL recover = TP de la jambe gagnante.
    """
    mode = MODES.get(setup_mode, MODES["SYM"])
    ratio = mode["ratio_tp_sl"]
    pip = 0.0001

    direction_recover = "SELL" if direction_perdant == "BUY" else "BUY"

    tp_distance = pips * ratio * pip

    if direction_recover == "BUY":
        tp_recover = prix_entree_gagnant                        # BE du SELL gagnant
        sl_recover = round(prix_entree_gagnant + tp_distance, 5)  # TP du SELL gagnant
    else:  # SELL
        tp_recover = prix_entree_gagnant                        # BE du BUY gagnant
        sl_recover = round(prix_entree_gagnant - tp_distance, 5)  # TP du BUY gagnant

    return direction_recover, tp_recover, sl_recover

def calculer_lot(balance, risque_pct, pips, direction, setup_mode):
    mode = MODES.get(setup_mode, MODES["SYM"])
    risque = mode["risque_jambe"]
    pip = 0.0001
    risque_montant = balance * risque
    lot_brut = risque_montant / (pips * pip * 100000)
    lot = round(round(lot_brut / 0.01) * 0.01, 2)
    return max(lot, 0.01)

def calculer_lot_recover(balance, setup_mode, pips):
    mode = MODES.get(setup_mode, MODES["SYM"])
    risque = mode["risque_recover"]
    pip = 0.0001
    risque_montant = balance * risque
    lot_brut = risque_montant / (pips * pip * 100000)
    lot = round(round(lot_brut / 0.01) * 0.01, 2)
    return max(lot, 0.01)