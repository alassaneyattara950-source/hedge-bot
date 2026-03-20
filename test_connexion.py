import MetaTrader5 as mt5

# Connexion à MT5
if not mt5.initialize():
    print("Erreur de connexion à MT5")
    print(mt5.last_error())
else:
    print("Connexion réussie !")
    
    # Infos du compte
    compte = mt5.account_info()
    print(f"Compte : {compte.login}")
    print(f"Broker : {compte.company}")
    print(f"Balance : {compte.balance}")
    print(f"Devise : {compte.currency}")
    
    # Déconnexion
    mt5.shutdown()
    print("Déconnecté proprement")