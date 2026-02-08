import os
import sys

# Add the parent directory to sys.path so we can import modules from the root
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server import RequestHandler

# Vercel's Python runtime expects a variable named 'handler' which can be
# a WSGI/ASGI app or a BaseHTTPRequestHandler subclass.
handler = RequestHandler
