"""Names of places and people. The books themselves are written in library.py and tales.py."""
import textwrap

DWARF_A = "Khaz Kar Dur Bal Thor Grim Brun Zar Nor Gund Mor Azan Kibil Barak Kheled Ung".split()
DWARF_B = "dum ak-Gor modan -Zigil grund heim -Morn ulduum garth -Baraz karak bizar -Nala thrond".split()
MAN_A = "Ael Cor Vel Osr Tar Mir Hal Bel Ser Lor Ith Eld Car Syl Ves Aur".split()
MAN_B = "anthor ildan andria enor oth amere issar undel adorn imar avel osse evarn ethil".split()
KEEP_A = "Raven Storm Winter Thorn Iron Grey Wolf Ember Falcon Hollow Black Ash Frost Oath Crow Stag".split()
KEEP_B = "hold keep watch spire crag mere gate fall crest moor helm ward".split()
FIRST_D = "Thrain Durgin Balrik Orla Hild Fundin Borri Dagna Gorm Sigrun Nali Brokk Eitri Vigdis".split()
FIRST_M = "Aldric Maren Tobin Isolde Corvin Elspeth Rowan Ysolt Garrick Linnea Osric Tamsin Edric Wrenna".split()
PIT_N = ["the Maw", "the Long Descent", "the Throat of the World", "the Well of Echoes", "the Sunken Stair",
         "the Drowned Sun", "the Hollow Deep", "the Penitents' Stair", "the Devourer", "the Nine Hundred Steps"]
EPITHET = ["the Stubborn", "Ironhand", "the Quiet", "Goldseeker", "the Twice-Crowned", "Stonebrow", "the Unlucky",
           "Lampbearer", "Deepdelver", "the Last", "Oathkeeper", "the Fair"]
TREES = ["the Elder Root", "the Mother of Forests", "the Green Pillar", "Old Greatbough", "the Sky-Holder", "the First Tree", "the Thousand Winters"]
PEAK = ["Gate", "Bastion", "Stair", "Halls", "Rampart", "Bulwark"]
SUN = "Itzam Chaka Tzul Xoqal Kuhul Yaxha Balam Ixmal Tikan Quetla Zotz Nakbe".split()
KIND_NAME = {"city": "the city of {}", "hold": "the dwarf-hold of {}", "ruins": "the fallen city of {}", "sky": "the sky-city of {}", "carved": "the mountain-city of {}",
             "pyramid": "the pyramid of {}", "nether": "the burning city of {}"}


def site_name(rng, kind, used):
    for _ in range(200):
        if kind == "hold":
            n = rng.pick(DWARF_A) + rng.pick(DWARF_B)
        elif kind in ("city", "ruins", "sky", "carved"):
            n = rng.pick(MAN_A) + rng.pick(MAN_B)
        elif kind == "nether":
            n = rng.pick("Cinder Ember Brim Scorch Soot Char Gloam Slag Pyre Smoulder".split()) + rng.pick("gate maw hold wick reach throne hearth fall mouth".split())
        elif kind == "fortress":
            n = rng.pick(KEEP_A) + rng.pick(["fang", "peak", "horn", "crest", "tor"]) + " " + rng.pick(PEAK)
        elif kind == "pyramid":
            n = rng.pick(SUN)
        elif kind == "tree":
            n = rng.pick(TREES)
        elif kind == "hut":
            n = rng.pick(FIRST_M) + "'s " + rng.pick(["Hut", "Rest", "Hearth", "Solitude"])
        elif kind == "cave":                                    # a person's name means a hermit lives there
            n = rng.pick(FIRST_M) + "'s " + rng.pick(["Hollow", "Cave", "Burrow", "Nook"]) if rng.ch(.4) else \
                "the " + rng.pick(KEEP_A) + " " + rng.pick(["Diggings", "Warren", "Caves", "Grotto", "Dens"])
        elif kind == "bones":
            n = "the Bones of " + rng.pick(["Old Mawgrim", "Vhaeldrath", "the Sleeper", "Ushgorond", "Skarn", "the Last Wyrm"])
        elif kind == "lighthouse":
            n = rng.pick(KEEP_A) + " Light"
        elif kind == "eyrie":
            n = rng.pick(KEEP_A) + " " + rng.pick(["Eyrie", "Beacon", "Lookout", "Pinnacle"])
        elif kind == "castle":
            n = rng.pick(KEEP_A) + rng.pick(KEEP_B)
        elif kind == "strip":
            n = "the " + rng.pick(KEEP_A) + " " + rng.pick(["Cut", "Workings", "Strike", "Lode"])
        elif kind == "pit":
            n = rng.pick(PIT_N)
        else:
            n = rng.pick(KEEP_A) + " " + rng.pick(["Stones", "Shrine", "Marker", "Rest", "Tower"])
        if n not in used:
            break
    else:
        n += " " + rng.pick(["Minor", "Reborn", "Secunda"])
    used.add(n)
    return n


def person(rng, kind="city"):
    return rng.pick(FIRST_D if kind == "hold" else FIRST_M) + " " + rng.pick(EPITHET)


def bearing(a, b):
    dx, dz = b.x - a.x, b.z - a.z
    ns = "north" if dz < 0 else "south"
    ew = "west" if dx < 0 else "east"
    if abs(dx) > 2.4 * abs(dz):
        return ew
    if abs(dz) > 2.4 * abs(dx):
        return ns
    return ns + "-" + ew


def page_lines(text, width=19):
    """Lines a book page needs, estimated on the wide side. A page shows 14 and hides the rest."""
    return sum(max(1, len(textwrap.wrap(t, width))) for t in text.split("\n"))


def _split(text, most=13):
    """Break text into pages that fit, at line ends if possible, else between sentences or words."""
    if page_lines(text) <= most:
        return [text]
    cuts = [i for i, ch in enumerate(text) if ch in " \n" and page_lines(text[:i].rstrip()) <= most]
    late = [i for i in cuts if i > cuts[-1] * .45]
    at = next((c[-1] for c in ([i for i in late if text[i] == "\n"], [i for i in late if text[i - 1] in ".!?'"], cuts) if c))
    return [text[:at].rstrip()] + _split(text[at:].lstrip(), most)
