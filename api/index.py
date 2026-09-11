import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "csitgod.settings")

from django.core.wsgi import get_wsgi_application

app = get_wsgi_application()