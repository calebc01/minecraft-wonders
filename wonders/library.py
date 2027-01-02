"""Decides what every book in the world says, once everything is built.

Generators only leave blank books behind. This pass gives each great site exactly one book about itself: who has it now, or why the
people left. It fills some of the rest with tales, ordinary days and hermits' notes. Every book stands alone: none mentions another
place. No story is used twice in a world. Where nobody knows what happened, every book was left by explorers.
"""
import json
import re
from . import annals, marvels, lives, lore, mysteries, nbt
from .tales import TALES
from .voxel import Rng
from .world import STATES, Canvas

MARK = "wonders_book"
TALES_PER_SITE = 2

# What is hidden at the site itself. Generators name one of these by its key.
SECRETS = {
    "ziggurat": ["The stepped temple is hollow. We sealed the queen inside and told no one.", "Knock on the stepped temple, low down. Then ask yourself why it sounds like a drum.",
                 "The queen was never found. She was never looked for in the one place with no door.", "Whoever laid the last stone of the stepped temple laid it from the outside. I have always hoped so."],
    "keep": ["Under the keep lie the cells, and past the cells, what my grandfather would not speak of.", "The cook sent down eleven suppers every night. We had nine prisoners.",
             "The keep has a floor that is not on the plans. You go down to it.", "Past the last cell the wall is newer than the rest.", "He counted his gold at night, and he always carried the lamp downstairs, never up."],
    "mine": ["The lowest mine is not the bottom. Follow the stair to where the floor is fire; the paymaster kept his chest across it.", "We were paid on Fridays, from a chest too hot to touch. Work it out.",
             "When the ladders end, keep going. The paymaster did, and he was not a brave man.", "Go down until your boots smoke. That is where they kept the wages.", "No thief ever robbed the paymaster. They all stopped at the fire."],
    "dug": ["The great shovel stopped where it stopped for a reason. Look at what it was facing.", "On the lowest bench there's a hole in the wall that no drill made. We put a rope across it. It seemed polite.",
            "The last thing we dug up at {name} is still down there. We dug it up, looked at it, and went home.", "Follow the rails until they end, and then follow the draft.", "The foreman's strongbox went into the last hole with him. Only the noise came out."],
    "cellar": ["Where the earth has slid into the cellars, dig. We buried what we could not carry.", "The houses are gone, but I know my own cellar when I stand on it. So will you, if you dig.",
               "Mother said to leave the chest and run, and then she threw earth over it. She was always practical.", "Soft ground inside square walls. That's all the map you need here.", "Half the cellars fell in. It was the better half."],
    "root": ["It drinks from something under the roots. Go down as well as up.", "Everybody climbs. Hardly anyone thinks to look underneath.", "The oldest door in it is the one below the ground.",
             "Put your ear to the lowest root. It's hollow, and it hums."],
    "tomb": ["In the hall of tombs a shaft of pale light falls on the last lord of {name}.", "The last lord of {name} was afraid of the dark. Look for the grave with a light on.", "We buried them in rows, and one of them with rather more than the others.",
             "Follow the pale light to the lord who lies beneath it. He won't mind. He hardly ever does."],
    "throne": ["The king kept his dearest things beneath the throne itself. Go around behind it, and stoop.", "Everyone bows to the front of a throne. Try the back.", "He never once stood up while there were guests. I dusted that throne. I know why.",
               "A king sits on what he loves best. Look under him."],
    "plates": ["Count the stones that are a little too clean. Gravel overhead means gravel on your head. And the first chest in the tomb is not the one you want.", "Throw something down the passage before you walk it. Not your lunch. I regret the lunch.",
               "Nobody dusts a tomb. If a stone is clean, something has been moving it.", "The first chest you come to down there is a joke. The priests thought that it was very funny.", "Step where the skeletons aren't."],
    "star": ["Dig into the fallen star. It is not all stone. I heard it ring.", "The star is still down there at the bottom of the hole. It has gone cold on the outside.", "The smith put his hammer to the star and it rang like a bell. He wouldn't sell what he found.",
             "They said to leave the thing in the crater alone. So naturally I've looked. It has a middle."],
    "oubliette": ["The great stair doesn't stop at the cells, or at the crypts. The jailer never spoke of the last landing.", "We put our worst prisoners at the bottom. Then we found that we needed somewhere to put the thing at the bottom.",
                  "Count the steps from the tower to the black water. I made it to nine hundred before something else began to count along.", "There's a round room under everything, with a moat. Ask yourself which way a moat like that is facing.",
                  "The treasury was moved below the crypts, on the grounds that no sane person would go there. The treasurer went. He proved the point."],
    "wings": ["Our wings are kept on the small cloud, the one we never bridged. We trusted no one who could only walk.", "There's one cloud with no bridge to it. Ask yourself what we'd keep where nobody could stroll.",
              "I left my wings on the far cloud, the lonely one. They're patched, but they held me.", "Count the clouds, then count the bridges. You'll come out one short."],
    "altar": ["Behind the great altar a stair goes down to where we keep our dead. Not all of them lie still.", "The choir used to hear singing from below. They took it as a compliment. Look behind the altar.", "There are more of us under the great church than there ever were in it.",
              "The priest went behind the altar to fetch the wine, and it always took him an hour."],
    "screen": ["At the far end of the great hall, past the last pillar, a round stair goes down to the dead. The lamps on it are always out by the ninth step.",
               "Visitors admire the ceiling. That's what the ceiling is for. The way down to the tombs is in the floor.", "They built the great hall over the old stair on purpose. A crowd is quieter than a lock.",
               "I swept the great hall for thirty years. Dust falls down. In the far corner, by the stairs, it used to come up."],
    "hatch": ["Some houses have a hatch in the floor. The old families never trusted the front door.", "Lift the rug. Failing that, look where a rug would have been.", "The rich went to visit one another in the rain, and arrived dry. Think about that. Then look at the floor.",
              "My neighbor's house had no back door, and I never once saw him leave by the front."],
}
HERMIT = [
    "Day 1,204. Nobody came. Good.", "The carrots are up. The rabbits know it too.", "I came here to be left alone, and the owls have not got the message.",
    "Mended the roof. Sat under it. A fine day's work.", "I used to be a duke. I'm much better at turnips.", "Talked to the kettle today. It has a point.",
    "I have named the spider. This was a mistake. Now I can't move the broom.", "The fox and I have an understanding. He understands it better than I do.",
    "I had a visitor in the spring. We agreed about everything. I was glad when he left.", "Forgot my own birthday. Remembered it a week later and had some soup.",
    "It rained for a month. I have carved nineteen spoons. I own one bowl.", "I've taken up whistling. The birds have asked me to stop.",
    "Tried to grow a melon. Grew a friend for the pig instead. He won't let me cut it.", "My beard has reached the third button. I have only three buttons. I'm not sure what happens next.",
    "I left the city because of the noise. The frogs here are worse, but they mean it.", "Lost at chess again. I play both sides. I'm fairly sure that I cheat.",
    "I have written one good sentence in ten years, and this isn't it.", "Someone keeps leaving flowers on my step. I've begun leaving them back.",
]
SIGNOFF = [
    "Stranger: eat what you like. Shut the door after you.", "If I am out, the stew is not poisoned. Probably.", "Take the food. Leave the bed.",
    "Back soon. Or not. Water the beans.", "Wipe your feet. I shall know.", "You may borrow the axe. I've counted the axes.",
    "If the bed's still warm, I'm hiding behind the woodpile. Please go away.", "Help yourself to the potatoes. Do not help yourself to the chair.",
    "Do sit down. Then do get up again, and be on your way.", "Whatever the goat has told you, it isn't true.",
    "The third floorboard creaks. That's all right. It's meant to.", "Close the lid, or the mice will write to me about it.",
    "Wipe the spoon when you've done with it.",
    "The door sticks. Lift it, then push.",
    "If it's raining, you can stay. If it's stopped, you can't.",
    "Don't sit on the left side of the bed. It isn't attached.",
    "There's honey on the top shelf. I was going to say there isn't.",
    "Put a log on before you go. Not the good log.",
    "The bucket is for the roof. Leave it where it is.",
    "I've gone to see about the noise.",
    "Take a carrot. Take two, they're small.",
    "If the kettle's missing, I've got it with me.",
    "Please don't tidy. I know where it all is.",
    "Mind your head on the way in. I ought to have put this on the outside.",
    "The blue cup is mine. The other cup is for company. There's no company.",
    "You can have the soup. I made it on Tuesday. I don't know what today is.",
    "Gone to check the snares. Back by dark, or a bit after.",
    "If a badger comes in, he's allowed.",
    "Leave the window open a crack, for the bird.",
    "I don't need anything, thank you for asking.",
]
NOTES = ["{who}'s Notes", "{who}'s Almanac", "Property of {who}", "{who}: Private", "Not Yours. {who}'s.", "{who} Alone", "The Wisdom of {who}", "{who}'s Good Days", "{who}, Undisturbed",
         "What {who} Did Today", "{who} and the Beans", "A Quiet Year, by {who}", "{who}'s Bad Mood", "Thoughts of {who}", "{who} Is Not In", "{who} vs. the Rabbits", "Leave Me Be, by {who}", "{who}'s Weather Book"]
HERMIT_AS = ["the Hermit", "the Quiet", "Who Walked Away", "of No Town", "at Home", "the Unbothered", "of the Turnips"]


class Deck:
    """Draws without repeats. An *endless* deck reshuffles once every card is used."""

    def __init__(self, rng, used, name, cards, endless=False):
        self.rng, self.used, self.name, self.endless = rng, used, name, endless
        self.all, self.left = {str(k): c for k, c in enumerate(cards)}, []
        self.left = [k for k in rng.shuffled(self.all) if f"{name}{k}" not in used]

    def draw(self, ok=lambda c: True):
        for again in range(2):
            for k in self.left:
                if ok(self.all[k]):
                    self.left.remove(k)
                    self.used.add(self.name + k)
                    return self.all[k]
            if not self.endless:
                return None
            self.left += self.rng.shuffled(k for k in self.all if k not in self.left)


def state(s):
    """Who has the place now: villagers, illagers, "vanished" where nobody does and it is a mystery, or None for a plain ruin."""
    return getattr(s, "folk", None) or ("vanished" if getattr(s, "mystery", False) else None)


def _caps(t):
    """Site names such as 'the Maw' need a capital when they open a sentence."""
    return re.sub(r"(^|[.!?:]['\"]?\s+|\n)(the|of) ", lambda m: m[1] + m[2].capitalize() + " ", t)


class Scribe:
    def __init__(self, rng, sites, dv, used):
        self.rng, self.dv, self.sites = rng, dv, sites
        self.major = [s for s in sites if s.major]
        self.people = set()
        deck = lambda n, c, e=False: Deck(rng, used, n, c, e)
        self.left = {k: deck("left-" + k, v, True) for k, v in annals.WHY_LEFT.items()}
        self.own = {(k, c): deck(f"own-{k}-{c}", v, True) for k, d in annals.OWN.items() for c, v in d.items()}
        self.titles = {"left": deck("t-left", annals.LEFT_TITLES, True), "found": deck("t-found", annals.FOUND_TITLES, True), "own": deck("t-own", annals.OWN_TITLES, True)}
        self.seen = {k: deck("seen-" + k, v) for k, v in annals.SEEN.items()}
        self.notebook, self.day = deck("field", annals.NOTES), deck("day", annals.DAYS)
        self.live = {(w, k): deck(f"{w}-{k}-", v, w not in ("day", "part")) for w, d in (("open", lives.OPEN), ("now", lives.NOW), ("day", lives.DAY), ("part", lives.PARTING), ("title", lives.TITLES)) for k, v in d.items()}
        for w, v in (("open", mysteries.OPEN), ("now", mysteries.NOW), ("part", mysteries.PARTING), ("title", mysteries.TITLES)):
            self.live[w, "vanished"] = deck(f"{w}-vanished-", v, True)
        self.riddle, self.odd = deck("riddle", mysteries.GREAT), deck("odd", mysteries.SMALL)
        self.witch, self.gone, self.witchy = deck("witch", lives.WITCH), deck("gone", lives.GONE), deck("wtitle", lives.WITCH_TITLES, True)
        self.secret = {k: deck("secret-" + k, v) for k, v in SECRETS.items()}
        self.tales = Deck(rng, used, "tale:", [])
        self.tales.all = {t[0]: t for t in TALES + lives.TALES}
        self.tales.left = [k for k in rng.shuffled(self.tales.all) if "tale:" + k not in used]
        self.note, self.signoff = deck("note", HERMIT), deck("bye", SIGNOFF)
        self.notes = deck("notes", NOTES, True)

    def full(self, s):
        return lore.KIND_NAME.get(s.kind, "{}").format(s.name)

    def item(self, title, author, pages):
        pages = [p for q in pages for p in lore._split(_caps(q))]
        pg = [{"raw": nbt.s(p if self.dv >= 4325 else json.dumps(p))} for p in pages]
        return {"id": nbt.s("minecraft:written_book"), "count": nbt.i(1), "components": nbt.d({
            "minecraft:written_book_content": nbt.c(title=nbt.c(raw=nbt.s(title[:32])), author=nbt.s(author), pages=nbt.lst(nbt.COMPOUND, pg))})}

    def account(self, s, secret):
        """The one book about the place itself: who lives there now, or what became of those who did."""
        r, folk = self.rng, state(s)
        for _ in range(40):
            who = lore.person(r, s.kind)
            if who not in self.people: break
        self.people.add(who)
        f = dict(name=s.name, full=self.full(s), who=who)
        cause = getattr(s, "cause", None) or "unknown"
        later = not folk and cause == "unknown"                              # written by somebody who only came to look
        if folk:
            pages = [self.live["open", folk].draw() + "\n\n" + self.live["now", folk].draw()]
            day = self.live["day", folk].draw() if ("day", folk) in self.live else None
            if day: pages.append(day)               # with none left, better no entry than one seen before
            titles = self.live["title", folk]
        elif s.kind in annals.OWN and cause != "star":
            pages = list((self.own.get((s.kind, cause)) or self.own.get((s.kind, "any"))).draw())
            titles = self.titles["own" if (s.kind, "any") in self.own else "found" if later else "left"]
        else:
            pages = list((self.left[cause].draw(lambda q: q[0] is None or s.kind in q[0]) or self.left["unknown"].draw())[1])
            titles = self.titles["found" if later else "left"]
        told = None
        if secret: told = (self.seen[secret] if later and secret in self.seen else self.secret[secret]).draw()
        if told: pages.append(told)
        bye = self.live["part", folk].draw() if folk else None
        if bye: pages.append(f"{bye}\n\n- {who}")
        else: pages[-1] += f"\n\n- {who}"
        short = re.sub("^the ", "", s.name)
        t = titles.draw(lambda t: len(t.format(name=short)) <= 32)
        s.book = (t.format(name=short) if t else short)[:32]
        return self.item(s.book, who, [p.format(**f) for p in pages])

    def marvel(self, s):
        """The only book that will ever be found at one of the one-of-a-kind sights."""
        return self.item(*marvels.CATALOGUE[s.piece].book)

    def mystery(self, s):
        """What was left behind in a place that is empty and should not be: three accounts of a great one, one of a small."""
        if s.major:
            t = self.riddle.draw(lambda t: t[0] and s.kind in t[0]) or self.riddle.draw(lambda t: not t[0])
            books = t[1] if t else []
        else:
            t = self.odd.draw(lambda t: t[2] and s.kind in t[2]) or self.odd.draw(lambda t: not t[2])
            books = [(t[0], t[1], t[3])] if t else []
        return [self.item(a.format(here=s.name), b.format(here=s.name), [p.format(here=s.name) for p in ps]) for a, b, ps in books]

    def tale(self, s):
        host = getattr(s, "near", None) or s
        fits = lambda t: not t[2] or kind in t[2] or s.kind in t[2] or "@" + str(getattr(host, "folk", None)) in t[2]
        kind = "small" if s.kind in ("eyrie", "cave", "monument") else s.kind
        if not state(host) and getattr(host, "cause", None) == "unknown":      # no one who lived here left a word
            t = self.notebook.draw()
            return t and self.item(t[0], t[1], list(t[2]))
        t = None
        if self.rng.ch(.7):                                                    # mostly, people wrote about their day
            folk = "@" + str(getattr(host, "folk", None))
            t = (self.day.draw(lambda t: t[2] and folk in t[2]) if self.rng.ch(.5) else None) or self.day.draw(lambda t: t[2] and fits(t)) or self.day.draw(fits)
        t = t or self.tales.draw(lambda t: t[2] and fits(t)) or self.tales.draw(fits) or self.day.draw(fits)
        return t and self.item(t[0], t[1], [p.format(here=s.name) for p in t[3]])

    def hermit(self, s):
        folk = getattr(s, "folk", None)
        if s.kind == "hut" and folk == "illagers":
            a = self.witch.draw()
            return a and self.item(self.witchy.draw(), "a Lady of Parts", [a])
        a = self.note.draw() if folk else self.gone.draw() or self.note.draw()
        if not a: return None
        first = s.name.split("'")[0]
        who = f"{first} {self.rng.pick(HERMIT_AS)}"
        bye = self.signoff.draw()
        return self.item(self.notes.draw().format(who=first), who, [a, f"{bye}\n\n- {who}"] if bye else [f"{a}\n\n- {who}"])


def _blanks(world):
    """Every blank book that survived the build: (site number, chunk entry, index in Items or None)."""
    for c in (world.chunks[k] for k in sorted(world.dirty)):
        for e in nbt.get(c, "block_entities", default=(0, []))[1]:
            if "Book" in e and MARK in e["Book"][1]:
                yield e["Book"][1][MARK][1], e, None
            elif "Items" in e:
                for it in e["Items"][1][1]:
                    if MARK in it: yield it[MARK][1], e, it


def _in_chest(world, s):
    """No lectern survived: use the site's chest nearest its entrance. A treasure chest if there is one, else an ordinary one."""
    x0, z0, x1, z1 = s.box[0], s.box[1], s.box[-2], s.box[-1]
    best = None
    for k in sorted(world.dirty):
        if not (x0 >> 4 <= k[0] <= x1 >> 4 and z0 >> 4 <= k[1] <= z1 >> 4): continue
        for e in nbt.get(world.chunks[k], "block_entities", default=(0, []))[1]:
            if e["id"][1] != "minecraft:chest" or not (x0 <= e["x"][1] <= x1 and z0 <= e["z"][1] <= z1): continue
            fixed = "Items" in e and len(e["Items"][1][1]) < 27
            if not fixed and "LootTable" not in e: continue
            q = (not fixed, sum(abs(e[a][1] - p) for a, p in zip("xyz", s.entrance)))
            if best is None or q < best[0]: best = q, e
    return best and best[1]


def bind(world, seed, entries, sites, used):
    """entries: [(site, ctx)] by number. Returns the books written per entry; adds what was used to *used*."""
    rng = Rng([seed, 77])
    scribe = Scribe(rng, sites, world.dv, used)
    slots, count, empty = {}, [0] * len(entries), []
    for n, e, it in _blanks(world):
        slots.setdefault(n, []).append((e, it))

    def put(n, slot, book):
        e, it = slot
        if it is None: e["Book"] = nbt.d(book)
        else:
            it.pop(MARK); it.update(book)
        count[n] += 1

    def discard(slot):
        e, it = slot
        if it is None: empty.append(tuple(e[a][1] for a in "xyz"))
        else: e["Items"][1][1].remove(it)

    for n, (s, ctx) in enumerate(entries):
        mine = slots.get(n, [])
        if s.major:
            at = lambda q: (q[1] is not None, sum(abs(q[0][a][1] - p) for a, p in zip("xyz", s.entrance)))
            mine.sort(key=at)
            b = s.box                                                 # an aqueduct's far end is no place for the only book about a city
            home = [q for q in mine if b[0] <= q[0]["x"][1] <= b[-2] and b[1] <= q[0]["z"][1] <= b[-1]]
            if home:
                mine.remove(home[0]); put(n, home[0], scribe.account(s, ctx.secret))
            else:
                e = _in_chest(world, s)
                if e is None:
                    world.log(f"  Note: no place for a book about {s.name}")
                else:
                    if "LootTable" in e:
                        e.pop("LootTable"); e.pop("LootTableSeed", None)
                        e["Items"] = nbt.lst(nbt.COMPOUND, [{"Slot": nbt.b(k), "id": nbt.s("minecraft:" + i), "count": nbt.i(q)} for k, i, q in ((4, "torch", 9), (11, "bread", 4), (15, "gold_ingot", 3))])
                    have = {i["Slot"][1] for i in e["Items"][1][1]}
                    e["Items"][1][1].append({"Slot": nbt.b(min(set(range(27)) - have)), **scribe.account(s, ctx.secret)})
                    count[n] += 1
        if getattr(s, "mystery", False) and not (s.kind == "hut" and scribe.gone.left):    # a hermit leaves a note instead
            for book in scribe.mystery(s) if mine else []:
                if not mine: world.log(f"  Note: part of the mystery of {s.name} has no place to lie"); break
                put(n, mine.pop(0), book)
        if s.kind == "marvel":
            lect = [q for q in mine if q[1] is None] or mine
            if lect: mine.remove(lect[0]); put(n, lect[0], scribe.marvel(s))
            for q in mine: discard(q)
            mine = []
        slots[n] = rng.shuffled(mine)
    # Tales are dealt round by round, so a small stock is shared out between sites.
    order = rng.shuffled(range(len(entries)))
    for turn in range(TALES_PER_SITE):
        for n in order:
            s = entries[n][0]
            if not slots[n] or (turn and not s.major): continue
            book = scribe.hermit(s) if s.kind == "hut" or (s.kind == "cave" and "'s " in s.name) else scribe.tale(s)
            if book: put(n, slots[n].pop(), book)
    for q in slots.values():
        for slot in q: discard(slot)
    groups = {}
    for x, y, z in empty: groups.setdefault((x >> 4, z >> 4), []).append((x, y, z))
    for (cx, cz), ps in groups.items():                          # lecterns left without a book stand empty
        c = Canvas(world, rng, cx * 16, cz * 16, cx * 16 + 15, cz * 16 + 15)
        for x, y, z in ps:
            name, props = STATES[c.get(x, y, z)]
            c.set(x, y, z, f"lectern[facing={dict(props)['facing']},has_book=false]")
        c.commit()
    return count
