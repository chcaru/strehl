"""help: every call on one screen, a page for each, a search in your own words. Made from the code.

How a call carries its help, for whoever builds the next one:

 1. Write `@call` over `def`, and put the name into `__all__` of `__init__.py`. That is all the wiring.
 2. Its page is its docstring, and nothing else is written anywhere. First one sentence, what it does; it
    stands on the one screen too. Then parts, each at the margin: `When:` (the complaint that sends a
    photographer to it, in his words), `Changes:` (nothing, a file or a step; how that is taken back;
    whether it may ask), `Group:` (one of GROUPS), `Asked as:` (what people type who do not know the call,
    with commas), `Arguments:`, `Example:`, `Gives:`, `Costs:`, `Cannot:`, `Near:`.
 3. A call that does two things has two lines under `Changes:` and `Costs:`, each beginning with `- `.
 4. An argument is a line `name (what it is, with its unit): sentence`. The default is read from the code.
 5. The example starts from `made_stack()` and ends with one expression: the thing it made. If that is a
    picture it is drawn, and the page gives its path. It must run as it stands, in seconds.
 6. `Costs:` says what is spent (a render, disk, the card), never a time: the runs on this PC add it.
 7. `Cannot:` ends with what can. `Not yet:` (may be left out) lists arguments of the design that you did
    not build, `name: what to do until then`. A refused call prints that line. Name no call that is not built.
 8. Write a docstring on every class that you hand out, with its attributes, and on its properties:
    `help(thing)` reads them. Take your line out of `planned.py`.
 9. Give it a block in `asked.txt`: a dozen ways in which people ask for it who do not know it. The search
    of this file reads them, and a test counts them.
10. Before you hand back: `python scripts/asked.py taken`. It names each kept question that your words took from another
    call, and the line that did it.
11. Run `python scripts/test-help.py`, with BENCH_PROGRAM naming a built strehl.
"""
import ast
import builtins
import contextlib
import difflib
import functools
import hashlib
import importlib
import inspect
import io
import json
import os
import pathlib
import pydoc
import re
import shutil
import struct
import sys
import textwrap
import time
import tomllib
import zlib

import numpy as np

GROUPS = ('Open a photograph', 'See', 'Take and give', 'Change the merge', 'Change the picture',
          'The stage', 'Keep', 'Share', 'Beside the calls')
PARTS = ('When', 'Changes', 'Group', 'Asked as', 'Arguments', 'Example', 'Gives', 'Costs', 'Cannot',
         'Not yet', 'Near')
CALLS = {}                                      # name: the call, in the order they were built
ROOT = pathlib.Path(__file__).resolve().parents[2]
SHELL = 'python scripts/bench'                  # typed in the repository's folder
SETUP = ('First, once in each shell: BENCH_PROGRAM names a strehl built from this source (cargo build --locked '
         '--release -p strehl-cli --bin strehl puts it in target/release; it needs NASM, and in a sparse checkout '
         'first git sparse-checkout add third-party experiments/native-gpu-gather), and BENCH_STORE a folder that '
         'exists, with about 7 GB of room for each place that you open.')
GUARDS = (                                      # section 11 of the design; a test holds the names together
    ('The shots', 'Deleting or compacting a capture. Ask, with the list. Shots are read, never written. '
                  'keep_recipe alone may add its folder to a stack; no program stops a script of yours that writes there, and it is forbidden.'),
    ('The house', 'Publishing, sending to anybody but your person, showing to an online model. Ask, with the '
                  'exact pixels and words.'),
    ('The rig', 'Shutter wear, a lamp or a plug, a moved animal. Ask, unless a limit was set beforehand.'),
    ("Everybody's Strehl", "A default or a control. It takes the project's checks, then a person's yes."),
    ("A stranger's code", 'What it could do to this PC. Ask once for each author.'),
    ('What a person made', 'A version, saved settings, a finished file, the installed program. Never write over '
                           'it: new work gets a new name.'),
    ('The PC', 'A full disk, a frozen graphics card, a program pushed out of memory. Look at what is free first, '
               'and follow the rules of this PC for sharing its card. See python scripts/bench queue.'))


QUEUE = (                                       # `python scripts/bench queue`: who waits for the card, and who does not
    'A PC that several share may keep a folder for its lock and its queue. BENCH_LOCKS names that folder: ask whoever '
    'keeps the PC, for the bench knows none by itself. BENCH_LANE is your name in the queue, and BENCH_HOME a folder of '
    'your own, where a hold keeps its notes. WITHOUT BENCH_LOCKS THE BENCH TAKES NO LOCK AND LOOKS AT NO LOCK FOLDER: '
    'look, develop and offer go on at once, whoever has the card, and so does render.held, below, which says so. A new window '
    'or a whole render waits only for another job of that kind, for two of them never run at once on this PC. It looks at the memory. Where a larger spare is all that lacks it looks on for half an hour, and else it refuses at once.',
    ('Wants the PC to itself', 'window for a new place, a whole render by render.fold, and strehl stack given to render.run: they have '
     'the program read EVERY SHOT of a stack. The most that was seen is 24 to 40 GB of memory, for one to four minutes, and two at once '
     'run a PC of 64 GB out of memory. Each says before it starts what it expects. One runs at a time. Shots of less than 1 GB in all '
     'are a small job.'),
    ('How it gets the PC', 'when it comes, and its memory is in reach, no small job starts any more; those that run end, then it runs, '
     'and the small ones go on after it. So keep a hold of your own short. In reach means for ten looks, a second apart, with what the '
     'running ones will give back. A lock made by hand gives nothing back that the bench could see. A whole job that has just run '
     'hands its turn on to the next at once, but after a quarter of an hour of them the small ones have five minutes.'),
    ('When it does not get it', 'if the memory is gone for three looks in a row the small ones may start, and for a minute no whole job '
     'stops them. After twelve minutes without its turn, for small jobs that do not end or memory that comes and goes, it lets them go '
     'for a quarter of an hour. So they never stand still for longer than twelve minutes at a stretch for a whole job that does not run. '
     'Its own wait has no end. Where the program that started yours holds a lock, or yours does by hand, it refuses at once: each would '
     'wait for the other, and everybody for both. It finds that program through shell scripts too. Where one between them has ended and '
     'nobody can say, it refuses as well. A lock that such a program takes while yours waits already is waited for, for a quarter of an hour.'),
    ('The memory of a whole job', 'it starts at once where this PC can promise 15 GB more than the job takes: 3, and a leap of 12 that nobody has seen, or the larger one that was seen. Else it looks '
     'on for half an hour, and 3 GB more are enough, with as much again as what this PC can promise went up and down in that time, if that was over 1.5 GB. So a large program that lies '
     'still keeps nothing back, and one that takes memory in bursts does, until half an hour after its last. A second whole job that your program starts within a minute need not look on anew. What this stack took before in a job of the same kind, by the same '
     'program, is written down in the folder measured beside the queue, and is the next forecast, with up to 2 GB more, and never under 24 GB. The arguments and the size of the place belong to the kind: a run with --limit 8 '
     'says nothing of the whole. A stack never read so, by this program and at this pace, starts with no less room than the greediest that was seen: with shorter exposures 49 GB at once, or 37 after the half hour.'),
    ('Where memory is short', 'a whole job works at a sparing pace: fewer shots are decoded, read ahead and merged at once. No pixel changes, and no name of a window or a render. '
     'It takes about a seventh longer, by one stack, and is expected to take 32 GB where the full pace takes 34. The full pace is taken only where the job may start at once. Only a program with the memory '
     'cuts of 2026-12-26 steps down. A pace that you name yourself stays: STREHL_DECODE_THREADS, STREHL_READ_AHEAD_MB, STREHL_PYRAMID_WORKERS.'),
    ('What the keeper of a PC says once', 'three files in the lock folder, written by hand and by no program. floor.txt: the least room, in GB, with which any whole job may start; it only raises what the bench asks. burst.txt: for how large a burst of others a start at once keeps room, 12 GB without it. beside.txt: '
     'the programs of other heavy work, one name a line: each whole job waits until those have rested for ten minutes. A file that cannot be read refuses every whole job. FILL_BESIDE names a file with more names. The queue says the floor, and how many of the names are at work, and no name.'),
    ('One new place by one call from a script of yours', 'from bench import fills; fills.fill(a name, a folder, at=(x, y), program=, sha256=, like= an older window of the place, record= a render that says where the shots lie, '
     'switches={...}, go=sys.argv[1:]). Without a word behind the script it only looks: the room, the disk, the floor, the forecast, and each reason not to start. With --go it fills once, attended, into a store of its own. It asks the PC '
     'for its figures, and prints no name of a place of shots. For whoever keeps the PC, and on his word: help(fills.fill).'),
    ('To name the figures yourself', 'BENCH_ROOM_GB: what this PC must be able to promise to programs. BENCH_FREE_GB: the memory that must be free, '
     'which is less. Both are of a whole job alone. BENCH_SPARE_GB takes the place of the 15 and the 3, and nobody looks on then. BENCH_NEED_GB still works: for a small job it is the '
     'free memory, for a whole one it is both, and it says so. A figure under what the job is expected to take, and 3 GB, is refused, for programs of others would fail: '
     "BENCH_ROOM_GB='20 anyway' says that you mean it."),
    ('When a whole job runs', 'it is looked at twice a second, and at its end one line says how it ended, its minutes, its peak, the least that this PC could '
     'still promise, and for how long another program had come back. attend(job, hours) gives up the wait after so many hours, waits until a build that you name rests, obeys a file that says stop, and keeps a trace. When less than 3 GB can be promised while it runs, it is ended, for '
     'the programs of others go first. A program that takes memory by leaps can still be quicker than that, if it leaps higher than it did in the half hour before, or '
     'had not leapt at all. So start none beside a large build of something else.'),
    ('Waits its turn by itself', 'what is made of a photograph of more than 8 million pixels, be the file ever so small: '
     'any file, any whole picture and any preset, by look, develop, offer, compose, ask with shows=, or field(S, "picture"). In '
     'look also three places and more, beside=, "grid" and "all". Each asks for 27 GB of free memory; a new window of a '
     'small stack for 2.'),
    ('Starts the engine and takes no turn', 'it waits only while the sign of a whole job stands, or that of whoever keeps the PC, and not inside a turn of yours or of the program that started yours: renders, fold, finish, why, replay, by_size, '
     'written_by and the like, which fold; peek, and lost with the shots; one or two places in look; the places that sheet '
     'and price develop, and .white() of a picture, but where the whole has to be made for them, as for Relief, it waits; the quick side of '
     'look(quick=True), but not a photograph beside it, whose whole is made the first time; and the short first run for new '
     'settings; every example (run ...) and the tour, but for a window of the made stack; a study, which takes no turn of its '
     'own. If your PC wants a turn for these, take one hold round them:'),
)
HOLD = ('from bench import render                             # with BENCH_LOCKS it needs BENCH_HOME too',
        "with render.held('what for', need=12):               # GB that must be free. It waits, prints, and gives back",
        '    folds = [fold(w), fold(w, without=\'clamp\')]      # several in one hold: you wait once',
        "with render.whole('what for', the_shots):            # a new window or two, or a program of yours that reads all",
        '    w = window(the_shots, at=(3100, 4700))           # and what you fold of them, in one turn')
HELD = ('Inside a hold look, develop and offer do not wait again. Where BENCH_LOCKS is set, a new window and render.fold refuse inside held, and go on inside whole. For a second read of every shot give render.whole the switches= too. Start no program in it that takes a hold too: where no '
        'other lock is free, or too little memory, it waits for you, and if you wait for it, neither ever goes on. The lock is a folder, gpu.lock, '
        'and one job has it at a time. A PC that carries more says so in the file slots.txt of its lock folder, a number '
        'from 1 to 9: with 3 there are also gpu2.lock and gpu3.lock, and the oldest three tickets may run, if there is '
        'memory for them. Memory is looked at when a job may start, and what one that began just before will still take '
        'nobody knows then: ask for no less than you need. With render.held a lane has two tickets in the queue at most, '
        'or as many as there are locks. A job that asks for more memory than the PC has in all is refused at once. Work that needs no engine, such as lost(w, at, shots=False), texture and along, '
        'needs no hold.')
LEFT = ('What a job of the bench leaves that is ended by force, its ticket, its locks and its sign, is taken away within seconds by a watcher that every whole job and every render starts, or by the next one that '
        'waits and is on this code, which says so. That holds on Windows, where all that such a job started ends with it. A lock that does not say that of itself, as '
        'one made by hand, by an older bench or elsewhere, stays: those who wait are told THAT PROGRAM IS GONE AND LEFT THE '
        'LOCK. Whoever keeps the PC then looks that no strehl which it started still runs, and deletes that one folder, gpu.lock or the like.',
        'The sign of a whole job is the file quiet.flag in the lock folder. While it stands no small job starts. Whoever keeps '
        'the PC may raise one by hand, with any text in it: then nothing starts that uses the engine, no whole job either, until he takes it down. '
        'A script that takes a lock by hand has to look at it before every start. The bench takes down only its own.')


DISK = (                                        # `python scripts/bench disk`: what may go
    'All this lies in the folder that BENCH_STORE names, but for a window opened with store=, and for masters, which lie '
    'where they were rendered: with render.py in BENCH_HOME.',
    ('May go when no Python with the bench is open', 'made and all that begins with made-, for a program drew it; tmp, '
     'known and dark. The next call makes again what it needs. All that begins with fill-, which a render that was ended by '
     'force left, and the small files that end on .lock. A folder with .part- in its name is half a window: the number at its end is the program that '
     'wrote it, and it may go when that is gone. In photographs/<name>, looks: the sheets that you were shown, and who was who in a '
     'blind look, are gone then. Whole pictures go by themselves: when a new one is made and those of one photograph '
     'take more than 12 GB together, or BENCH_KEEP_GB, the oldest without a name are dropped. In BENCH_HOME, what begins with strehl-recipe-, '
     'which a recipe call that was ended by force left: clear_home() takes it away.'),
    ('May go when nobody works with it', "arms, the merges that arms(...) kept: the next call makes again what it needs. And a window's folder, w.folder, some 7 GB. Only the shots and one whole render "
     'bring it back, and if an older program filled it, not the same one. A window can lie on the disk under two names, '
     "and then deleting one frees nothing: (w.folder / 'planes.bin').stat().st_nlink counts them."),
    ('Ask first, with the list', 'a master: only the shots, its placement map, the same program and the same switches '
     'make it again, so look whether they are still there. The rest of photographs/<name>: masks, kept pictures, pages '
     "of compose, and offers with the answers of its person. Whatever lies in another's folder."),
    ('Never, for it frees nothing', 'stacks.json: it holds the names that somebody gave to photographs, with their masters '
     'and settings, and nothing makes it again. asked: without it no window is found by its call, and the next call renders the whole stack. files: it tells '
     'which part of a photograph a written file shows. And BENCH_KEPT: without its Strehls no kept recipe is ever made again.'),
    ('Never without a yes', 'shots.'),
)


RENDER = (                                      # `python scripts/bench render`: a whole stack, by the bench's own render.fold
    'A whole stack is merged by render.fold. It reads every shot and takes the PC for itself: '
    'some minutes, 24 to 40 GB of memory at the most that was seen, and about 1 GB of disk for the master. Try the switch at a kept place first: '
    'arms(w, {...}) shows it in seconds, and price and drawing say what it does.',
    ('What it wants', 'BENCH_PROGRAM, the program that merges, and BENCH_HOME, a folder of your own. stacks.json in that folder '
     'gives a stack its short name, {"stacks": {"beetle": {"path": "the folder of its shots", "map": "its placement map"}}}; without a map the placing is solved anew. '
     'Where BENCH_LOCKS is set it waits for the PC. See python scripts/bench queue.'),
    ('What it gives', "a dict: 'folder', where master.tiff and run.json lie, 'master', the hash of the master, and 'again', whether it was made now. What was "
     'rendered before with the same stack, switches, program and placing is given back at once. The switches are laid over what the desktop sets. '
     'A render that ended well is never deleted: where it cannot be read or written up at that moment the call says so, and the same call takes it up.'),
    ('By a recipe', 'render.fold(stack, recipe=file). A recipe names every switch itself, and switches= is refused beside it.'),
    ('What it cannot', 'say that the picture is better: judge has the two masters read blind, and drawing(w, stack(master), sizes=True) says how strongly one '
     'draws. A switch that is not cleared marks the master, and every file made of it says so.'))
SWITCHES = (                                    # `python scripts/bench switches`: for whoever adds one to the engine or changes one
    'What a switch does, what it takes and what it still owes stands in one list. A test fails where the list and the engine part.',
    ('The page of one', 'its name: python scripts/bench STREHL_SITE_LIFT_DETAIL.'),
    ('The list', 'crates/strehl-cli/src/switches.toml. Its first lines say what each entry means. The evidence for a default stands in '
     'scripts/check-defaults.py.'),
    ('Its copy on the shelf', 'shelf/switches.toml, for a checkout without the engine, and shelf/index.txt, which has a line for each switch. '
     'Whoever changes the list makes both again, in the same commit: python scripts/shelf.py --switches crates/strehl-cli/src/switches.toml. '
     'Then python scripts/shelf.py --check says whether they agree.'),
    ('To try one', 'arms(w, {...}) at a kept place, for one that acts in the merge or after it. python scripts/bench render has a whole stack.'))
PYTHON = (                                      # `python scripts/bench python`: what to install
    'In the folder of the repository type the line below. It installs the versions of the list, and takes away other versions of the '
    'same packages. To leave your Python as it is, make one for the bench first, with python -m venv and the name of a new folder, and '
    'start both, this line and the bench, with the python that lies in it.',
    ('Why a start asks for all seven', 'every start loads four of them. pillow, scipy and fonttools are loaded only by some calls, such as compose, develop, peek and remake. The bench does not start without these three either: so you type one line, once, and no call stops for them in the middle of your work.'),
    ('Why no other Python', 'an older one cannot read the code or this tifffile, and for a newer one there is no built numpy or scipy of the list. Where several are installed, {start} scripts/bench starts one that fits.'),
    ('Another version of a package', 'the bench starts all the same. The list has the versions of one PC on which the tests pass, and nobody has tried others. '
     'If a call fails or a number differs, try the version of the list first.'),
    ('Another import', 'whoever imports one more package in scripts/, shelf/, studies/ or finishes/ gives it a line in the list. python scripts/test-bench-env.py fails until it has one.'),
    ('A TIFF packed with LZW or JPEG', 'it is read only where the package imagecodecs is here too. Nothing here imports it, so the list '
     'has it not. The refusal of tifffile names it.'),
    ('The rest', SETUP))
TAKEN = (                                       # `python scripts/bench taken`: for a lane that brings ways of asking
    'Whoever gives a call its ways of asking may take a question that led to another call. This names each such question and the line that '
    'took it, before a test fails. In the folder of the repository, on your branch: python scripts/asked.py taken',
    ('What it holds against each other', 'your tree, as its files stand now, and the commit where it left main. --tree names another tree, --against another '
     'commit or a folder with a whole tree. The questions are the kept ones of the tree before: PHRASES of scripts/test-help.py, the sets in '
     'experiments/agent-toolbox-build/find, and what the other test sets ask, in scripts/held-questions.txt.'),
    ('What it says', 'the figure before and after, which is how often the first name is right where the search voices no doubt. It holds nobody. Then LOST: each question that was '
     'answered rightly and no longer is, the name it had, the name it has, and the line of asked.txt, of same-words.txt or of a page that took it, with '
     'its number; and whether a narrower wording would have kept it. Then each answer that is sure and wrong now, or no longer sure and was right: how '
     'far the mere number of your lines moved it, and how far your own words did. Under that, what changed and lost nothing, what was nearly taken, and '
     'new lines that lie near a kept question of another call. A question that a test asks and that stands on no list is named as not looked at.'),
    ('How it ends', 'with 1 when a question is lost by your own words, when one of a test stands on no list, or when your own words moved a chance by a tenth or more and '
     'the answer is sure and wrong now, or a guess that was sure and right. With 0 when none is so: a question that is lost by the number of your lines alone ends with 0, and is named. With 2 when it could not look.'),
    ('What a 1 means', 'a list to work through. Each named answer is settled in one of three ways: the lane narrows its line; or its reader, not the lane, finds '
     'that the new call does answer, and adds it to the key; or the reader finds a tie, where no name moved by a hundredth. What is settled by none of these '
     'bars the merge. After the second and the third way the 1 stays, for the key is read from the tree before and a tie is still a loss: then it is the paper '
     'of the reader that settles the answer, with its name and the way, and not this tool. The figure need not be at least that of main: the floor of .82 in scripts/test-help.py stands under a search that is broken, and under no lane.'),
    ('How sure an answer is', 'the search holds each call for some chance. From one half on it names the first plainly, and is right about nine times in ten; under '
     'it, it says that it guesses, and is right about six times in ten. Every new call moves these chances a little, so an answer that lay at one '
     'half steps over it: that is told, and holds nobody.'),
    ('What to do then', 'say the line with words that are of your call alone, or leave it out. Do not move a number of asked.py, do not reword a kept question, and '
     'do not take one out.'),
    ('What it cannot', 'know a question that nobody kept: "None lost" is said of the kept ones alone. If main has gone on, merge it first; it says so. '
     'Where several lines take a question together it names the fewest that it found.'))
GATHERED = (                                    # `python scripts/bench gathered`: the questions of use
    'What you ask the bench in your own words is written down in the folder that BENCH_STORE names, one line a question, in asked-questions.txt: the date, '
    'the question, how sure the answer was, and the calls that it named. Nothing is sent anywhere.',
    ('What is left out', 'whatever looks like a path or like the name of a folder, before the line is written; what stands in quotes; and a word that '
     'the bench does not know, where it looks like a name. [...] stands there then. It takes out too much rather than too little.'),
    ('Where nothing is written', 'without BENCH_STORE, in a capture folder, in the folders of the desktop, in a repository. BENCH_ASKED_LOG=off switches it off. '
     'To take it back, delete the file.'),
    ('To read them', 'python scripts/asked.py gathered STORE, and more stores after it. It prints each question once, those that found nothing first.'),
    ('What it is for', 'a person reads them, says which call was right, and puts the question into PHRASES of scripts/test-help.py by hand. No program adds one.'))
STAYS = (                                       # on the page, and not in what the search reads: it was frozen when this was added
    'What stays', 'a name that is a plain word, as in "kestrel looks soft at the eye", and most names that begin a question: no rule can tell these '
    'from other words. Read the file before you give it to anybody.')
PYTHON_ASKED = ('python', 'install', 'requirements', 'requirements.txt', 'pip', 'packages', 'what do i need', 'what does it need', 'setup', 'set up',
                'which versions', 'imagecodecs')
RENDERS = ('from bench import render, stack',
           "r = render.fold('beetle', switches={'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'})",
           "S = stack(r['folder'] + '/master.tiff')")


def call(f):
    """Make `f` one of the calls: it has a page, and says what it takes when it is refused. One of a history (HISTORY, below)
    is not listed with the others: its file is loaded in the middle of a session, and the one screen is the same in all."""
    @functools.wraps(f)
    def checked(*given, **named):
        try:
            inspect.signature(f).bind(*given, **named)
        except TypeError as why:
            raise TypeError(_refusal(f, named, why)) from None
        return f(*given, **named)
    if f.__module__ != f'{__package__}.history':
        CALLS[f.__name__] = checked
    return checked


@call
def help(what=None, *, run=False):
    """Shows every call on one screen, the page of one, or the nearest to what you want.

    When: I do not know what there is, or what it is called.
    Changes: no picture. It writes your question, without paths, into the file asked-questions.txt in the folder of BENCH_STORE.
        One that finds nothing goes into help-found-nothing.txt too. To take that back, delete the file; BENCH_ASKED_LOG=off stops it.
    Group: Beside the calls
    Asked as: manual, man, documentation, instructions, how do I, list of calls, commands, what can I do
    Arguments:
        what (a call, its name, a sentence, 'tour', 'guards', 'queue', 'disk', 'render', 'switches', 'python', 'taken', 'gathered', or a thing in your hand): nothing
            gives the one screen; a sentence is a search; 'tour' runs every call on the made beetle; 'guards' says what
            cannot be taken back; 'queue' how to share a graphics card, 'disk' what may be
            deleted, 'render' how a whole stack is rendered under a switch, 'switches' where
            the engine's switches are listed, 'python' what to install, 'taken' which question your new ways of asking
            take from another call, 'gathered' what people asked; the name of a switch has its page; a window or a merge says what it holds.
        run (True or False): with a call, runs its example here and now.
    Example:
        help('this pit looks painted')
    Gives: text on the screen. For what is not of the bench, Python's own help answers.
    Costs: nothing; with run=True, or for the tour, what the example costs.
    Cannot: open a photograph's own history. The words of the design stand in
        docs/proposals/agent-toolbox-4/words.md.
    Near: made_stack
    """
    name = what if isinstance(what, str) else getattr(what, '__name__', '')
    if what is None:
        text = screen()
    elif isinstance(what, str) and what == 'tour':
        return _tour()
    elif isinstance(what, str) and what == 'guards':
        text = guards()
    elif isinstance(what, str) and what == 'queue':
        text = queue()
    elif isinstance(what, str) and what == 'disk':
        text = disk()
    elif isinstance(what, str) and what == 'render':
        text = whole_render()
    elif isinstance(what, str) and what == 'switches':
        text = _rows('THE SWITCHES OF THE ENGINE, AND WHO CHANGES THEIR LIST.', SWITCHES)
    elif isinstance(what, str) and what == 'taken':
        text = _rows('WHICH QUESTION A NEW WAY OF ASKING TAKES FROM ANOTHER CALL.', TAKEN)
    elif isinstance(what, str) and what == 'gathered':
        text = _rows('WHAT PEOPLE ASKED THE BENCH, FOR WHOEVER MENDS THE HELP.', (*GATHERED[:2], STAYS, *GATHERED[2:]))
    elif isinstance(what, str) and _of_python(what):
        text = python()
    elif isinstance(what, str) and name not in CALLS and _switches_in(what)[0]:
        found, rest = _switches_in(what)
        text = '\n\n'.join([*map(_switch_page, found), *([search(rest)] if len(_stems(rest)) > 1 else [])])
    elif name in CALLS and (isinstance(what, str) or what is CALLS[name]):
        if run:
            _show(name, run_example(name))
            return
        text = page(name)
    elif name in HISTORY and getattr(what, '__module__', '') == f'{__package__}.{HISTORY[name][0]}':
        text = _history_page(name)
    elif isinstance(what, str):
        text = (_history_page(what) if what in HISTORY else
                _planned_page(what) if what in _planned() else search(what))
    elif (what if isinstance(what, type) else type(what)).__module__.split('.')[0] == __package__:
        text = thing(what)
    else:
        return pydoc.help(what)
    _say(text)


# ---- the one screen ----------------------------------------------------------------------------

# Two picture lanes had read the screen and searched, and wrote by hand what these do: a bare name among twenty said nothing to them.
WEIGH = {'arms': '', 'price': 'what each costs', 'drawing': '', 'judge': '', 'fallen': '', 'nearer': '', 'new_edges': '',
         'sheet': '', 'noise_in': '', 'blind': '', 'texture': '', 'foreign': '', 'seam': '', 'finish': ''}
WHOLE = ('first_look', 'lies_on', 'mix', 'pieces', 'stripes')              # on whole renders
CLEAN = ('outline', 'crumbs', 'cover')                          # on a finished picture

SIGN = " Sign: stack(name, author='...')."


def screen():
    """Every call that runs, by group; under them the names of what does not run yet."""
    out = ['THE BENCH: open a photograph, look at true pixels, change its picture, merge a place again.',
           f'  {SHELL} fold                      the page of one call',
           f'  {SHELL} "a film over dark legs"   what to reach for, in your own words',
           f'  {SHELL} tour                      every call in turn, on a small made beetle',
           "  In a script: import sys; sys.path.insert(0, 'scripts'); from bench import *; help(fold), or help(your_thing)",
           *_ready()]
    if other := os.environ.get('BENCH_SCREEN'):     # two designs on trial, in screens.py. Who does not name one sees nothing of them
        from .screens import SCREENS
        if other in SCREENS:
            return '\n'.join([*out, *SCREENS[other](list(CALLS), list(_planned()), list(HISTORY), _wrap), _last()])
    for group in GROUPS[:-1]:                       # no empty lines before or between them: all calls must fit on one screen
        out += [group] if any(parts(n)['Group'] == group for n in CALLS) else []
        out += [f'  {n:<11} {parts(n)["For"]}' + (SIGN if n == 'stack' else '') for n in CALLS if parts(n)['Group'] == group]
    if _planned():
        kept = [n for n in _planned() if n in HISTORY]
        rest = [n for n in _planned() if n not in kept]
        out.append(f'Not built yet: {", ".join(rest)}. By hand: {SHELL} {(rest or kept)[0]}'
                   + (f'. With a history: {", ".join([*kept, "steps"])}' if kept else ''))
    more = [n for n in CALLS if parts(n)['Group'] == GROUPS[-1]]
    weigh = [f'{n} ({WEIGH[n]})' if WEIGH[n] else n for n in WEIGH if n in more]
    out += _wrap(f'More pages: merges, {", ".join(weigh)}; whole renders, {", ".join(n for n in WHOLE if n in more)}; '
                 f'drafts, {", ".join(n for n in CLEAN if n in more)}; '
                 f'{", ".join(n for n in more if n not in (*WEIGH, *WHOLE, *CLEAN))}, render (a whole stack under a switch), python (what to install), taken, gathered.'
                 + (' Unless you sign, undo does not know you.' if 'undo' in CALLS else ''), 110)
    if 'shelf' in CALLS and not (ROOT / 'shelf/index.txt').is_file():
        out.append('This copy lacks the folder shelf/, and shelf, use and put need it: git sparse-checkout add shelf')
    return '\n'.join([*out, _last()])


def _last():
    return ('What you do to a photograph can be taken back. ' if 'undo' in CALLS else
            'Undo is not built: write new files, never over old ones. ') + f'What nobody takes back: {SHELL} guards'


def guards():
    return '\n'.join(['Change what you like in a photograph, and do not ask first. Seven things cannot be undone:', '',
                      *(line for k, (name, text) in enumerate(GUARDS, 1)
                        for line in _wrap(f'{name}. {text}', 98, f'  {k}. ', '     ')),
                      '', *_wrap('The search leads here by words, and it does not know them all. It knows send, mail, share, post and publish. It does not know '
                                 'text, message, transfer or ship, or a thing put into a shared folder. That it does not name this page gives no leave.', 98),
                      '', f'Why, and what is marked: {DESIGN}, section 11.'])


def disk():
    return '\n'.join(['WHAT OF THE BENCH MAY BE DELETED. The bench itself deletes no sound window, no master of yours and no shot.', '',
                      *_wrap(DISK[0], 98), '',
                      *(line for head, body in DISK[1:] for line in _wrap(f'{head}: {body}', 98, '  - ', '    '))])


def whole_render():
    first, *rows = RENDER
    return '\n'.join(['HOW A WHOLE STACK IS RENDERED UNDER A SWITCH.', '', *_wrap(first, 98), '', *(f'      {line}' for line in RENDERS), '',
                      *(line for head, body in rows for line in _wrap(f'{head}: {body}', 98, '  - ', '    '))])


def _rows(head, page):
    return '\n'.join([head, '', *_wrap(page[0], 98), '', *(line for name, body in page[1:] for line in _wrap(f'{name}: {body}', 98, '  - ', '    '))])


def _of_python(words):
    """Whether somebody asks for the page on Python: one of its words, or the name of a package of the list, and nothing else."""
    from . import pins
    words, (_, *lists) = words.lower().strip(' ?.!'), pins.listed()
    return words in PYTHON_ASKED or any(words in (name.lower(), package.lower()) for part in lists for name, (package, _) in part.items())


def python():
    """What the bench needs of Python, and what of it is here."""
    from . import pins
    (oldest, newest, tried), *lists = pins.listed()
    out = ['WHAT TO INSTALL FOR THE BENCH, AND WHAT IS HERE.', '', *_wrap(PYTHON[0], 98), '', f'      {pins.pip("-r " + pins.TYPED)}', '',
           f'  Python {oldest[0]}.{oldest[1]} to {newest[0]}.{newest[1]}; the tests ran on {tried}. Here: {sys.version.split()[0]}, {sys.executable}']
    for head, part in zip(('The bench does not start without:', 'Only some other programs and tests want:'), lists):
        out.append(f'  {head}')
        for name, (package, version) in part.items():
            has = pins.here(name, package)
            out.append(f'    {package:<17} {version:<12} ' + ('not here' if has is None else 'here' if has == version else f'here: {has}'))
    return '\n'.join([*out, '', *(line for name, body in PYTHON[1:] for line in _wrap(f'{name}: {body.replace("{start}", pins.start(tried))}', 98, '  - ', '    '))])


# Two switches that refuse each other, as the program says when it is asked: neither one's own line in the register has it.
BESIDE = {'STREHL_PYRAMID_PITS': ' two-reads wants STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast beside it, and does not go together with '
                                 'STREHL_SITE_LIFT_DETAIL=whole or STREHL_SITE_LIFT=off.',
          'STREHL_SITE_LIFT_DETAIL': ' whole does not go together with STREHL_PYRAMID_PITS=two-reads or STREHL_SITE_LIFT=off.'}


def _switches():
    from . import closed
    return {k: v for k, v in closed._register().items() if k.startswith('STREHL_') and isinstance(v, dict) and 'stage' in v}


def _switch_page(name):
    """One switch of the engine, as the tree's own list has it."""
    from .arms import ALONE, ELSEWHERE, FINISHES, FOLDS
    about = _switches()[name]
    takes = [*about.get('values', ())] or [about.get('form', 'a text')]
    whole = 'render.fold shows it on a whole stack.'
    where = {'merge': f'It acts in the merge: arms(w, {{...}}) shows it at a kept place, and {whole}' if name in FOLDS else
             'It acts in the merge, but no kept window is folded under it. ' + (ELSEWHERE[name][1] if name in ELSEWHERE else
                                                                                 'So window(stack, switches={...}) fills a new one under it, or render.fold a whole stack') + '.',
             'before': 'It acts before the merge: window(stack, switches={...}) fills a place under it, or render.fold a whole stack.',
             'after': f'It acts after the merge: arms(w, {{...}}, finished=True) shows it at a kept place, and {whole}' if name in FINISHES else
             f'It acts where the restoration measures the lens: finish(w, w.recipe | {{...}}, alone=True) shows it, and {whole}' if name in ALONE else
             f'It acts after the merge, and no finished place of a kept window takes it: {whole}'}
    out = [f'{name}: a switch of the engine.', '', *_wrap(about.get('what', ''), 98), '', *_wrap(f'Takes: {", ".join(map(str, takes))}. '
           f'By default: {about.get("default", "not said")}. ' + ('' if about.get('rung') != 'not-cleared' else 'Not cleared: a picture made under it says so. ')
           + where.get('after' if name.startswith('STREHL_GLINT_LAYER') else about['stage'], 'It changes no pixel.') + BESIDE.get(name, ''), 98)]
    if about.get('owed'):
        out += _wrap(f'Owed: {"; ".join(about["owed"])}.', 98)
    return '\n'.join(out + ([f'Its record: {about["record"]}'] if about.get('record') else []))


def _switches_in(words):
    """The switches that a sentence names, in any letters, with STREHL_ or without; and what else it says."""
    known, found = _switches(), []
    for word in re.findall(r'\w+', words):
        name = next((n for n in (word.upper(), 'STREHL_' + word.upper()) if '_' in word and n in known), None)
        if name:
            found, words = [*found, name], words.replace(word, ' ', 1)
    return list(dict.fromkeys(found)), words


def _now():
    """Who waits and runs at this moment, where this PC has a lock folder."""
    from . import pace
    root = pace.locks()
    if root is None:
        return ['', 'NOW: BENCH_LOCKS is not set, so nobody can be listed here.', '']
    if not root.is_dir():
        return []
    return ['', 'NOW:', *(line for said in pace.standing(root) for line in _wrap(said, 98, '  - ', '    ')), '']


def queue():
    first, *rows = QUEUE
    return '\n'.join(['WHO WAITS FOR THE GRAPHICS CARD.', *_now(), *_wrap(first, 98), '',
                      *(line for head, body in rows for line in _wrap(f'{head}: {body}', 98, '  - ', '    ')), '',
                      *(f'      {line}' for line in HOLD), '', *_wrap(HELD, 98), '', *_wrap(LEFT[0], 98), '', *_wrap(LEFT[1], 98)])


def _ready():
    """What stands behind the calls here, or the two names that a first call needs, said together."""
    program, store = (os.environ.get(n) for n in ('BENCH_PROGRAM', 'BENCH_STORE'))
    own = os.environ.get('BENCH_SHELF')
    own = f'Your own shelf: {own}' if own else 'BENCH_SHELF names a folder for tools of your own: see put.'
    if program and store:
        return [f'The program that merges: {program}', f'Windows, pictures and notes are kept in {store}', own]
    lacks = ' and '.join(n for n, v in (('BENCH_PROGRAM', program), ('BENCH_STORE', store)) if not v)
    return _wrap(f'{SETUP} Missing here: {lacks}. {own}', 98)


def needs(program, store):
    """The program and the folder that a window needs. One refusal names all that is missing."""
    program, store = (pathlib.Path(given or os.environ.get(name) or 'none given') for given, name in
                      ((program, 'BENCH_PROGRAM'), (store, 'BENCH_STORE')))
    lacks = [text for there, text in (
        (program.is_file(), f'the program that merges ({program}): program=... or BENCH_PROGRAM'),
        (store.is_dir(), f'the folder for windows ({store}): store=... or BENCH_STORE')) if not there]
    if lacks:
        raise FileNotFoundError(f'Not there: {"; and ".join(lacks)}. {SETUP}')
    return program, store


REGISTER = 'crates/strehl-cli/src/switches.toml'


def which(said):
    """The engine's refusal of a switch, with the kind of the switch in front: it is unknown, it is settled when
    a window is filled, or it acts after the merge. Read from the engine's own register of switches."""
    from .arms import ELSEWHERE
    named = re.search(r'--set (\S+): a kept window cannot be folded under it. It (?:is unknown here|acts )', said)
    if not named or not (ROOT / REGISTER).is_file():
        return said
    name, known = named[1], tomllib.loads((ROOT / REGISTER).read_text(encoding='utf-8'))
    switch = known.get(name)
    if not switch or 'stage' not in switch:
        close = difflib.get_close_matches(name, [n for n in known if n.startswith('STREHL_')], 1, 0.75)
        kind = 'the engine has no such switch' + (f'. It has {close[0]}' if close else '')
    elif switch['stage'] == 'machine':
        kind = 'it changes no pixel, so there is nothing to compare'
    elif 'add --finish' in said:
        light = ', light=a' if 'Not beside --rule' in said else ''    # a is what the rule folded
        kind = (f"it acts after the merge. finish(w, w.recipe | {{'{name}': ...}}{light}) carries this place on to the finished "
                'picture under it' + (', with alone=True' if '--alone' in said else ''))
    elif switch['stage'] == 'after' or name.startswith('STREHL_GLINT_LAYER'):
        kind = (f'it acts after the merge, and no window holds that. Render the whole picture under it: {TONIGHT}, '
                f'the row of fold(S, ...)')
    elif name in ELSEWHERE:
        kind = f'it acts in the merge, but no kept window is folded under it. {ELSEWHERE[name][1]}'
    else:
        kind = (f"it is settled before a window is kept. Fill a new one, window(..., switches={{'{name}': ...}}), and "
                'fold that')
    what = f' ({switch["what"].rstrip(".")})' if switch and 'what' in switch else ''
    return f'{name}{what}: {kind}.\n{said}'


# ---- the page of a call ------------------------------------------------------------------------

def parts(name):
    """The parts of a call's docstring, `For` being its first sentence."""
    text = inspect.cleandoc(CALLS[name].__doc__ or '')
    cut = re.split(rf'^({"|".join(PARTS)}):[ \t]*', text, flags=re.M)
    out = {'For': ' '.join(cut[0].split())}
    for part, body in zip(cut[1::2], cut[2::2]):
        out[part] = (textwrap.dedent(body).strip('\n') if part == 'Example' else inspect.cleandoc(body)).strip()
    return out


def listed(text):
    """`name (what): sentence` lines, going on over more deeply set lines: {name: (what, sentence)}."""
    out, last = {}, None
    for line in textwrap.dedent('\n' + text).strip('\n').splitlines():
        new = re.match(r'([\w, ]+?)(?: \((.*?)\))?: (.*)', line)
        if new and not line.startswith(' '):
            last = [new[2] or '', new[3]]                   # one for all the names of the line, whose sentence goes on
            out |= dict.fromkeys(new[1].split(', '), last)
        elif last:
            last[1] += ' ' + line.strip()
    return {k: tuple(v) for k, v in out.items()}


def page(name):
    """A call's page of eight lines: when to reach for it, what it changes, what it takes, an example, what
    it gives, what it costs, what it cannot do, and what is near."""
    p, out = parts(name), [f'{name}{inspect.signature(CALLS[name])}', '']

    def row(head, body):
        for k, one in enumerate(re.split(r'(?:^|\n)- ', body.strip()) if body.strip().startswith('- ') else [body]):
            if one.strip() or not body.strip():
                out.extend(_wrap(one, 98, f'  {head:<9}', ' ' * 11))
                head = ''

    def takes(arg, body):
        out.extend(_wrap(body, 98, f'    {arg:<14} ', ' ' * 19) if len(arg) < 15 else
                   [f'    {arg}', *_wrap(body, 98, ' ' * 19, ' ' * 19)])

    row('When', f'"{p.get("When", "")}" {p.get("For", "")}')
    row('Changes', p.get('Changes', ''))
    row('Takes', '')
    named = inspect.signature(CALLS[name]).parameters
    for arg, (what, sentence) in listed(p.get('Arguments', '')).items():
        default = named[arg].default if arg in named else None
        stands = '' if default in (None, inspect.Parameter.empty) else f' {default!r} if you say nothing.'
        takes(arg, f'{what}: {sentence}{stands}')
    row('Example', f'it runs as it stands: {SHELL} run {name}')
    out.extend('    ' + line for line in p.get('Example', '').splitlines())
    made = _ran(name)
    if made and made.get('picture'):
        out.append(f'    # its picture: {made["picture"]}')
    row('Gives', p.get('Gives', ''))
    row('Costs', p.get('Costs', ''))
    out += _wrap(_seconds(made), 98, ' ' * 11, ' ' * 11)
    row('Cannot', p.get('Cannot', ''))
    until = {}
    for arg, (_, sentence) in listed(p.get('Not yet', '')).items():
        until.setdefault(sentence, []).append(arg + '=')
    if until:
        out.append(' ' * 11 + 'Arguments of the design that are not built, and what to do until then:')
    for sentence, args in until.items():
        takes(', '.join(args), sentence)
    row('Near', ', '.join(n for n in re.findall(r'\w+', p.get('Near', '')) if n in CALLS))
    return '\n'.join(out)


def _wrap(text, wide, first='', rest=''):
    """One paragraph as lines, no word cut."""
    return textwrap.wrap(' '.join(text.split()), wide, initial_indent=first, subsequent_indent=rest,
                         break_on_hyphens=False, break_long_words=False) or [first.rstrip()]


def _refusal(f, named, why):
    """What a call says when it cannot take what it was given."""
    name, takes = f.__name__, inspect.signature(f).parameters
    p = parts(name) if name in CALLS else {}
    not_yet, said = listed(p.get('Not yet', '')), []
    for word in (w for w in named if w not in takes):
        if word in not_yet:
            said.append(f'{name} has no {word}= yet. Until it has: {not_yet[word][1]}')
            continue
        close = difflib.get_close_matches(word, takes, 1) or [
            a for a, (what, line) in listed(p.get('Arguments', '')).items()
            if re.search(rf'\b{re.escape(word)}\b', f'{what} {line}')][:1]
        said.append(f'{name} has no {word}=.' + (f' It has {close[0]}=.' if close else
                                                 f' It takes {", ".join(takes)}.'))
    return ' '.join(said or [f'{name}: {why}.']) + f' Its page: help({name}), or {SHELL} {name}'


# ---- what is not built -------------------------------------------------------------------------

def _planned():
    from .planned import PLANNED
    return {p.name: p for p in PLANNED if p.name not in CALLS}


def _planned_page(name):
    p = _planned()[name]
    return '\n'.join([f'{name}: NOT BUILT. Step {p.step} of the design builds it.', *_wrap(p.sentence, 98), '',
                      *_by_hand(name), '',
                      f'What it will take: {DESIGN}, section 4; agent-toolbox-4/words.md beside it.'])


def _by_hand(name):
    """How a call that is not built goes by hand."""
    p, out = _planned()[name], [f'{name} needs a photograph whose history is kept. Without one, by hand, it goes so:'
                                if name in HISTORY else f'{name} is not built, and by hand it goes so:']
    rows = _tonight(p.tonight)
    for row in (*p.hand, *rows) or ['nobody has written that down yet.']:
        out += _wrap(row, 98, '  - ', '    ')
    if re.search(r'\b[DK]/', ' '.join(rows)):
        out += _wrap(_shorts(), 98, '  ', '  ')
    return out + (_wrap(f'From {TONIGHT}. Read its four traps first.', 98, '  ') if rows else [])


# Calls for a photograph whose history is kept. That is off for everybody else, so the one screen does not name
# them. name: (its file here, what people type who do not know the call)
HISTORY = {
    'undo': ('history', 'take back, revert, reverse, go back, restore, wrong step, mistake, drop a try, redo, bring back, agent did '
                        'yesterday, nothing of mine, undo a step, take off the layer'),
    'steps': ('history', 'steps, step by step, each step, how it was made, before and after, what did each step change, '
                         'what does this step do, show the edits one by one, as sheets, separation, without this step, take over'),
    'keep': ('history', 'save, name, version, snapshot, bookmark, protect, hold, lock, leave alone, do not touch, forbid, limit, '
                        'come back to this, hold this place, hold a place, nobody may touch'),
    'marks_of': ('history', 'marks, marked, what was done to the light, declared, honest, drawn or real, is it real, debts, owed, not '
                            'timed, what does it owe, disclose, credit line, label a picture, caption'),
    'layer': ('history', 'effect, own light, own array, deeper, darker skin, mirrors, metal, shiny, pale, burnt, highlights, '
                         'glow, background, dodge, burn, brush, even light, only this part, blend, mask, layer, own code, own function, '
                         'two lights mixed, mix two captures, crossed polariser, second pass'),
    'merged_again': ('history', 'merged again, merged the photograph again, merge again in its place, rendered again, new '
                                'master, the history is refused, not the file that this history was written for')}


def _of_history(name):
    """Such a call without loading its file, which would put more calls on the screen: its first line, its text."""
    file = pathlib.Path(__file__).with_name(HISTORY[name][0] + '.py')
    tree = ast.parse(file.read_text(encoding='utf-8'))
    f = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    return f'{name}({ast.unparse(f.args)})', ast.get_docstring(f)


def _history_page(name):
    head, text = _of_history(name)
    first, _, rest = text.partition('\n\n')
    return '\n'.join([*_wrap(head, 98, '', ' ' * (len(name) + 1)), '', *_wrap(first, 98), *(['', rest] if rest else []), '',
                      *_wrap(f'For a photograph whose history is kept: from bench.{HISTORY[name][0]} import {name}. S is what '
                             'stack(...) opened.', 98), *(['', *_by_hand(name)] if name in _planned() else [])])


DESIGN = 'docs/proposals/2026-12-agent-toolbox-4.md'
TONIGHT = 'docs/proposals/agent-toolbox-4/tonight.md'


def _text(file):
    try:
        return (ROOT / 'docs/proposals/agent-toolbox-4' / file).read_text(encoding='utf-8')
    except OSError:
        return ''


def _shorts():
    """What the letters D and K stand for in those rows, in the page's own words."""
    return ' '.join(re.findall(r'`[DK]`\s+is\s+`.*?`', _text('tonight.md'), re.S))


def _table(file, heading):
    """The rows of the first table under a heading of a page of the design; none without the page."""
    body = _text(file).partition(f'\n## {heading}\n')[2].partition('\n## ')[0]
    plain = lambda cell: re.sub(r'\[(.*?)\]\(.*?\)', r'\1', cell).replace('*', '').strip()
    rows = [[plain(c) for c in line.strip('|').split(' | ')] for line in body.splitlines()
            if line.startswith('|') and not line.startswith('| ---')]
    return rows[1:]


def _tonight(keys):
    """What to type until a call is built: the rows of the design's own page for that."""
    return [f'{row[0]}: {row[1]}' for key in keys for row in _table('tonight.md', 'The calls')
            if row[0].startswith(key)]


# ---- the search --------------------------------------------------------------------------------

IDLE = set('a an and any are as at be been but by can could did do does ever for from get had has have he her '
           'here him his how i in into is it its just know like make me my need of off on one only or other our '
           'please put she should so some something that the through their them then there these they thing this to too up '
           'us use used want was way we were what when where which who why will with would you your before after bit'
           .split())


def _stems(text):
    """The words of a sentence without their endings."""
    out = []
    for word in re.findall(r"[a-z0-9]+", text.lower().replace("'s", '')):
        if word in IDLE or len(word) < 2:
            continue
        for end in ('ings', 'ing', 'edly', 'ed', 'ies', 'es', 's', 'ly', 'e', 'y'):
            if word.endswith(end) and len(word) - len(end) >= 3:
                word = word[:-len(end)]
                break
        out.append(word[:-1] if len(word) > 3 and word[-1] == word[-2] else word)
    return out


def _cards():
    """Everything that can be found: (kind, name, sentence, the words that count much, those that
    count little)."""
    for name in CALLS:
        p = parts(name)
        yield ('a call', name, p['For'], ', '.join(p.get(k, '') for k in ('When', 'Asked as', 'For')),
               ' '.join(p.get(k, '') for k in ('Changes', 'Arguments', 'Gives', 'Cannot', 'Not yet')))
    yield ('what cannot be taken back', 'guards', 'Seven things that you ask for first, or never do.',
           'delete old shots clear out throw away free disk space compact publish post upload send mail online lamp '
           'plug camera default install overwrite', ' '.join(t for _, t in GUARDS))
    yield ('a page', 'disk', 'What of the bench may be deleted, and what never.',
           'disk is full, filling up, free space, delete files, clean up, tidy, which files may go, how many gigabytes, room',
           ' '.join([DISK[0], *(' '.join(r) for r in DISK[1:])]))
    yield ('a page', 'queue', 'Who waits for the graphics card, and how a program of yours takes a turn: render.held.',
           'wait my turn, one turn for a test program, my own program on the card, a build and the card, queue for builds, ticket, share the card, graphics card, gpu, hold, held, other agents, busy, out of memory, whole job, fill, who runs now',
           ' '.join([QUEUE[0], *(' '.join(r) for r in QUEUE[1:]), HELD, *LEFT]))
    yield ('a page', 'render', 'How a whole stack is rendered under a switch: render.fold.',
           'render a whole stack, whole render, render the whole picture, render with a switch, render under another recipe, whole stack with a '
           'switch, merge the whole stack, new master, make a master, stack again as a whole',
           ' '.join([RENDER[0], *(' '.join(r) for r in RENDER[1:])]))
    yield ('a page', 'switches', 'The list of the engine\'s switches, and what else to mend when one is added.',
           'add a switch, new switch, a switch was added, register of switches, list of switches, engine switches, change a switch, switch of the engine',
           ' '.join([SWITCHES[0], *(' '.join(r) for r in SWITCHES[1:])]))
    yield ('a page', 'python', 'What to install for the bench: Python and its packages, and which of them are here.',
           'python version, version of python, which python, install packages, install the requirements, pip install, what do I need, missing package, no module named, '
           'ModuleNotFoundError, ImportError, import fails, set up the bench, setup, dependencies, virtual environment, venv, numpy, opencv, cv2, tifffile, pillow, scipy', '')
    yield ('a page', 'taken', 'Which kept question your new ways of asking take from another call, and which line did it.',
           'which question did my new words take, a question is lost since my new call, the figure of the search fell, before I hand back a new call, '
           'my ways of asking steal from another call, check my lines in asked.txt', ' '.join([TAKEN[0], *(' '.join(r) for r in TAKEN[1:])]))
    yield ('a page', 'gathered', 'What people asked the bench in their own words, and where that is written down.',
           'what did people ask, questions from use, is my question written down, switch off the log of my questions, which questions found nothing',
           ' '.join([GATHERED[0], *(' '.join(r) for r in GATHERED[1:])]))
    for p in _planned().values():
        if p.name in HISTORY:                       # its card is below; by hand is how it goes without a history
            continue
        yield 'not built yet', p.name, p.sentence, f'{p.asked}, {p.sentence}', ''
    for name, (_, asked) in HISTORY.items():
        first = ' '.join(_of_history(name)[1].partition('.')[0].split()) + '.'
        yield 'for a photograph with a history', name, first, f'{asked}, {first}', ''
    for row in _table('words.md', 'Words with one meaning'):
        yield 'word', row[0], row[1], '', ''


def _shelf(words):
    """What the shelf's own search says to these words, line by line, and whether a tool shares two of them, which
    is what a call must do too; nothing where this copy has no shelf."""
    if not (ROOT / 'shelf/index.txt').is_file():
        return [], False
    try:
        shelf = importlib.import_module(f'{__package__}.shelf').shelf
    except ImportError:
        return [], False
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        got = shelf(words)
    return out.getvalue().splitlines() if got else [], any(len(e.shared) > (len(_stems(words)) > 1) for e in got)


BY_HAND = ("By hand, on a picture: look(your_function, at=(x, y)) shows what code of yours makes of a place, field(S, 'master') hands "
           'you its light as an array, and window(...) every shot of a place. put keeps what you wrote for the next animal.')


@functools.lru_cache(maxsize=2)
def _ready_to_ask(cards):
    from .asked import Asked
    return Asked(cards)


def _study_even_so(words, asker):
    """The nearest study whose own card has two of the question's words, one of which stands in no way of asking for what is outside. Such a
    word is what the reading as outside cannot account for. Small words do not count."""
    from .asked import STILL, words as spelt
    if not (ROOT / 'shelf/index.txt').is_file():
        return None
    asked = set(spelt(words)) - STILL
    outside = {w for name, way in asker.ways if name.startswith('- ') for w in spelt(way)}
    if not asked - outside:
        return None
    try:
        near = importlib.import_module(f'{__package__}.shelf').shelf_search(words, kind='study')
    except ImportError:
        return None
    for e in near:
        both = asked & set(spelt(f"{e.card.get('answers', '')} {e.card.get('shows', '')}"))
        if len(both) > 1 and both - outside:
            return e
    return None


def search(words):
    """The nearest calls, tools and words of the bench, by how people ask: asked.py weighs them. Where nothing lies near enough, or
    the question is about what the bench does not do, the answer says so, and how it goes by hand. Such an answer is written down.
    Where the first call is a guess, it says that too, and names the next as its equals."""
    from . import gathered
    from .asked import named, read
    every = list(_cards())
    cards = {name: (kind, sentence, said, little) for kind, name, sentence, said, little in every if kind != 'word'}
    asker = _ready_to_ask(tuple((name, f'{sentence}, {said}', little) for name, (_, sentence, said, little) in cards.items()))
    found = asker.ask(words)
    how, about, calls = read(found)
    best = named(how, calls)
    fits, outside = how in ('sure', 'doubt'), how == 'outside'
    gathered.note(words, how, [name for _, name in best[:3]])
    before = best and best[0][1] == 'guards' and getattr(found, 'act', '')
    tools, a_tool = _shelf(words)
    if not fits:
        out = _wrap((f'No call fits "{words}", but a tool or a study of the shelf comes near, below. ' if a_tool and not outside else
                     f'Nothing here fits "{words}", as far as its words go. ') + (asker.says[about] if outside else BY_HAND) +
                    f' {gathered.found_nothing(words)} {SHELL} shows every call on one screen.', 98)
        out += ['', 'If it is about a photograph after all, the nearest, and none is certain:' if outside else 'Nearest, and none is certain:'] if best else []
    elif before:
        out = [*_wrap(f'Read guards before you {before}: it says what cannot be taken back, and whom to ask. Nearest to "{words}":', 98), '']
    elif how == 'doubt':
        out = _wrap(f'Nearest to "{words}", but this is a guess: where no call stands out, as here, the first name is wrong nearly every other '
                    'time. Read these as equals:', 98) + ['']
    else:
        out = [f'Nearest to "{words}":', '']
    for _, name in best:
        out += _wrap(f'{name} ({cards[name][0]}): {cards[name][1]}', 98, '  ', '      ')
    if how == 'doubt' and about:
        out += ['', *_wrap(f'Or it is none of them. {asker.says[about]}', 98)]
    if outside and (study := _study_even_so(words, asker)):
        out += ['', *_wrap(f'If it is a kind of picture that you want, a study of the shelf has these words: {study.name}, '
                           f"{study.card['answers'].rstrip('.')}. shelf('{study.name}') says more.", 98)]
    typed = set(_stems(words))
    meant = [(name, sentence) for kind, name, sentence, *_ in every if kind == 'word' and typed & set(_stems(name))]
    if meant:
        out += ['', 'Words:']
        for name, sentence in meant:
            out += _wrap(f'{name}: {sentence}', 98, '  ', '      ')
    if tools and not a_tool and not outside:
        out += ['', "None of the nearest tools on the shelf shares two of these words. shelf('...') shows them, and yours too."]
    elif tools and not outside:
        out += ['', 'On the shelf of shared tools:']
        for line in tools:
            out += _wrap(line, 98, '  ', '      ')
    if fits:                                    # by hand: the first, and another that lies as near
        for score, name in best[:3]:
            if name in _planned() and score >= best[0][0] * 0.75:
                out += ['', *_by_hand(name)]
    if best:
        out += ['', 'A whole page: ' + ', '.join(f'{SHELL} {name}' for _, name in best[:3])]
    return '\n'.join(out)


# ---- a thing in the hand -----------------------------------------------------------------------

def thing(it):
    """What a window, a merge or the made stack holds, and which calls take it."""
    kind = it if isinstance(it, type) else type(it)
    named = getattr(kind, '_called', kind.__name__.lower().strip('_'))
    out = [f'A{"n" * (named[0] in "aeiou")} {named}.',
           *_wrap(kind.__doc__ or 'It has no page.', 98)]
    for name, member in inspect.getmembers(kind):
        if name[0] != '_' and member.__doc__ and (isinstance(member, property) or inspect.isfunction(member)):
            call_ = '' if isinstance(member, property) else str(inspect.signature(member)).replace('self, ', '')
            out += _wrap(member.__doc__, 98, f'  .{name}{call_}  ', '      ')
    takes = [n for n in CALLS if any(named in re.findall(r'\w+', what.lower()) for what, _ in listed(parts(n)['Arguments']).values())]
    return '\n'.join(out + ['', 'Calls that take it: ' + (', '.join(takes) or 'none that is built') + '.'])


# ---- examples that run -------------------------------------------------------------------------

def run_example(name):
    """Run a call's example as it stands and hand back what its last line gave."""
    import bench
    tree = ast.parse(parts(name)['Example'])
    *body, last = tree.body
    if not isinstance(last, ast.Expr):
        raise ValueError(f'the example of {name} must end with one expression: the thing it made')
    names = {n: getattr(bench, n) for n in bench.__all__}
    found = 'window(' in parts(name)['Example'] and any(_home().glob('made-*/store/asked/*.json'))
    own, shelf = os.environ.get('BENCH_SHELF'), _home() / 'shelf-of-the-examples'
    shutil.rmtree(shelf, ignore_errors=True)
    shelf.mkdir()
    os.environ['BENCH_SHELF'] = str(shelf)                      # an example puts nothing on a person's shelf
    try:
        started = time.perf_counter()
        exec(compile(ast.Module(body, []), f'<example of {name}>', 'exec'), names)
        gave = eval(compile(ast.Expression(last.value), f'<example of {name}>', 'eval'), names)
        spent = time.perf_counter() - started
    finally:
        os.environ.pop('BENCH_SHELF')
        if own is not None:
            os.environ['BENCH_SHELF'] = own
    before, picture = _ran(name) or {}, _draw(gave, name)
    run = {'key': _key(name), 'first': before.get('first', None if found else round(spent, 1)), 'last': round(spent, 1), 'picture': picture}
    from .closed import alone
    from .photograph import write
    with alone(_home() / 'help-runs.json'):                     # another program may have run an example meanwhile
        write(_home() / 'help-runs.json', _runs() | {name: run})
    return gave


def _home(tell=True):
    from .closed import home
    return home(tell)


def _runs():
    try:
        return json.loads((_home(tell=False) / 'help-runs.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def _key(name):
    """A run counts for this example, this source and this program only."""
    p = pathlib.Path(os.environ.get('BENCH_PROGRAM') or 'none')
    stamp = f'{p} {p.stat().st_size} {p.stat().st_mtime_ns}' if p.is_file() else 'none'
    text = parts(name)['Example'] + inspect.getsource(sys.modules[CALLS[name].__module__]) + stamp
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _ran(name):
    run = _runs().get(name)
    return run if run and run['key'] == _key(name) else None


def _seconds(run):
    if not run:
        return 'Not timed: its example has not run on this PC.'
    first = f'{run["first"]:g} s at first' if run['first'] is not None else 'its window was kept already,'
    return (f'Time: on the made stack here, {first} and {run["last"]:g} s the last time, beside whatever else ran. '
            'A real stack of four shots a plane has some 400 times the pixels.')


def _draw(it, name):
    """An array [i, j, 3] as a PNG on disk: square root of the light, the brightest hundredth burnt."""
    it = getattr(it, 'light', it)
    if not (isinstance(it, np.ndarray) and it.ndim == 3 and it.shape[2] == 3):
        return None
    a = np.nan_to_num(it.astype(float))
    if a.dtype.kind == 'f':
        a = np.sqrt(np.clip(a / max(float(np.percentile(a, 99)), 1e-9), 0, 1)) * 255
    a = a.astype(np.uint8)
    chunk = lambda kind, data: (struct.pack('>I', len(data)) + kind + data
                                + struct.pack('>I', zlib.crc32(kind + data)))
    rows = b''.join(b'\0' + row.tobytes() for row in a)
    out = _home() / 'pictures' / f'{name}.png'
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', a.shape[1], a.shape[0], 8, 2, 0, 0, 0))
                    + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))
    return str(out)


def _show(name, gave):
    shape = f', {" x ".join(map(str, gave.shape))}' if isinstance(gave, np.ndarray) else ''
    _say(f'{name} ran. ' + ('' if gave is None else f'Its example gave a {type(gave).__name__}{shape}. ')
         + (f'Its picture: {_ran(name)["picture"]}' if _ran(name)['picture'] else ''))


def _tour():
    """Every call that runs, in the order of a day's work, on the made stack."""
    _say('THE TOUR: each stop is one call, on a small beetle that a program drew.\n'
         + '\n'.join(_ready()))
    order = ('made_stack', 'stack', 'renders', 'look', 'lost', 'window', 'fold', 'develop', 'layer', 'retouch',
             'compose', 'undo', 'keep', 'offer', 'ask', 'asks', 'peek', 'shelf', 'use', 'put')
    stops = [n for n in order if n in CALLS] + [n for n in CALLS if n not in (*order, 'help')]
    for k, name in enumerate(stops, 1):
        _say(f'\n{k}. {name}. {parts(name)["For"]}\n' + textwrap.indent(parts(name)['Example'], '    '))
        try:
            _show(name, run_example(name))
        except (FileNotFoundError, ValueError) as why:
            _say(f'It did not run: {why}')
    _say(f'\nGo on from any stop: {SHELL} {stops[-1]} is a page.')


# ---- is a page whole? --------------------------------------------------------------------------

def faults(name):
    """What is wrong with a call's page, without running anything: a list of sentences."""
    p, takes = parts(name), inspect.signature(CALLS[name]).parameters
    out = [f'{name}: no {part}' for part in ('For', *PARTS) if part != 'Not yet' and not p.get(part)]
    if p.get('Group') and p['Group'] not in GROUPS:
        out.append(f'{name}: no group is called {p["Group"]}')
    if p.get('Changes', '').startswith('- ') != p.get('Costs', '').startswith('- '):
        out.append(f'{name}: Changes and Costs do not both say two things')
    out += [f'{name}: Not yet sends to {n}, which is not built' for n in _planned()
            if re.search(rf'\b{n}\(', p.get('Not yet', ''))]
    if len(p['For']) > 90:
        out.append(f'{name}: its sentence has {len(p["For"])} characters and does not fit the screen')
    told = listed(p.get('Arguments', ''))
    out += [f'{name}: argument {a} is not on its page' for a in takes if a not in told]
    out += [f'{name}: its page has an argument {a} that the code lacks' for a in told if a not in takes]
    out += [f'{name}: {a} stands under Not yet and is built' for a in listed(p.get('Not yet', '')) if a in takes]
    out += [f'{name}: Near names {n}, which is no call' for n in re.findall(r'\w+', p.get('Near', ''))
            if n not in CALLS and n not in _planned() and not hasattr(sys.modules[__package__], n)]
    try:
        tree = ast.parse(p.get('Example', ''))
    except SyntaxError as why:
        return out + [f'{name}: its example does not read: {why}']
    used = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in CALLS]
    if name not in [n.func.id for n in used]:
        out.append(f'{name}: its example does not call it')
    for n in used:
        given = [None] * len(n.args), {k.arg: None for k in n.keywords if k.arg}
        try:
            inspect.signature(CALLS[n.func.id]).bind(*given[0], **given[1])
        except TypeError as why:
            out.append(f'{name}: its example calls {n.func.id} wrongly: {why}')
    return out


def _say(text):
    """Print, whatever letters the window can show."""
    code = getattr(sys.stdout, 'encoding', None) or 'utf-8'
    builtins.print(text.encode(code, 'replace').decode(code), flush=True)
