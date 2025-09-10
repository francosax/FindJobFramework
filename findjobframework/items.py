# FindJobFramework/findjobframework/items.py
# Define here the models for your scraped items
import scrapy


class JobItem(scrapy.Item):
    # Dati principali estratti dallo scraping
    title = scrapy.Field()
    company = scrapy.Field()
    location = scrapy.Field()
    description = scrapy.Field()
    link = scrapy.Field()
    source = scrapy.Field()
    scraped_at = scrapy.Field()

    # Dati aggiunti dalle pipeline di analisi
    score = scrapy.Field()
    sector = scrapy.Field()
    keywords = scrapy.Field()

