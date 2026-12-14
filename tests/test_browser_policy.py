import ast
import json
import sys
import unittest
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1]/'deployment/kiosk'
sys.path.insert(0,str(ROOT))
from install_restricted_browser import validate_policy

class BrowserPolicyTests(unittest.TestCase):
    def setUp(self):
        self.p=validate_policy(ROOT/'firefox-policies.json')
        tree=ast.parse((ROOT/'launcher.py').read_text())
        self.apps=next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='APPS' for t in n.targets))
    def test_default_deny(self):
        self.assertEqual(self.p['WebsiteFilter']['Block'],['<all_urls>'])
    def test_devtools_and_config(self):
        for k in ['DisableDeveloperTools','BlockAboutConfig','BlockAboutAddons','BlockAboutProfiles']:
            self.assertTrue(self.p[k])
    def test_extensions_blocked(self):
        self.assertEqual(self.p['ExtensionSettings']['*']['installation_mode'],'blocked')
    def test_web_launches_use_restricted_copy(self):
        found=0
        for v in self.apps.values:
            cmd=v.elts[-1].elts
            if isinstance(cmd[-1],ast.Constant) and str(cmd[-1].value).startswith('https://'):
                found+=1
                self.assertIsInstance(cmd[0],ast.Name)
                self.assertEqual(cmd[0].id,'RESTRICTED_FIREFOX')
                self.assertIn('--kiosk',[x.value for x in cmd if isinstance(x,ast.Constant)])
        self.assertEqual(found,6)
    def test_launch_domains_covered(self):
        patterns=self.p['WebsiteFilter']['Exceptions']
        for v in self.apps.values:
            last=v.elts[-1].elts[-1]
            if isinstance(last,ast.Constant) and str(last.value).startswith('https://'):
                host=urlsplit(last.value).hostname
                self.assertTrue(any(host==urlsplit(p).hostname or (urlsplit(p).hostname.startswith('*.') and (host==urlsplit(p).hostname[2:] or host.endswith(urlsplit(p).hostname[1:]))) for p in patterns),host)
    def test_no_google_or_general_wildcard(self):
        for p in self.p['WebsiteFilter']['Exceptions']:
            self.assertNotIn('google.',p)
            self.assertNotEqual(p,'https://*/*')
    def test_spotify_unchanged(self):
        idx=[k.value for k in self.apps.keys].index('spotify')
        self.assertEqual(ast.literal_eval(self.apps.values[idx].elts[-1]),['flatpak','run','com.spotify.Client'])

if __name__=='__main__': unittest.main()
