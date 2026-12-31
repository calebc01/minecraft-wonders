"""Standalone stories. Each is used at most once in a world.

(title, author, where, pages). *where* limits a tale to kinds of place; None fits anywhere.
{here} is the place it is found, {there} another great place in the same world.
"""
TALES = [
    ("The Baker's Complaint", "Hob Tannery", ("city", "ruins", "castle"), [
        "To the Council, for the ninth time.\n\nMy oven is not haunted. My oven is HOT. It is an oven.",
        "The knocking is the flue. The voice is my brother-in-law, who sleeps behind it. The weeping is also my brother-in-law.\n\nPlease send back my customers.",
        "P.S. My brother-in-law has been away since spring. I have only now thought about this.\n\nPlease send someone."]),
    ("A Wager", "Sefa Quill", None, [
        "Dunmar bet me nine emeralds that I could not walk from {here} to {there} without speaking a word.",
        "Day 1. Easy.\nDay 2. A bear. Did not scream. Proud.\nDay 4. Met a man who asked the way. Pointed. He went the wrong way. Could not correct him.",
        "Day 6. Arrived. Dunmar was waiting with the emeralds and said, 'Well done!'\n\nI said, 'Thank you.'\n\nHe is insufferable."]),
    ("Letters Never Sent", "Imre", None, [
        "Anneth,\nThey say the road to {there} is closed. I have written every week. The carrier takes the letters and will not meet my eye.",
        "Anneth,\nI followed the carrier. He keeps them all in a dry barrel under the bridge. He said he could not bear to tell me.",
        "Anneth,\nI have decided to go on writing. He has decided to go on carrying them. It is a kind of friendship."]),
    ("The Carrier's Book", "Old Pell", None, [
        "I have carried letters for thirty years and lost only one.\n\nIt was addressed to me.",
        "I knew the hand. I knew what it would say. I put it in the river below {here} and told myself the bag had torn.",
        "Now I am old and I would give the thirty years to know if I was right."]),
    ("Instructions for the Cat", "Marguerite Ash", None, [
        "To whoever finds this house:\n\nThe cat is called Magistrate. He is fed at dawn. He will tell you he is fed at noon as well. This is a lie.",
        "He may sit on the maps. He may not sit on the soup.\n\nIf he stares at the corner, look away. If he growls at the corner, leave.",
        "He has outlived three owners and attended all the funerals. Be polite."]),
    ("The Second-Best Swordsman", "Corwen Dray", ("castle", "fortress", "city", "carved"), [
        "I have been beaten once. She was a cook. She had a ladle.",
        "I had come to challenge her master, and I would not wait until supper was served. She asked me twice.",
        "I still practice every morning. I have beaten dukes. In my dreams I hear a pot being set down, very gently, on a stone counter."]),
    ("On the Keeping of Bees", "Brother Fennick", None, [
        "A bee must be told the news. When the abbot died I told them. When the well failed I told them.",
        "When the soldiers came I told the bees, and the bees considered it.\n\nThere are no longer any soldiers.",
        "I have asked the bees not to do it again. They have made no promise."]),
    ("What the Diver Saw", "Ket of the Shallows", ("lighthouse", "pit", "city", "small"), [
        "They paid me to find the bell that fell in the lake. I found it on the third dive, upright in the mud, as if someone had set it down.",
        "I put my hand on it. It was humming.\n\nThere were other hands on it already.",
        "I told them there was no bell. I gave back the money. I live in the hills now, a long way from any water."]),
    ("The Tax Collector's Apology", "Wendel Pryce", None, [
        "In my life I took: four hundred cows, one mill, a wedding ring, and a wooden horse.",
        "I have returned the horse. The boy was sixty-one. He looked at it a long time, and then he showed me where its ear had been glued.",
        "I am looking for the ring next. If you knew a Dorothea near {there}, tell her I am coming, and I am slow, but I am coming."]),
    ("Dorothea's Ring", "D. Marl", None, [
        "A tax man took my ring in the bad year. I was glad. I never told anyone.",
        "Every night for eleven years I had prayed for some way to be rid of it that would not be my fault.",
        "If he should ever try to bring it back, tell him I moved to {there}. Tell him I moved to the moon."]),
    ("The Night Watch", "Joss, Third Bell", ("city", "castle", "fortress", "sky", "carved"), [
        "All's well at first bell.\nAll's well at second bell.\nAt third bell someone on the far wall called back, 'All's well.'",
        "There is nobody posted on the far wall.\n\nI called again. It answered again, and it had learned my name.",
        "Fourth bell. It is doing my voice now. If you hear me tell you all is well, do not open the gate."]),
    ("My Life as a Ghost", "Percival Oddling", ("castle",), [
        "It began because I was late with the rent. I moved a few candles. I moaned. The landlord fled.",
        "For six years I have had the whole east wing. I dine on what they leave to appease me. Tonight it was goose.",
        "Lately someone else has been moving the candles.\n\nI have started leaving out goose."]),
    ("The Bridge Mason", "Tolliver Crane", None, [
        "Every bridge has one stone that is holding it up and a hundred that think they are.",
        "I mark mine. A small bird, on the underside, where only a fish would see it.",
        "My apprentice asked what happens if someone takes out the bird. I said: Then it was never a bridge, only a habit. He wrote that down. I had made it up."]),
    ("A Recipe for Courage", "Nan Hollis", None, [
        "One potato, baked. One hour, wasted. One friend, if you have one.",
        "Eat the potato slowly. Complain about it. By the time you are done, the thing you feared will have got bored or got closer, and either way you'll have eaten.",
        "This has worked for me against wolves, my mother, and the sea."]),
    ("The Map-Seller", "Quillon Bray", None, [
        "I have never been anywhere. I should like that known. I draw them by the fire, and I put in a lake where the page looks empty.",
        "Last winter a woman came back to thank me. She had found the lake. She had built a house on it. She had brought me a fish.",
        "I have not dared to draw anything since. I keep thinking about the dragons I put in the corners."]),
    ("Seven Brothers", "Unsigned", None, [
        "The first went to fetch water. The second went to fetch the first.",
        "You see how this goes. By the sixth I had begged them to stop being so fond of each other.",
        "I am the seventh. I have a rope, a lantern, and a very good idea that it is a hole.\n\nIt was a hole. They are all fine. They had started a card game."]),
    ("The Clock at Midday", "Ansel Verge", ("city", "sky", "castle", "carved"), [
        "The clock stopped at noon on the day my wife died, and the town took it for a tribute. They brought flowers.",
        "It was rust. I had not oiled it. I had been busy.\n\nBut they were so kind about it that I have never dared to mend it.",
        "So it is always noon here. We have all grown used to eating lunch."]),
    ("The Honest Thief", "No One You Know", None, [
        "I steal only things that people have forgotten they own. You would be amazed. Whole rooms.",
        "In {here} I stole a staircase. It took a month. Nobody has mentioned it.",
        "Once I took a man's grudge. He came looking for me for years, to say thank you or to get it back. I never waited to learn which."]),
    ("Tam and the Creeper", "For my daughter", None, [
        "Once there was a boy who was not afraid of creepers, because nobody had told him what they were.",
        "He met one in the wheat and said, 'You look sad.' And it was. It had never once in its life been hugged, for reasons it could not explain.",
        "So Tam waved instead, from a good way off. And it waved back, as well as it could.\n\nThe moral, my love, is the good way off."]),
    ("The Understudy", "Lisbet Morrow", ("city", "ruins", "sky"), [
        "For twenty years I learned the Queen's part in case she should fall ill. Not on the stage. The Queen.",
        "I knew her walk, her cough, her way of being bored. She never missed a day. When the end came she took my hands and said, 'Now.'",
        "I went out on the balcony and was magnificent. She went out by the kitchens. I hope that she is fat and old and cheats at cards."]),
    ("Against Heroes", "Agnes Thorpe, Innkeeper", None, [
        "They never wipe their feet. They pay in old gold that no one can change. They ask if I have heard any rumors.",
        "Yes. I have heard that heroes break the chairs.",
        "One of them did the washing-up, once, and never said her name. The next morning the thing in the hills was dead. I have kept her cup."]),
    ("The Last Lesson", "Master Ilario", None, [
        "I taught my pupils to see in the dark. It took nine years. The secret is that you cannot. You only stop expecting to.",
        "The clever ones left angry. One slow boy stayed, and swept, and hummed.",
        "When the lamps failed it was he who led out two hundred people, by the hand, humming. I was the last in line."]),
    ("Fishing Diary", "Barnaby Rusk", None, [
        "Monday: nothing.\nTuesday: nothing.\nWednesday: a boot.\nThursday: the other boot.",
        "Friday: trousers.\nSaturday: a hat, quite good.\n\nI do not think I shall go on Sunday."]),
    ("The Quiet Game", "Written small", None, [
        "Mother says it is a game and whoever is quietest wins. We are in the cupboard under the stairs. I am winning.",
        "It went past the door. It has a lot of feet.",
        "Mother says the game is finished and we both won. She is crying, but in the good way. We are going to go and live in {there}."]),
    ("The Gravedigger's Accounts", "Mossop", ("city", "ruins", "castle", "small"), [
        "Item: one grave, deep.\nItem: one grave, shallow, by request.\nItem: one grave, filled in again, as he had got better.",
        "Item: one grave, dug for nobody. I had the afternoon free and the soil was good.",
        "Item: found it occupied this morning. Neatly done. Someone had left me the correct money."]),
    ("How I Lost the War", "General Aubrey Stitch", ("castle", "fortress"), [
        "I had the high ground. I had the numbers. I had the sun behind me. I had written the speech.",
        "It was a long speech. I will admit that now. When I looked up from it, the enemy had gone home, and so had we.",
        "They have put up a statue. It is of the man who coughed."]),
    ("The Lamplighter's Girl", "Pia", ("city", "sky", "ruins"), [
        "Papa lights ninety lamps. I count them so he doesn't miss one. Ninety. Ninety. Ninety. Ninety-one.",
        "The ninety-first is at the end of our street. It is very pretty. Papa says there is no lamp there and to come away.",
        "Tonight it is outside my window. I think that it only wants to be counted."]),
    ("Grammar for Parrots", "Dr. Emeric Voss", None, [
        "After eleven years I can report that parrots understand every word. They simply find us repetitive.",
        "Mine has learned one sentence of its own making. It says it each evening when I cover the cage.\n\n'And how was yours?'",
        "I had never once been asked. I uncovered the cage. We talked until morning."]),
    ("The Unfinished Song", "Wren Tallow", None, [
        "I have the first line and the last line. I have walked from {there} looking for the middle.",
        "A shepherd gave me a verse and took my coat. A widow gave me a verse and took nothing, and that one hurts to sing.",
        "I think now that it will not be finished. I think that that is what the last line has been saying."]),
    ("A Warning About Geese", "Constable Ruddock", None, [
        "In my time I have arrested murderers, forgers, and a baron. All came quietly.",
        "On the fourth of harvest I attempted to arrest a goose.",
        "I write this from the roof. It has been two days. It has sent for others."]),
    ("The Weight of the Crown", "A Royal Valet", ("castle", "city", "sky"), [
        "Eleven pounds, four ounces. I weighed it. He asked me to, the night before he put it on, and he laughed at the number.",
        "He never laughed at it again. I polished it for forty years. It does not get lighter, but the man under it gets shorter.",
        "At the end he gave it to me to hold while he slept. I am holding it still. I don't like to wake him."]),
    ("The Shovel's Name", "Bertram Sleet, driver", ("strip",), [
        "The company called her Number Four. I called her Margaret, after nobody. She could lift a cottage and set it down without waking the cat.",
        "The day we broke through, she stopped by herself. Full steam up, and the lever down, and she would not take one more bite. I have been told that engines don't do that.",
        "I took my hat off to her and climbed out. If you find her, knock the rust from her step. She was the only one of us with any sense."]),
    ("Eleven Thousand Buckets", "Tally clerk, name smudged", ("strip",), [
        "One mark for each bucket. It's restful work, if you don't think about where the hill is going.",
        "I have worked it out. If we put it all back, there would be some left over. I showed the foreman. He asked me not to show anybody else.",
        "Bucket eleven thousand and one came up by itself."]),
    ("Dear Monster", "Oona, aged 8", None, [
        "Dear Monster Under The Bed,\nThank you for not eating my brother. Please think about it again.",
        "Dear Oona,\nI have considered your brother. He is mostly elbows.\n\nIt is dry under here and you do not snore. I would like to stay. I can offer protection from the wardrobe.",
        "Dear Monster,\nWHAT IS IN THE WARDROBE"]),
    ("The Swordsmith's Daughter", "Hesper Vane", ("castle", "fortress", "city", "hold", "carved"), [
        "My father made nine great swords and named every one. He forgot my name twice in the same week.",
        "So I made a tenth. I folded it a hundred times and quenched it in the rain and did not name it. I told him it was one of his.",
        "He held it to the light and wept, and said it was the best he ever made. I have never decided whether I won."]),
    ("The Patient", "Healer Maud Sorrel", None, [
        "He came in with an arrow in his shoulder, an arrow in his leg, and an arrow in his hat. 'Start with the hat,' he said. 'It was a gift.'",
        "He came in every spring for twelve years. Always arrows. I asked what he did. He said he was learning to dodge.",
        "This spring there was nothing wrong with him at all. He stood in the door turning his hat around, and I said, 'Well, sit down then.'"]),
    ("The Man Who Sold Weather", "Jericho Fipps", None, [
        "Rain, two emeralds. Sun, three. I looked at the ants and I took my chances, and I was right more often than the priests.",
        "Then a farmer near {there} asked for snow in summer, to see it once more before she died. I couldn't sell her that.",
        "So I climbed the mountain with a barrow. It took eleven trips. She had one white field for the space of an hour. I have retired. I shall not better it."]),
    ("Notes on a Door", "Surveyor Ives", None, [
        "In the lowest hall there is a door. It has no hinges, no handle, and no other side. I have walked all around it.",
        "I knocked, as a joke.\n\nIt was polite enough to wait until I had gone back to my tent before it knocked in return.",
        "Every night, one knock more. I have been counting. I do not know what it is counting to."]),
    ("The Twin Towers of Ebb and Flo", "A Mason's Tale", ("city", "small", "ruins"), [
        "Two sisters each built a tower to look down on the other. A floor, and a floor, and a floor.",
        "At forty floors Ebb called across, 'Can you still see the ground?' 'No,' said Flo. 'Can you?' 'No.' It was the first thing they had said in nine years.",
        "They threw a plank across. They are up there yet, for all I know. Neither one had thought to build stairs you could go down in the dark."]),
    ("My Husband the Statue", "Goodwife Perrin", None, [
        "He looked at what he should not have looked at. I told him not to. He is granite now, with an expression of mild surprise.",
        "I have put him in the garden. He is good company. The birds like him. He has not once told me how to prune the roses.",
        "Sometimes I think that he has turned his head a little, to see the sunset. I move his chair around for him, just in case."]),
    ("The Lost Patrol", "Sergeant Bram Ott", None, [
        "We are not lost. I have told the men so. We have passed the same dead oak four times because it is an important oak.",
        "Private Lum says that we should follow the river. Private Lum was a baker. Private Lum has been right three times and it is bad for morale.",
        "We have followed the river. We are home. I have put Lum forward for a medal and also for latrines."]),
    ("What the Echo Said", "Silas Wick", ("pit", "hold", "fortress", "carved"), [
        "I shouted my name down the shaft and it came back, as names do.\n\nI shouted 'Hello' and it came back 'Hello.'",
        "I shouted 'Is anyone there?'\n\nIt took much too long. Then it said, 'Is anyone there?' and it sounded hopeful.",
        "I have gone to get a longer rope. I know how this looks. But you didn't hear it."]),
    ("Nine Rules of the Deep", "Chalked, then copied", ("hold", "pit", "fortress", "carved"), [
        "1. Never whistle.\n2. Never dig straight down.\n3. Share your light.\n4. Share your bread.\n5. If the bats leave, leave.",
        "6. Do not count the crew twice.\n7. If you have counted twice, do not say the number.\n8. The extra one is always friendly.",
        "9. Share your bread with him too."]),
    ("The Canary", "Nibb the Younger", ("hold", "fortress", "strip"), [
        "They gave me the bird to carry because I was the smallest. I was told: if he stops singing, run.",
        "On the ninth day he stopped. Forty of us ran, and the roof came down behind the last boot.",
        "When the dust had settled he was looking at me with his head on one side. There was nothing wrong with him.\n\nHe had only stopped to listen."]),
    ("A Beard Undone", "Dagrun Flintbraid", ("hold",), [
        "My beard was forty-one braids, one for each year at the forge. This morning I cut it off.",
        "There was a boy down the collapsed gallery and no rope was long enough. It was a good beard. It held.",
        "He's asked if he may have a braid to keep. The others have stopped trimming theirs. They say you never know."]),
    ("The Gold That Wasn't", "Ulf Brassbottom", ("hold", "fortress"), [
        "We struck a vein as wide as a door and sang for two days. I had already named my palace.",
        "The assayer bit it. He chewed. He looked puzzled. He said, 'It is cheese.'",
        "Nobody has explained it. It was very old and extremely good. We mined it for a year. I am the only dwarf in {here} ever to retire fat."]),
    ("Two Thrones", "Recorded by a Page", ("hold",), [
        "The old king had a second throne made, exactly like the first, and set it beside him, and would not say who it was for.",
        "Suitors sat in it and were asked to leave. Generals sat in it and were asked to leave.",
        "One night I brought the lamp oil and he was asleep in the wrong chair with his hand on the arm of the right one. The dust on it had a gap, just the width of a hand."]),
    ("The Cloud-Shepherd", "Ilya Windless", ("sky",), [
        "My job is to keep the small clouds from wandering. They are not clever. They follow rain about and come home thin.",
        "I lost one in the spring. I looked for it all summer. A traveler told me there was a valley under a patch of shade that never moved, and the wheat there was wonderful.",
        "I have marked it down as lost."]),
    ("The Boy Who Fell", "A Schoolroom Copy", ("sky",), [
        "Every child in {here} knows about the boy who leaned too far. We are told it so that we won't lean.",
        "What teacher doesn't say is that he waved. My grandmother saw. All the way down, until he was too small to see.",
        "She says that a year later a kite came up through the cloud on a very long string. There was a drawing of a cow on it."]),
    ("On Never Having Seen a River", "Celandine", ("sky",), [
        "They describe it as water that is going somewhere. I asked where. They said the sea. I asked what the sea was for.",
        "I've read all nine books about the ground. In every one of them, someone is sad, and then they sit beside a river.",
        "I have made myself wings from a tent. I am not unhappy. I should just like to have the option."]),
    ("The Honest Oracle", "Priestess Xoch", ("pyramid",), [
        "They ask: will I be rich? Will I be loved? I breathe the smoke and tell them what they came to hear. It is a living.",
        "A girl asked me: 'What should I ask?'\n\nIn thirty years no one had. I had to sit down.",
        "She is the priestess now. I carry the water. It is the first morning in my life that I don't know what will happen."]),
    ("The Trap-Maker", "Name Scratched Out", ("pyramid",), [
        "A good trap is a question. The plate asks: are you looking? The dart asks: are you sure?",
        "I built forty for the priests. On the last day they thanked me and walked me out through the hall by the long way, and stood back, smiling.",
        "I walked across it like a man crossing his own kitchen. They had forgotten who they were smiling at. Two of them tried to follow me."]),
    ("The Jaguar's Debt", "As told by the river people", ("pyramid", "tree"), [
        "A hunter pulled a thorn from a jaguar's paw. The jaguar said: 'I owe you one life.' The hunter laughed and went home.",
        "It followed him for sixty years. It ate his goats. It frightened off two wives. It sat on his roof and waited for him to be in danger, and he never was.",
        "When he was dying, it came in and lay down by the bed. 'You see,' it said, 'I was very thorough.'"]),
    ("The Squirrel King", "Bryony Alder", ("tree",), [
        "I climbed up to steal eggs and was brought before the King. He sat on a gold coin. He was about nine inches tall.",
        "I was charged with Largeness. I pleaded guilty. I was sentenced to carry acorns until spring.",
        "It is autumn again and nobody has stopped me. I have been promoted. I have a hat."]),
    ("Rings", "Forester Aldous Penn", ("tree",), [
        "A tree writes down every year. Here is the drought. Here is the fire. Here, no wider than a hair, is the winter my father died.",
        "And here is one ring, deep in, as wide as my hand. Nobody alive knows what happened that year.",
        "It must have been wonderful."]),
    ("The Keeper's Log", "Keeper Hale Morrow", ("lighthouse",), [
        "Lit the lamp. No ships.\nLit the lamp. No ships.\nLit the lamp. No ships. Wrote to the harbor to ask if there are any ships.",
        "The harbor replies that there have been no ships for eleven years. They had assumed I knew.",
        "Lit the lamp.\n\nThere was a ship."]),
    ("The Drowned Keeper", "Second Keeper", ("lighthouse",), [
        "They told me the last keeper drowned. They didn't tell me he had kept to his hours.",
        "Wet footprints on the stair, going up, every dusk. The lamp is always trimmed before I get to it. He does it better than I do.",
        "I have started leaving out two cups. In the morning one is full of sea water and there's a small coin beside it."]),
    ("To the Ships", "Keeper Una Strand", ("lighthouse",), [
        "You never see who keeps the light. That is as it should be. But I see you.",
        "I see the little lamp at your stern, and I think: there is someone peeling a potato. There is someone with a letter in his coat.",
        "I have never once met any of you. Good night. Good night. Mind the rocks."]),
    ("The Giant's Tooth", "Rook the Tinker", ("bones", "small"), [
        "I sold the tooth for a table. The man who bought it dreamed of running, every night, on four legs, under a green sky.",
        "He offered me double to take it back. I ate my supper off it for a week. I have never slept so well.",
        "I have a wagon now. I am going back for the rest of him."]),
    ("Standing Stones", "Hedge-Priest Colm", ("small",), [
        "There are eleven stones. The old song says that there are twelve.",
        "I sat with them on the longest night to see what they do. They do nothing. It's a very loud sort of nothing.",
        "At dawn I got up, stiff as a post, and looked at the gap where the twelfth should be. It was precisely as wide as I am. I walked home quickly."]),
    ("The Colossus", "Ordell, Stonecutter", ("small",), [
        "They asked for a statue of the Emperor. The Emperor would not sit, so I used my uncle.",
        "It is very like him. For a hundred years people will kneel to a man who once got his head stuck in a milk churn.",
        "I asked if he was pleased. He said that I'd got the nose wrong."]),
    ("The Watchtower", "Corporal Finch", ("small", "castle", "fortress"), [
        "My orders were to watch the east road and light the fire if they came. That was in my father's time. They were his orders. I've inherited them.",
        "Nobody has come up the east road. I've grown beans on it.",
        "Today, dust. I had the torch in my hand. It was a woman with a cart who wished to know who owned the beans. We're to be married in spring. She's on the west window."]),
    ("The Bargain", "Tobias Reed", ("pit", "small", "ruins"), [
        "I went down and offered my shadow for a full purse. It seemed a fair price. I wasn't using it.",
        "You don't know how dark it is, being the only thing between yourself and the light.",
        "I've come back to return the purse. Nobody's here. There is a row of shadows hanging on hooks, very neat, and none of them is mine."]),
    ("Down Is Easy", "Scratched on slate", ("pit",), [
        "Step 1. Fine.\nStep 200. Fine.\nStep 611. Ate my lunch.\nStep 900. It is warmer. Is that right?",
        "Step 1,340. I dropped a pebble an hour ago, to hear it land.\n\nStep 1,341. It has just gone past me. Going up."]),
    ("The Cellar", "Mistress Ivy Gaunt", ("ruins", "city"), [
        "We owned a cellar with a house on top. I would say it that way around. The house came and went, but we always had a cellar.",
        "Six families lived down there in the bad winter, and a cow. We drew lots for who slept beside the cow. You wanted the cow.",
        "They have built us fine new houses now. I still find my neighbors down there some evenings, sitting in the dark, not talking. It's nice."]),
    ("The Star-Counter", "Leopold Finn", None, [
        "I've counted 4,811 stars, and I wish to report one missing.",
        "It was small and it was never bright, and it stood a little to the left of the Plough. I had named it for my brother.",
        "I've gone over my figures. I have written to the authorities. In the meantime I have put a candle in the window, for something to stand there."]),
    ("A Fair Fight", "Greta Munk", None, [
        "The troll said, 'Answer my riddle or be eaten.' I said, 'Answer mine or let me by.' He was so pleased. Nobody had ever asked him one.",
        "That was in the spring. We're on four hundred and six. He's got better. He puts the kettle on when he hears my cart.",
        "I don't need to cross the bridge. I've no business on the other side at all."]),
    ("The Undelivered Crown", "Rider Ansgar", None, [
        "I was given a crown and a fast horse and told: to {there}, and do not stop. The king there was dead, and his heir must be crowned by dawn.",
        "The horse went lame. I arrived at noon. They'd grown tired of waiting and had elected a woman who sold onions.",
        "She tried it on, to be kind. It didn't suit her. I have it here in a sack somewhere. She was the best ruler they ever had."]),
    ("Snow", "Unsigned", None, [
        "It snowed in the night and there's one line of footprints from my door, going out.",
        "I live alone. I've checked, and my boots are dry. I've checked, and I am here.",
        "I would like to know who it was, and whether they slept well, and why they folded the blanket."]),
]
