# FindJobFramework/findjobframework/spiders/indeed_spider.py
# Versione di Sviluppo - Aggiunto output a console per i risultati
import scrapy
from findjobframework.items import JobItem
from datetime import datetime
import logging


class IndeedSpider(scrapy.Spider):
    name = 'indeed'
    handle_httpstatus_list = [301, 302, 307]

    def __init__(self, keywords=None, location=None, *args, **kwargs):
        super(IndeedSpider, self).__init__(*args, **kwargs)
        if not keywords or not location:
            raise ValueError("I parametri 'keywords' e 'location' sono obbligatori.")

        self.search_keywords = keywords

        from urllib.parse import quote
        search_keywords_quoted = quote(keywords)
        search_location_quoted = quote(location)
        self.base_url = f"https://it.indeed.com/jobs?q={search_keywords_quoted}&l={search_location_quoted}"
        logging.info(f"Spider Indeed inizializzato per la ricerca: '{keywords}' a '{location}'")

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
            callback=self.parse_search_results
        )

    async def parse_search_results(self, response):
        page = response.meta["playwright_page"]

        try:
            cookie_button_selector = '#onetrust-accept-btn-handler'
            if await page.is_visible(cookie_button_selector, timeout=7000):
                logging.info("Banner dei cookie di Indeed trovato. Clicco su 'Accetta'.")
                await page.click(cookie_button_selector)
                await page.wait_for_timeout(2000)

            first_job_link_selector = "h2.jobTitle > a"
            await page.wait_for_selector(first_job_link_selector, timeout=15000)
            logging.info("Annunci di Indeed trovati. Inizio lo scroll della pagina...")

            for _ in range(5):
                await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                await page.wait_for_timeout(2500)

            job_links = await page.locator(first_job_link_selector).all()

            # --- NUOVA STAMPA A CONSOLE ---
            print(f"[INDEED] ✅ Trovati {len(job_links)} annunci sulla pagina.")
            logging.info(f"Trovati {len(job_links)} link di annunci da Indeed dopo lo scroll.")

            for link_element in job_links:
                link = await link_element.get_attribute('href')
                if link:
                    yield scrapy.Request(
                        url=response.urljoin(link),
                        meta=dict(playwright=True, playwright_include_page=True, playwright_context="persistent",
                                  errback=self.errback),
                        callback=self.parse_job_details
                    )

        except Exception as e:
            logging.error(f"Errore critico nel parsing della pagina dei risultati di Indeed: {e}")
            await page.screenshot(path="indeed_debug.png")
            logging.info("Screenshot salvato in 'indeed_debug.png' per analisi.")
        finally:
            if 'page' in response.meta and not response.meta['page'].is_closed():
                await response.meta['page'].close()

    # ... (metodo parse_job_details e errback invariati) ...
    async def parse_job_details(self, response):
        """Esegue il parsing della pagina di dettaglio di un singolo annuncio."""
        page = response.meta["playwright_page"]
        job_item = JobItem()
        job_item['link'] = response.url
        job_item['source'] = 'Indeed'
        job_item['scraped_at'] = datetime.now().isoformat()

        try:
            try:
                title = await page.locator('h1.jobsearch-JobInfoHeader-title').inner_text(timeout=5000)
                job_item['title'] = title.strip()
            except Exception:
                logging.error(f"Impossibile estrarre il TITOLO per l'annuncio {response.url}")
                return

            try:
                company_element = page.locator('div[data-testid="job-info-header"] a').first
                if await company_element.count() > 0:
                    company = await company_element.inner_text(timeout=3000)
                    job_item['company'] = company.strip()
                else:
                    company = await page.locator('div[data-testid="inlineHeader-companyName"]').inner_text(timeout=3000)
                    job_item['company'] = company.strip()
            except Exception:
                job_item['company'] = 'N/A'
                logging.warning(f"Azienda non trovata per: {job_item['title']}")

            try:
                location = await page.locator('div[data-testid="inlineHeader-companyLocation"]').inner_text(
                    timeout=3000)
                job_item['location'] = location.strip()
            except Exception:
                job_item['location'] = 'N/A'
                logging.warning(f"Località non trovata per: {job_item['title']}")

            try:
                description = await page.locator('div#jobDescriptionText').inner_text(timeout=5000)
                job_item['description'] = description.strip()
            except Exception:
                job_item['description'] = 'Nessuna descrizione trovata.'
                logging.warning(f"Descrizione non trovata per: {job_item['title']}")

            yield job_item

        except Exception as e:
            logging.error(f"Errore critico nel parsing dei dettagli di Indeed: {e} (URL: {response.url})")
        finally:
            if 'page' in response.meta and not response.meta['page'].is_closed():
                await response.meta['page'].close()

    async def errback(self, failure):
        """Gestisce gli errori nelle richieste di Playwright."""
        page = failure.request.meta.get("page")
        if page and not page.is_closed():
            logging.error(f"Playwright ha incontrato un errore: {failure.value}")
            await page.screenshot(path="indeed_errback.png")
            await page.close()

