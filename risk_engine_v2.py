import random
from datetime import datetime, timedelta

MODES = {
    "1:1.5": {"ratio_tp_sl": 1.5, "risque_recover": 0.0017},
    "1:2":   {"ratio_tp_sl": 2.0, "risque_recover": 0.0025},
    "SYM":   {"ratio_tp_sl": 1.0, "risque_recover": 0.0},
}

RISQUE_BASE = 0.0058

def tirer_pips_aleatoire(pips_min, pips_max):
    return random.randint(pips_min, pips_max)

def tirer_heure_aleatoire(heure_min_str, heure_max_str):
    h_min = datetime.strptime(heure_min_str, "%H:%M")
    h_max = datetime.strptime(heure_max_str, "%H:%M")
    delta = int((h_max - h_min).total_seconds() / 60)
    minutes_random = random.randint(0, delta)
    heure_cible = h_min + timedelta(minutes=minutes_random)
    return heure_cible.strftime("%H:%M")

def calculer_niveaux(prix_ref, pips, setup_mode, direction, pip_size=0.0001):
    mode = MODES.get(setup_mode, MODES["SYM"])
    ratio = mode["ratio_tp_sl"]
    sl_distance = pips * pip_size
    tp_distance = round(pips * ratio * pip_size, 5)
    if direction == "BUY":
        tp = round(prix_ref + tp_distance, 5)
        sl = round(prix_ref - sl_distance, 5)
    else:
        tp = round(prix_ref - tp_distance, 5)
        sl = round(prix_ref + sl_distance, 5)
    return tp, sl

def calculer_niveaux_recover(direction_perdant, prix_entree_gagnant, pips, setup_mode, pip_size=0.0001):
    mode = MODES.get(setup_mode, MODES["SYM"])
    ratio = mode["ratio_tp_sl"]
    direction_recover = "SELL" if direction_perdant == "BUY" else "BUY"
    tp_distance_gagnant = round(pips * ratio * pip_size, 5)
    if direction_recover == "BUY":
        tp_recover = prix_entree_gagnant
        sl_recover = round(prix_entree_gagnant + tp_distance_gagnant, 5)
    else:
        tp_recover = prix_entree_gagnant
        sl_recover = round(prix_entree_gagnant - tp_distance_gagnant, 5)
    return direction_recover, tp_recover, sl_recover

def calculer_lot(balance, pips, setup_mode, pip_size=0.0001, volume_min=0.01, volume_step=0.01):
    mode = MODES.get(setup_mode, MODES["SYM"])
    ratio = mode["ratio_tp_sl"]
    risque_montant = balance * (RISQUE_BASE / ratio)
    lot_brut = risque_montant / (pips * pip_size * 100000)
    lot = round(round(lot_brut / volume_step) * volume_step, 10)
    return float(max(lot, volume_min))

def calculer_lot_recover(balance, setup_mode, pips, pip_size=0.0001, volume_min=0.01, volume_step=0.01):
    mode = MODES.get(setup_mode, MODES["SYM"])
    risque_recover = mode["risque_recover"]
    if risque_recover == 0:
        return float(volume_min)
    risque_montant = balance * risque_recover
    lot_brut = risque_montant / (pips * pip_size * 100000)
    lot = round(round(lot_brut / volume_step) * volume_step, 10)
    return float(max(lot, volume_min))