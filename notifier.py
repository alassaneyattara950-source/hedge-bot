import requests
import json

# ═══════════════════════════════════════
# NOTIFIER — TELEGRAM
# ═══════════════════════════════════════

def charger_config():
    with open("config.json", "r") as f:
        config = json.load(f)
    return config["telegram_token"], config["telegram_chat_id"]

def envoyer_notification(message, priorite="INFO"):
    try:
        token, chat_id = charger_config()

        emoji = {
            "CRITIQUE": "🔴",
            "HAUTE":    "🟠",
            "INFO":     "🟡"
        }.get(priorite, "⚪")

        texte = f"{emoji} *HEDGE BOT*\n\n{message}"

        url = f"https://api.telegram.org/bot{token}/sendMessage"
        response = requests.post(url, data={
            "chat_id":    chat_id,
            "text":       texte,
            
        }, timeout=10)

        if response.status_code == 200:
            return True
        else:
            print(f"  [NOTIF] Erreur Telegram : {response.text}")
            return False

    except Exception as e:
        print(f"  [NOTIF] Erreur : {e}")
        return False

# ═══════════════════════════════════════
# FONCTIONS PAR ÉVÉNEMENT
# ═══════════════════════════════════════

def notif_precheck_fail(details):
    envoyer_notification(
        f"PRECHECK FAILED\n{details}\nIntervention humaine requise.",
        "CRITIQUE"
    )

def notif_ordre_failed(id_compte, erreur):
    envoyer_notification(
        f"ORDRE FAILED\nCompte : {id_compte}\nErreur : {erreur}\nIntervention humaine requise.",
        "CRITIQUE"
    )

def notif_misaligned(id_compte, ecart_tp, ecart_sl):
    envoyer_notification(
        f"TP/SL MISALIGNED\nCompte : {id_compte}\nÉcart TP : {ecart_tp} pips\nÉcart SL : {ecart_sl} pips",
        "HAUTE"
    )

def notif_buffer_critique(buffer_pct):
    envoyer_notification(
        f"BUFFER CRITIQUE\nBuffer : {buffer_pct*100:.2f}%\nSeuil : -1.5%\nIntervention humaine requise.",
        "HAUTE"
    )

def notif_cycle_aborted(raison):
    envoyer_notification(
        f"CYCLE ABORTED\nRaison : {raison}",
        "CRITIQUE"
    )

def notif_fermeture_news(titre):
    envoyer_notification(
        f"FERMETURE NEWS\nNews : {titre}\nTous les trades fermés.",
        "INFO"
    )

def notif_fermeture_heure_limite():
    envoyer_notification(
        f"FERMETURE HEURE LIMITE\nTous les trades fermés.",
        "INFO"
    )

def notif_cycle_termine(raison, buffer_pct, mode_prochain):
    envoyer_notification(
        f"CYCLE TERMINÉ\nRaison : {raison}\nBuffer : {buffer_pct*100:.2f}%\nMode prochain cycle : {mode_prochain}",
        "INFO"
    )

# ═══════════════════════════════════════
# TEST
# ═══════════════════════════════════════
if __name__ == "__main__":
    print("Test notification Telegram...")
    ok = envoyer_notification("Test de connexion Hedge Bot ✅", "INFO")
    if ok:
        print("✅ Notification envoyée avec succès")
    else:
        print("❌ Échec de l'envoi")
