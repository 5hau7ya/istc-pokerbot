# Variant rules

**Guillotine Hold'em** is heads-up No-Limit Texas Hold'em with one twist: **after the river is dealt, the highest board card is cut,** unless exactly one player sacrifices a hole card to save it. Then comes the final betting round.

Everything else is plain Hold'em: two hole cards, flop, turn, river, no-limit betting, best five cards wins. If you already know Hold'em, the parts to read closely are [the guillotine](#the-guillotine) and [the guillotine phase](#the-guillotine-phase). New to poker? Read [which hands win](#which-hands-win) first.

The competition itself (schedule, limits, uploads, the ladder, results) is in [the rules](rules.md). To set up and write your bot, go to [Getting Started](/docs/setup).

## A match

| What | How |
|---|---|
| Players | two bots, heads-up |
| Hands | 1,000 per match |
| Stack | 5,000 chips each, reset at the start of every hand |
| Blinds | 10 and 20; the button posts the small blind |
| Button | seat A on odd hands, seat B on even hands |
| Deal | a fresh shuffle every hand; nothing repeated or mirrored |
| Score | your net chips over the match |

## How a hand goes

1. **Pre-flop, flop, turn:** dealt and bet exactly as in Hold'em
2. **River dealt,** with no betting before the guillotine phase
3. **Guillotine phase:** each bot keeps, or sacrifices a hole card
4. **Final betting round,** the big blind acting first as on every street after the flop
5. **Showdown**

A fold before the river ends the hand there, with no guillotine phase. If someone is all in, the remaining betting rounds are skipped, but the guillotine phase still runs.

## The guillotine

The **doomed card** is the highest-ranked of the five board cards, ace high. If two cards tie for highest, the one dealt first is doomed; the three flop cards count in the order they were dealt.

Both players see the river and the doomed card, then each secretly chooses **Keep** or **Sacrifice**. A sacrifice is exactly one of your hole cards, any rank or suit. If only one player sacrifices, the doomed card is saved, for both players. If both sacrifice, the sacrifices cancel: both keep their cards and the doomed card is cut anyway.

| Choices | Doomed card | Board | Hole cards left |
|---|---|---|---|
| Both keep | cut | 4 cards | 2 each |
| One sacrifices | saved for both | 5 cards | 1 for the sacrificer, 2 for the other |
| Both sacrifice | cut: the sacrifices cancel | 4 cards | 2 each |

> **Example: a tie.** The board is `Kh 9h 5c 2h Ks`. Two kings tie for highest, and `Kh` was dealt first, so it is doomed. If both keep, the board becomes `9h 5c 2h Ks`.

**Where does the cut card usually come from?** Over 200,000 hands between two bots that always keep, it came from the flop about two hands in three (64.5%), and from the turn or the river a little under one in five each (18.5% and 17.1%). The top rank was tied on about one board in seven.

## The guillotine phase

Both bots choose at the same time, and neither learns whether the other has chosen. The choices are revealed together, only once both are in.

A sacrificed card is shown to both bots and then leaves the hand: it isn't on the board and doesn't go back in the deck. A cut card leaves the hand for good too. Cancelled sacrifices stay hidden, so neither bot learns which card the other offered.

There's no folding, checking or betting in this phase. An invalid choice, a card you don't hold, or a timeout counts as Keep.

## Betting

The button acts first pre-flop. On every later round, the final one included, the other bot acts first.

Check when there's nothing to call; fold or call when there is. You can't fold when you could check.

A raise is a raise *to* a total wager for the round:

- at least your wager + the cost to call + the larger of (cost to call, big blind), or all in if that's less
- at most all in, or what the opponent can match

Once a bot is all in, every remaining betting round is skipped. Stacks start equal, so a called all-in leaves both bots all in.

> **Example: the smallest raise.** Pre-flop the button has 10 in and faces the big blind's 20. Cost to call: 10. Smallest raise: to 10 + 10 + 20 = **40**. Biggest: all in, **5,000**.

## Showdown

If neither bot folds, both show their cards. Each bot makes its **best five-card hand** from what's left: its 1 or 2 hole cards plus the final board of 4 or 5. After a cut that's six cards to choose from (2 hole cards and a 4-card board); after a save, six for the bot that sacrificed (1 and 5) and seven for the other (2 and 5), as in Hold'em. A bot can use both hole cards, one, or none. **The better hand wins the pot,** by the ranking below. Equal hands split the pot; both bots have put in the same chips by then, so there's never an odd chip. The kit scores hands with `pkbot.hands.score(cards)`, the same function the engine uses: a bigger score is a better hand.

### Which hands win

Every five-card hand is one of these ten kinds. A higher kind beats any lower one: any flush beats any straight, any pair beats a high card.

![Hold'em hand rankings, best first: royal flush, straight flush, four of a kind, full house, flush, straight, three of a kind, two pair, pair, high card.](figures/hands.svg)

- **Same kind?** The higher cards win: a pair of kings beats a pair of nines, and a king-high flush beats a jack-high one. Two pair compare the top pair first, then the second
- **Still equal?** The kickers decide, highest first: a pair of nines with an ace beats a pair of nines with a king
- **Suits never rank.** Two hands with the same five ranks split the pot
- **Aces** are high, and also low in the one straight A 2 3 4 5 (the lowest straight)

**Worked example.** The board is `Qd 8s 8c 4h 3d`, so `Qd` is doomed. A holds `Qs Jc`, B holds `Tc Th`.

| A | B | A's hand | B's hand | Winner |
|---|---|---|---|---|
| Keep | Keep | pair of eights | tens and eights | B |
| Sacrifice `Jc` | Keep | queens and eights | tens and eights | A |
| Keep | Sacrifice `Th` | queens and eights | pair of eights | A |
| Sacrifice `Jc` | Sacrifice `Th` | pair of eights | tens and eights | B |

## Side by side

| | Hold'em | Guillotine |
|---|---|---|
| Board at showdown | 5 | 4 after a cut, 5 after a save |
| Hole cards at showdown | 2 | 2, or 1 after a sacrifice |
| Betting rounds | 4 | 4; none between the river deal and the guillotine |
| Simultaneous decisions | none | the guillotine phase |

## What your bot sees

The engine sends a full view at every decision. The fields that are new for this game:

| Field | Meaning |
|---|---|
| `phase` | `"bet"` or `"guillotine"` (or `"over"` when the hand ends) |
| `street` | board cards dealt so far: 0, 3, 4, 5 (a cut card still counts) |
| `board` | the board in play: 5 cards in the guillotine phase, then 4 after a cut |
| `doomed_card` | the doomed card, from the guillotine phase on |
| `cut_card` | the doomed card once cut, else none |
| `my_sacrificed_card`, `opp_sacrificed_card` | what each bot gave up this hand, once revealed |
| `legal_actions` | `keep` and `sacrifice` in the guillotine phase |

In `pkbot`, `PokerState.street` is `'guillotine'` during the phase and `'river'` for the final betting round. The full protocol, `PokerState` and examples are in the bot guide in the kit.
