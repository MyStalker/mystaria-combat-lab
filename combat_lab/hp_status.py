"""Opt-in current-HP status state; no mutation of historical status engines.

Timing choices whose canon is open must be supplied by the caller. All threshold
arithmetic uses exact decimal-input fractions; rounding happens only for damage.
"""
from copy import deepcopy
from fractions import Fraction
from math import ceil

STATUSES = ('burning', 'freeze', 'binding', 'sonic')


def exact(value):
    return Fraction(str(value))


def threshold(hp, maximum, hero):
    value = max(exact(hp), exact(maximum) / 4) if hero else exact(hp)
    if value <= 0:
        raise ValueError('status threshold: zero-HP non-Hero routing is unresolved')
    return value


class Statuses:
    def __init__(self, policy):
        self.policy = deepcopy(policy)
        self.entries = {}
        self.turn = 0
        self.deafened = False
        self.stun_through = 0

    def add(self, name, amount, basis, round_number, part=None):
        if name not in STATUSES or exact(amount) < 0 or basis <= 0:
            raise ValueError('status: supported nonnegative buildup and positive threshold')
        if name == 'sonic' and self.deafened:
            return dict(applied=0, immune=True, severity=2)
        if not amount:
            return dict(applied=0, immune=False, severity=self.severity(name))
        old = self.entries.get(name)
        if old and not old['severity'] and round_number-old['refreshed']>=3:
            # A new attacker contact may precede the victim's start-turn event.
            # It must not revive an already expired accumulation window.
            del self.entries[name]
        entry = self.entries.setdefault(name, dict(buildup=0, severity=0,
            refreshed=round_number, part=part, next_tick=None))
        if name == 'binding' and entry['part'] is None:
            if part not in ('arm', 'leg', 'mouth', 'eyes'):
                raise ValueError('binding: actual fixed target part required')
            entry['part'] = part
        before = entry['severity']
        entry['buildup'] = float(exact(entry['buildup']) + exact(amount))
        entry['refreshed'] = round_number
        entry['severity'] = max(before, min(2, int(exact(entry['buildup']) / basis)))
        if name == 'burning' and entry['severity'] and (not before or
            before == 1 and entry['severity'] == 2 and self.policy['burning_upgrade'] == 'reset_test'):
            entry['next_tick'] = self.turn + 1
        if name == 'sonic' and before < 2 and entry['severity'] == 2:
            self.deafened = True
            self.stun_through = self.turn + 1
        return dict(applied=float(amount), immune=False, severity=entry['severity'],
                    newly_active=before == 0 and bool(entry['severity']))

    def severity(self, name):
        return self.entries.get(name, {}).get('severity', 0)

    def reduce(self, name, amount, basis, clear=False):
        entry = self.entries.get(name)
        if entry is None:
            return
        before = entry['severity']
        entry['buildup'] = max(0, float(exact(entry['buildup']) - exact(amount)))
        entry['severity'] = 0 if clear else min(before, min(2, int(exact(entry['buildup']) / basis)))
        if clear or entry['buildup'] == 0:
            del self.entries[name]
        elif name == 'burning' and before == 2 and entry['severity'] == 1:
            entry['next_tick'] = self.turn + 1

    def restore_hearing(self):
        self.entries.pop('sonic', None)
        self.deafened = False
        self.stun_through = 0

    def start(self, round_number):
        self.turn += 1
        # A buildup window is independent of an already active physical condition.
        # Retaining active buildup is a declared test policy, never an implied cure.
        for name, entry in list(self.entries.items()):
            if round_number - entry['refreshed'] >= 3 and not entry['severity']:
                del self.entries[name]

    def end(self, maximum):
        entry = self.entries.get('burning')
        if entry and entry['severity'] and self.turn >= entry['next_tick']:
            entry['next_tick'] = self.turn + (2 if entry['severity'] == 1 else 1)
            return ceil(exact(maximum) / 3)
        return 0

    def effects(self, basis):
        binding = self.entries.get('binding', {})
        part = binding.get('part') if binding.get('severity') else None
        pressure = 2 * bool(self.severity('freeze')) + 2 * bool(self.severity('sonic') or self.deafened)
        pressure += int(part == 'leg')
        pressure = min(3, pressure)
        sonic = self.entries.get('sonic', {}).get('buildup', 0)
        return dict(pressure=pressure, agility_penalty=-2 * pressure,
            trapped=pressure == 3, binding_part=part,
            incapacitated=self.severity('freeze') == 2 or self.severity('binding') == 2,
            stunned=self.turn <= self.stun_through and self.stun_through > 0,
            half_movement=bool(self.severity('freeze') or part == 'leg'),
            acoustic_scrambled=exact(sonic) >= basis / 2,
            deafened=self.deafened)

    def snapshot(self):
        return dict(entries=deepcopy(self.entries), proper_turn=self.turn,
                    deafened=self.deafened, stun_through=self.stun_through)
