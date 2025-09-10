# FindJobFramework/findjobframework/pipelines.py
# Versione di Sviluppo - Aggiunto output a console per le operazioni sul DB
import sqlite3
from sentence_transformers import SentenceTransformer, util
from .items import JobItem
import logging
import os

logger = logging.getLogger(__name__)


class SemanticAnalysisPipeline:
    """Pipeline per l'analisi semantica degli annunci di lavoro."""

    def __init__(self):
        self.model = None

    def open_spider(self, spider):
        """Carica il modello all'apertura dello spider."""
        logger.info("Caricamento del modello SentenceTransformer per la pipeline...")
        try:
            self.model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
            logger.info("Modello caricato.")
        except Exception as e:
            logger.error(f"Impossibile caricare il modello SentenceTransformer: {e}")

    def process_item(self, item, spider):
        """Processa un singolo annuncio (item) per calcolare il punteggio di pertinenza."""
        if not self.model:
            logger.warning("Salto analisi semantica: modello non disponibile.")
            item['score'] = 0.0
            return item

        ideal_job_text = spider.search_keywords
        embedding_1 = self.model.encode(ideal_job_text, convert_to_tensor=True)
        embedding_2 = self.model.encode(item['title'], convert_to_tensor=True)
        score = util.pytorch_cos_sim(embedding_1, embedding_2).item()

        item['score'] = round(score * 100, 2)
        logger.info(f"Annuncio '{item['title'][:30]}...' analizzato. Punteggio: {item['score']}%")

        return item


class SQLitePipeline:
    """Pipeline per il salvataggio dei dati in un database SQLite."""

    def __init__(self):
        self.connection = None
        self.cursor = None

    def open_spider(self, spider):
        """Crea la connessione al database e la tabella con il vincolo UNIQUE."""
        db_path = "FindJobFramework.db"
        self.connection = sqlite3.connect(db_path)
        self.cursor = self.connection.cursor()
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, company TEXT,
                location TEXT, link TEXT UNIQUE, description TEXT,
                source TEXT, scraped_at TEXT, score REAL
            )
        ''')
        self.connection.commit()
        logger.info("Pipeline SQLite avviata. Database connesso.")

    def close_spider(self, spider):
        """Chiude la connessione al database alla chiusura dello spider."""
        if self.connection:
            self.connection.close()
            logger.info("Pipeline SQLite chiusa. Database disconnesso.")

    def process_item(self, item, spider):
        """Salva un singolo annuncio nel database e stampa a console l'esito."""
        try:
            self.cursor.execute('''
                INSERT OR IGNORE INTO jobs (title, company, location, link, description, source, scraped_at, score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                item.get('title'), item.get('company'), item.get('location'),
                item.get('link'), item.get('description'), item.get('source'),
                item.get('scraped_at'), item.get('score', 0.0)
            ))
            self.connection.commit()

            # --- NUOVA STAMPA A CONSOLE ---
            if self.cursor.rowcount > 0:
                print(f"[DATABASE] ✔️ SALVATO: {item.get('title', 'N/A')[:60]}...")
                logger.info(f"Annuncio '{item['title'][:30]}...' salvato nel database.")
            else:
                print(f"[DATABASE] ⚠️ SCARTATO (duplicato): {item.get('title', 'N/A')[:60]}...")
                logger.warning(f"Annuncio '{item['title'][:30]}...' già presente nel database. Saltato.")

        except sqlite3.Error as e:
            # Stampa l'errore anche a console
            print(f"[DATABASE] ❌ ERRORE: Impossibile salvare '{item.get('title', 'N/A')[:60]}...' - {e}")
            logger.error(f"Errore durante il salvataggio nel database: {e}")

        return item

