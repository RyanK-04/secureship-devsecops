import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    APP_VERSION = "0.1.0"
