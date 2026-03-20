# ═══════════════════════════════════════
# BUFFER & DESYM ENGINE
# ═══════════════════════════════════════

# Modes désym
MODE_SYM          = "SYM"
MODE_DESYM_LEGERE = "DESYM_LEGERE"
MODE_DESYM_MOYENNE = "DESYM_MOYENNE"
MODE_DESYM_FORTE  = "DESYM_FORTE"
MODE_SYM_FORCE    = "SYM_FORCE"

# Risques par mode
RISQUES = {
    MODE_SYM:           {"A": 0.0058, "B": 0.0058},
    MODE_DESYM_LEGERE:  {"profit": 0.0048, "retard": 0.0058},
    MODE_DESYM_MOYENNE: {"profit": 0.0040, "retard": 0.0058},
    MODE_DESYM_FORTE:   {"profit": 0.0038, "retard": 0.0058},
    MODE_SYM_FORCE:     {"A": 0.0058, "B": 0.0058},
}

def calculer_buffer(balances_A, balances_B, balance_initiale):
    """
    balances_A : dict {id: balance} pour le groupe A
    balances_B : dict {id: balance} pour le groupe B
    balance_initiale : balance de départ de référence
    """
    if not balances_A or not balances_B:
        return 0.0, "—", "—"

    # Pire compte de chaque groupe
    pire_A_id = min(balances_A, key=balances_A.get)
    pire_B_id = min(balances_B, key=balances_B.get)

    pire_A_val = balances_A[pire_A_id]
    pire_B_val = balances_B[pire_B_id]

    buffer = pire_A_val - pire_B_val
    buffer_pct = buffer / balance_initiale

    return round(buffer_pct, 4), pire_A_id, pire_B_id

def calculer_profit_leader(balances_A, balances_B, balance_initiale):
    """
    Retourne le profit % du groupe leader (celui qui a le plus progressé)
    """
    moy_A = sum(balances_A.values()) / len(balances_A)
    moy_B = sum(balances_B.values()) / len(balances_B)

    profit_A = (moy_A - balance_initiale) / balance_initiale
    profit_B = (moy_B - balance_initiale) / balance_initiale

    if profit_A >= profit_B:
        return round(profit_A, 4), "A"
    else:
        return round(profit_B, 4), "B"

def choisir_mode_desym(buffer_pct, profit_leader_pct, groupe_leader):
    """
    Retourne le mode désym et le groupe à réduire
    """
    # Avant 2% de profit → toujours SYM
    if profit_leader_pct < 0.02:
        return MODE_SYM, None

    # Proche target (≥ 3.42%) → SYM de sécurisation
    if profit_leader_pct >= 0.0342:
        return MODE_SYM, None

    # Buffer critique → SYM forcé
    if buffer_pct < -0.015:
        return MODE_SYM_FORCE, None

    # Zone désym (2% à 3.42%)
    if buffer_pct > -0.005:
        return MODE_DESYM_LEGERE, groupe_leader
    elif buffer_pct > -0.010:
        return MODE_DESYM_MOYENNE, groupe_leader
    elif buffer_pct > -0.015:
        return MODE_DESYM_FORTE, groupe_leader

    return MODE_SYM, None

def get_risques_par_compte(mode, groupe_leader, comptes):
    """
    Retourne un dict {id_compte: risque%} selon le mode et le groupe leader
    """
    risques = {}

    for compte in comptes:
        id_c    = compte["id"]
        groupe  = compte["groupe"]

        if mode == MODE_SYM or mode == MODE_SYM_FORCE:
            risques[id_c] = 0.0058

        else:
            risque_mode = RISQUES[mode]
            if groupe == groupe_leader:
                risques[id_c] = risque_mode["profit"]
            else:
                risques[id_c] = risque_mode["retard"]

    return risques

def run_buffer_engine(balances_A, balances_B, balance_initiale, comptes):
    """
    Fonction principale — calcule tout et retourne le résultat
    """
    print("\n  [BUFFER] Calcul buffer & désym...")

    buffer_pct, pire_A, pire_B = calculer_buffer(balances_A, balances_B, balance_initiale)
    profit_pct, groupe_leader  = calculer_profit_leader(balances_A, balances_B, balance_initiale)
    mode, groupe_reduit        = choisir_mode_desym(buffer_pct, profit_pct, groupe_leader)
    risques                    = get_risques_par_compte(mode, groupe_reduit, comptes)

    print(f"  [BUFFER] Buffer       : {buffer_pct*100:.2f}%")
    print(f"  [BUFFER] Profit leader: {profit_pct*100:.2f}% (groupe {groupe_leader})")
    print(f"  [BUFFER] Mode         : {mode}")
    if groupe_reduit:
        print(f"  [BUFFER] Groupe réduit: {groupe_reduit}")
    print(f"  [BUFFER] Pire A : {pire_A} | Pire B : {pire_B}")

    return {
        "buffer_pct":     buffer_pct,
        "profit_pct":     profit_pct,
        "groupe_leader":  groupe_leader,
        "mode":           mode,
        "groupe_reduit":  groupe_reduit,
        "pire_A":         pire_A,
        "pire_B":         pire_B,
        "risques":        risques
    }

# ═══════════════════════════════════════
# TEST
# ═══════════════════════════════════════
if __name__ == "__main__":
    import json
    with open("config.json", "r") as f:
        config = json.load(f)

    comptes = config["comptes"]

    # Simulation : A gagne, B perd
    balances_A = {"A1": 101500.0, "A2": 101800.0}
    balances_B = {"B1": 98500.0,  "B2": 98200.0}
    balance_initiale = 100000.0

    resultat = run_buffer_engine(balances_A, balances_B, balance_initiale, comptes)
    print(f"\n  Risques par compte : {resultat['risques']}")
