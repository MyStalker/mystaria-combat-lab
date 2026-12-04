"""Versioned entity-addressed paired rolls, independent of unrelated roster order."""
from hashlib import sha256
from struct import pack
from .engine import canonical

SAMPLER='sha256-encounter-entity-event-rejection-d20-v1'


class Rolls:
    def __init__(self,seed,trial,teams):
        self.prefix=b'Mystaria encounter-1\0'+pack('>II',seed,trial//2)
        self.parity=trial%2;self.teams=teams

    def d20(self,round_number,entity,team,kind,detail=''):
        seat=self.teams.index(team)^self.parity;attempt=0
        address=self.prefix+canonical([round_number,seat,entity,kind,detail]).encode()
        while True:
            value=int.from_bytes(sha256(address+pack('>I',attempt)).digest()[:4],'big')
            if value<4294967280:return value%20+1
            attempt+=1
