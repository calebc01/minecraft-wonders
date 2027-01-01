"""Decides what every book in the world says, once everything is built.

Generators only leave blank books behind. This pass gives each great site exactly one clue book, naming the site and pointing
to another, and fills some of the rest with tales and hermits' notes. No tale, note or opening is used twice in a world.
"""
import json
import re
from . import marvels, lives, lore, mysteries, nbt
from .tales import TALES
from .voxel import Rng
from .world import STATES, Canvas

MARK = "wonders_book"
TALES_PER_SITE = 2

# {full} "the city of X", {name} "X", {who} the author. Each opens one book.
OPENINGS = [
    "I was born in {name}, and I am the last who can say so.",
    "Inventory of {full}, taken in its final winter:\n\nBread, none. Candles, eleven. Hope, see bread.",
    "To my sister, if the post still runs.\n\nDo not come to {name}. I know that I begged you to. I was wrong.",
    "They will tell you {name} was cursed. It was not cursed. It was governed.",
    "My grandchildren ask what {name} was like. I tell them it smelled of rain and frying onions, and they think I am hiding something.",
    "SOLD, to the bearer of this deed: {full}, entire, with all fixtures.\n\nThe buyer is advised not to visit at night.",
    "I came to {name} to write its history. I have ended up in it.",
    "Forgive the handwriting. My good hand is holding the door.",
    "Being the confession of {who}, who had the keys to {name}, and used them.",
    "Every child here knows the rhyme:\n\nOne for the tower, two for the well,\nThree for {name}, and none to tell.",
    "I counted the lights of {name} from the hill tonight, as I used to do when I was small. I counted one. It was mine.",
    "Complaint the 212th, to whoever is still in charge of {name}:\n\nNobody is in charge of {name}.",
    "A traveler asked me the way to {name}. I said, 'You are standing in it.' He looked around for quite some time.",
    "We were so proud of {name}. You should know that first, before the rest.",
    "This is my eleventh attempt to explain what happened here. The other ten were kinder.",
    "Do not trust the maps of {name}. I drew them, and I was paid to leave things out.",
    "The bells of {name} have not been rung in a year. Last night I heard them, and so did the dog.",
    "If my son should come looking for me at {name}, tell him I waited as long as the bread did.",
    "Lesson for today: {name}. Spell it. Now write down what it was, before we all forget.",
    "I swore an oath to defend {name} until relieved. I should like, very much, to be relieved.",
    "They buried the founder of {name} standing up, so that he could keep an eye on things. I went to look. He has turned around.",
    "Expedition notes, day 40. We have found {name}. We had been camped in it since day 31.",
    "Nobody believes that I lived in {name}. I have started to carry a brick.",
    "In the beginning there was one hearth, and one stubborn woman, and she called it {name}.",
    "The physician says that I should write down what frightens me.\n\n1. {name}.",
    "I have locked up {name} for the night. I do this every night. There is no one to lock out, but one likes to keep things regular.",
    "Of the three hundred who dwelt in {name}, I was by far the worst at hide and seek. That is the only reason I am here to write this.",
    "My lord asked for a poem in praise of {name}. Here is as far as I got:\n\n'O.'",
    "Found: one glove, near the gates of {name}. Lost: everyone else.",
    "It is said a place dies twice, once when the people go, and once when its name is last spoken. So: {name}. {name}. {name}.",
    "The rats left {name} in good order, two by two, with the old ones in the middle. We ought to have packed that same night.",
    "I have been the mayor of {name} since Tuesday. There was no vote. There was no one else.",
    "You have found {name}. It took me nineteen years, two horses and a marriage. I hope that you had an easier time of it.",
    "Whoever told you that there was treasure at {name} was right, and was not your friend.",
    "I painted {name} every year on the same day. Laid side by side the pictures show it plainly. I only wish I had laid them side by side.",
    "Testimony of {who}, taken at the inn, as the witness would not go back to {name} to give it there.",
    "What I miss most about {name} is the noise. You never think it will be the noise.",
    "They offered me gold to forget {name}. I took it. I have forgotten how much.",
    "Rule one of {name}: be home by dark. We never asked the reason. We were good children.",
    "The last cart left {name} this morning. I waved. I had told them I would be on it.",
]
FALLS = [
    "The lamps went out one street at a time, and none who went to relight them came back.",
    "We dug where the stone was warm. We should have wondered why it was warm.",
    "First the water failed. Then the wells began to whisper.",
    "They did not break the gates. Someone opened them from within.",
    "The ground shook for nine days. On the tenth it was silent, and that was worse.",
    "No army came. We simply grew fewer, each winter, until the place was too large for us.",
    "It was the wheat. It came up black, and we were hungry, and we ate it.",
    "Two brothers both wanted to rule. They each got half, and neither half could stand up alone.",
    "A stranger came in from the rain and asked to stay the night. We said yes. That is all I know for certain.",
    "Our debts came due all at once, and not all of them were owed to people.",
    "The young ones went to see the world, and wrote to say that it was very good.",
    "There was singing under the floor. It was lovely. People went down to hear it better.",
    "We built one story too many. The wise woman told us which one. We laughed, and we built it.",
    "The sleepers could not be woken. Each morning, there were a few more of them.",
    "The tax was one coin, then two, then a son. After that there was nobody left to tax.",
    "Something had been holding the dark back, and we'd never thought to ask what it was, or to thank it.",
    "The birds stopped landing here. We made jokes about it for a whole summer.",
    "A plague, the priests said. But the sick were all smiling.",
    "We went to war over the color of a flag. We won. I can't remember what color it was.",
    "One day the road simply stopped bringing people.",
    "We woke it. I will not write down what. It has very good ears.",
    "The treasury was opened, and it was empty, and had been for a hundred years. After that nobody would pretend any more.",
    "The mist came up to the walls and stayed. Those who walked into it sounded happy, for a little while.",
    "Our dead began to come home. They meant no harm. They only wanted their houses back.",
]
# Nobody was born in a pit, a pyramid or a tree: these have their own (opening, history) pairs.
WILD = {
    "nether": [("{name} was not built here. It was not here on Monday.", "It came up through the ground in one night, walls and lamps and all, and the grass has been going red ever since."),
               ("My compass spins in {name}. So does my stomach.", "There is a door in the middle of it, taller than a church and the color of a bruise. It hums. They come out of it when it rains."),
               ("Do not dig for coal in {name}. The coal digs back.", "We thought it was a meteor. Then the meteor lit its street lamps."),
               ("To the Surveyor General: I regret that {name} must be added to the map.", "I have marked it in red. The ink was black when I began."),
               ("They sell nothing in {name}, and they would like all your gold.", "Grandfather walked in wearing his gold tooth and his gold ring, and walked out again. He says manners had nothing to do with it."),
               ("The snow does not settle on {name}.", "On the far side of that door, they say, is a hole of exactly this size, with grass in the bottom, and a very surprised cow.")],
    "strip": [("I have worked at {name} since before it was a hole.", "There was a hill here. I used to eat my lunch on it. I am told that I have now eaten my lunch on it, and also under it."),
              ("Wages book, {name}. Deductions: candles, boots, and singing.", "The seam ran out in the spring. The owners said dig deeper, so we dug deeper, and in the autumn the drill went through into nothing."),
              ("Dear Mother, {name} is very large and I am quite well.", "They have stopped the great shovel. Nobody will say why. The driver walked up all the ramps without his coat and has not come back for it."),
              ("Notice to all hands at {name}: the bottom bench is closed. This is not a holiday.", "The company sent a man in a good hat to look at what we'd found. He looked. He signed everything over to us and left on the next cart."),
              ("They said {name} would last a hundred years. It did eleven.", "We took out the coal, and then the iron, and then the gold. After that there was only one thing left down there, and it wasn't ours to take."),
              ("Surveyor's note: {name} is now deeper than it is legal.", "I dropped a plumb line from the rim each morning. One morning it came back up with the knot tied differently.")],
    "pit": [("I have measured {name} with forty ropes tied end to end. I need more rope.", "It was here before the first people. They found the stair already cut, and already worn."),
            ("They call it {name}. My grandmother just called it 'No.'", "Each spring the elders lowered a basket of bread. Each spring it came up empty, and neatly folded."),
            ("Log of the descent into {name}. Party of nine. I'll keep count as we go.", "Nine went down. Nine camped at the second landing. Ten had breakfast."),
            ("If you are reading this at the edge of {name}, take three steps back. Good. Now we can talk.", "It gets a little wider every year. The ones who measured it moved away without telling anyone why."),
            ("I threw my wedding ring into {name}. This morning it was on my windowsill.", "People used to bring it their troubles. It took them all, and it began to get heavy."),
            ("The Guild asks what {name} is for. I would rather ask who.", "The builders wouldn't take gold. They wanted to be let off going back down.")],
    "pyramid": [("I carried stones for {name} for thirty years. I was never once told what goes in the middle.", "On the day it was finished, the priests went in to give thanks. We were told to wait. We waited for a season."),
                ("Rubbing taken from the lowest step of {name}. The scholar who made it is resting. He'll be resting for some time.", "It was not built to keep us out. We read the carvings backward. It was built to keep the sun from looking in."),
                ("Day 12. The guides will go no nearer to {name}. They have asked to be paid now, while I have hands.", "The rains came late one year, so the priests offered more. The rains still came late. There was a great deal of more."),
                ("Nine steps for the nine skies, says the song of {name}. I've climbed it. There are ten.", "The last king went in to speak with his fathers. We can hear that they're still arguing."),
                ("My rival got to {name} before me. I found his hat, and then, further along, the rest of his theory.", "The jungle took it in a single summer. It was in a hurry to cover it up.")],
    "tree": [("I leaned my cart against {name} when I was a boy. The cart is now forty feet up.", "Kings came to cut it down. It has some of their axes yet, grown over, like splinters."),
             ("The leaves of {name} fall upward, some nights. I've stopped telling people.", "A village lived in its branches once. They came down one by one, to marry, and forgot the way back up."),
             ("Botanical notes. Subject: {name}. Height: yes.", "It was planted over something. You don't plant a thing that size for the shade."),
             ("I asked {name} a question when I was nine. I'm eighty now, and I believe it's about to answer.", "In the year of the great fire everything burned but this. The fire went around. It looked embarrassed.")],
}
AGES = [                                                                       # a city that nothing happened to, except time
    "People ask what disaster it was. There wasn't one. A roof went, and nobody was living under it. Then the next one.",
    "My grandmother's grandmother was the last baby born here. They rang the bell for her. The bell has since fallen down.",
    "I've counted the walls that are taller than I am. There were thirty when I was young. This year there are eleven, and I have not grown.",
    "The river trade moved, then the bakers, then everyone who liked bread. The stones stayed. The stones are in no hurry.",
    "Nothing burned it. Nobody sacked it. It rained, that's all. It rained for eight hundred years.",
    "Half the farms round about are built out of this city. You can tell which ones. They have very grand doorsteps.",
    "An oak is growing in what was the treasury. It is the only thing in the whole place still making money, if you count acorns.",
    "The last keeper of the gate locked it behind him each night until he died. By then there was no wall on either side of it.",
]
STARS = [
    "A star fell on us. It came at noon, brighter than the sun, and where the great houses stood there was a hole with fire in it.",
    "We had prayed for a sign. It was a very large sign. It landed on the temple quarter.",
    "The astronomer ran through the streets in his nightshirt, shouting numbers. We'd just begun to laugh when it got light.",
    "For a week there was a second moon, and it grew. On the last night you could have read a book by it.",
]
# {to} the other place, {way} a bearing, {far} paces, {at} coordinates. Each sends the reader on from one site.
ROADS = [
    "Those who could walk went {way}, to {to}, some {far} paces from here.\n\nMy map marks it near\n{at}.",
    "I have hidden my savings and my hopes in {to}. Go {way} for {far} paces. You may keep the hopes.\n\n{at}",
    "There is an older place than this. {to}, {way} of here. The surveyors put it at\n{at}\nand would not go back to check.",
    "My brother went to {to}. He sent one letter. It said only:\n\n{at}\n\nand on the back: 'Bring rope.'",
    "On a clear day, look {way}. You won't see {to}. It is {far} paces off. But look anyway. I always do.\n\n{at}",
    "Carved on the back of the door:\n\n{at}\n\nIt took me a year to learn that it meant {to}.",
    "If you must go somewhere, go {way}. {far} paces will bring you to {to}, and to better company than mine.\n\n{at}",
    "We traded with {to} once. Their carts came from the {way}. Then the carts came with no one driving them.\n\n{at}",
    "I dreamed of {to} three nights running, so I measured it out. {far} paces, {way}.\n\n{at}\n\nI have not dared go and see.",
    "Payment for this book is owed to a scribe at {to}. If you are passing:\n\n{at}\n\nTell him that I am good for it.",
    "The refugees took a vote. North, said some. Home, said others. They went {way}, to {to}.\n\n{at}",
    "Torn from an atlas:\n\n'...{to}, being {far} paces {way} of the last safe inn...'\n\n{at}",
    "The smoke you used to see to the {way} was {to}. You used to see it.\n\n{at}",
    "I leave my maps to my niece. The one she'll want is of {to}.\n\n{at}\n\nThe stain is wine. Most of it is wine.",
    "They sent for help to {to}, {far} paces {way}. The rider got there. I've often wondered what he found, that he never came back to tell us.\n\n{at}",
    "A prisoner told me this in exchange for bread: there's a way in to {to} that nobody guards.\n\n{at}",
    "My mother's people came from {to}. She'd turn her chair to the {way} in the evenings and wouldn't say why.\n\n{at}",
    "The pigeons all fly {way}. I followed them one autumn, {far} paces, as far as {to}. They had more sense than to go in.\n\n{at}",
    "Scratched under the table, where a child might sit:\n\nTHE GOOD PLACE IS {to}\n{at}\nDONT TELL",
    "You'll have noticed the arrow cut in the floor. It points {way}. It is pointing at {to}, and we never found out who cut it.\n\n{at}",
    "Ask any smuggler for the {way} run, and he will say he's never heard of {to}. Then he'll ask how you heard.\n\n{at}",
    "I should have gone to {to} when I was young. {far} paces! I have walked further to borrow a pan.\n\n{at}",
    "The king's own seal is on this order: that {to} be struck from every map. So here it is.\n\n{at}",
    "Half of the key is here. I gave the other half to a woman who was going {way}, to {to}. There is no lock. I only wanted a reason to follow her.\n\n{at}",
]
WHY = {
    "city": ["Its markets are quiet now, but the dead beneath its streets were buried rich.", "Mind the towers. The stairs were built by the lowest bidder.",
             "Go into the great church, and then go under it.", "Everyone ran, and nobody runs carrying the silver."],
    "hold": ["The dwarves there delved deeper than they ever admitted. Look for the great stair.", "Dwarves lock the front of a thing, and forget the back.",
             "There is a bridge in there with fire under it. Do not stop halfway to look.", "They buried their kings with the light on."],
    "castle": ["Its lord trusted no bank and no heir. Search below the keep.", "It never fell to a siege. That should worry you more than it does.",
               "The dungeon has more rooms than the castle does.", "They say the lord still dines there. They say he is not a picky eater."],
    "strip": ["You could lose a cathedral in it. Take the ramps, and mind the carts.", "They left half the ore showing in the walls. Ask yourself what would make a miner do that.",
              "The scaffolds are quicker than the road, in both directions.", "Ride the rails down if you like. Look at the brake before you do."],
    "pit": ["A stair goes down and down, to a place where the rock itself burns.", "Drop a stone in, and then go and have your supper. You'll be back before it lands.",
            "Whoever cut those steps was going to a great deal of trouble to meet something.", "Keep to the wall. The wall is the side that is there."],
    "ruins": ["Little stands there now but cellar walls. Dig where the earth has filled them.", "You could walk straight over it and only think the ground was uneven.",
              "Rain took the houses. It didn't take what was under them.", "Bring a shovel, and bring some respect."],
    "nether": ["The door in the middle of it still opens. I did not go and see where.", "Follow the red grass. Stop when your boots begin to smoke.", "Wear something gold, if you have it. It won't help with all of them.",
               "Whatever you kill there, more will come. Go in quickly, and come out the same way."],
    "sky": ["Look up. No road goes there, and no stair. You will have to build one, or find wings.", "I can give you the spot. I can't give you the height.",
            "When its shadow crossed our fields, we used to wave.", "Pieces of it come down now and then. So it must be up there still."],
    "fortress": ["Its gate is cut into the mountain, and behind the gate the mines go down to the fire.", "The soldiers held the front. No one was watching the bottom.",
                 "The mountain is the wall. It has never once been taken. It was left.", "The garrison dug for iron. Later on, they dug to get away from what they'd dug up."],
    "carved": ["What you took for a cliff has windows. Knock at the bottom, and keep climbing until you run out of mountain.", "One stair joins all of it, from the cells to the sky. They charged a toll at every landing.",
               "The passages are narrow because they were cut by hand, by people who were not paid by the yard.", "From the great hall you may go up or down. Most of us were only ever invited to go up."],
    "pyramid": ["Watch the floor. The priests hid their plates among the paving, and the walls listen for a footstep.", "Every step in it was thought about by somebody who didn't like you.",
                "If a chest is too easy to reach, let somebody else reach it.", "The jungle has eaten everything but the traps."],
    "tree": ["You can climb it from the inside. What the roots are wrapped around, I never dared to touch.", "It was old when the hills were put in.",
             "From the top you can see where you ought to have gone instead.", "Knock before you go in. It's only manners."],
}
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
PARTINGS = [
    "Take what you find. Gold is no use to ghosts.", "Walk softly. Not everything here is asleep.", "Light your torches as you go, and count them on the way back.",
    "Remember us.", "If you hear hammering below, turn around.", "The candle is nearly done, and so am I.", "Please put this back where you found it. Somebody else will need it.",
    "I had more to say, but it's at the door.", "Burn this. Or don't. I'm hardly in a position to insist.", "Eat something. You look thin. They always look thin.",
    "There. That's all of it. I feel no better.", "If you meet anyone who asks for me, you haven't.", "Shut the gate behind you. Old habits.",
    "Do not read this part aloud.", "I was happy here. Put that down too.", "The rest of the page is blank. I have checked it twice.",
    "Whatever it offers you, ask for it in writing.", "I'm going for a walk. I shan't need the lamp.", "Tell it better than I did.",
    "Forgive us. We thought that we had more time.", "Sharpen your sword. Then hope you've wasted the effort.", "And that, your honor, is why the cow was on the roof.",
    "Leave a flower, if you see one. It needn't be a good one.", "I've left the kettle where you can find it.",
]
TITLES = ["The Fall of {name}", "Last Days of {name}", "A Record of {name}", "What Befell {name}", "{name}, Remembered", "The Truth About {name}", "On Leaving {name}", "My Years at {name}",
          "{name}: A Warning", "A Farewell to {name}", "Before {name} Was Lost", "The {name} Papers", "Found at {name}", "Who Remembers {name}?", "The Silence at {name}", "Lines on {name}",
          "Leave {name} Alone", "{name} by Lamplight", "Letters from {name}", "The Ghosts of {name}", "Nobody Goes to {name}", "{name}, With Regrets", "The Last of {name}", "Ask Me About {name}",
          "Once, at {name}", "The Keys of {name}", "{name} in Winter", "A Short Book on {name}", "Concerning {name}", "Down with {name}!", "{name}: Errata", "The Road from {name}"]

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
RUMOUR = [
    "A peddler told me there is a place {way} of here: {to}. He would not sit with his back to it.",
    "On clear evenings I walk out to the {way} and don't quite look at {to}.",
    "My grandmother always said never go {way}. I asked her what was there. '{to},' she said, and spat.",
    "A boy came by with mud to his knees, asking the road to {to}. I pointed him {way}. I've felt badly about it since.",
    "The wolves won't hunt to the {way}. That'll be {to}. Wolves are no fools.",
    "Some nights there's a light to the {way}, where {to} would be. I close the shutter and I deal the cards.",
    "Found an old coin in the bean patch, stamped with the name of {to}. It must have walked here from the {way}.",
    "They used to invite me to {to}, just {way} of here. I'm sorry now that I never went. I'm glad, too.",
]
SIGNOFF = [
    "Stranger: eat what you like. Shut the door after you.", "If I am out, the stew is not poisoned. Probably.", "Take the food. Leave the bed.",
    "Back soon. Or not. Water the beans.", "Wipe your feet. I shall know.", "You may borrow the axe. I've counted the axes.",
    "If the bed's still warm, I'm hiding behind the woodpile. Please go away.", "Help yourself to the potatoes. Do not help yourself to the chair.",
    "Do sit down. Then do get up again, and be on your way.", "Whatever the goat has told you, it isn't true.",
    "The third floorboard creaks. That's all right. It's meant to.", "Close the lid, or the mice will write to me about it.",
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
        self.pointed, self.people = {}, set()
        self.sights = [s for s in sites if s.kind == "marvel"]              # each is hinted at once, in the nearest clue book to spare
        deck = lambda n, c, e=False: Deck(rng, used, n, c, e)
        self.opening, self.fall, self.star = deck("open", OPENINGS, True), deck("fall", FALLS, True), deck("star", STARS, True)
        self.age = deck("age", AGES, True)
        self.wild = {k: deck("wild-" + k, v, True) for k, v in WILD.items()}
        self.road, self.parting = deck("road", ROADS, True), deck("part", PARTINGS, True)
        self.why = {k: deck("why-" + k, v) for k, v in WHY.items()}
        self.title = deck("title", TITLES, True)
        self.live = {(w, k): deck(f"{w}-{k}-", v, w != "why") for w, d in (("open", lives.OPEN), ("now", lives.NOW), ("road", lives.ROADS), ("why", lives.WHY), ("part", lives.PARTING), ("title", lives.TITLES))
                     for k, v in d.items()}
        for w, v in (("open", mysteries.OPEN), ("now", mysteries.NOW), ("road", mysteries.ROADS), ("why", mysteries.WHY), ("part", mysteries.PARTING), ("title", mysteries.TITLES)):
            self.live[w, "vanished"] = deck(f"{w}-vanished-", v, True)
        self.riddle, self.odd = deck("riddle", mysteries.GREAT), deck("odd", mysteries.SMALL)
        self.witch, self.gone, self.witchy = deck("witch", lives.WITCH), deck("gone", lives.GONE), deck("wtitle", lives.WITCH_TITLES, True)
        self.secret = {k: deck("secret-" + k, v) for k, v in SECRETS.items()}
        self.tales = Deck(rng, used, "tale:", [])
        self.tales.all = {t[0]: t for t in TALES + lives.TALES}
        self.tales.left = [k for k in rng.shuffled(self.tales.all) if "tale:" + k not in used]
        self.note, self.rumour, self.signoff = deck("note", HERMIT), deck("rumour", RUMOUR), deck("bye", SIGNOFF, True)
        self.notes = deck("notes", NOTES, True)

    def near(self, s, n):
        return sorted((o for o in self.major if o is not s), key=lambda o: (o.x - s.x) ** 2 + (o.z - s.z) ** 2)[:n]

    def full(self, s):
        return lore.KIND_NAME.get(s.kind, "{}").format(s.name)

    def item(self, title, author, pages):
        pages = [p for q in pages for p in lore._split(_caps(q))]
        pg = [{"raw": nbt.s(p if self.dv >= 4325 else json.dumps(p))} for p in pages]
        return {"id": nbt.s("minecraft:written_book"), "count": nbt.i(1), "components": nbt.d({
            "minecraft:written_book_content": nbt.c(title=nbt.c(raw=nbt.s(title[:32])), author=nbt.s(author), pages=nbt.lst(nbt.COMPOUND, pg))})}

    def clue(self, s, secret):
        """The one book that names its site, says how it fell, or who has it now, and points to another."""
        r, folk = self.rng, state(s)
        for _ in range(40):
            who = lore.person(r, s.kind)
            if who not in self.people: break
        self.people.add(who)
        f = dict(name=s.name, full=self.full(s), who=who)
        if folk: first, fell = self.live["open", folk].draw(), self.live["now", folk].draw()
        elif s.kind in WILD: first, fell = self.wild[s.kind].draw()
        else: first, fell = self.opening.draw(), (self.star if getattr(s, "crater", False) else self.age if getattr(s, "aged", False) else self.fall).draw()
        pages = [first.format(**f) + "\n\n" + fell]
        near = self.near(s, 5)
        if near:
            o = min(near, key=lambda q: (self.pointed.get(q.name, 0), near.index(q)))       # spread the clues, so every place is pointed to
            self.pointed[o.name] = self.pointed.get(o.name, 0) + 1
            far = round(((o.x - s.x) ** 2 + (o.z - s.z) ** 2) ** .5, -1)
            them = state(o)
            pages.append((self.live["road", them] if them else self.road).draw().format(to=self.full(o), way=lore.bearing(s, o), far=int(far), at=f"X {round(o.x, -1)}, Z {round(o.z, -1)}"))
            why = (self.live["why", "strong" if getattr(o, "level", 0) > 2 else them] if them else self.why[o.kind]).draw()
            if why: pages.append(why)                                    # a very large world runs out: better to leave it out than say it twice
        see = min(self.sights, key=lambda q: (q.x - s.x) ** 2 + (q.z - s.z) ** 2, default=None)
        if see and ((see.x - s.x) ** 2 + (see.z - s.z) ** 2) ** .5 < 1500:
            self.sights.remove(see)
            t = marvels.CATALOGUE[see.piece].hint.format(way=lore.bearing(s, see))
            pages.append(t[0].upper() + t[1:])
        told = self.secret[secret].draw() if secret else None
        if told: pages.append(told.format(**f))
        pages.append((self.live["part", folk] if folk else self.parting).draw() + f"\n\n- {who}")
        short = re.sub("^the ", "", s.name)
        t = (self.live["title", folk] if folk else self.title).draw(lambda t: len(t.format(name=short)) <= 32)
        title = t.format(name=short) if t else short
        return self.item(title, who, pages)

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
        kind = "small" if s.kind in ("eyrie", "cave", "monument") else s.kind
        folk = "@" + str(getattr(getattr(s, "near", None) or s, "folk", None))
        # Tales written for this kind of place come first, so they are not used up by accident elsewhere.
        t = self.tales.draw(lambda t: t[2] and folk in t[2]) if self.rng.ch(.75) else None
        t = t or (self.tales.draw(lambda t: t[2] and kind in t[2]) if self.rng.ch(.6) else None)
        t = t or self.tales.draw(lambda t: not t[2]) or self.tales.draw(lambda t: t[2] and kind in t[2])
        if not t: return None
        near = self.near(s, 6)
        there = self.rng.pick(near).name if near else "the coast"
        return self.item(t[0], t[1], [p.format(here=s.name, there=there) for p in t[3]])

    def hermit(self, s):
        folk = getattr(s, "folk", None)
        if s.kind == "hut" and folk == "illagers":
            a = self.witch.draw()
            return a and self.item(self.witchy.draw(), "a Lady of Parts", [a])
        a = self.note.draw() if folk else self.gone.draw() or self.note.draw()
        if not a: return None
        pages, near, r = [a], self.near(s, 1), self.rng
        if near and r.ch(.5):
            q = self.rumour.draw()
            if q: pages.append(q.format(to=self.full(near[0]), way=lore.bearing(s, near[0])))
        first = s.name.split("'")[0]
        who = f"{first} {r.pick(HERMIT_AS)}"
        return self.item(self.notes.draw().format(who=first), who, pages + [self.signoff.draw() + f"\n\n- {who}"])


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
            b = s.box                                                 # an aqueduct's far end is no place for a city's only clue
            home = [q for q in mine if b[0] <= q[0]["x"][1] <= b[-2] and b[1] <= q[0]["z"][1] <= b[-1]]
            if home:
                mine.remove(home[0]); put(n, home[0], scribe.clue(s, ctx.secret))
            else:
                e = _in_chest(world, s)
                if e is None:
                    world.log(f"  Note: no place for a clue book in {s.name}")
                else:
                    if "LootTable" in e:
                        e.pop("LootTable"); e.pop("LootTableSeed", None)
                        e["Items"] = nbt.lst(nbt.COMPOUND, [{"Slot": nbt.b(k), "id": nbt.s("minecraft:" + i), "count": nbt.i(q)} for k, i, q in ((4, "torch", 9), (11, "bread", 4), (15, "gold_ingot", 3))])
                    have = {i["Slot"][1] for i in e["Items"][1][1]}
                    e["Items"][1][1].append({"Slot": nbt.b(min(set(range(27)) - have)), **scribe.clue(s, ctx.secret)})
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
