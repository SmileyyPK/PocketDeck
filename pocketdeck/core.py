import json
import secrets
import subprocess
import time
from pathlib import Path
from threading import RLock
from .actions import execute

ACTIONS = ('prev', 'next', 'timer', 'reset', 'down', 'play', 'up')
ICONS = ['←','→','◷','↺','−','▶','+','★','◆','●']
COLORS = ['#ff2a3d','#ab85ff','#44cdb0','#ffb04a','#65adff']


def tile(key):
    return dict(action=key, icon=ICONS[ACTIONS.index(key)], label='', color=COLORS[0],
                width=2 if key not in ('play','down','up') else (2 if key=='play' else 1))


def initial():
    return dict(lang='en', profiles=[
        dict(name='', tiles=[tile(k) for k in ACTIONS[:4]]),
        dict(name='', tiles=[tile(k) for k in ACTIONS[4:]])], selected=0)


def valid(config):
    profiles = config['profiles']
    return (config.keys() == {'lang','profiles','selected'} and config['lang'] in ('en','pl')
            and isinstance(profiles,list) and 2 <= len(profiles) <= 16
            and type(config['selected']) is int and 0 <= config['selected'] < len(profiles)
            and all(p.keys()=={'name','tiles'} and isinstance(p['name'],str)
                    and len(p['name'])<=32 and isinstance(p['tiles'], list)
                    and len(p['tiles'])<=24 and all(
                        t.keys()=={'action','label','color','icon','width'}
                        and t['action'] in ACTIONS and t['icon'] in ICONS
                        and t['color'] in COLORS and isinstance(t['label'],str)
                        and len(t['label'])<=30 and type(t['width']) is int
                        and t['width'] in (1,2,3,4) for t in p['tiles']) for p in profiles))


class Deck:
    def __init__(self, path, language=None, clock=time.monotonic, run=execute):
        self.path = Path(path)
        self.clock, self.run = clock, run
        self.lock = RLock()
        self.config = initial()
        if self.path.exists():
            data = json.loads(self.path.read_text('utf8'))
            if not valid(data):
                raise ValueError('Invalid profile file')
            self.config = data
        self.revision = 0
        self.admin = secrets.token_urlsafe(32)
        self.pair_reset()
        self.started = None
        self.elapsed = 0
        self.closed = False
        if language:
            self.save(dict(self.config, lang=language))

    def pair_reset(self):
        self.invite = secrets.token_urlsafe(24)
        self.expires = self.clock()+120
        self.pending = self.phone = ''
        self.code = ''
        self.sequence = 0
        self.last_seen = None

    def save(self, data):
        if not valid(data):
            raise ValueError
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(data, ensure_ascii=False), 'utf8')
        tmp.replace(self.path)
        self.config = data
        self.revision += 1

    def request(self, token, body, local=False):
        with self.lock:
            now = self.clock()
            op = body['op']
            admin = local and token == self.admin
            if self.closed:
                raise PermissionError
            if not self.phone and now >= self.expires:
                self.pair_reset()
            if op == 'join' and not self.phone and not self.pending and token == self.invite:
                self.pending = secrets.token_urlsafe(32)
                self.code = f'{secrets.randbelow(1000000):06d}'
                return dict(key=self.pending, code=self.code)
            if token and token == self.pending and op=='state':
                return dict(wait=True,code=self.code,lang=self.config['lang'])
            phone = bool(token and token==self.phone)
            if not admin and not phone:
                raise PermissionError
            if phone:
                self.last_seen = now
            if op=='state':
                pass
            elif admin and op=='approve' and self.pending and body['code']==self.code:
                self.phone, self.pending = self.pending, ''
                self.code = ''
            elif admin and op=='disconnect':
                self.pair_reset()
            elif admin and op=='quit':
                self.closed = True
                self.pair_reset()
            elif admin and op=='save' and body['rev']==self.revision:
                self.save(body['config'])
            elif phone and op in ('tap','select'):
                if (body['rev']!=self.revision or body['seq']!=self.sequence+1
                        or type(body['index']) is not int or body['index']<0):
                    raise ValueError
                i = body['index']
                self.sequence += 1
                if op=='select':
                    self.save(dict(self.config,selected=i))
                else:
                    key = self.config['profiles'][self.config['selected']]['tiles'][i]['action']
                    if key=='reset':
                        self.started, self.elapsed = None, 0
                    elif key=='timer':
                        if self.started is None:
                            self.started = now
                        else:
                            self.elapsed += now-self.started
                            self.started = None
                    else:
                        try:
                            self.run(key)
                        except (OSError,subprocess.SubprocessError):
                            return dict(error='blocked',seq=self.sequence)
            else:
                raise PermissionError
            seconds = self.elapsed + (now-self.started if self.started is not None else 0)
            state = dict(config=self.config, rev=self.revision, seq=self.sequence,
                         seconds=int(seconds), running=self.started is not None)
            if admin:
                state.update(invite=self.invite if not self.phone else '',code=self.code,
                             paired=bool(self.phone), online=self.last_seen is not None and now-self.last_seen<5,
                             ttl=max(0,int(self.expires-now)))
            return state
