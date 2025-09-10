# FindJobFramework/findjobframework/spiders/linkedin_spider.py
# Versione di Sviluppo - Aggiunto output a console per i risultati
import scrapy
from findjobframework.items import JobItem
from datetime import datetime
import logging
import time
import configparser
import os
import random


class LinkedinSpider(scrapy.Spider):
    name = 'linkedin'
    handle_httpstatus_list = [999]

    # ... (codice __init__ e metodi di login invariati) ...
    def _load_credentials(self):
        """Carica le credenziali dal file config.ini."""
        if not os.path.exists('config.ini'):
            raise FileNotFoundError("File 'config.ini' non trovato. Esegui prima 'setup_credentials.py'.")
        config = configparser.ConfigParser()
        config.read('config.ini')
        email = config.get('linkedin', 'email', fallback=None)
        password = config.get('linkedin', 'password', fallback=None)
        if not email or not password:
            raise ValueError("Email o password non trovate in 'config.ini'. Esegui di nuovo 'setup_credentials.py'.")
        return email, password

    def __init__(self, keywords=None, location=None, *args, **kwargs):
        super(LinkedinSpider, self).__init__(*args, **kwargs)
        if not keywords or not location:
            raise ValueError("I parametri 'keywords' e 'location' sono obbligatori.")

        self.linkedin_email, self.linkedin_password = self._load_credentials()
        self.search_keywords = keywords

        from urllib.parse import quote
        search_keywords_quoted = quote(keywords)
        search_location_quoted = quote(location)
        self.base_url = f"https://www.linkedin.com/jobs/search/?keywords={search_keywords_quoted}&location={search_location_quoted}"
        logging.info(f"Spider LinkedIn inizializzato per la ricerca: '{keywords}' a '{location}'")

    async def start(self):
        """Metodo di avvio dello spider."""
        yield scrapy.Request(
            url=self.base_url,
            meta=dict(
                playwright=True,
                playwright_include_page=True,
                playwright_context="persistent",
                errback=self.errback,
            ),
            callback=self.check_login_status
        )

    async def check_login_status(self, response):
        """Controlla se l'utente è già loggato."""
        page = response.meta["playwright_page"]

        if "login" in page.url or "authwall" in page.url:
            logging.warning("Sessione non attiva o authwall rilevato. Avvio del processo di login...")
            yield scrapy.Request(
                url="https://www.linkedin.com/login",
                meta=dict(
                    playwright=True,
                    playwright_include_page=True,
                    playwright_context="persistent",
                    errback=self.errback,
                ),
                callback=self.login,
                dont_filter=True
            )
        else:
            logging.info("Sessione già attiva. Procedo direttamente con lo scraping.")
            async for item in self.parse_search_results(response):
                yield item

    async def login(self, response):
        """Gestisce il processo di login."""
        page = response.meta["playwright_page"]
        logging.info("Pagina di login caricata. Inserimento credenziali...")

        try:
            cookie_button_selector = 'button[action-type="ACCEPT"]'
            if await page.is_visible(cookie_button_selector, timeout=5000):
                logging.info("Banner dei cookie trovato. Clicco su 'Accetta'.")
                await page.click(cookie_button_selector)

            await page.type('input#username', self.linkedin_email, delay=random.randint(50, 150))
            await page.type('input#password', self.linkedin_password, delay=random.randint(50, 150))
            await page.click('button[type="submit"]')

            logging.info("Pausa di 90 secondi per permettere l'intervento umano (login/CAPTCHA).")
            print("\n" + "=" * 70)
            print(">>> AZIONE RICHIESTA: CONTROLLA LA FINESTRA DEL BROWSER <<<")
            print("Questa è un'operazione da fare UNA SOLA VOLTA.")
            print("Effettua il login e risolvi eventuali verifiche. La sessione verrà salvata.")
            print("=" * 70 + "\n")

            await page.wait_for_timeout(90000)

            logging.info("Navigazione verso la pagina di ricerca annunci...")
            yield scrapy.Request(
                url=self.base_url,
                meta=dict(
                    playwright=True,
                    playwright_include_page=True,
                    playwright_context="persistent",
                    errback=self.errback,
                ),
                callback=self.parse_search_results
            )

        except Exception as e:
            logging.error(f"Errore critico durante il processo di login: {e}")
            await page.screenshot(path="linkedin_login_error.png")
            if not page.is_closed():
                await page.close()

    async def parse_search_results(self, response):
        page = response.meta["playwright_page"]

        try:
            job_list_selector = "ul.jobs-search__results-list"
            await page.wait_for_selector(job_list_selector, timeout=15000)
            logging.info("Lista annunci trovata. Inizio lo scroll...")

            for _ in range(5):
                await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                await page.wait_for_timeout(2500)

            job_links = await page.locator('a.base-card__full-link').all()

            # --- NUOVA STAMPA A CONSOLE ---
            print(f"[LINKEDIN] ✅ Trovati {len(job_links)} annunci sulla pagina.")
            logging.info(f"Trovati {len(job_links)} link di annunci dopo lo scroll.")

            for link_element in job_links:
                link = await link_element.get_attribute('href')
                if link:
                    yield scrapy.Request(
                        url=link,
                        meta=dict(playwright=True, playwright_include_page=True, playwright_context="persistent",
                                  errback=self.errback),
                        callback=self.parse_job_details
                    )
        except Exception as e:
            logging.error(f"Errore nel parsing della pagina dei risultati: {e}")
            await page.screenshot(path="linkedin_debug.png")
        finally:
            if 'page' in response.meta and not response.meta['page'].is_closed():
                await response.meta['page'].close()

    # ... (metodo parse_job_details e errback invariati) ...
    async def parse_job_details(self, response):
        """Esegue il parsing della pagina di dettaglio in modo robusto."""
        page = response.meta["playwright_page"]
        job_item = JobItem()
        job_item['link'] = response.url
        job_item['source'] = 'LinkedIn'
        job_item['scraped_at'] = datetime.now().isoformat()

        try:
            try:
                title = await page.locator('h1.top-card-layout__title').inner_text(timeout=5000)
                job_item['title'] = title.strip()
            except Exception as e:
                logging.error(f"Impossibile estrarre il TITOLO per l'annuncio {response.url}: {e}")
                return

            try:
                company = await page.locator('a.topcard__org-name-link').inner_text(timeout=5000)
                job_item['company'] = company.strip()
            except Exception:
                job_item['company'] = 'N/A'
                logging.warning(f"Azienda non trovata per l'annuncio: {job_item['title']}")

            try:
                location = await page.locator('span.topcard__flavor--bullet').first.inner_text(timeout=5000)
                job_item['location'] = location.strip()
            except Exception:
                job_item['location'] = 'N/A'
                logging.warning(f"Località non trovata per l'annuncio: {job_item['title']}")

            try:
                show_more_button = page.locator('button[aria-label="Show more, visually expands the content"]')
                if await show_more_button.count() > 0:
                    await show_more_button.click()
                description = await page.locator('div.description__text').inner_text(timeout=5000)
                job_item['description'] = description.strip()
            except Exception:
                job_item['description'] = 'Nessuna descrizione trovata.'
                logging.warning(f"Descrizione non trovata per l'annuncio: {job_item['title']}")

            yield job_item

        except Exception as e:
            logging.error(f"Errore critico nel parsing dei dettagli: {e} (URL: {response.url})")
        finally:
            if 'page' in response.meta and not response.meta['page'].is_closed():
                await response.meta['page'].close()

    async def errback(self, failure):
        """Gestisce gli errori nelle richieste di Playwright."""
        page = failure.request.meta.get("page")
        if page and not page.is_closed():
            logging.error(f"Playwright ha incontrato un errore: {failure.value}")
            await page.screenshot(path="linkedin_errback.png")
            await page.close()

