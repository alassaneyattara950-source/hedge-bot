import json
import os
from datetime import datetime

DOSSIER_RAPPORTS = "rapports"

def creer_dossier():
    if not os.path.exists(DOSSIER_RAPPORTS):
        os.makedirs(DOSSIER_RAPPORTS)

def generer_nom_fichier(symbole, cycle_id):
    cycle_propre = cycle_id.replace("/", "-").replace(":", "h").replace("_", "_")
    return f"{DOSSIER_RAPPORTS}/cycle_{cycle_propre}_{symbole}.json"

def ecrire_rapport(cycle_id, symbole, etat_final, raison_cloture,
                   heure_precheck, heure_go, heure_cloture,
                   prix_reference, tp_cible, sl_cible,
                   mode_desym, comptes,
                   buffer_pct_avant, buffer_pct_apres,
                   pire_compte_a, pire_compte_b,
                   mode_desym_prochain,
                   news_detectees, anomalies):

    creer_dossier()

    rapport = {
        "cycle_id": cycle_id,
        "etat_final": etat_final,
        "raison_cloture": raison_cloture,

        "heure_precheck": heure_precheck,
        "heure_go": heure_go,
        "heure_cloture": heure_cloture,

        "prix_reference_go": prix_reference,
        "tp_cible": tp_cible,
        "sl_cible": sl_cible,
        "mode_desym": mode_desym,

        "comptes": comptes,

        "buffer_pct_avant_cycle": buffer_pct_avant,
        "buffer_pct_apres_cycle": buffer_pct_apres,
        "pire_compte_a": pire_compte_a,
        "pire_compte_b": pire_compte_b,
        "mode_desym_prochain_cycle": mode_desym_prochain,

        "news_detectees_pendant_cycle": news_detectees,
        "anomalies": anomalies
    }

    nom_fichier = generer_nom_fichier(symbole, cycle_id)

    with open(nom_fichier, "w", encoding="utf-8") as f:
        json.dump(rapport, f, indent=4, ensure_ascii=False)

    print(f"✅ Rapport écrit : {nom_fichier}")
    return nom_fichier

# Test avec des données fictives
if __name__ == "__main__":
    comptes_test = {
        "A1": {
            "statut": "FILLED",
            "spread_go": 0.2,
            "lot_demande": 0.01,
            "lot_reel": 0.01,
            "prix_entree": 1.15241,
            "tp_reel": 1.15513,
            "sl_reel": 1.14913,
            "ecart_tp": 0.0,
            "ecart_sl": 0.0
        },
        "B1": {
            "statut": "FILLED",
            "spread_go": 0.2,
            "lot_demande": 0.01,
            "lot_reel": 0.01,
            "prix_entree": 1.15239,
            "tp_reel": 1.14913,
            "sl_reel": 1.15513,
            "ecart_tp": 0.0,
            "ecart_sl": 0.0
        }
    }

    ecrire_rapport(
        cycle_id="2026/03/18_09:35",
        symbole="EURUSD",
        etat_final="CLOSED",
        raison_cloture="TP_ATTEINT",
        heure_precheck="09:30:00",
        heure_go="09:35:00",
        heure_cloture="09:45:00",
        prix_reference=1.15241,
        tp_cible=1.15513,
        sl_cible=1.14913,
        mode_desym="SYM",
        comptes=comptes_test,
        buffer_pct_avant=0.0,
        buffer_pct_apres=0.58,
        pire_compte_a="A1",
        pire_compte_b="B1",
        mode_desym_prochain="SYM",
        news_detectees=[],
        anomalies=[]
    )
