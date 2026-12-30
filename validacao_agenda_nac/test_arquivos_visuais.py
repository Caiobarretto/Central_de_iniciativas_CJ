"""Regressão da ausência de arquivos visuais, sem acesso à produção."""
import unittest
from unittest.mock import patch
import test_revisao as base
import workspace_ui as ui
class MissingPresentationTests(unittest.TestCase):
 def test_missing_network_does_not_break_pages(self):
  client=base.Client().login();real=ui.read
  def read(path):
   if str(path).endswith('/cj/ui/network.js'):raise FileNotFoundError(str(path))
   return real(path)
  with patch.object(ui,'read',side_effect=read):
   for route in ['/central','/pops','/nac','/resultados-cj','/lugares','/ferias']:
    with self.subTest(route=route):
     status,body,_=client.call(route);self.assertEqual(status,200);self.assertIn(b'id="wsRail"',body);self.assertNotIn(b'<script data-cj-network>',body)
 def test_missing_css_or_navigation_script_keeps_original_module(self):
  client=base.Client().login();real=ui.read
  for missing in ['workspace.css','workspace.js']:
   def read(path):
    if str(path).endswith('/cj/ui/'+missing):raise FileNotFoundError(str(path))
    return real(path)
   with patch.object(ui,'read',side_effect=read):
    status,body,_=client.call('/central');self.assertEqual(status,200);self.assertIn(b'id="wsInstallNotice"',body);self.assertNotIn(b'id="wsRail"',body);self.assertNotIn(b'data-cj-shell=',body);self.assertIn(b'id="cards"',body)
 def test_missing_asset_request_returns_404(self):
  with patch.object(ui,'read',side_effect=FileNotFoundError('test')):
   self.assertEqual(base.Client().call('/ui/workspace.css')[0],404)
 def test_missing_independent_calendar_reuses_existing_source_after_auth(self):
  client=base.Client().login();real=ui.read
  def read(path):
   if str(path).endswith('/cj/ferias.html'):raise FileNotFoundError(str(path))
   return real(path)
  with patch.object(ui,'read',side_effect=read):
   self.assertEqual(base.Client().call('/ferias')[0],302);status,body,_=client.call('/ferias');self.assertEqual(status,200);self.assertIn(b'id="calendar"',body)
