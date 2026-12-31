"""Places that stand empty and in good repair, and what was left behind there to wonder about.

GREAT mysteries come in three parts by three hands, found in three spots of the same landmark.
SMALL ones are a single book. {here} is the place it is found.
"""

# (kinds or None, [(title, author, pages) x 3])
GREAT = [
    (None, [
        ("Supper for Ninety", "The Cook", [
            "I laid for ninety, as I do each night. They sat. Somebody made the joke about the turnips. Then the bell rang, once.",
            "I was in the cellar after onions. I heard all of the chairs go back together.\n\nWhen I came up the soup was still going round in the bowls, from the stirring.",
            "That was a month ago. I lay for ninety, still. It seems worse not to. In the morning the bowls are clean.\n\nI haven't been washing them."]),
        ("A Game of Hiding", "Pip, aged 6", [
            "Mama said it's a hiding game and I'm to count to a hundred with my eyes shut. I am very good at counting.",
            "I counted to a hundred. I looked in the kitchen, and under the big table, and in the well.\n\nThey're ever so good at it.",
            "I counted again in case I did it wrong. When I got to ninety I heard somebody giggle, right by my ear.\n\nI didn't peek."]),
        ("To Whoever Came Looking", "All of Us", [
            "We're quite well. Please don't dig. Please don't fetch a priest. The last one was very loud.",
            "We can see you. You've a kind face. You are standing where Osbert's chair was, but he says he doesn't mind.",
            "You'll hear the bell at supper time. If you do, stay seated.\n\nOr don't. There's room. Pip found us in the end."])]),
    (None, [
        ("Lamp Accounts", "Lamplighter, {here}", [
            "Oil used this month: none.\n\nI checked it twice. I've lit every lamp, every night, and the cask is as full as it was in the spring.",
            "Candles used: none. They burn all night. In the morning they're as tall as they were. I cut a notch in one. The notch has not moved.",
            "Told the mayor. He went rather white. He asked me if I'd noticed that nobody had had a birthday."]),
        ("The Mayor's Last Order", "The Mayor", [
            "It's a kindness, I think. Nothing here wears out. The roofs do not leak. The bread doesn't go stale. My knee has stopped hurting.",
            "But the baby at the mill has been a baby for eleven years, and her mother came to me and asked me when it would stop.",
            "So we're going. All of us, tonight, over the hill, to where things break. We'll leave the lamps lit. We couldn't put them out if we tried."]),
        ("Report on {here}", "Royal Surveyor", [
            "Found the place empty, and in excellent order. Stayed one night to finish the map. The bed was made up. The fire was lit.",
            "On the ridge I met a very old woman, coming slowly the other way. She wanted to know whether the lamps were still lit. I said yes.",
            "She said that she had been the baby at the mill. She'd come to see it once more. She wouldn't go in.\n\n'I would only want to stay,' she said."])]),
    (None, [
        ("The Extra Room", "Housekeeper", [
            "There are forty rooms in the east side. I ought to know, I sweep them.\n\nOn Monday there were forty-one.",
            "It's a nice room. Good light. Somebody had put flowers in it. By Friday there were forty-four, and they were all of them nicer than ours.",
            "The Pells have moved into one. They say it's like a room they had as children. They're so happy in there. They have stopped coming out for meals."]),
        ("Measurements", "Tobit, Mason", [
            "Outside of the east side: ninety paces. Inside: ninety paces, Monday. A hundred and thirty, Friday. Four hundred, today.",
            "I walked down the passage with a lantern. It's lovely work. There isn't a tool mark on it. I passed everybody that I know, sitting by their fires.",
            "They all waved. I called to them to come out. They looked at each other as if I had said something in another language."]),
        ("Room One", "Housekeeper", [
            "There's only me on this side now. There are forty rooms, the same as there always were. The passage at the end is a wall again.",
            "I put my ear against it. I can hear a fiddle, and the Pells laughing.",
            "This morning there was a door in my own room. It's got my mother's coat hanging on it. I haven't seen that coat since I was five.\n\nI've swept. I've put the key back."])]),
    (None, [
        ("Minutes of the Last Meeting", "Clerk of {here}", [
            "Item 1: The drains.\nItem 2: The goat, again.\nItem 3: Motion, that everyone leave on Thursday.\n\nCarried. All in favor.",
            "Nobody could recall who had proposed it. It isn't in my notes, and I take very good notes.",
            "There was some talk of what to pack. It was felt that we wouldn't need to.\n\nItem 4: Who is to feed the cat. Not resolved."]),
        ("A Carrier's Note", "The Friday Post", [
            "Came on the Friday, as I always do. Forty-one letters. Nobody to give them to. Kettles warm. Boots all by the doors, in pairs.",
            "Boots! Wherever they went to, they went there barefoot. There was a frost. I looked for tracks, and there weren't any.",
            "I've left the letters. I looked at the last one, which I shouldn't. It was addressed to all of them, in a hand like the frost on a window.\n\nIt just said, 'Thursday, then.'"]),
        ("The One Who Said No", "Unsigned", [
            "I voted against. I'd like that written down somewhere, since the clerk didn't.",
            "We are ninety-six. I counted heads while they were counting hands. There were ninety-six hands up. And I had not put up mine.",
            "I've hidden in the loft since Thursday. This afternoon somebody knocked, very politely, and asked if I'd care to vote again."])]),
    (None, [
        ("Music Lessons", "Miss Averil", [
            "The little ones have a new tune. I didn't teach it to them. It has nine notes, and it stops just before it ought to end.",
            "Now the smiths hammer to it. The women at the well hum it. I've tried to write it down, and my pen keeps on wanting to go farther.",
            "It wants a tenth note. That's all that is wrong. It's like a sneeze that won't come. Everyone is very cheerful. No one is sleeping."]),
        ("What I Saw", "Garrod, Deaf Mason", [
            "I have never heard a thing in my life, so I will just put what I saw. It was noon. They all stopped, and lifted their heads.",
            "They smiled as you do when you've remembered a word. They set down whatever they were holding, very gently. Then they walked out, all in step.",
            "I ran along beside my brother and shook him. He patted my hand. His mouth was moving, and so was everyone's. I counted. Ten times. Then a stop."]),
        ("Nine Notes", "Garrod", [
            "I've written down how their feet fell, since I couldn't write what they sang. Long, short, short, long. Nine steps and then a tenth.",
            "A trader came through here and read it. He began to tap it on the table. I took the page away from him. He was tapping it when he left.",
            "I have burned it. If you've had a tune in your head since you came through the gate, please don't finish it."])]),
    (None, [
        ("Diary of a Tuesday", "Wat Fuller", [
            "Tuesday. Rain. Mended the gate. Bess burned the pie. We laughed about it.\n\nTuesday. Rain. Gate broken. Bess burned the pie.",
            "Tuesday. I told Bess, watch the pie. She asked me how I knew. I couldn't say. It burned.\n\nTuesday. Rain.",
            "Tuesday. I've stopped mending the gate. I've been sitting with her instead, while it burns. It is a good pie. It's a good rain. I could do a lot more Tuesdays."]),
        ("Notes on the Weather", "Schoolmaster", [
            "By my marks upon the wall it has been Tuesday four hundred times. I'm the only one who has kept count, or the only one who'll admit it.",
            "I've used it well. I have read every book here. I've learned the flute. I have told Agnes I love her, thirty-one ways. She's surprised each time.",
            "Tonight I'll stay awake. If a man were to watch the whole night through, and not blink, perhaps he could hold the door for Wednesday."]),
        ("Wednesday", "Schoolmaster", [
            "It's a fine, clear morning. The birds are all new ones. The gate's mended. There's a pie on the sill, and it's perfect.",
            "There is no one here. I called until noon. I suppose that they're asleep, back there, in the rain. I suppose they'll wake up and it will be raining.",
            "I only meant to hold the door open. I didn't know that I'd have to go through it.\n\nAgnes, it is Wednesday. I hope you're surprised."])]),
    (None, [
        ("Commission", "Ysmay, Painter", [
            "The town wants everybody in one picture, along the great wall. A hundred and four faces. They've paid in advance, and in cheese.",
            "Did the miller today. A good likeness. He was very pleased with it. He hasn't been in for his dinner, his wife says.",
            "Did the miller's wife."]),
        ("To the Painter", "The Reeve", [
            "Madam: I must ask you to stop. That is thirty-eight now. We've searched the woods and the wells.",
            "I went to look at the wall by candlelight. The miller was on the left side when you painted him. He's standing with his wife now. He's got his arm round her.",
            "They look well, I'll say that. They look better than we do.\n\nI have thought it over. My mother's up there. Would Thursday suit you, for my sitting?"]),
        ("The Last Face", "Ysmay", [
            "A hundred and three. There's a space left near the middle, beside the tall lad with the dog. They've all moved up a bit, to make room.",
            "If you have looked for the picture, don't be sad you can't find it. I painted a door in it, last of all. They wanted to see what was behind the hill.",
            "I've no mirror, so I am doing this one from memory. I've made my nose a little better.\n\nThe paint's nearly dry."])]),
    (("sky",), [
        ("Street Overhead", "Cloud-Warden", [
            "Clear night. No wind. I looked up to see to the stars and there was a cobbled street there. The underside of one. I could see the drains.",
            "It was about a mile up. It had lamps. Somebody leaned out over the edge, and looked down at us for a while, just as we look down at the farms.",
            "Told the council. They laughed. Then they went out on the balcony, and stopped laughing, and somebody up there waved."]),
        ("Rope, One Coil", "Quartermaster", [
            "It came down in the night: a rope, silver, very fine. There's no end to it that I can see. It smells of snow.",
            "There was a note tied on it. 'You look so cold down there,' it said. 'And so low.'\n\nWe've been so proud of being high up.",
            "They're going in families, smallest ones first. It bears any weight. No one has called down to say what it's like. But no one has come back down it, either."]),
        ("I Stayed", "Old Hesper", [
            "I am afraid of heights. It's a silly thing, in {here}. I've never told anybody. I said that I had to see to the lamps.",
            "They pulled the rope up after. The street has gone. On still nights a crumb falls, or a button. I keep them in a dish.",
            "Last night there was a new note. It was in my sister's hand. It said, 'Don't look up, dear.'\n\nShe never did tell me what to do. I'd have thought she would say 'come.'"])]),
]

# (title, author, kinds or None, pages)
SMALL = [
    ("The Lamp Is Lit", "Relief Keeper", ("lighthouse",), [
        "Came to relieve old Fenn. No Fenn. Lamp lit, stair swept, a chop in the pan. His boat's still tied up.",
        "The log is in order right up to today. Today's page says: 'Relief came. Nice lad. Read this far.'\n\nIt's been dry for a week, that ink."]),
    ("Sounding", "Keeper Aldous", ("lighthouse",), [
        "Something out past the rocks has begun to answer the light. One long, two short. That isn't a ship. There's a reef there.",
        "I changed my signal, and it changed too. I asked who it was. It's taken nine nights to spell out: YOU LEFT YOUR LAMP ON.\n\nI'm rowing out to say sorry."]),
    ("Nine Steps More", "The Keeper", ("lighthouse",), [
        "Seventy-one steps to the lamp. I've climbed them for twelve years. Tonight there were eighty.",
        "The room at the top was the same, but the sea was on the wrong side. It was so calm. There was a boat with my name on it.\n\nI've come down for my coat."]),
    ("Letter Under the Lamp", "E.", ("lighthouse",), [
        "Dear Tom, I kept it burning. Eleven years. They told me that you had drowned, and I said, then he'll need it all the more.",
        "Last night there was a knock. I can't stop to write. Your coat's still wet! I've told you and told you about that coat.\n\nWe're going for a walk."]),
    ("Watch Report", "Sentry, Alone", ("eyrie",), [
        "Fires on the north hill: three. Fires on the east hill: one. Fires on this hill: one. Good.\n\nFires on this hill: two.",
        "I've been all round the tower. There is no other fire. But I can see it from the window, and there's a man sitting by it.\n\nHe has a cup out for me."]),
    ("The Top of the Stair", "A Climber", ("eyrie",), [
        "They told me nobody had lived here for a hundred years. There was bread on the table, and it was warm.",
        "I waited three days, to thank them. Each morning there's a new loaf. There is one more cup than there was.\n\nI think I've been taken for the owner. I'm not sure I will correct it."]),
    ("On Being High Up", "Hermit of the Peak", ("eyrie",), [
        "I came up here to be nearer to the sky. It has been very civil. It's leaned down, a little, most evenings.",
        "Tonight it's so low that I could put my hand flat against it. It is not cold. It gives, like a cat's side.\n\nI wonder if one could just"]),
    ("Pigeon Post", "Signal Tower", ("eyrie",), [
        "Bird in, dawn: 'ALL WELL.' Bird in, noon: 'ALL WELL.' Bird in, dusk: 'ALL WELL. WHO ARE YOU?'",
        "Sent back my name and post. Reply: 'THAT POST WAS STRUCK FROM THE ROLLS. YOU WERE TOLD. YOU ALL CAME HOME.'\n\nThey're right. I remember it now. I'd better go."]),
    ("The Wall at the Back", "A Digger", ("cave",), [
        "I've been cutting myself another room. I heard tapping. I stopped, and it stopped. I tapped three times. It tapped three times.",
        "It's a neighbor! After nine years! We've worked at it from both sides all week. We are nearly through.\n\nHe has the same cough as me."]),
    ("Handprints", "Unsigned", ("cave",), [
        "There was a hand painted on the wall when I came here. Red. Very old. I put mine up beside it, for company.",
        "This morning there were three. The new one's small, and still wet.\n\nI have found some more red. I am going to go farther in, and look for the rest of the family."]),
    ("Do Not Follow the Draft", "Somebody Sensible", ("cave",), [
        "There's a draft from the back wall. It's solid rock. I have been over every inch of it. The draft smells of cut hay, and someone's cooking.",
        "It's winter out there. I've eaten my boots. I know what I called this book.\n\nI can see a light round the edges."]),
    ("Good Neighbors", "The Tenant", ("cave",), [
        "Rent is due at new moon. I leave it on the flat stone: a button, a bit of cheese. In the morning it's gone, and the floor's been swept.",
        "I'd nothing to leave last night. I wrote a note: 'Will you take me on trust?'\n\nThey've written back. They have lovely writing. They say that I'm to come down and discuss it."]),
    ("Back in a Minute", "The Owner", None, [
        "Back in a minute.\n\nBack in an hour.\n\nBack by dark.",
        "(On the back, in the same hand, but shaky:)\n\nIt was only a minute. I'm sure that it was. I went just as far as the bend.\n\nWho put moss on my step?"]),
    ("One Set of Footprints", "A Tracker", None, [
        "Fresh snow. One set of prints, from this door, straight out across the field. A steady walker. No hurry. In the very middle, they stop.",
        "They don't turn back. They don't blur. The last one's a bit deeper than the others, like you'd make if you had bent your knees, to jump."]),
    ("A List", "Household", None, [
        "To do:\nMend the latch.\nAir the beds.\nAsk it what it wants.\nPickle the onions.",
        "Done:\nMended the latch.\nAired the beds.\nPickled the onions.\n\nIt wants us to come and see. It says it won't take long. It's asked twice, and it was so polite."]),
    ("Found in a Coat", "Name Rubbed Out", None, [
        "If you are reading this then you've got my coat on. It's a good coat. I had it from the man who was here before me.",
        "There was a note in the pocket, just like this one. I laughed too.\n\nIt does fit you, doesn't it? It always fits. I'm sorry. Look behind the door."]),
]

# The clue book of such a place, and what other books say when they point to it. As in lives.py.
OPEN = [
    "Nobody has ever seen a light go out in {name}. Nobody has ever seen who lights them, either.", "I've come to {name} to find my sister. Her knitting is on the chair. It's warm.",
    "Inventory of {name}, made for the Crown.\n\nEverything: present.\nEveryone: see below.", "You've noticed it too, then. How clean it is. How quiet {name} is, for somewhere so clean.",
    "The clocks in {name} are all wound. I've been here for six days, and I have not wound them.", "I am the ninth to be sent to learn what became of {name}. I found the other eight's notes. They're very neat. They all stop on a Tuesday.",
    "There are no graves in {name}. There are no bones, and no blood. I'd feel a good deal better if there were.", "Every door in {name} was unlocked, and every bed was turned down. I'd the feeling I was expected.",
]
NOW = [
    "There are three books here that aren't mine. Read them in any order you like. I've tried them all, and it doesn't help.", "Whatever it was, it wasn't war. No one lays the table for a war.",
    "The gardens are weeded. I sat up all night to see who does it. I fell asleep for one moment, and there was a blanket over me.", "The folk here wrote things down. Go and find them. I'd like somebody else to have read them.",
    "I asked in every village for ten miles around. They say, 'Oh, they're lovely people.' They say 'they're.' Not one has seen them since the frost.",
    "I found their coats, and their boots, and their money. I found a half-peeled apple. It was still white.", "There's a cat. It walks from door to door in the evening, and it stops at each, and it purrs, and it looks up at nobody.",
    "They left their own accounts of it, up and down the place. They don't agree. I believe all of them.",
]
ROADS = [
    "Go {way} to {to}, if you like a riddle. The lamps are lit, the beds are made, and there's no one there.\n\n{at}", "I delivered a letter to {to}. I knocked on every door. Someone had just been in every room.\n\n{at}",
    "There's nothing wrong with {to}. That is what's wrong with it. {far} paces, {way}.\n\n{at}", "If you should learn what happened at {to}, write it on something, and leave it where I'll find it.\n\n{at}",
    "They've stopped answering at {to}. We can see their lights from here, to the {way}. We wave a lantern. Nothing waves.\n\n{at}", "My uncle went {way} to {to} to ask after some cousins. He sent word that he'd found them. He didn't say anything else.\n\n{at}",
    "A place shouldn't be that tidy with nobody in it. Look at {to} for yourself.\n\n{at}",
]
WHY = [
    "Read what they left there. There are three accounts, by three hands. Then sleep somewhere else.", "It isn't a ruin. I almost wish it was. You know where you are with a ruin.", "Nothing will hurt you in the streets. I'm nearly sure of it. I still walked backward out of the gate.",
    "Take whatever you need. They don't seem to be using it. But I would say thank you, out loud.", "Look for the books. It was somebody's idea to leave them out.", "If a bell rings while you are there, I would very much like to know who rang it.",
]
PARTING = [
    "I'm staying one more night. Just the one.", "There. I heard it again. It sounded like chairs.", "If I'm not here when you read this, my coat will be.", "The kettle has just started to sing. I didn't put it on.",
    "I shall leave this open, in case they'd like to add anything.", "Somebody has corrected my spelling.",
]
TITLES = ["Where Is {name}?", "The Empty Beds of {name}", "Nobody at {name}", "{name}: An Inquiry", "The {name} Question", "Still Warm: {name}", "Who Lights {name}?", "The Quiet of {name}", "All Present at {name}"]
