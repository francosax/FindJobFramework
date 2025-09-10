# Scrapy settings for findjobframework project

BOT_NAME = 'findjobframework'

SPIDER_MODULES = ['findjobframework.spiders']
NEWSPIDER_MODULE = 'findjobframework.spiders'

USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/98.0.4758.102 Safari/537.36'

ROBOTSTXT_OBEY = False
DOWNLOAD_DELAY = 3

ITEM_PIPELINES = {
   'findjobframework.pipelines.SemanticAnalysisPipeline': 300,
   'findjobframework.pipelines.SQLitePipeline': 400,
}

LOG_FILE = 'findjob_framework.log'
LOG_FILE_APPEND = False
LOG_LEVEL = 'INFO'
LOG_FORMAT = '%(asctime)s - [%(name)s] - %(levelname)s: %(message)s'

# --- CONFIGURAZIONE PER PLAYWRIGHT ---
DOWNLOAD_HANDLERS = {
    "http": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
    "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
}

TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"

# --- CORREZIONE DEFINITIVA ---
# Unisce la logica di sessione persistente con il comando per rendere il browser visibile.
# Questo è il metodo standard e più robusto per ottenere il comportamento desiderato.
PLAYWRIGHT_CONTEXTS = {
    "persistent": {
        "user_data_dir": "playwright_user_data", # Salva i dati della sessione qui
        # --- OPZIONE CHIAVE ---
        # Aggiunge le opzioni di avvio direttamente al contesto, inclusa la visibilità.
        "launch_options": {
            "headless": False
        }
    }
}

# # 1. Opzioni di avvio del browser: forza la modalità visibile.
# PLAYWRIGHT_LAUNCH_OPTIONS = {
#     "headless": False,
# }
#
# # 2. Contesto del browser: salva i dati della sessione in una cartella.
# PLAYWRIGHT_CONTEXTS = {
#     "persistent": {
#         "user_data_dir": "playwright_user_data"
#     }
# }