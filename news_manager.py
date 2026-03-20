import requests
from datetime import datetime, timedelta

FENETRE_AVANT = 15
FENETRE_APRES = 15
DEVISES_SURVEILLEES = ["USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD"]
JBLANKED_API_KEY = "iB3tspU8pO12asPDBU6FPV7gt972RGfi"

def get_news_jblanked():
    headers = {"Authorization": f"Api-Key {JBLANKED_API_KEY}"}
    news = []
    vus = set()

    sources = ["forex-factory", "mql5", "fxstreet"]

    for source in sources:
        try:
            url = f"https://www.jblanked.com/news/api/{source}/calendar/today/"
            response = requests.get(url, headers=headers, timeout=10)
            print(f"  [NEWS] {source} : status {response.status_code}")

            if response.status_code != 200:
                print(f"  [NEWS] {source} réponse : {response.text[:200]}")
                continue

            data = response.json()
            print(f"  [NEWS] {source} : {len(data)} événements reçus")
            if data:
                print(f"  [NEWS] {source} exemple : {data[0]}")

            for event in data:
                strength = str(event.get("Strength", event.get("strength", event.get("impact", "")))).lower()
                if strength not in ["high", "3", "fort", "forte"]:
                    continue

                devise = event.get("Currency", event.get("currency", ""))
                if devise not in DEVISES_SURVEILLEES:
                    continue

                titre  = event.get("Name", event.get("name", event.get("title", "")))
                dt_str = event.get("Date", event.get("date", event.get("datetime", "")))

                try:
                    try:
                        dt = datetime.strptime(str(dt_str), "%Y.%m.%d %H:%M")
                    except Exception:
                        dt = datetime.fromisoformat(str(dt_str).replace("Z", ""))

                    cle = (str(titre)[:20], dt)
                    if cle not in vus:
                        vus.add(cle)
                        news.append({
                            "source":   source,
                            "titre":    titre,
                            "devise":   devise,
                            "impact":   "High",
                            "datetime": dt
                        })
                except Exception:
                    continue

        except Exception as e:
            print(f"  [NEWS] {source} erreur : {e}")
            continue

    return news

def news_dans_fenetre(news_list, minutes_avant=FENETRE_AVANT):
    now    = datetime.now()
    limite = now + timedelta(minutes=minutes_avant)
    for n in news_list:
        if now <= n["datetime"] <= limite:
            return True, n
    return False, None

def dans_fenetre_post_news(news_list, minutes_apres=FENETRE_APRES):
    now = datetime.now()
    for n in news_list:
        fin_fenetre = n["datetime"] + timedelta(minutes=minutes_apres)
        if n["datetime"] <= now <= fin_fenetre:
            return True, n
    return False, None

def charger_news():
    print("  [NEWS] Chargement du calendrier JBlanked...")
    news = get_news_jblanked()
    print(f"  [NEWS] Total : {len(news)} news HIGH aujourd'hui")
    return news

if __name__ == "__main__":
    news = charger_news()

    print("\nNews HIGH aujourd'hui :")
    for n in news:
        print(f"  {n['datetime'].strftime('%H:%M')} | {n['devise']} | {n['titre']} | {n['source']}")

    bloque, event = news_dans_fenetre(news)
    if bloque:
        print(f"\n⛔ NEWS dans les {FENETRE_AVANT} min : {event['titre']}")
    else:
        print(f"\n✅ Aucune news dans les {FENETRE_AVANT} min")