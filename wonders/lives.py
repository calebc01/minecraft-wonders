"""What the books say where somebody lives: villagers who have made a home of a place, or raiders who have taken one.

library.py holds the words for places that stand empty. Decks here are keyed by who is there now.
{name}, {full} and {who} as in library.OPENINGS; {to}, {way}, {far} and {at} as in library.ROADS.
"""

# The first page of a clue book: who is writing, then how things stand.
OPEN = {
    "villagers": [
        "Welcome to {name}! Wipe your feet. If you have come about the goat, it is not our goat.",
        "Being the town book of {name}, kept by {who}, because nobody else would.",
        "People ask whether {name} is haunted. Only on washdays.",
        "Minutes of the {name} council.\n\nPresent: all.\nAwake: most.",
        "We found {name} empty, with the doors open, and the kettles still on their hooks. It seemed rude not to put one on.",
        "My mother carried me into {name} in a turnip basket. I have been told that I was the lighter of the two loads.",
        "To whoever comes after us in {name}: the third stair is loose. We have left it so. It is how we know who's a stranger.",
        "Census of {name}, done properly this time.\n\nPeople: enough.\nCats: too many.\nGhosts: declined to answer.",
        "I, {who}, do write this at the well of {name}, where the light is good and the gossip is better.",
        "Rules of {name}:\n\n1. Bar the door at dusk.\n2. Share the soup.\n3. There is no third rule. We couldn't agree.",
        "They told us in the lowlands that nobody could live in {name}. We've got nineteen kinds of jam.",
        "The first winter in {name} we burned the furniture. The second, we made furniture. That's all the history you need.",
        "This is a proud day for {name}. We have mended the roof, and we know now where the rain was going.",
        "I came to {name} for a night, to get out of the wet. That was thirty-one years ago. It is still wet.",
        "Every lamp in {name} has a name. Mine is Gerald. If you see that Gerald is out, please knock.",
        "Notice!\n\nThe {name} harvest supper is on the usual day, in the usual place, with the usual argument.",
        "My son asked me who built {name}. I said giants. It was easier than saying that they were people like us, and that they left.",
        "Schoolbook of {name}. If found, return to {who}. If found by Etta, put it back, Etta.",
        "A stranger said {name} was a ruin with washing hung on it. I said thank you.",
        "The old folk of {name} left us their walls, their well and their debts. We have kept up with the first two.",
    ],
    "illagers": [
        "PROPERTY OF THE GARRISON AT {name}.\n\nIf you can read this you are the wrong sort.",
        "I am kept in the small cell at {name}. They let me have paper because they think it's for eating.",
        "Roll call at {name}. Forty answered. I've got thirty-nine. We are not discussing it.",
        "I sold turnips in {name} until the spring. Now I hide under the floor of my own shop, and I listen to them sell each other my turnips.",
        "Orders for {name}:\n\nHold the gate. Watch the road. Whoever is feeding the beast from the table, stop it.",
        "They did not take {name} by storm. They knocked. We were always so polite.",
        "I kept the ledgers of {name} for the old lord. The new ones can't count, so they have kept me. I am adding very slowly.",
        "To the next prisoner in {name}: the loose brick is the ninth from the left. You're welcome.",
        "The captain says that {name} is ours now. It's cold, it leaks, and it's looking at me.",
        "I was a spy in {name} for a month. They promoted me twice. I have had to leave before I was made captain.",
        "Dear Mother. I am well. We've captured {name}. It is mostly stairs.",
        "I watched {name} from the ridge for nine days. Here is all that I learned, and I'll thank you to learn it at the same distance.",
        "They have painted over the names on the gate of {name}. They spelled the new ones wrong.",
        "If the bell of {name} rings once, it's supper. If it rings twice, they have seen you.",
        "Complaints to the captain at {name} go in the box. The box goes in the fire. The fire is very good, I will say that.",
        "My grandmother was born in {name}. I went back for her chair. There was one of them sitting in it, with his boots off.",
        "Tactical report upon {name}, by {who}, who would like it noted that running away was the tactic.",
        "They sing at night in {name}. I'd expected it to be frightening. It is about a duck.",
    ],
}
NOW = {
    "villagers": [
        "It took nine of us, one summer, and more torches than I like to think about. Then one morning somebody laughed, and it was ours.",
        "We keep to the lit streets. What's below was here first, and we leave it alone, and so far it has done us the same kindness.",
        "The masons say another ten years and you will never know it fell. I shall know. I've carried most of it.",
        "We mended the road before we mended our own roofs. A place with no road isn't a town. It's only a secret.",
        "There was bad blood over the well for a while. Then there was a wedding. There's still bad blood, but it is all one family's now.",
        "Trade is slow. We make good rope, fair cheese, and a kind of beer that travelers describe as 'brave.'",
        "The young ones want to leave, and see the world. We tell them it's out there. We point. They've been as far as the bridge.",
        "Nobody here is anybody much. I've come to think that's why it works.",
        "The iron fellow came with the place. He doesn't say much. He gave my daughter a flower, and she has not stopped talking about it since.",
        "We've had raiders twice. The first time we hid. The second time Marta was in the middle of baking, and she was not in the mood.",
        "Each family has taken one ruined house, and one grave with nobody left to tend it. That was the bargain that we made with the place.",
        "At noon we ring the bell. There isn't any need to. It's only so that we can hear that we're all still here.",
        "The first baby was born in the old guardroom. She's six. She has asked when the rest of the guard is coming.",
        "We drew lots for the big house and an old man won it. He said it echoed. He sleeps in the shed, and rents it to swallows.",
        "It used to be that you could hear the wind go right through. Now it has to go around, like anybody else.",
        "We don't lock up. If you need it badly enough to take it, sit down and tell us about it, and have some soup.",
    ],
    "illagers": [
        "They came in the mist with black banners. By noon they had the walls. By supper they were quarreling over the good beds.",
        "They mend nothing. When a roof falls in, they move one room along. I believe they'll run out of rooms before I run out of patience.",
        "There is one in robes that even the others won't sit near. He claps his hands, and the floor grows teeth.",
        "They've a beast in the yard the size of a hay cart. It has a saddle. I have seen what's left of the last man who asked why.",
        "One of them I have seen in four places at once. I've stopped trying to work out which one to throw things at.",
        "The old woman in the corner does their potions. She tastes them first. She has been three different colors since Monday.",
        "We thought that they wanted gold. They wanted us to be somewhere else. We ought to have asked.",
        "They keep their prisoners behind iron. A door like that has a button. I mention it only because you've got hands.",
        "They take the bridges' stones to build their fires round. That is why you got your feet wet.",
        "They have a captain, and the captain has a list. It's alphabetical. My name is Zebulon, and I've never been so glad of it.",
        "The axes come first and the arrows after. If you see neither, look behind you.",
        "They're afraid of something as well. They bar the cellar from this side.",
        "I counted twenty bows upon the wall. I counted them again as I ran, and then it seemed like more.",
        "They laugh a great deal, for people with nothing to laugh about. They do it all at once, and they stop all at once.",
        "They had a truce with us for a week. On the eighth day they explained to us what they'd thought the word meant.",
    ],
}
# Sends the reader on to a place where somebody lives.
ROADS = {
    "villagers": [
        "If you want a hot supper, go {way}. {far} paces will bring you to {to}. Say that you're a friend of mine. They'll feed you anyway.\n\n{at}",
        "My cousin has moved to {to}, {way} of here. She writes that the air is thin and that the neighbors are not.\n\n{at}",
        "They have lit the lamps again at {to}. On a clear night it's one more star, low down, to the {way}.\n\n{at}",
        "We send our cheese {way}, to {to}, and they send us back candles. Neither of us has ever said who's getting the better of it.\n\n{at}",
        "A road is only as good as who's at the end of it. At the end of ours is {to}, {far} paces {way}, and they've swept it.\n\n{at}",
        "If you are tired of ruins, go to {to}. There are people in it. They'll want to know what you've seen, and you must lie a little.\n\n{at}",
        "I owe a man at {to} for a hat. If you are going {way}, tell him that it blew off, and I'd like another.\n\n{at}",
        "The peddler's round goes here, then {way} to {to}, then home. He says they drive a hard bargain, but they throw in a bun.\n\n{at}",
        "When my knees were good I'd walk to {to} for the dancing. {far} paces there. It always felt like more coming back.\n\n{at}",
        "They're looking for a blacksmith at {to}. They're looking for a doctor too, since the last blacksmith.\n\n{at}",
        "Somebody at {to} is teaching the children to read. I'm sending this book on when I have finished with it. Go {way}.\n\n{at}",
        "You can tell you are getting near {to} when the road stops trying to kill you.\n\nIt's {way}, {far} paces.\n\n{at}",
    ],
    "illagers": [
        "Do not go {way}. {to} is {far} paces off, and it's theirs now.\n\nI'm writing down where, so you can be certain to miss it.\n\n{at}",
        "They took my brother to {to}. I'm too old to go and get him. You don't look too old.\n\n{at}",
        "Black banners over {to}. I saw them from the ridge, looking {way}, and I have not had the fire lit since.\n\n{at}",
        "Everything they've stolen between here and the sea is at {to}. I'm not suggesting anything. I am only telling you where it is.\n\n{at}",
        "WANTED, by the folk of three valleys: whoever will go {way} to {to}, and make them stop.\n\n{at}",
        "You'll know that you are near {to} by the road. They let it go to pieces, and then they watch the pieces.\n\n{at}",
        "A man with an arrow in his hat told me about {to}. {far} paces, {way}. He'd run the whole of it.\n\n{at}",
        "They march out of {to} at the new moon, and they come back heavier. It's {way} of here, and I sleep with my boots on.\n\n{at}",
        "I was a cook at {to} until they came. I left by the kitchen drain. I left a pie, too, and that is what I'm angry about.\n\n{at}",
        "From a dead raider's coat: a button, a biscuit, and a map to {to}.\n\n{at}\n\nThe biscuit was good.",
        "If a gray man asks you the way to {to}, he's lost. Send him anywhere else. If he asks you the way to here, run.\n\n{at}",
        "Two went {way} to parley at {to}. Their horses came home. The horses won't talk about it either.\n\n{at}",
    ],
}
# Said of that other place. Raiders get a second set for the strongholds that are truly dangerous.
WHY = {
    "villagers": [
        "Bring something to trade. They've no use for gold, but they'd do a great deal for coal and string.", "Ask for the elder. The elder has a thing or two put by that you won't find in any shop.",
        "Be kind to the iron one. He takes things to heart.", "They'll sell you bread. They'll give you advice. The bread is worth having.",
        "It isn't rich, but it's lit, and you'll sleep.", "Stay up on the lit streets, and leave the cellars to whatever's in them.",
        "They've children there, and a bell, and a bean patch. You've no idea how rare that is. Or perhaps you have.", "Mind your manners there, and mind the cats.",
        "They'll tell you the place is perfectly safe. They mean the top half.", "It was as dead as this, once. I like to think about that.",
        "Somebody there will try to sell you a carrot for an emerald. Haggle. They enjoy it.", "They leave a lamp in the window for travelers. Nobody remembers who asked them to.",
        "There's a bed for anyone who asks, and a list of chores for anyone who stays.", "They'll want your news. Bring some, even if you have to make it up.",
        "If the bell rings, get indoors with everyone else, and ask your questions afterward.", "Don't take vegetables from the garden. They know every one of them by name.",
    ],
    "illagers": [
        "A few bows and a lot of shouting. A steady hand could turn them out.", "They're lazier than they look. The back way is hardly ever watched.", "Not many of them, they say. But then, it's they who say it.",
        "They post one man on watch, and he's asleep by moonrise.", "If there's somebody in the cell, deal with the guards first. They don't like to see a door opened.", "It's only a small nest. Small nests still sting.",
    ],
    "strong": [
        "Don't go there alone. Don't go there on a whim. Make a will, and go there with friends.", "They have everything that's cruel under one roof: axes, spells, and a beast with a saddle on. Their treasury is worth it. Few have been able to say so.",
        "The worst of them all are there, and they've kept the best of everything for themselves.", "An army broke itself on it. If you must go, eat first, and carry a shield, and don't stand where he's pointing.",
        "Whoever holds it can call things out of the air. Kill the one in robes. Then kill whichever of the other ones is real.", "I'd need nine good men and a tenth to carry the milk. I'm told that milk helps.",
    ],
}
PARTING = {
    "villagers": [
        "Must stop. The bread's done.", "Come back when the plums are ripe.", "Leave the gate as you found it. It took us a month to hang.", "If you're staying, there's a spare blanket. If you're not, take it with you.",
        "The kettle's on. It is always on. We've lost the knack of turning it off.", "Whoever borrowed my good shears, I know that it's you, and I know that you'll read this.", "Written by lamplight. Think of it! Lamplight!",
        "That's enough of that. There are beans to pick.", "Next page: recipes. (Someone has torn out the recipes. It was Etta.)", "All well here. I never thought that I'd get to write those words down.",
        "Mind how you go. We'd like you to come back.", "The children have asked me to add that there is a very good frog.",
    ],
    "illagers": [
        "I can hear boots. This goes under the stone now.", "If they find this, I shall say that it's poetry.", "The guard has a cold. I've told him to keep warm. I don't know why I did that.",
        "Don't light a lamp. They come to lamps.", "Tell somebody. Anybody. Tell them with an army.", "When it's over, somebody should water the plants.", "They're at the door. It is my door. I'd like that remembered.",
        "I'm going to try for the wall tonight. If the ink runs here, that was rain.", "Bring rope. Bring a file. Bring a sandwich.", "The one with the axe has asked what I'm writing. I said, 'a list of your good points.' He's waiting.",
        "Free whoever you can. Start with the ones who are shouting.", "One day there'll be washing hung on these walls again. I should like to see that.",
    ],
}
TITLES = {
    "villagers": ["Notices of {name}", "The {name} Almanac", "{name} Town Book", "New Days at {name}", "Lamps in {name}", "{name}, Mended", "How We Came to {name}", "Nine Winters in {name}", "At Home in {name}",
                  "{name} Is Not Haunted", "Good Morning, {name}", "The Folk of {name}", "Soup and Other News: {name}", "The Bell of {name}", "{name}: A Guide", "Our {name}", "Who's Who in {name}", "{name} Begins Again"],
    "illagers": ["Under the Floor at {name}", "Black Flags at {name}", "Taken: {name}", "The {name} Garrison", "Prisoner of {name}", "How {name} Was Taken", "Orders for {name}", "{name}, Occupied", "Gray Men at {name}",
                 "Nine Days Watching {name}", "Free {name}!", "{name} by the Back Way", "The Captain of {name}", "Not Our {name}", "{name}: Keep Away", "Whispers from {name}", "The Cell at {name}", "Axes at {name}"],
}
# Found in a hut whose hermit has been replaced by somebody with a cauldron.
WITCH = [
    "Moved in on Tuesday. The last owner objected. He objects a good deal less now, and mostly at dusk, from the pond.", "Swamp too damp. Forest too leafy. This one has a shelf. I shall say it was always mine.",
    "To make a man honest: nightshade, a pinch. To make him sorry: rather more than a pinch.", "They have stopped calling me 'the old woman.' They've stopped calling. It's wonderful.",
    "The cat has given notice. She says it's the smell. I said, 'You try it, with no eye of newt and only the one good spoon.'", "A knight came to slay me. He was so thirsty, poor lamb, from the walk.",
]
# Found in a hut that nobody lives in any longer.
GONE = [
    "I've gone to look for the sea. If I find it, I shan't be back. If I don't, I shan't admit it.", "Nobody lives here now. I'm the one who used to not see anybody.", "Took the good spoon. Left the bad one. You may draw your own conclusions about me.",
    "I got lonely. There, I've written it down. I've gone to find some people, and try again.", "The beans have the run of the place now. They were always going to win.", "I walked out to see what the light was, over the hill. I've left the door on the latch.",
]
WITCH_TITLES = ["Under New Ownership", "A Brew for All Seasons", "Mind the Cauldron", "Frogs I Have Known", "Do Not Drink This", "The Good Spoon"]

# Tales for places with people in them. "@villagers" and "@illagers" say who must be there now.
TALES = [
    ("The Great Bean War", "Dorrit Plum", ("@villagers",), [
        "It began when Hob's beans came over my wall. I ate them. He said that they were his. I said that they had emigrated.",
        "By midsummer there were two sides, and flags. By autumn we'd had a battle. It was mostly marrows. No one could look at a marrow after.",
        "We have signed a peace. The beans may go where they like. Hob and I are to be married, which I gather was his plan all along."]),
    ("The Iron Man's Flower", "Tansy, aged 8", ("@villagers",), [
        "The iron man gave me a flower. I said thank you. He did not go away.",
        "I gave him a bun. He held it all day. He held it all night too. In the morning it was very wet and he was still holding it.",
        "I think he's waiting to see what it grows into. I haven't told him. I put a flower in the middle of it when he was not looking."]),
    ("How to Move Into a Ruin", "Bram Oakes", ("@villagers",), [
        "1. Knock.\n2. If somebody answers, apologize and leave.\n3. If nothing answers, knock again, in case it is shy.",
        "4. Sweep.\n5. Whatever you've swept up, do not ask what it was.\n6. Light everything.\n7. No, everything.",
        "8. Hang up a curtain. It'll do no good at all. But the dark can tell the difference between an empty house and a home, and it's the curtains."]),
    ("The Census-Taker", "R. Poole", ("@villagers",), [
        "I was sent to {here} to count the people. They kept giving me soup.",
        "I'd get as far as eleven, and somebody would bring out a chair. I'd begin again. There would be a baby I hadn't seen, and I'd have to hold it.",
        "I've written to the capital that the count is not yet finished. I've been writing that for six years. Lately I've begun to count myself."]),
    ("The Other Baker", "Hetty Crumb", ("@villagers",), [
        "There were two bakers in {here}, and we did not speak. His loaves were tall. Mine were honest.",
        "In the bad winter he had flour and no fire, and I had fire and no flour. We stood in the road for an hour before one of us coughed.",
        "It was the best bread that either of us ever made. We've gone back to not speaking. But he's moved his shop next door, so we can do it properly."]),
    ("The Bell-Ringer's Day Off", "Jonas Pike", ("@villagers",), [
        "I've rung noon for twenty years. Last week I overslept, and rang it at two.",
        "Nobody said a word. They had all sat with their spoons in their hands, waiting for it to be noon.",
        "I rang it at one the next day, to see. At three, the day after that. I could make it Thursday, if I liked. I've never been so frightened of a rope."]),
    ("What My Neighbor Dug Up", "Fenna Reed", ("@villagers",), [
        "He was digging a cellar and he struck a door. It was lying flat, and it was locked. From this side.",
        "The council met. Some were for opening it. Some were for leaving. My aunt said, 'What about a rug?'",
        "It is a very nice rug. We all put money toward it. On quiet nights, something down there knocks, and we've agreed that it's asking us to keep the noise down."]),
    ("The Cat Who Was Mayor", "Clerk to the Council", ("@villagers",), [
        "The vote was tied, so somebody put down the cat, as a joke. The cat won by nine.",
        "She has passed no laws. She's started no wars. She sits in on all the meetings and leaves when they've gone on too long, and so do we all.",
        "She stands again in the spring. There's a dog running against her. He's very keen. We don't trust it."]),
    ("A Letter Home", "Your loving Piers", ("@villagers",), [
        "Dear Father,\nYou said that I'd be back within the month. It's been four years. I have a door. I made the door. I've enclosed a drawing.",
        "There's a girl here who mends walls. She says mine is the worst she has ever seen. She comes by most days to say it again.",
        "We'd like you to come. There's a bed. You needn't say anything about the door.\n\nBut if you could look at it, for a bit, as you come in."]),
    ("The Trader Who Paid Too Much", "Silas Weft", ("@villagers",), [
        "I bought a stick from a child in {here} for an emerald. She'd told me it was a very good stick.",
        "The next day there were nine children, with sticks. I have a wagon, and I'm not made of stone. By the week's end I had all the sticks.",
        "On the road home I was set upon by wolves, in the dark, in the snow, a long way from any tree.\n\nIt was a very good stick. They were all very good sticks."]),
    ("Night Lights", "Old Marta", ("@villagers",), [
        "My job is the torches. There are four hundred and six. I go round with a ladder and a bag.",
        "Folk ask me if I'm not afraid, out there at the edge, where the last one is. I tell them no. I tell them I hum.",
        "Truth is that I leave one extra, every night, a little way past the wall. Somebody takes it. I don't know who's out there in the dark, but they need a light as well."]),
    ("The Wall We Didn't Build", "Mason Alban", ("@villagers",), [
        "They wanted a wall, twelve feet high. I said I'd need a hundred days. They gave me every hand in the place.",
        "On the fortieth day I looked round. There they all were, mixing and carrying, and somebody singing. They'd not spoken in a year, half of them.",
        "I've been putting the stones back at night. I'm on day three hundred. It is four feet high, and I'll have it finished when they don't need it."]),
    ("Private Oddfellow's Diary", "Pvt. Oddfellow", ("@illagers",), [
        "Day 1. Raided a village. Everyone very excited. I got a chicken.\n\nDay 2. The chicken's called Beatrice.",
        "Day 9. Captain says we eat Beatrice on Sunday.\n\nDay 10. Have told the captain that Beatrice is a scout.",
        "Day 30. Beatrice has been made sergeant. I am to salute her. I would've anyway."]),
    ("On Being Captured", "A. Guest", ("@illagers",), [
        "They ask me every morning where the emeralds are. Every morning I tell them that they're in the river.",
        "They've dug up the river. They have moved it a quarter mile. They're very thorough, and they aren't at all bright.",
        "There were never any emeralds. But the fields by my sister's house have wanted a river for years. Tomorrow I'll tell them to try farther east."]),
    ("The Beast's Keeper", "Lugg", ("@illagers",), [
        "They gave me the beast since nobody'd miss me. It broke the first gate, the second gate, and my arm.",
        "I read to it. There's only the one book, and it's about cabbages. It puts its great head down. It likes the part with the frost.",
        "Tomorrow they'll put the saddle on and point it at somebody. I've told it about the cabbages, in case it wants something else to think of."]),
    ("The Conjurer's Apprentice", "No. 7", ("@illagers",), [
        "Lesson one. Raise the hands. Say the word. Out of the floor come the teeth.\n\nLesson two. Stand somewhere else when you do lesson one.",
        "Lesson three was the little winged ones. They have knives, and they giggle. You can call them up. He never did tell us how you make them stop.",
        "There were twelve apprentices. I'm good at sums, so I have worked out what lesson four is. I'm leaving tonight."]),
    ("Four of Me", "The Mirror-Man", ("@illagers",), [
        "It's a simple trick. You bend the light, and there are four of you. They stab the wrong one. You laugh. That's the living it is.",
        "I did it one night to make up a card table. They were good company. They all let me win.",
        "This morning I let the spell go, and there are still two of us. He says that he's thinking the same thing. One of us has stopped finding it funny."]),
    ("Recipe Found on a Witch", "unsigned", ("@illagers",), [
        "For the troops, to make them brave: one part spider, two parts sugar. Do not tell them about the spider.",
        "For the captain, to make him sleep: valerian, warm milk, and a dull book. For the captain, to make him sleep LONGER: see over.",
        "(On the back:)\n\nHe has asked me to taste it first. He isn't as stupid as he looks. I'll have to think of something for myself, to make me immune. Or sorry."]),
    ("The Axe-Man's Excuse", "Gorrick", ("@illagers",), [
        "I don't mind the chopping. What I mind is the doors. We never knock. It's all splinters.",
        "Once I did knock, just to see. An old woman opened it. She said, 'You're letting the cold in.' So I went in. I had some pie.",
        "I told the captain that the house was empty. I said it had been empty for years. There was pie on my axe. He looked at that for a long while, and he said, 'So it was.'"]),
    ("Escape Plan, Ninth Draft", "Cell 2", ("@illagers",), [
        "Draft 1: dig. (Rock.)\nDraft 2: bribe the guard. (With what?)\nDraft 5: pretend to be ill. (Was ill.)\nDraft 6: befriend a rat.",
        "Draft 7: train the rat to press the button.\n\nDraft 8: train the rat to press the button when I'm IN the cell, and not when the guard is.",
        "Draft 9: the rat's got it! The rat presses it perfectly.\n\nThe rat has left."]),
    ("The Banner-Maker", "Isolde Threnn", ("@illagers",), [
        "They wanted a face on their flag, to frighten people. I'm a prisoner here, and I sew, so I was given the black cloth.",
        "I gave it my husband's scowl. He would make it whenever I'd moved his chair. For twenty years I have loved that scowl.",
        "Now it goes ahead of them over the hills, and everybody runs from it. I wave to it from the window. He would've been so pleased."]),
    ("How to Be a Raider", "Standing Orders", ("@illagers",), [
        "Look grim. If you can't look grim, stand behind Torvald.\n\nWhen the horn goes, shout. It doesn't matter what. Last time it was 'Tuesday!' and it worked.",
        "Do not pet the golem. Do not challenge the golem. Do not, Torvald, attempt to explain things to the golem.",
        "AMENDMENT: in future, if you can't look grim, stand behind Osk. Torvald is no longer available to be stood behind."]),
    ("The Last Turnip", "Nobody, Under the Floor", ("@illagers",), [
        "There are two of us under here. We've one turnip. Neither one of us will mention it.",
        "Up above they're roasting my own pig. We have been guessing the herbs. She said thyme. I said she'd make a fine cook. She said that she'd been one, here, before.",
        "She has cut it in half in the dark, by feel. I've checked with my thumb. Hers is the smaller one. If we get out of here I am going to buy her a field."]),
]
