"""Host-only Astro navigation model; never accesses camera or native IDs."""
from dataclasses import dataclass

@dataclass
class Nav:
    active: bool=False
    row: int=0
    editing: bool=False
    draft: int=0
    choices: tuple=(3,2,2,0,0)
    values: tuple=(0,0,0,0,0)

    def event(self, ev, category=6, tab_focus=True):
        # Symbolic input events; only direction mapping is established in firmware.
        if not self.active:
            if ev=="right" and category==6 and tab_focus:
                self.active=True; self.row=0
                return "consume"
            return "stock"
        if ev in ("close","owner_destroyed","unknown"):
            self.active=False; self.editing=False
            return "close_then_stock" if ev!="owner_destroyed" else "consume"
        if self.editing:
            if ev in ("up","down","left","right"):
                self.draft=(self.draft+(1 if ev in ("down","right") else -1))%self.choices[self.row]
            elif ev=="ok":
                vals=list(self.values); vals[self.row]=self.draft; self.values=tuple(vals)
                self.editing=False
            elif ev=="back": self.editing=False
            return "consume"
        if ev in ("up","down"):
            self.row=(self.row+(1 if ev=="down" else -1))%5
        elif ev=="ok" and self.choices[self.row]:
            self.draft=self.values[self.row];self.editing=True
        elif ev in ("left","back"):
            self.active=False
        return "consume"

def test():
    import itertools
    for seq in itertools.product(("up","down","left","right","ok","back","close","owner_destroyed","unknown"), repeat=5):
        n=Nav(); assert n.event("right")=="consume"
        for ev in seq:
            was=n.active
            result=n.event(ev)
            assert 0<=n.row<5
            assert not n.editing or n.active
            assert all(0<=n.values[i]<max(1,c) for i,c in enumerate(n.choices))
            if was and ev=="ok": assert result=="consume"
            if ev=="owner_destroyed": assert not n.active
    n=Nav(); assert n.event("right",5)=="stock"
    assert n.event("right",6,False)=="stock"
    assert n.event("right")=="consume";n.event("ok");n.event("down");n.event("ok");assert n.values[0]==1
    n.event("ok");n.event("down");n.event("back");assert n.values[0]==1
    assert n.event("owner_destroyed")=="consume";assert not n.active
    print("E18_HOST_NAV_PASS 59049 sequences; no camera binding")

if __name__=="__main__": test()
