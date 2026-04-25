"""Centralised settings (env-driven)."""
import os


class Settings:
    CUSTOMER_SERVICE_URL = os.getenv("CUSTOMER_SERVICE_URL", "http://localhost:8001")
    RESTAURANT_SERVICE_URL = os.getenv("RESTAURANT_SERVICE_URL", "http://localhost:8002")
    PAYMENT_SERVICE_URL = os.getenv("PAYMENT_SERVICE_URL", "http://localhost:8004")
    DELIVERY_SERVICE_URL = os.getenv("DELIVERY_SERVICE_URL", "http://localhost:8005")
    HTTP_TIMEOUT_SECONDS = float(os.getenv("HTTP_TIMEOUT_SECONDS", "3"))
    HTTP_MAX_RETRIES = int(os.getenv("HTTP_MAX_RETRIES", "2"))
    TAX_RATE = float(os.getenv("TAX_RATE", "0.05"))
    DELIVERY_FEE = float(os.getenv("DELIVERY_FEE", "30"))
    MAX_ITEMS_PER_ORDER = int(os.getenv("MAX_ITEMS_PER_ORDER", "20"))
    MAX_QTY_PER_ITEM = int(os.getenv("MAX_QTY_PER_ITEM", "5"))


settings = Settings()
