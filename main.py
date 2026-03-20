import json
import time
import copy
from datetime import datetime
from multiprocessing import Process, Queue
from buffer_engine import run_buffer_engine
from executor import generer_magic
from reporter import ecrire_rapport
from worker import run_worker
from notifier import (notif_precheck_fail, notif_ordre_failed, notif_misaligned,
                      notif_buffer_critique, notif_cycle_aborted, notif_fermeture_news,
                      notif_fermeture_heure_limite, notif_cycle_termine)
from risk_engine_v2 import (tirer_pips_aleatoire, tirer_heure_aleatoire,
                              calculer_niveaux, calculer_niveaux_recover,
                              calculer_lot, calculer_lot_recover)
from sequence_state import Sequence, SequenceState, SequenceResult

# ═══════════════════════════════════════
# CHARGEMENT CONFIG
# ═══════════════════════════════════════
with open("config.json", "r") as f:
    CONFIG = json.load(f)

HEURE_LIMITE    = CONFIG["heure_limite"]
COMPTES         = CONFIG["comptes"]
SETUP_MODE      = CONFIG["setup_mode"]
RECOVER_ENABLED = CONFIG["recover_enabled"]
LECTURES_GO     = CONFIG["lectures_go"]
INTERVALLE      = CONFIG["intervalle"]

# ═══════════════════════════════════════
# DÉTECTION MARCHÉ AUTOMATIQUE
# ═══════════════════════════════════════
def get_marche_actuel():
    jour = datetime.now().weekday()  # 0=lundi ... 5=samedi, 6=dimanche
    if jour >= 5:
        marche = CONFIG["crypto"]
        print("  📅 Weekend → marché CRYPTO")
    else:
        marche = CONFIG["forex"]
        print("  📅 Semaine → marché FOREX")
    return marche

# ═══════════════════════════════════════
# UTILITAIRES
# ═══════════════════════════════════════
def heure_actuelle():
    return datetime.now().strftime("%H:%M:%S")

def heure_limite_atteinte():
    return datetime.now().strftime("%H:%M") >= HEURE_LIMITE

def envoyer_a_tous(queues_cmd, message):
    for q in queues_cmd.values():
        q.put(copy.deepcopy(message))

def envoyer_a_un(queues_cmd, id_compte, message):
    queues_cmd[id_compte].put(copy.deepcopy(message))

def collecter(queues_res, nb, timeout=10):
    reponses = {}
    debut = time.time()
    while len(reponses) < nb:
        if time.time() - debut > timeout:
            break
        for id_c, q in queues_res.items():
            if id_c not in reponses and not q.empty():
                reponses[id_c] = q.get()
    return reponses

# ═══════════════════════════════════════
# CYCLE PRINCIPAL
# ═══════════════════════════════════════
def run_cycle(queues_cmd, queues_res):
    from news_manager import charger_news, news_dans_fenetre, dans_fenetre_post_news, FENETRE_AVANT

    # Détection automatique marché
    marche      = get_marche_actuel()
    symbole     = marche["symbole"]
    pip_size    = marche["pip_size"]
    spread_max  = marche["spread_max"]
    pips_min    = marche["tp_sl_pips_min"]
    pips_max    = marche["tp_sl_pips_max"]
    heure_min   = marche["heure_entree_min"]
    heure_max   = marche["heure_entree_max"]

    cycle_id     = datetime.now().strftime("%Y/%m/%d_%H:%M")
    heure_pcheck = heure_actuelle()
    nb_comptes   = len(COMPTES)
    heure_cible  = tirer_heure_aleatoire(heure_min, heure_max)
    pips         = tirer_pips_aleatoire(pips_min, pips_max)
    sequence     = Sequence(cycle_id, SETUP_MODE, pips)
    NEWS         = charger_news()

    print("\n" + "═" * 50)
    print(f"CYCLE {cycle_id}")
    print("═" * 50)
    print(f"  Symbole : {symbole} | Heure cible : {heure_cible} | Pips : {pips} | Mode : {SETUP_MODE}")

    # ── PRECHECK ──
    print("\n[1/6] PRECHECK")
    envoyer_a_tous(queues_cmd, {"commande": "GET_SPREAD", "symbole": symbole})
    reponses = collecter(queues_res, nb_comptes, timeout=10)

    comptes_ok = []
    for id_c, rep in reponses.items():
        if rep.get("statut") == "CONNEXION_FAILED":
            print(f"  ❌ [{id_c}] CONNEXION FAILED — {rep.get('erreur')}")
        else:
            comptes_ok.append(id_c)
            print(f"  ✅ [{id_c}] Connecté — spread {rep.get('spread')} pips")

    if len(comptes_ok) < nb_comptes:
        print(f"  ❌ PRECHECK FAIL — {len(comptes_ok)}/{nb_comptes} comptes connectés")
        notif_precheck_fail(f"{len(comptes_ok)}/{nb_comptes} comptes connectés")
        ecrire_rapport(
            cycle_id=cycle_id, symbole=symbole,
            etat_final="ABORTED", raison_cloture="PRECHECK_FAILED",
            heure_precheck=heure_pcheck, heure_go="—", heure_cloture=heure_actuelle(),
            prix_reference=0, tp_cible=0, sl_cible=0, mode_desym=SETUP_MODE,
            comptes={}, buffer_pct_avant=0, buffer_pct_apres=0,
            pire_compte_a="—", pire_compte_b="—", mode_desym_prochain=SETUP_MODE,
            news_detectees=[], anomalies=["PRECHECK_FAILED"]
        )
        return None

    print(f"  ✅ PRECHECK GLOBAL : PASS — {nb_comptes}/{nb_comptes} comptes OK")

    # ── WAITING ──
    print("\n[2/6] WAITING — attente heure cible + spread + news")
    lectures_ok = 0

    while lectures_ok < LECTURES_GO:
        if heure_limite_atteinte():
            print("  ⛔ Heure limite — cycle annulé")
            return None

        now = datetime.now().strftime("%H:%M")
        if now < heure_cible:
            print(f"  ⏳ Attente heure cible ({heure_cible}) — maintenant {now}")
            time.sleep(30)
            lectures_ok = 0
            continue

        bloque, event = news_dans_fenetre(NEWS)
        if bloque:
            print(f"  ⛔ NEWS dans {FENETRE_AVANT} min : {event['titre']} — on attend")
            lectures_ok = 0
            time.sleep(60)
            continue

        envoyer_a_tous(queues_cmd, {"commande": "GET_SPREAD", "symbole": symbole})
        reponses = collecter(queues_res, nb_comptes, timeout=5)

        spreads = {id_c: rep.get("spread") for id_c, rep in reponses.items()}
        tous_ok = all(s is not None and s <= spread_max for s in spreads.values())

        if tous_ok:
            lectures_ok += 1
            print(f"  ✅ Spreads OK {spreads} ({lectures_ok}/{LECTURES_GO})")
        else:
            lectures_ok = 0
            print(f"  ⏳ Spreads {spreads} — attente")

        time.sleep(INTERVALLE)

    heure_go = heure_actuelle()
    print(f"  🚀 GO à {heure_go}")

    # ── RISK ENGINE ──
    print("\n[3/6] RISK ENGINE")
    envoyer_a_tous(queues_cmd, {"commande": "GET_PRIX", "symbole": symbole})
    reponses_prix = collecter(queues_res, nb_comptes, timeout=10)

    prix_list = [rep["prix"] for rep in reponses_prix.values() if rep.get("prix")]
    balances  = [rep["balance"] for rep in reponses_prix.values() if rep.get("balance")]

    if not prix_list or not balances:
        print("  ❌ Impossible de lire les prix/balances")
        return None

    prix_ref = round(sum(prix_list) / len(prix_list), 5)
    balance  = sum(balances) / len(balances)

    tp_buy,  sl_buy  = calculer_niveaux(prix_ref, pips, SETUP_MODE, "BUY",  pip_size)
    tp_sell, sl_sell = calculer_niveaux(prix_ref, pips, SETUP_MODE, "SELL", pip_size)
    lot = calculer_lot(balance, pips, SETUP_MODE, pip_size)

    print(f"  Prix ref : {prix_ref}")
    print(f"  TP BUY   : {tp_buy} | SL BUY  : {sl_buy}")
    print(f"  TP SELL  : {tp_sell} | SL SELL : {sl_sell}")
    print(f"  Lot      : {lot}")

    # ── EXECUTOR ──
    print("\n[4/6] EXECUTOR")
    magic_affichage, magic_mt5 = generer_magic()

    for compte in COMPTES:
        id_c      = compte["id"]
        direction = compte["direction"]
        tp = tp_buy  if direction == "BUY" else tp_sell
        sl = sl_buy  if direction == "BUY" else sl_sell
        envoyer_a_un(queues_cmd, id_c, {
            "commande": "GO",
            "symbole":  symbole,
            "lot":      lot,
            "tp":       tp,
            "sl":       sl,
            "magic":    magic_mt5
        })

    reponses_go = collecter(queues_res, nb_comptes, timeout=15)
    comptes_rapport = {}

    for id_c, rep in reponses_go.items():
        if rep.get("statut") == "FILLED":
            print(f"  ✅ [{id_c}] FILLED — ticket {rep['ticket']} — prix {rep['prix_entree']}")
        else:
            print(f"  ❌ [{id_c}] FAILED — {rep.get('erreur')}")
            notif_ordre_failed(id_c, rep.get('erreur'))
        comptes_rapport[id_c] = rep

    # ── VERIFIER ──
    print("\n[5/6] VERIFIER")
    envoyer_a_tous(queues_cmd, {
        "commande": "VERIFY",
        "symbole":  symbole,
        "magic":    magic_mt5,
        "tp_buy":   tp_buy,
        "sl_buy":   sl_buy,
        "tp_sell":  tp_sell,
        "sl_sell":  sl_sell,
        "tolerance": 0.5
    })
    reponses_verify = collecter(queues_res, nb_comptes, timeout=10)

    for id_c, rep in reponses_verify.items():
        statut = "✅ ALIGNED" if rep.get("aligned") else "❌ MISALIGNED"
        print(f"  {statut} [{id_c}]")
        if not rep.get("aligned"):
            notif_misaligned(id_c, "?", "?")

    # Ouvrir la séquence
    prix_buy  = next((rep["prix_entree"] for id_c, rep in comptes_rapport.items()
                     if any(c["id"] == id_c and c["groupe"] == "A" for c in COMPTES)
                     and rep.get("statut") == "FILLED"), None)
    prix_sell = next((rep["prix_entree"] for id_c, rep in comptes_rapport.items()
                     if any(c["id"] == id_c and c["groupe"] == "B" for c in COMPTES)
                     and rep.get("statut") == "FILLED"), None)

    sequence.ouvrir(
        jambe_buy={"prix_entree": prix_buy,  "tp": tp_buy,  "sl": sl_buy,  "lot": lot},
        jambe_sell={"prix_entree": prix_sell, "tp": tp_sell, "sl": sl_sell, "lot": lot}
    )

    # ── ACTIVE ──
    print("\n[6/6] ACTIVE — surveillance en cours")
    raison_cloture = "EN_COURS"

    while True:
        # ── News ──
        bloque_news, event_news = news_dans_fenetre(NEWS)
        if bloque_news:
            print(f"  ⚠️ NEWS : {event_news['titre']}")
            envoyer_a_tous(queues_cmd, {"commande": "GET_PRIX", "symbole": symbole})
            reps = collecter(queues_res, nb_comptes, timeout=5)
            prix_vals = [r["prix"] for r in reps.values() if r.get("prix")]
            tick_now = sum(prix_vals) / len(prix_vals) if prix_vals else None

            if tick_now:
                dist_tp = abs(tick_now - tp_buy) / pip_size
                dist_sl = abs(tick_now - sl_buy) / pip_size

                if dist_tp <= 5 or dist_sl <= 5:
                    print("  ⚠️ Prix proche TP/SL — retrait des niveaux")
                    envoyer_a_tous(queues_cmd, {"commande": "REMOVE_SLTP", "symbole": symbole, "magic": magic_mt5})
                    collecter(queues_res, nb_comptes, timeout=10)
                    print("  ⏳ Attente fin fenêtre news...")
                    while True:
                        _, post = dans_fenetre_post_news(NEWS)
                        if not post:
                            break
                        time.sleep(30)
                    print("  ✅ Remise des TP/SL")
                    for compte in COMPTES:
                        direction = compte["direction"]
                        tp = tp_buy if direction == "BUY" else tp_sell
                        sl = sl_buy if direction == "BUY" else sl_sell
                        envoyer_a_un(queues_cmd, compte["id"], {
                            "commande": "SET_SLTP", "symbole": symbole,
                            "magic": magic_mt5, "tp": tp, "sl": sl
                        })
                    collecter(queues_res, nb_comptes, timeout=10)
                else:
                    print("  ⚠️ Fermeture avant news")
                    notif_fermeture_news(event_news['titre'])
                    envoyer_a_tous(queues_cmd, {"commande": "CLOSE_ALL", "symbole": symbole, "magic": magic_mt5})
                    collecter(queues_res, nb_comptes, timeout=10)
                    raison_cloture = "NEWS"
                    sequence.fermer_sequence(SequenceResult.LOSS_FULL)
                    break

        # ── Heure limite ──
        if heure_limite_atteinte():
            print("  ⛔ Heure limite — fermeture forcée")
            notif_fermeture_heure_limite()
            envoyer_a_tous(queues_cmd, {"commande": "CLOSE_ALL", "symbole": symbole, "magic": magic_mt5})
            collecter(queues_res, nb_comptes, timeout=10)
            raison_cloture = "HEURE_LIMITE"
            sequence.fermer_sequence(SequenceResult.LOSS_FULL)
            break

        # ── Surveillance positions ──
        envoyer_a_tous(queues_cmd, {"commande": "GET_STATUS", "symbole": symbole, "magic": magic_mt5})
        reponses_status = collecter(queues_res, nb_comptes, timeout=10)

        positions_A = sum(r.get("positions_ouvertes", 0) for id_c, r in reponses_status.items()
                         if any(c["id"] == id_c and c["groupe"] == "A" for c in COMPTES))
        positions_B = sum(r.get("positions_ouvertes", 0) for id_c, r in reponses_status.items()
                         if any(c["id"] == id_c and c["groupe"] == "B" for c in COMPTES))
        total = positions_A + positions_B

        # ── Détection SL → RECOVER ──
        if sequence.state == SequenceState.OPEN:
            if positions_A == 0 and positions_B > 0:
                sequence.sl_touche("BUY")
                print("  ⚡ SL groupe A (BUY) — recover SELL")
            elif positions_B == 0 and positions_A > 0:
                sequence.sl_touche("SELL")
                print("  ⚡ SL groupe B (SELL) — recover BUY")

        # ── Ouverture recover ──
        if sequence.state == SequenceState.RECOVER_PENDING and RECOVER_ENABLED and not sequence.recover_done:
            jambe_gagnante_info = sequence.jambe_buy if sequence.jambe_gagnante == "BUY" else sequence.jambe_sell
            prix_entree_gagnant = jambe_gagnante_info["prix_entree"]

            direction_recover, tp_recover, sl_recover = calculer_niveaux_recover(
                direction_perdant=sequence.jambe_perdante,
                prix_entree_gagnant=prix_entree_gagnant,
                pips=pips,
                setup_mode=SETUP_MODE,
                pip_size=pip_size
            )

            lot_recover = calculer_lot_recover(balance, SETUP_MODE, pips, pip_size)
            _, magic_recover = generer_magic()

            comptes_perdants = [c for c in COMPTES if c["groupe"] == ("A" if sequence.jambe_perdante == "BUY" else "B")]

            for compte in comptes_perdants:
                envoyer_a_un(queues_cmd, compte["id"], {
                    "commande": "GO",
                    "symbole":  symbole,
                    "lot":      lot_recover,
                    "tp":       tp_recover,
                    "sl":       sl_recover,
                    "magic":    magic_recover
                })

            reponses_recover = collecter(queues_res, len(comptes_perdants), timeout=15)
            recover_info = {
                "direction": direction_recover,
                "tp": tp_recover, "sl": sl_recover,
                "lot": lot_recover, "magic": magic_recover,
                "comptes": [c["id"] for c in comptes_perdants]
            }

            for id_c, rep in reponses_recover.items():
                if rep.get("statut") == "FILLED":
                    print(f"  ✅ [{id_c}] RECOVER FILLED — prix {rep['prix_entree']}")
                    recover_info["prix_entree"] = rep.get("prix_entree")
                else:
                    print(f"  ❌ [{id_c}] RECOVER FAILED")

            sequence.ouvrir_recover(recover_info)

        # ── Fermeture totale ──
        if total == 0:
            if sequence.state == SequenceState.RECOVER_OPEN:
                print("  ✅ Recover terminé")
                sequence.fermer_sequence(SequenceResult.WIN_WITH_RECOVER)
            elif sequence.state == SequenceState.OPEN:
                print("  ✅ Positions fermées")
                sequence.fermer_sequence(SequenceResult.WIN_CLEAN)
            raison_cloture = "TP_OU_SL_ATTEINT"
            break

        time.sleep(5)

    # ── REPORT ──
    ecrire_rapport(
        cycle_id=cycle_id, symbole=symbole,
        etat_final="CLOSED", raison_cloture=raison_cloture,
        heure_precheck=heure_pcheck, heure_go=heure_go, heure_cloture=heure_actuelle(),
        prix_reference=prix_ref, tp_cible=tp_buy, sl_cible=sl_buy, mode_desym=SETUP_MODE,
        comptes=comptes_rapport, buffer_pct_avant=0, buffer_pct_apres=0,
        pire_compte_a="—", pire_compte_b="—", mode_desym_prochain=SETUP_MODE,
        news_detectees=[], anomalies=[sequence.to_dict()]
    )
    print("\n✅ Cycle terminé")

    # ── BUFFER & DESYM ──
    print("\n[BUFFER & DESYM]")
    envoyer_a_tous(queues_cmd, {"commande": "GET_PRIX", "symbole": symbole})
    reponses_buffer = collecter(queues_res, nb_comptes, timeout=10)

    balances_A = {}
    balances_B = {}
    for compte in COMPTES:
        id_c   = compte["id"]
        groupe = compte["groupe"]
        rep    = reponses_buffer.get(id_c, {})
        bal    = rep.get("balance")
        if bal:
            if groupe == "A":
                balances_A[id_c] = bal
            else:
                balances_B[id_c] = bal

    balance_initiale = CONFIG["balance_initiale"]
    resultat_buffer = run_buffer_engine(balances_A, balances_B, balance_initiale, COMPTES)

    if resultat_buffer["buffer_pct"] < -0.015:
        notif_buffer_critique(resultat_buffer["buffer_pct"])

    notif_cycle_termine(raison_cloture, resultat_buffer["buffer_pct"], resultat_buffer["mode"])

    return resultat_buffer

# ═══════════════════════════════════════
# LANCEMENT
# ═══════════════════════════════════════
if __name__ == "__main__":
    queues_cmd = {c["id"]: Queue() for c in COMPTES}
    queues_res = {c["id"]: Queue() for c in COMPTES}

    processes = []
    for compte in COMPTES:
        p = Process(
            target=run_worker,
            args=(compte, queues_cmd[compte["id"]], queues_res[compte["id"]])
        )
        p.start()
        processes.append(p)

    print(f"Workers démarrés ({len(COMPTES)} comptes) — attente 3 secondes...")
    time.sleep(3)

    try:
        run_cycle(queues_cmd, queues_res)
    finally:
        envoyer_a_tous(queues_cmd, {"commande": "STOP"})
        for p in processes:
            p.join()
        print("Tous les workers arrêtés")