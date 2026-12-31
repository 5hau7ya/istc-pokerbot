# Getting Started

This page takes you from nothing to a bot playing ranked matches. If Python is already on your laptop it's about 15 minutes, a bit longer if not. Go through it top to bottom and type each command yourself: every step tells you what you should see, so you'll know right away if something's off.

> **New to poker?** Read [which hands win](/docs#which-hands-win) first: your bot can't play well without knowing what beats what.

If you haven't watched the video and read the [variant rules](/docs) yet, do that first. Your bot only makes sense once you know what the guillotine does.

## 1. Install Python and Git

The server runs Python 3.12, so you need 3.12 too (older versions can't run the kit). Check what you have:

```sh
python3.12 --version
git --version
```

On Windows, the first one is `py -3.12 --version`.

You should see `Python 3.12` followed by a patch number, and a Git version. If either says "command not found", install it: Python from [python.org/downloads](https://www.python.org/downloads/), Git from [git-scm.com/downloads](https://git-scm.com/downloads). On Windows, tick **Add python.exe to PATH** in the Python installer. On a Mac, the first `git` command may offer to install the developer tools; say yes. Then open a new terminal and check again.

Any editor works. If you don't have a favourite, VS Code with the Python extension is a safe pick. A GitHub account is optional; you only need one to back your bot up ([last step](#save-your-work-optional)).

## 2. Get the kit

The kit is everything you need in one folder: the game engine, the `pkbot` package your bot imports, a starter bot, house bots to practise against, and `dealer`, the small tool you'll run for everything else. Clone it wherever you keep code (same commands in Windows PowerShell):

```sh
git clone https://github.com/ISTC27/engine-guillotine.git
cd engine-guillotine
```

## 3. Set it up

Run this once, inside the kit folder.

**macOS and Linux:**

```sh
./dealer setup
./dealer version
```

**Windows (PowerShell):**

```powershell
.\dealer setup
.\dealer version
```

`setup` gives the kit its own Python environment (a `.venv` folder with numpy and eval7), and `dealer` uses it from then on, so there's nothing to activate. `version` should print the kit's version number. If the site ever says a newer kit is out, `./dealer update` fetches it.

> **Windows says running scripts is disabled?** Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then run `.\dealer setup` again.

From here on, commands are written the macOS and Linux way. On Windows, type `.\dealer` where you see `./dealer`.

## 4. Play a test match

Your bot lives in `bots/my_bot.py`. It already plays, just not well. Put it up against a house bot:

```sh
./dealer play bots/my_bot.py house:caller
```

If the match runs to the end without an error, your setup is done. The other house bots are `house:random` and `house:tight`, and you can also play two of your own files against each other: `./dealer play bots/my_bot.py bots/example.py`.

Every match writes a log to `logs/`. Open one and read it hand by hand:

```sh
./dealer read logs/<match>.tell
```

Or drop the `.tell` file on the [Replay](/replay) page. Do look at a few hands: it's the quickest way to see what your bot is really doing.

## 5. Make it yours

Open `bots/my_bot.py`. Your bot is a class, and the engine calls three of its methods.

`get_move` is called every time it's your turn, and returns what you do. While betting that's `ActionFold()`, `ActionCheck()`, `ActionCall()` or `ActionRaise(amount)`. In the guillotine phase (when `current_state.phase` is `'guillotine'`) it's `ActionKeep()` or `ActionSacrifice(card)`. `on_hand_start` and `on_hand_end` are called around every hand, for anything you want to remember between hands.

Keep the bot guide open while you write. It's `docs/bot-guide.pdf` in the kit, or the PDF button at the top of this page, and it lists every field your bot can see. Then work in small loops: change one thing, play a test match, read a few hands, repeat.

Your file has to follow a few rules, or the upload is rejected (the full list is in [the rules](/docs/rules)):

- One `.py` file, at most 2 MB, ending with `run_bot(MyBot(), parse_args())`
- Only the standard library, `numpy`, `eval7` and `pkbot`
- 2 s per action, and 30 s of thinking time for the whole match

Before you upload, run the same checks the server runs:

```sh
./dealer check bots/my_bot.py
```

If it passes here, it passes on upload.

## 6. Upload

On the [Dashboard](/), drop `bots/my_bot.py` on the upload box. The server plays it 100 hands against a house bot to make sure it starts and stays within the limits. Once it's accepted, it becomes your active version and starts playing ladder matches straight away. Your score, rank and matches show up on the Dashboard, and every match has a replay and a log.

Then keep improving it and upload again. You get up to 3 accepted uploads an hour, at least 5 minutes apart. A new version starts a little lower on the board while the ladder works out how good it is ([here's why](/docs/rules#how-youre-scored)), so don't worry if it dips at first. If a new version turns out worse, make an older one active again from your version list.

## Save your work (optional)

Commit your bot whenever it gets better, so you can always go back:

```sh
git add bots/my_bot.py
git commit -m "Folds weak hands pre-flop"
```

For a backup on GitHub, [create a new **private** repository](https://github.com/new) (no README, no licence) and push to it:

```sh
git remote add mine https://github.com/<you>/<your-repo>.git
git push mine main
```

> **Make it private, and don't fork the kit.** A fork is public, and sharing code with another participant is against [the rules](/docs/rules). Push to `mine`; the kit stays `origin`.
>
> **Kit fixes during the event:** `./dealer update` pulls them in. Once you have commits of your own, use `git pull --rebase origin main` instead.

## Stuck?

Most problems are one of these.

- **`python3.12: command not found`:** Python 3.12 isn't installed, or isn't on your PATH. Reinstall it from python.org and open a new terminal
- **`dealer setup needs Python 3.12`:** install it from python.org (on Windows, tick "Add python.exe to PATH"), open a new terminal and run `./dealer setup` again
- **`dealer needs Python 3.12 or later`** or **`No module named 'numpy'`:** `./dealer setup` hasn't run in this kit folder yet, or it failed. Run it again
- **`./dealer: Permission denied`:** run `chmod +x dealer` once

Anything else, ask in the event channel on the ISTC Discord. Paste the command you ran and the full error, and we'll sort it out.
