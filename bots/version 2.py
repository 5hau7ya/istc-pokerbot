"""Guillotine Hold'em Adaptive v3. Only this file is needed by the dealer."""
from math import exp, log
from itertools import combinations, islice
from random import Random

from eval7 import Card, evaluate
from pkbot import (ActionCall, ActionCheck, ActionFold, ActionKeep, ActionRaise,
                   ActionSacrifice, BaseBot, parse_args, run_bot)

CARDS = {r+s: Card(r+s) for r in '23456789TJQKA' for s in 'cdhs'}
DECK = list(CARDS.values())
ROYAL = [CARDS[r+"h"] for r in "TJQKA"]

# Random opponent, 32,000 runouts per starting class. See experiments/preflop.py.
# Row is lower rank for suited hands, higher for offsuit. 0 = deuce.
PREFLOP = (
    (0.5277, 0.3174, 0.3269, 0.3456, 0.3574, 0.366, 0.3896, 0.4061, 0.4282, 0.4512, 0.4833, 0.5061, 0.547),
    (0.3061, 0.5665, 0.3499, 0.3608, 0.3795, 0.3883, 0.3928, 0.4156, 0.4375, 0.466, 0.492, 0.5149, 0.5582),
    (0.3161, 0.3373, 0.6013, 0.3868, 0.4015, 0.4071, 0.4119, 0.428, 0.4572, 0.474, 0.506, 0.5284, 0.573),
    (0.3362, 0.3537, 0.3729, 0.6353, 0.4193, 0.4304, 0.4356, 0.4506, 0.4604, 0.4886, 0.5142, 0.5445, 0.5851),
    (0.347, 0.366, 0.3892, 0.4066, 0.6659, 0.4458, 0.456, 0.4669, 0.4873, 0.4985, 0.5333, 0.5612, 0.5882),
    (0.3533, 0.3744, 0.3952, 0.4216, 0.4336, 0.6899, 0.4711, 0.4779, 0.4978, 0.5156, 0.5356, 0.5681, 0.6025),
    (0.3729, 0.376, 0.404, 0.422, 0.4482, 0.4628, 0.7199, 0.497, 0.5105, 0.5322, 0.5502, 0.5748, 0.6146),
    (0.3952, 0.402, 0.4165, 0.4406, 0.4559, 0.4718, 0.485, 0.7492, 0.526, 0.54, 0.5673, 0.5862, 0.6258),
    (0.4216, 0.4276, 0.4379, 0.4532, 0.4723, 0.4871, 0.5014, 0.5078, 0.7732, 0.5584, 0.5808, 0.6106, 0.6354),
    (0.4465, 0.4509, 0.4642, 0.4793, 0.4855, 0.5074, 0.5221, 0.5289, 0.5464, 0.7946, 0.5859, 0.6088, 0.6464),
    (0.465, 0.481, 0.4934, 0.5077, 0.5216, 0.5306, 0.5407, 0.5532, 0.5662, 0.5813, 0.819, 0.6259, 0.6549),
    (0.4944, 0.5065, 0.5205, 0.5362, 0.5448, 0.5582, 0.5615, 0.588, 0.5929, 0.6051, 0.6075, 0.839, 0.6641),
    (0.5386, 0.5508, 0.5618, 0.5786, 0.579, 0.5929, 0.6066, 0.6188, 0.6259, 0.6377, 0.6484, 0.6508, 0.8654),
)


def pre(a, b):
    i, j = a.rank, b.rank
    if (i > j) == (a.suit == b.suit):
        i, j = j, i
    return PREFLOP[i][j]


def share(a, b):
    return 1.0 if a > b else 0.5 if a == b else 0.0


def raise_to(s, amount):
    lo, hi = s.raise_bounds
    return ActionRaise(max(lo, min(hi, int(amount))))


def passive(s):
    return ActionCall() if s.cost_to_call else ActionCheck()


class Rate:
    def __init__(self, mean, n=12):
        self.yes = n*mean
        self.n = n

    def add(self, yes):
        # Discount stale tendencies after roughly 65 opportunities.
        if self.n>=65:
            self.yes *= 64/65
            self.n = 64
        self.n += 1
        self.yes += yes

    @property
    def p(self):
        return self.yes / self.n


# Regularized showdown model. Fit with experiments/fit_river.py from 96
# matches. Only the fitted coefficients and public in-game features are used.
RIVER = (-0.788517, -1.860112, 0.936565, 0.424517, -1.171097, 0.158558,
         1.089723, 0.767641, 2.488134, 0.058393, 0.336976, -0.010792, -0.338136,
         -0.367772, -0.195712, -0.162098, -0.143153, -0.924041, 0.209661,
         0.26662, 1.703761, 0.377373, 2.250563, 0.672111, -0.953069, -1.167197,
         -0.215281, 0.56982, -0.136396, 2.011204, 0.248767)


class MyBot(BaseBot):
    def __init__(self):
        self.rng = Random(6091)
        self.bb_fold = Rate(.4)
        self.fold_to_three = Rate(.43, 10)
        self.fourbet = Rate(.08, 10)
        self.bluffs = Random(2045)
        self.threebet = Rate(.13)
        self.open = Rate(.5)
        self.jam = Rate(.01, 8)
        self.offer = Rate(.16, 14)
        self.lead = {n:Rate(.39) for n in (3,4,5)}
        self.big = {n:Rate(.19) for n in (3,4,5)}
        self.fold = {n:Rate(.38) for n in (3,4,5)}
        self.repop = {n:Rate(.11) for n in (3,4,5)}
        self.give_up = {}
        self.cache = {}

    def on_hand_start(self, game_info, current_state):
        self.cache.clear()

    @staticmethod
    def bucket(ratio):
        return min(60,round(32*ratio))

    def on_hand_end(self, game_info, s):
        # The first two history entries are blinds. Reconstruct the pot before
        # each street and separate opening bets from responses to raises.
        if s.is_bb:
            pre = [e for e in s.history if not e['street_cards'] and e['action']!='blind']
            if len(pre)>=3 and pre[0]['action']==pre[1]['action']=='raise':
                self.fold_to_three.add(pre[2]['action']=='fold')
                self.fourbet.add(pre[2]['action']=='raise')
        pot = 0
        street = -1
        first = True
        for e in s.history:
            n, act, who = e['street_cards'],e['action'],e['by']
            if n != street:
                street = n
                base = pot
                wager = {'me':0, 'opp':0}
                size = None
            if act in ('keep','sacrifice'):
                if who=='opp':
                    self.offer.add(act=='sacrifice')
                continue
            if who=='opp' and act!='blind':
                if not n and first:
                    if s.is_bb:
                        self.open.add(act=='raise')
                    elif wager['me']>20:
                        self.bb_fold.add(act=='fold')
                        self.threebet.add(act=='raise')
                    self.jam.add(act=='raise' and e.get('to',0)>=2000)
                    first=False
                elif n and wager['me']>wager['opp']:
                    if not wager['opp']:
                        self.fold[n].add(act=='fold')
                        self.repop[n].add(act=='raise')
                    elif size is not None:
                        self.give_up.setdefault(size,Rate(.44,6)).add(act=='fold')
                        size=None
                elif n:
                    self.lead[n].add(act=='raise')
                    self.big[n].add(act=='raise' and e['to']>=.72*base)
                    if act=='raise':
                        size=(n,self.bucket(e['to']/base))
            if 'to' in e:
                pot += e['to']-wager[who]
                wager[who]=e['to']

    def before_flop(self, s):
        eq = pre(*(CARDS[c] for c in s.my_hand))
        cost = s.cost_to_call
        if s.opp_wager == 20:
            if s.is_bb:
                return raise_to(s,85) if eq>=.55 else ActionCheck()
            # A consistent opening size conceals strength.
            if self.bb_fold.p>.57 or eq >= .42+.18*(self.threebet.p-.13):
                return raise_to(s,55)
            return ActionCall() if eq>=.36 or self.threebet.p<.06 else ActionFold()

        reraised = s.my_wager > 20
        freq = self.threebet.p if reraised else self.open.p
        if cost > 1150:
            if self.jam.p > .30:
                cutoff = .545 if self.jam.p > .65 else .61
            elif freq>.65 and s.my_wager<200:
                cutoff=.71
            else:
                cutoff=.819 if s.my_wager<900 else .78
            return passive(s) if eq>=cutoff else ActionFold()

        threshold = (.81 if reraised else .67) - .09*max(0,freq-.45)
        # Recognize wide steals separately from players who actually
        # release to a three-bet. Never use this bluff against a large open.
        if s.is_bb and not reraised and s.opp_wager<=70 and self.open.p>.48:
            release = self.fold_to_three.p
            if self.fold_to_three.n>=18 and release>.54 and self.fourbet.p<.14:
                threshold -= min(.075, .025+max(0,release-.40)*.18)
                freq_bluff = max(0,min(.45,(release-.49)*2.6))
                if .39<=eq<.52 and self.bluffs.random()<freq_bluff:
                    return raise_to(s,3*s.opp_wager)
        if s.can_act(ActionRaise) and eq>=threshold and (s.my_wager<300 or eq>.835):
            return raise_to(s,3*s.opp_wager)
        odds = cost/(s.pot+cost)
        cutoff = .445 + .60*(odds-.29) + .14*(.45-freq)
        # Defend economical opens more often, particularly against a wide button.
        if s.is_bb and not reraised and s.opp_wager<=55 and freq>.8:
            cutoff -= .025
        if reraised:
            cutoff = .60 + .38*(odds-.33) + .32*(.13-freq)
        if cost>=240:
            cutoff = max(cutoff,.73 if freq<.28 else .59)
        return passive(s) if eq>=cutoff else ActionFold()

    def range_weights(self, s):
        """Soft likelihood by starting strength, given opponent's preflop bets."""
        raises = [e['to'] for e in s.history if e['by'] == 'opp'
                  and e['street_cards'] == 0 and e['action'] == 'raise']
        if not raises:
            return None
        freq = self.open.p if s.is_bb else self.threebet.p
        if self.jam.p > .5:
            return None
        threshold = .56 - .18*(freq-.15)
        if raises[-1] >= 250 and freq < .45:
            threshold += .06
        return threshold

    def rollout(self, s, count):
        """Simulate remaining board and both private sacrifice choices."""
        a, b = (CARDS[c] for c in s.my_hand)
        board = [CARDS[c] for c in s.board]
        deck = [c for c in DECK if c not in board and c != a and c != b]
        draw = self.rng.sample
        line = self.range_weights(s)
        total = mass = 0.
        for _ in range(count):
            x, y, *runout = draw(deck, 7-len(board))
            full = board+runout
            cut = full.copy()
            cut.remove(max(full, key=lambda c: c.rank))
            u, v = evaluate(cut+[a,b]), evaluate(cut+[x,y])
            us = max(evaluate(full+[a]), evaluate(full+[b]))
            vs = max(evaluate(full+[x]), evaluate(full+[y]))
            floor = evaluate(full) >> 24
            offer = us >> 24 > max(floor, u >> 24)
            opp = vs >> 24 > max(floor, v >> 24)
            if self.offer.p < .045:
                opp = False
            if offer != opp:
                u = us if offer else evaluate(full+[a,b])
                v = vs if opp else evaluate(full+[x,y])
            w = 1 if line is None else min(1, max(.08, .55+10*(pre(x,y)-line)))
            total += w*share(u,v)
            mass += w
        return total/mass

    def decide_cut(self, s, short=False):
        """Compute both choices against the same 990 possible opponent pairs.

        Offering either hole card has the same outcome on cancellation.
        When accepted, retain the stronger one-card hand. Estimate the
        opponent offer probability separately for each possible holding.
        """
        a, b = (CARDS[c] for c in s.my_hand)
        board = [CARDS[c] for c in s.board]
        cut = [CARDS[c] for c in s.board if c != s.doomed_card]
        deck = [c for c in DECK if c not in board and c != a and c != b]
        u = evaluate(cut+[a,b])
        both = evaluate(board+[a,b])
        ua, ub = evaluate(board+[a]), evaluate(board+[b])
        one = max(ua, ub)
        discard = s.my_hand[1 if ua >= ub else 0]
        floor = evaluate(board) >> 24
        singles = {c: evaluate(board+[c]) for c in deck}
        line = self.range_weights(s)
        rate = self.offer.p
        high = min(.97, rate*5.4)
        low = max(.005, (rate-.15)*1.1)
        keep = give = mass = 0.
        max_cut = max_saved = 0
        # Conditional river equity, indexed by (my offer, opponent offer).
        sums = [0.]*4
        weights = [0.]*4
        # When behind the match clock, take a random systematic sample.
        if short:
            self.rng.shuffle(deck)
        pairs = combinations(deck, 2)
        if short:
            pairs = islice(pairs, self.rng.randrange(5), None, 5)
        for x, y in pairs:
            v = evaluate(cut+[x,y])
            solo = max(singles[x], singles[y])
            p = high if solo >> 24 > max(floor, v >> 24) else low
            w = 1 if line is None else min(1, max(.08, .55+10*(pre(x,y)-line)))
            c = share(u,v)
            pair = evaluate(board+[x,y])
            if v > max_cut:
                max_cut = v
            if pair > max_saved:
                max_saved = pair
            g = share(one,pair)
            k = share(both,solo)
            yes, no = p*w, (1-p)*w
            keep += no*c + yes*k
            give += no*g + yes*c
            mass += w
            sums[0] += no*c
            sums[1] += yes*k
            sums[2] += no*g
            sums[3] += yes*c
            weights[0] += no
            weights[1] += yes
            weights[2] += no
            weights[3] += yes
        self.cache['river'] = [t/w for t,w in zip(sums,weights)]
        # A sample alone cannot certify an unbeatable hand.
        safe_cut = not short and u >= max_cut
        safe_save = one >= max_saved and (not short or floor == 8 and evaluate(board) == evaluate(ROYAL))
        self.cache['safe'] = (safe_cut, False, safe_save, safe_cut)
        self.cache['singles'] = singles, both, board, cut, line, high, low
        if give > keep + .006*mass:
            return ActionSacrifice(discard)
        return ActionKeep()

    def river(self, s):
        if s.opp_sacrificed_card:
            singles, both, board, cut, line, high, low = self.cache['singles']
            dead = CARDS[s.opp_sacrificed_card]
            # Condition on the actual discard. A purposeful offer usually
            # retains the better card. A random offer can retain either.
            total = mass = 0.
            safe = True
            floor = evaluate(board) >> 24
            for x,solo in singles.items():
                if x == dead:
                    continue
                safe &= both >= solo
                v = evaluate(cut+[x,dead])
                best = max(solo,singles[dead])
                p = high if best >> 24 > max(floor, v >> 24) else low
                w = 1 if line is None else min(1, max(.08, .55+10*(pre(x,dead)-line)))
                purposeful = share(solo, singles[dead])
                w *= .5*low + (p-low)*purposeful
                total += w*share(both,solo)
                mass += w
            self.cache['unbeaten'] = safe
            return total/mass
        cancel = any(e['action']=='sacrifice' for e in s.history) and s.cut_card
        index = 3 if cancel else 2 if s.my_sacrificed_card else 0
        self.cache['unbeaten'] = self.cache['safe'][index]
        return self.cache['river'][index]

    def showdown_share(self, s, eq):
        """Calibrate raw card equity against a player who chose to bet."""
        cost = s.cost_to_call
        size = log(max(.1, min(5, cost/(s.pot-cost))))
        logit = log((eq+.005)/(1.005-eq))
        raised = bool(s.my_wager)
        attack, big = self.lead[5].p, self.big[5].p
        rr, offers = self.repop[5].p, self.offer.p
        cancel = bool(s.cut_card) and any(e['action']=='sacrifice' for e in s.history)
        us, them = bool(s.my_sacrificed_card), bool(s.opp_sacrificed_card)
        prev = [e for e in s.history if e['by']=='opp']
        earlier = [e['action'] for e in prev if 0<e['street_cards']<5]
        prebet = any(e['action']=='raise' and not e['street_cards'] for e in prev)
        opened, three = self.open.p, self.threebet.p
        features = (1, eq, logit, size, raised, s.is_bb, attack, big, rr,
                    self.fold[5].p, offers, cancel, us, them, earlier.count('call'),
                    earlier.count('raise'), log((s.pot-cost)/100), s.opp_chips==0,
                    opened, prebet, three, raised*eq, raised*rr, size*big, eq*size,
                    eq*offers, eq*them, eq*us, prebet*(opened if s.is_bb else three),
                    max(0,eq-.8), min(0,eq-.4))
        return 1/(1+exp(-sum(x*w for x,w in zip(features,RIVER,strict=True))))

    def extra_call(self, s, eq):
        # Avoid extrapolation against unusual preflop or sacrifice policies.
        # Bounds approximate the central 95% of the training observations.
        if not (.04 <= self.threebet.p <= .40 and .115 <= self.offer.p <= .505):
            return False
        cost = s.cost_to_call
        size = cost/(s.pot-cost)
        # The largest missed opportunities were against pot-sized bets
        # and overbets. Avoid loosening against small, infrequent wagers.
        if size < 1 and self.lead[5].p < .43:
            return False
        price = cost/(s.pot+cost)
        return self.showdown_share(s,eq)>price+.06

    def extreme_bet(self, s, eq):
        # Ten-pot bets are outside the calibration range. Guard against
        # isolated stacks committed to tiny pots, but not habitual jammers.
        return (not s.my_wager and s.cost_to_call>=1000
                and s.cost_to_call>=10*(s.pot-s.cost_to_call)
                and self.lead[5].p<.65 and self.big[5].p<.50
                and eq<.995 and not self.cache.get('unbeaten'))

    def after_flop(self, s, eq):
        if s.street_cards==5 and self.extreme_bet(s,eq):
            return ActionFold()
        action = self.bet_policy(s,eq)
        if s.street_cards==5 and isinstance(action,ActionFold) and self.extra_call(s,eq):
            return ActionCall()
        return action

    def bet_policy(self, s, eq):
        n = s.street_cards
        river = n==5
        cost = s.cost_to_call
        attack = self.lead[n].p
        rr = self.repop[n].p
        folds = self.fold[n].p
        can_raise = s.can_act(ActionRaise)
        beaten_possible = not self.cache.get('unbeaten')
        # A caller or aggressor in a previous postflop round has survived
        # a filter that a random pair of cards has not passed.
        previous = [e for e in s.history if 0<e['street_cards']<n and
                    e['by']=='opp' and e['action'] in ('raise','call')]
        committed = len(previous)
        sticky = any(e['action']=='call' for e in previous)
        contested = committed>=2 or (sticky and self.fold[3].p>.45)
        raise_size = .64 if n==3 else .72
        if cost:
            odds = cost/(s.pot+cost)
            ratio = cost/(s.pot-cost)
            if s.my_wager:
                # A raise after our bet implies a much narrower range than
                # a first bet. Keep draws only with a price or a frequent raiser.
                # Small flop check-raises can be light. Only play back after
                # repeated evidence, with a cap on the amount at risk.
                if (n==3 and can_raise and rr>.17 and self.repop[n].n>=24
                        and s.opp_wager<=420 and eq<.52 and ratio<1.15
                        and self.bluffs.random()<min(.76,(rr-.15)*4)):
                    return raise_to(s,s.opp_wager+.56*(s.pot+cost))
                threshold = min(.97, odds+.63-.95*rr)
                if river:
                    threshold = min(.98, max(.94-.46*rr, odds+.60-.75*rr))
                if eq<threshold and beaten_possible:
                    return ActionFold()
                if can_raise and (eq>.985 or (not beaten_possible and eq>.65)):
                    return raise_to(s,s.opp_wager+1.1*(s.pot+cost))
                return ActionCall()

            # Estimate whether this particular sizing folds to counterpressure.
            observed = self.give_up.get((n,self.bucket(ratio)))
            yields = observed.p if observed else .44
            rare_big = ratio>=.72 and self.big[n].p < .15
            if can_raise and not rare_big and ratio<1.55 and not contested:
                # Do not bluff-raise with too little stack left to get folds.
                enough = s.raise_bounds[1]-s.opp_wager >= .62*(s.pot+cost)
                probe = .49 if n==3 else .18 if n==4 else .08
                chance = min(.94,max(0,probe + 3.4*(yields-.44) + .45*(attack-.45)))
                if eq<(.42 if river else .59) and enough and self.rng.random()<chance:
                    return raise_to(s,s.opp_wager+raise_size*(s.pot+cost))
            premium = (.34 if river else .29) - .39*(attack-.32)
            threshold = odds + max(.055,premium)
            if contested:
                threshold += .115 if river else .09
            if ratio>=.72:
                threshold += .08
                if rare_big:
                    threshold = max(threshold,.92 if river else .83)
            if ratio>1.5 and attack<.55:
                threshold += .07
            if eq<min(.965,threshold) and beaten_possible:
                return ActionFold()
            raise_at = .965 if rare_big else .91 if ratio>=.72 else .855
            if contested:
                raise_at = max(raise_at,.965 if river else .925)
            if can_raise and eq>=raise_at:
                return raise_to(s,s.opp_wager+(.96 if river else raise_size)*(s.pot+cost))
            return ActionCall()

        if not can_raise:
            return ActionCheck()
        station = folds<.14 and rr<.10 and attack<.2
        if station and river and eq>=.72:
            return raise_to(s,s.raise_bounds[1])
        if station:
            return raise_to(s,.8*s.pot) if eq>=.565 else ActionCheck()
        cutoff = .71 if n==3 else .735 if n==4 else .77
        if contested:
            cutoff += .09
        # Induce light bets from opponents who stab at most checks.
        if s.is_bb and attack>.50 and n==3 and self.rng.random()<.83:
            return ActionCheck()
        size = 1.07 if river else .67
        if eq>=cutoff:
            return raise_to(s,s.pot*size)
        # Mix bluffs into the same sizes as value. Avoid turning medium
        # showdown hands into bluffs when last to act on the river.
        bluff = (.39 if n==3 else .24) + 2.8*(folds-.40) - max(0,rr-.12)
        if contested:
            bluff *= .12
        if eq<(.43 if river else .61) and self.rng.random()<min(.93,bluff):
            return raise_to(s,s.pot*size)
        return ActionCheck()

    def get_move(self, game_info, s):
        if s.street == 'pre-flop':
            return self.before_flop(s)
        # Include hand_start, hand_end and communication in the reserve.
        remaining = max(1, 1001-game_info.round_num)
        if s.phase == 'guillotine':
            return self.decide_cut(s, game_info.time_bank < 1 + .014*remaining)
        if s.street == 'river':
            eq = self.river(s)
        else:
            if s.street not in self.cache:
                count = 112 if game_info.time_bank > max(6, 1 + .022*remaining) else 32
                self.cache[s.street] = self.rollout(s, count)
            eq = self.cache[s.street]
        return self.after_flop(s, eq)


if __name__ == '__main__':
    run_bot(MyBot(), parse_args())
