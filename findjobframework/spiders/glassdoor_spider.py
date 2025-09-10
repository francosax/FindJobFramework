# FindJobFramework/findjobframework/spiders/glassdoor_spider.py
# Versione di Sviluppo - La configurazione del browser è ora gestita interamente da settings.py
import scrapy
from findjobframework.items import JobItem
from datetime import datetime
import logging
import time


class GlassdoorSpider(scrapy.Spider):
    name = 'glassdoor'
    handle_httpstatus_list = [403]

    def __init__(self, keywords=None, location=None, *args, **kwargs):
        super(GlassdoorSpider, self).__init__(*args, **kwargs)
        if not keywords or not location:
            raise ValueError("I parametri 'keywords' e 'location' sono obbligatori.")

        self.search_keywords = keywords
        self.search_location = location.split(',')[0]

        self.start_url = "https://www.glassdoor.it/Job/index.htm"
        logging.info(
            f"Spider Glassdoor inizializzato per la ricerca: '{self.search_keywords}' a '{self.search_location}'")

    async def start(self):
        """
        Metodo di avvio dello spider. Utilizza il contesto 'persistent' definito
        in settings.py, che ora gestisce sia la sessione che la visibilità del browser.
        """
        yield scrapy.Request(
            url=self.start_url,
            meta=dict(
                playwright=True,
                playwright_include_page=True,
                playwright_context="persistent",
                errback=self.errback,
            ),
            callback=self.perform_search
        )

    async def perform_search(self, response):
        """
        Simula l'inserimento dei dati nei campi di ricerca e l'avvio della ricerca.
        """
        page = response.meta["playwright_page"]
        logging.info("Pagina di ricerca caricata. Inizio interazione...")

        try:
            # Gestione del pop-up e dei cookie (se presenti)
            close_button_selector = 'button[aria-label="Close"]'
            if await page.is_visible(close_button_selector, timeout=5000):
                await page.click(close_button_selector)

            cookie_button_selector = '#onetrust-accept-btn-handler'
            if await page.is_visible(cookie_button_selector, timeout=5000):
                await page.click(cookie_button_selector)

            logging.info(f"Inserimento keyword: '{self.search_keywords}'")
            await page.fill('input#searchBar-jobTitle', self.search_keywords)

            logging.info(f"Inserimento località: '{self.search_location}'")
            await page.fill('input#searchBar-location', '')
            await page.type('input#searchBar-location', self.search_location)

            await page.wait_for_timeout(1000)

            logging.info("Avvio della ricerca...")
            await page.click('button[data-test="search-button"]')

            async for item in self.parse_search_results(response):
                yield item

        except Exception as e:
            print(f"[GLASSDOOR] ❌ ERRORE durante l'interazione con la form di ricerca: {e}")
            logging.error(f"Errore critico durante la ricerca interattiva: {e}")
            await page.screenshot(path="glassdoor_search_form_error.png")

    async def parse_search_results(self, response):
        """Esegue il parsing della pagina dei risultati di ricerca di Glassdoor."""
        page = response.meta["playwright_page"]

        try:
            first_job_link_selector = 'a[data-test="job-link"]'
            await page.wait_for_selector(first_job_link_selector, timeout=15000)
            logging.info("Annunci di Glassdoor trovati. Inizio lo scroll della pagina...")

            for _ in range(3):
                await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                await page.wait_for_timeout(3000)

            job_links = await page.locator(first_job_link_selector).all()

            print(f"[GLASSDOOR] ✅ Trovati {len(job_links)} annunci sulla pagina.")
            logging.info(f"Trovati {len(job_links)} link di annunci da Glassdoor dopo lo scroll.")

            if not job_links:
                logging.warning("Nessun link trovato su Glassdoor.")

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
            print(f"[GLASSDOOR] ❌ ERRORE nel parsing dei risultati: {e}")
            logging.error(f"Errore critico nel parsing della pagina dei risultati di Glassdoor: {e}")
            await page.screenshot(path="glassdoor_debug.png")
            logging.info("Screenshot salvato in 'glassdoor_debug.png' per analisi.")
        finally:
            if 'page' in response.meta and not response.meta['page'].is_closed():
                await response.meta['page'].close()

    async def parse_job_details(self, response):
        """Esegue il parsing della pagina di dettaglio di un singolo annuncio."""
        page = response.meta["playwright_page"]
        job_item = JobItem()
        job_item['link'] = response.url
        job_item['source'] = 'Glassdoor'
        job_item['scraped_at'] = datetime.now().isoformat()

        try:
            try:
                title = await page.locator('div[data-test="job-title"]').inner_text(timeout=5000)
                job_item['title'] = title.strip()
            except Exception:
                title = await page.locator('div.JobDetails_jobTitle__s_j5d').inner_text(timeout=3000)
                job_item['title'] = title.strip()

            try:
                company_text = await page.locator('div[data-test="employer-name"]').inner_text(timeout=3000)
                job_item['company'] = company_text.split('\n')[0].strip()
            except Exception:
                job_item['company'] = 'N/A'

            try:
                location = await page.locator('div[data-test="location"]').inner_text(timeout=3000)
                job_item['location'] = location.strip()
            except Exception:
                job_item['location'] = 'N/A'

            try:
                show_more_button = page.locator('button.JobDetails_showMore___Le_9')
                if await show_more_button.count() > 0:
                    await show_more_button.click()

                description = await page.locator('div[data-test="job-description"]').inner_text(timeout=5000)
                job_item['description'] = description.strip()
            except Exception:
                job_item['description'] = 'Nessuna descrizione trovata.'

            yield job_item

        except Exception as e:
            logging.error(f"Errore nel parsing dei dettagli: {e} (URL: {response.url})")
        finally:
            if 'page' in response.meta and not response.meta['page'].is_closed():
                await response.meta['page'].close()

    async def errback(self, failure):
        """Gestisce gli errori nelle richieste di Playwright."""
        page = failure.request.meta.get("page")
        if page and not page.is_closed():
            print(f"[GLASSDOOR] ❌ ERRORE PLAYWRIGHT: {failure.value}")
            logging.error(f"Playwright ha incontrato un errore: {failure.value}")
            await page.screenshot(path="glassdoor_errback.png")
            await page.close()

