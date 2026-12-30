"""Interactive offline E25 menu. No camera or firmware access."""
import sys
from test_integration_contract import Controller, LIMITS
from test_display_contract import display_state
fields = ('mode','brightness','evf','bulb_dry')
choices = (('OFF','M1','M2'),('MED','HIGH'),('original','warm'),('OFF','ON'))
labels = ('Display','Brightness','EVF','BULB TEST')
class Menu:
    def __init__(self):
        self.c = Controller()
        self.i = 0
        self.panel = 'LCD'
        self.view = 'shoot'
        self.open()
    def open(self):
        self.c.open(self.c.generation+1)
        self.view = 'menu'
    def key(self,k):
        c=self.c
        g=c.generation
        if k=='panel':
            self.panel='EVF' if self.panel=='LCD' else 'LCD'
        elif k=='menu' and not c.owner:
            self.open()
        elif k in ('menu','half','play','zoom'):
            c.close(g)
            self.view={'play':'playback','zoom':'magnify'}.get(k,'shoot')
        elif c.owner and k in ('+','-'):
            delta=1 if k=='+' else -1
            if c.draft:
                c.move(g,delta)
            else:
                self.i=(self.i+delta)%len(fields)
        elif c.owner and k=='ok':
            if c.draft:
                c.confirm(g)
                job=c.dispatch()
                if job:
                    c.complete(*job,True)  # synthetic acknowledgment only
            else:
                c.begin(g,fields[self.i])
        else:
            raise ValueError('Unavailable key')
    def show(self):
        c=self.c
        print(self.panel,self.view,display_state(c.applied,self.panel,self.view))
        if c.owner:
            for i,f in enumerate(fields):
                editing=c.draft and c.draft[0]==f
                v=c.draft[1] if editing else getattr(c.confirmed,f)
                print('>' if i==self.i else ' ',labels[i],choices[i][v],
                      '[disabled]' if not c.enabled(f) else '[draft]' if editing else '')
def check():
    if not __debug__:
        sys.exit('Run without -O')
    m=Menu()
    def keys(s):
        for k in s.split():
            m.key(k)
    def colors(ui,image):
        d=display_state(m.c.applied,m.panel,m.view)
        assert (d.ui,d.image)==(ui,image)
    keys('+ ok')
    assert m.c.draft is None
    keys('- ok - ok menu')
    colors('red','original')
    keys('menu + ok + ok half panel')
    colors('original','original')
    keys('panel play')
    colors('original','original')
    keys('half zoom')
    colors('original','original')
    keys('half menu - ok - ok menu')
    colors('red','red')
    keys('menu ok + ok - ok + half menu')
    assert m.c.confirmed.bulb_dry==0
    keys('ok + ok menu menu')
    assert m.c.confirmed.bulb_dry==1
    keys('ok + ok + ok + ok')
    assert not m.c.enabled('brightness') and not m.c.enabled('evf')
    keys('ok - ok')
    assert m.c.confirmed.brightness==1 and m.c.confirmed.mode==2
    keys('ok + ok menu')
    colors('original','original')
    assert m.c.applied.bulb_dry==0
    print('E25 MENU DEMO PASS | simulated keys and acknowledgments only')
if __name__=='__main__':
    if '--check' in sys.argv:
        check()
    else:
        print('E25 SIMULATION | + - wheel | ok edit/confirm | menu half play zoom panel | q quit')
        m=Menu()
        while True:
            m.show()
            try:
                line=input('key> ').strip()
            except EOFError:
                break
            if line=='q':
                break
            try:
                for k in line.split():
                    m.key(k)
            except ValueError as e:
                print(e)
