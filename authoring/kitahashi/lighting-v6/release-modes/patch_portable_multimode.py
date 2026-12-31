#!/usr/bin/env python3
"""Exact existing offline launcher patch: only manifest-allowed nested directory
index paths. No permissive file server, traversal, external URLs, or new provider.
"""
from pathlib import Path
import sys
src,dst=map(Path,sys.argv[1:3]);s=src.read_text();a="  k=unquote(urlsplit(self.path).path).lstrip('/') or 'index.html'\n  if k not in allowed:return self.send_error(404)";b="  k=unquote(urlsplit(self.path).path).lstrip('/') or 'index.html'\n  # Mode navigation from sealed day/evening/night roots uses a trailing slash.\n  if k.endswith('/') and k+'index.html' in allowed:k+='index.html'\n  if k not in allowed:return self.send_error(404)";assert s.count(a)==1,'portable launcher anchor changed';dst.write_text(s.replace(a,b))
