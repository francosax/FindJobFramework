# FindJobFramework/run_scraper.py
# Versione di Sviluppo - Aggiunto output a console per errori critici
import logging
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
import os
import sys

# La configurazione del logging principale rimane gestita da settings.py
logger = logging.getLogger(__name__)


def run_framework():
    """
    Avvia il processo di scraping per tutti gli spider configurati.
    """
    try:
        # Impostazioni di ricerca (comuni a tutti gli spider)
        search_keywords = "Senior Validation Manager"
        search_location = "Bologna, Italia"

        print(f"Avvio del framework per la ricerca: '{search_keywords}' a '{search_location}'")
        print(f"I log dettagliati verranno scritti nel file 'findjob_framework.log'")

        settings = get_project_settings()
        process = CrawlerProcess(settings)

        # Aggiungi qui i nomi degli spider che vuoi eseguire
        spiders_to_run = ['linkedin', 'indeed', 'glassdoor']

        for spider_name in spiders_to_run:
            print(f"-> Aggiunta dello spider '{spider_name}' al processo.")
            process.crawl(spider_name, keywords=search_keywords, location=search_location)

        process.start()

        print("Tutti gli spider hanno completato il loro lavoro.")

    except Exception as e:
        # Stampa l'errore critico anche a console per visibilità immediata
        print(f"\n❌ ERRORE CRITICO DURANTE L'AVVIO: {e}\n")
        logging.basicConfig()
        logger.critical(f"Errore critico durante l'esecuzione del framework: {e}", exc_info=True)


if __name__ == "__main__":
    run_framework()

