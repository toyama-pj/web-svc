from .settings import *

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "web-db-dev",
        "USER": "db",
        "PASSWORD": "agrinet",
        "HOST": "db",
        "PORT": "5432",
    },
}
