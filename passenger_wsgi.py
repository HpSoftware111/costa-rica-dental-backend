"""
Passenger/WSGI entry for cPanel.
Point Passenger to this file (or to config/wsgi.py).
Ensure virtualenv is activated: add path to site-packages or use passenger's python.
"""
import sys
import os

# Optional: use virtualenv on server
# INTERP = '/home/ymorad/dental_ehr/venv/bin/python'
# if sys.executable != INTERP:
#     os.execl(INTERP, INTERP, *sys.argv)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
os.environ.setdefault('DEPLOYMENT', 'production')

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
