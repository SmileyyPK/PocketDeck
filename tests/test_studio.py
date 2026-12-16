import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from pocketdeck.core import Deck


class Studio(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'profiles.json'
        self.now = 0
        self.actions = []
        self.deck = Deck(self.path, clock=lambda:self.now, run=self.actions.append)

    def admin(self, op, **args):
        return self.deck.request(self.deck.admin, dict(op=op, **args), True)

    def join(self, role='control'):
        invite = self.admin('invite')['invite']
        ticket = self.deck.request(invite, dict(op='join'))
        self.admin('approve', code=ticket['code'], role=role, remember=True)
        return ticket['key']

    def test_roles_and_revocation(self):
        editor, viewer, phone = self.join('edit'), self.join('view'), self.join()
        self.deck.request(editor, dict(op='save', config=self.deck.config, rev=0))
        tap = dict(op='tap', seq=1, index=1, rev=1)
        with self.assertRaises(PermissionError):
            self.deck.request(viewer, tap)
        for key in (editor, phone):
            self.deck.request(key, tap)
        self.assertEqual(self.actions, ['next','next'])
        self.admin('disconnect', device=self.admin('state')['devices'][0]['id'])
        with self.assertRaises(PermissionError):
            self.deck.request(editor, dict(op='state'))
        self.assertEqual(self.deck.request(phone, dict(op='state'))['seq'],1)
        self.assertFalse(Deck(self.path).devices.entries)

    def test_remember(self):
        self.deck.secure = True
        key = self.join()
        self.assertNotIn(key, self.deck.devices.path.read_text())
        self.deck = Deck(self.path)
        self.deck.secure = True
        self.assertTrue(self.deck.request(key,dict(op='state'))['remembered'])
        self.admin('disconnect')
        self.assertFalse(Deck(self.path).devices.entries)
