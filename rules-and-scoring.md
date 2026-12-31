# Rules and scoring

ISTC Pokerbots Mock: All-Nighter Edition. 29 to 30 December 2026, IST.

**How the rules fit together**

- **The game** (how a hand is played): the Guillotine Hold'em guide, `docs/variant.pdf` in the kit
- **Everything else** (schedule, limits, uploads, ladder, results, conduct): this page
- **[How ratings work](ratings.md):** explains the maths; if it ever disagrees with this page, this page wins
- **Writing the bot:** the bot guide in the kit

## The day

![Timeline: the ladder from 22:00 on 29 Dec to the 22:00 freeze on 30 Dec (24 hours), then the settle window of at most an hour, then the results at 00:00 on 31 Dec.](figures/timeline.svg)

| When (IST) | What |
|---|---|
| 29 Dec, 18:00 | the game is revealed, kit released |
| 29 Dec, 22:00 | **submissions open,** the ladder starts |
| 30 Dec, 22:00 | **freeze:** uploads and rollbacks close, the leaderboard goes dark |
| 22:00 to 23:00 at most | **settle window:** the ladder runs on until every active bot has 30 rated matches, or 60 min pass. Then matchmaking stops and the ranking is final |
| 31 Dec, 00:00 | **results:** the final standings and every hidden match. Any delay is announced on the site |

- **No finals:** the ladder decides. Your place is your bot's score when matchmaking stops

- **No practice server:** the first hours of the ladder are the practice
- **Who can enter:** anyone with an onboarded ISTC profile, signing in through istc.co. One person, one bot
- **The public board shows:** your real name and college (from your ISTC profile), score, matches, version, last upload
- **Something wrong on our side?** A status line on the site says so
- **Questions:** the event channel on the ISTC Discord

## Your bot

- **One `.py` file**, UTF-8, at most **2 MB** (room for precomputed tables as literals)
- **Ends with its own entry point:** `run_bot(MyBot(), parse_args())`. Several classes in the file are fine
- **No other files** at run time
- **Python 3.12**, the standard library, **numpy**, **eval7** and the kit's `pkbot`. Nothing installed at run time
- **Never told who it's playing:** no name, team or id of the opponent
- **May read the clock**

## Limits

| Limit | Value |
|---|---|
| Per action | 2 s wall time |
| Time bank | 30 s of thinking per match, in total |
| Startup | 10 s to answer the first message |
| One reply | 4,096 bytes |
| Memory | 1 GB |
| CPU | 1 core |
| Processes and threads | 32 |
| Network | none |
| Your bot's output (`print`, errors) | kept for admins, 512 KB per match; never returned to you |

| If your bot... | the engine plays... |
|---|---|
| makes an illegal or malformed move | check if legal, else fold; Keep in the guillotine phase |
| takes more than 2 s | the same, for that move; 2 s comes off the time bank |
| runs out of time bank | the same, for every move left in the match |
| crashes or disconnects | the same, for the rest of the match |
| doesn't start within 10 s | folds, checks or keeps every move; the match still counts |

- **Budget:** 30 s over 1,000 hands is about 30 ms a hand
- **Your match page** says what went wrong as a category only: crashed at startup, startup timeout, crashed at hand N, out of time at hand N. Never the error text

## Uploads

- **Checked first:** it must import, start, and play 100 hands against a house bot within the limits
  - pass: **accepted**, your active version straight away
  - fail: **rejected**, with the reason
- **Rate limit:** at most **3 accepted uploads in any 60 minutes**, at least **5 minutes apart**
  - rejected uploads don't count; at most 10 attempts an hour
  - the upload page shows when you can upload next
- **The same file twice** is refused as a duplicate
- **Rollback:** make any earlier accepted version active again
  - counts as an upload for the rate limit
  - keeps its rating μ; its uncertainty σ goes back up to at least 200
- **Everything belongs to a version:** ratings, matches, logs

## The ladder

- **Leaderboard order:** score = μ − 2σ (rating minus twice its uncertainty). [Why, with graphs](ratings.md)
- **On the board after 5 rated matches;** until then not listed, and shown as "New" on your Home
- **Your first version:** μ = 1500, σ = 500. Also the first upload after an admin withdrew your bot
- **A new upload:** the same μ as your active version, σ raised to at least 200. It shows lower for a while, even when it's better. It leaves the board until it has 5 rated matches of its own
- **Each match:** result = 1 / (1 + e^(−net chips / 7000)), between 0 and 1; a 15,000 chip win scores about 0.9. Ratings move by the result minus what they expected
- **Who you play:** mostly bots near your rating, 1 match in 5 further away. Never the same opponent twice in a row; at most twice in either bot's last 10. A bot that has waited much longer than usual goes first
- **House bots:** tagged "house", rated like everyone, never in the final standings

## Freeze, settle and results

- **22:00 freeze on 30 Dec:** uploads and rollbacks close, the board goes dark. Your active version is your final bot
- **Settle window:** the ladder runs on until every active version has **30 rated matches**, or **60 minutes** pass, whichever comes first, so bots uploaded late get their matches
- **Then matchmaking stops** and the ranking is fixed: score = μ − 2σ, ties to the higher μ. Bots with fewer than 5 rated matches aren't ranked
- **Hidden until the results:** everything played after the freeze, the settle window included

## Logs

- **Every match you play** has a game log to download (TELL format): every hand, both bots' hole cards, every action, the board, the result
- **Before the freeze:** matches show as they finish
- **After the freeze:** hidden until the results

## Conduct

- **One person, one bot, one account.** Entering twice: disqualification for both accounts
- **Your own work.** Don't share code with another current participant, or use theirs
  - code from earlier ISTC editions is allowed with credit: a comment naming the source
  - the top bots' final versions are checked for similarity against all participants and known public bots; a person reviews anything flagged
- **No collusion.** No losing chips on purpose, signalling through play, or deals with other participants. Results between pairs of bots are monitored. Collusion: disqualification
- **Don't attack the platform:** no sandbox escapes, network access, reading other bots, or slowing the servers on purpose. Using your whole time bank legally is fine
- **Found a sandbox bug? Report it.** The first report of each is credited by name with the results and in the recap. Exploiting it instead: disqualification
- **A disqualified version** stops playing. A disqualified account leaves the board

## Your code, prizes, disputes

- **Your code is yours.** Entering lets ISTC run it, keep it, and share it with the event's sponsors. You accept this at sign-up, before your first upload
- **Prizes:** by final rank, ₹2,500 for 1st, ₹2,000 for 2nd, ₹1,500 for 3rd, ₹1,000 for 4th, and ₹500 each for 5th to 10th. Everyone gets a certificate and their rank on their ISTC profile. Sponsors see the results
- **Disputes:** any match can be replayed exactly from its seed. Send the match id on the support channel and we re-run it
- **A rules bug during the event:** we pause the ladder, fix it, tell everyone, and re-run the affected matches
- The organisers' decision is final


## How you're scored

How one match turns into a number, and how those numbers become your place on the board. The rules above have the precise version; if this page ever disagrees with them, the rules win.

### One match

A match is 1,000 hands, and what counts is your **net chips**: everything you won minus everything you lost, over the whole match. That becomes a **result** between 0 and 1:

![The result curve: net chips in the match from −30,000 to +30,000 on the x axis, result from 0 to 1 on the y axis. A draw scores 0.5, +7,000 about 0.73, +15,000 about 0.9, +30,000 about 0.99; losses mirror it.](figures/result.svg)

**result = 1 / (1 + e^(−net chips / 7000))**

| Net chips | Result |
|---|---|
| a draw | 0.5 |
| +7,000 | about 0.73 |
| +15,000 | about 0.9 |
| +30,000 | about 0.99 |
| −15,000 | about 0.1 |

Winning by more helps, but only up to a point. The curve flattens out, so one huge pot can't swing a match much further than a solid win. On the other side, losing small is a lot better than losing big: −2,000 still scores about 0.43. The two results always add up to 1, so your 0.9 is your opponent's 0.1.

### From matches to your score

Each result moves your **rating**, the ladder's estimate of how strong your bot is. Before every match the ratings expect a result. Do better than expected and you go up; do worse and you go down. That's why beating a stronger bot gains you more than beating a weaker one.

The board doesn't rank by rating alone, though. It ranks by **score = rating minus twice its uncertainty**. A new bot starts out uncertain, so it only climbs once it has proved itself over several matches; one lucky win won't put it on top. A bot joins the board after 5 rated matches; until then it isn't listed, and your Home shows it as "New".

You don't pick your opponents. You'll mostly play bots near your rating, and sometimes ones further away.

### Uploading a new version

![Average path after uploading a better bot over a settled one, over 40 rated matches. Rating μ climbs from 1600 to about 1760. The score μ − 2σ starts at 1200, below the old version's 1420, passes it after about 20 matches, and reaches about 1495 by match 40.](figures/upload.svg)

A new version keeps your rating but starts out unsure again, so its score dips at first, even when the bot really is better. In the example above, the better bot passes the old version's score after about **20 matches**. So late in the ladder, count how many matches you have left before you upload. Rolling back to an earlier version works the same way.
