"""Event-addressed SHA256 rolls: independent of batching, tactics, or other matchups."""
from hashlib import sha256
from struct import pack

SAMPLER = "sha256-semantic-event-rejection-d20-v1"


class EventRolls:
    __slots__ = ("prefix",)

    def __init__(self, seed, encounter):
        self.prefix = pack(">II", seed, encounter)

    def d20(self, round_number, actor, event, strike=0):
        address = self.prefix + pack(">IBBB", round_number, actor, event, strike)
        attempt = 0
        while True:
            digest = sha256(address + pack(">I", attempt)).digest()
            for byte in digest:
                if byte < 240:
                    return byte % 20 + 1
            attempt += 1
