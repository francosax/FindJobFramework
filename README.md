# FindJobFramework - Scraper Avanzato con Scrapy
Questo progetto utilizza un framework professionale (Scrapy + Playwright) per ottenere la massima precisione ed efficacia nello scraping di annunci di lavoro.

## Architettura e Vantaggi
Framework Specializzato: Scrapy è costruito appositamente per lo scraping su larga scala.

Spider Dedicati: Un "bot" ottimizzato per ogni sito target.

Pipeline di Elaborazione: I dati vengono puliti, analizzati e salvati in modo strutturato.

Utilizzo del Profilo Browser Reale: Per bypassare i blocchi di sicurezza più avanzati, lo scraper utilizza il tuo profilo Google Chrome esistente, rendendo l'attività indistinguibile dalla normale navigazione.

## Struttura del Progetto
/FindJobFramework/
|-- scrapy.cfg
|-- run_scraper.py
|-- requirements.txt
|-- findjobframework/
|   |-- items.py
|   |-- settings.py
|   |-- pipelines.py
|   |-- /spiders/
|   |   |-- linkedin_spider.py
|-- FindJobFramework.db
|-- README.md

## Come Avviare il Progetto (Configurazione Iniziale)
### Passaggio 1: Trova e Configura il Tuo Profilo Chrome
Questa operazione va fatta una sola volta ed è FONDAMENTALE.

Chiudi completamente Google Chrome. Assicurati che non ci siano processi in background.

Trova il percorso del tuo profilo Chrome. Su Windows, di solito si trova qui:

C:\Users\<TuoNomeUtente>\AppData\Local\Google\Chrome\User Data

(Sostituisci <TuoNomeUtente> con il tuo nome utente di Windows).

Apri il file FindJobFramework/findjobframework/settings.py.

Incolla il percorso che hai copiato nella variabile user_data_dir, facendo attenzione a usare gli slash corretti (/ o \\). Esempio:

"user_data_dir": "C:/Users/MarioRossi/AppData/Local/Google/Chrome/User Data"

Accedi a LinkedIn: Apri Google Chrome normalmente e assicurati di aver effettuato l'accesso a LinkedIn. Poi chiudi di nuovo Chrome.

### Passaggio 2: Esecuzione dello Scraper
Prepara l'Ambiente: Crea e attiva un ambiente virtuale e installa le dipendenze:

pip install -r requirements.txt

playwright install

Configura la Ricerca: Apri run_scraper.py e modifica search_keywords e search_location.

Esegui lo Scraper:

python run_scraper.py

Lo scraper ora si collegherà al tuo profilo Chrome, bypassando completamente il login.
