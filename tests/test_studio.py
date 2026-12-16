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

    def test_layout_and_countdown(self):
        from pocketdeck.core import tile, valid
        cfg = self.deck.config
        profile = cfg['profiles'][0]
        profile.update(portrait=[2,3],landscape=[4,5],background='#123456')
        profile['tiles'] = [dict(tile('countdown'),minutes=2),dict(tile('folder'),target=1)]
        self.admin('save',config=cfg,rev=0)
        key = self.join()
        def tap(i,n):
            return self.deck.request(key,dict(op='tap',index=i,seq=n,rev=1))
        tap(0,1)
        self.now += 70
        self.assertEqual(tap(0,2)['countdown']['left'],50)
        self.now += 200
        self.assertEqual(tap(0,3)['countdown']['left'],50)
        self.assertEqual(tap(1,4)['config']['selected'],1)
        self.now += 51
        self.assertEqual(self.admin('state')['countdown']['left'],0)
        profile['tiles'][0]['image'] = 'bad'
        self.assertFalse(valid(cfg))

    def test_default_media_and_macros(self):
        from pocketdeck.core import tile
        self.assertEqual(len(self.deck.config['profiles'][1]['tiles']),3)
        self.deck.secure=True
        phone=self.join()
        recipe=dict(name='Example',tap=[['down','']],off=[['up','']],hold=[['wait','60'],['play','']])
        self.admin('macros',data={'test':recipe},rev=0)
        cfg=self.deck.config
        cfg['profiles'][0]['tiles']=[dict(tile('macro'),macro='test')]
        self.admin('save',config=cfg,rev=1)
        with self.assertRaises(PermissionError):
            self.deck.request(phone,dict(op='macros',data={},rev=2))
        for seq in range(1,4):
            result=self.deck.request(phone,dict(op='tap',index=0,seq=seq,rev=2,hold=seq==3))
            self.assertNotIn('macros',result)
            if seq==3:
                self.admin('cancel')
            self.deck.automation.thread.join(1)
        self.assertEqual(self.actions,['down','up'])
        self.assertFalse(self.deck.automation.busy())
