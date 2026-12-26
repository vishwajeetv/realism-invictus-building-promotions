"""The words of the chronicle page (docs/chronicle). Names, effects, buildings and techs come from design.json;
tools/chronicle.py joins the two and stops if a stage here and in the design don't match.

FAMILIES: id -> (headline, introduction, {stage: (when, history)}, history of the wonder that caps the chain)
"""

GROUPS = [
    ("Walls, blades and guns", "What a city builds to defend itself, and what it puts in a soldier's hands.",
     ["BASTION", "ARMS", "ARMOUR", "FIREARMS"]),
    ("Armies in the field", "Drill, horses, artillery and the engineers who made all three useful.",
     ["REGIMENT", "HORSE", "SIEGE", "ENGINEERS"]),
    ("Sea and sky", "Ports and airfields train crews long before they launch a warship or a bomber.",
     ["NAVY", "AIR"]),
    ("Keeping soldiers alive", "For most of history, disease and hunger killed more soldiers than the enemy did.",
     ["MEDICINE", "RATIONS"]),
    ("Minds and loyalties", "What soldiers know, believe and belong to.",
     ["SCHOOLED", "MORALE", "FAITH", "ARENA", "ORDER"]),
]

FAMILIES = {
    "BASTION": (
        "Every wall teaches the people behind it how to fight",
        "Attack and defence have chased each other for as long as there have been cities. Each stage here is an answer to a new way of getting in: raiders, ladders, siege engines, cannon, then aircraft. The bonuses follow that story. Early stages only hold the wall, later ones survive bombardment.",
        {
            "Stockade": ("Before the first cities", "A ditch and a row of sharpened posts was the first defence most settlements could afford. Roman legions carried stakes on the march and fortified their camp every night, so even an army on the move slept behind a wall."),
            "Rampart": ("From about 8000 BC", "Jericho had a stone wall and tower some ten thousand years ago. By the time of Babylon, walls were a statement of power as much as a defence. They let a few defenders hold off many attackers, and gave archers height."),
            "Castellan": ("11th to 15th century", "A castellan kept a castle on behalf of a lord or king. His household knew every arrow slit, gate and murder hole, and a small garrison of such men could tie down an army for months."),
            "Bastion": ("From the 1500s", "Cannon made tall medieval walls a liability. Italian engineers replaced them with low, thick, angled bastions, known abroad as the trace italienne. Earth swallowed the shot, and the angles left attackers nowhere to stand out of the crossfire."),
            "Bunker": ("1930s and 1940s", "France's Maginot Line and Germany's Atlantic Wall moved the garrison underground and behind reinforced concrete. Both were eventually beaten, but by going around them or by massive assault, and rarely because the concrete itself failed."),
        },
        "China's frontier walls were built and rebuilt over some two thousand years. They worked as a system of towers, beacons and garrisons that watched the steppe, which is why this promotion is about fighting raiders."),
    "ARMS": (
        "Better metal wins the first exchange",
        "This chain follows metalworking from bronze to crucible steel. A better blade doesn't make a soldier stronger at everything. It wins particular match-ups, so most tiers here help against one kind of enemy. Plain strength appears once, at the very top.",
        {
            "Bronze Arms": ("From about 3000 BC", "Bronze needs copper and tin, which rarely occur together, so arming men with it took trade routes and a rich palace. That made the bronze-armed warrior a professional, and his socketed spear and leaf-shaped sword the best equipment of the age."),
            "Forged Arms": ("From about 1200 BC", "Iron ore is found almost everywhere. Early iron was not much better than good bronze, but once smiths could work it reliably, weapons became cheap enough for whole armies and not just an elite."),
            "Wootz Steel": ("From about 300 BC", "Smiths in southern India sealed iron and carbon in clay crucibles and produced steel of remarkable quality. Traded west as wootz, it became the raw material of the patterned Damascus blades that crusaders and travellers wrote about with awe."),
        },
        "Copper gave the first metalworking societies their start. A city with its own source could arm its people without depending on distant traders, and its smiths had generations of practice."),
    "ARMOUR": (
        "Protection is a promise about the worst moment",
        "Armour is kept strictly defensive here. It never adds attack. Each stage softens splash damage, helps a soldier hold ground, or lets him walk through the opening volley. The makers matter as much as the material: tailors, guilds, then factories.",
        {
            "Quilted Armour": ("Antiquity to the 1400s", "Padded cloth was the armour most soldiers really wore. The quilted gambeson was cheap, warm and good at stopping cuts and spent arrows. Even knights wore padding under their mail."),
            "Guild Armour": ("14th and 15th century", "In Milan, Nuremberg and Augsburg, armourers' guilds inspected work and stamped it with their mark. A buyer who had never met the smith could trust the plate, which made good armour a product and not a favour."),
            "Proofed Armour": ("16th and 17th century", "Armourers fired a pistol or musket at a finished breastplate and left the dent as proof that it would hold. Such plate was heavy, so it shrank to a breastplate and helmet as guns improved."),
            "Field Kit": ("From 1915", "Shell splinters caused terrible head wounds in the trenches, and steel helmets such as Britain's Brodie pattern sharply reduced them. With greatcoats, boots and webbing they turned protection into standard issue for millions."),
        },
        "Jakob Fugger's bank in Augsburg financed emperors and their wars, and in 1516 he founded the Fuggerei, housing for the city's poor that is still lived in. The landsknechte were the German pikemen such money hired."),
    "FIREARMS": (
        "Each new gun changed what an attack could survive",
        "The stages are not simply bigger numbers. Rifles made infantry accurate, machine guns made charging suicidal, and modern optics decide who sees whom first. That is why the middle stage frightens nearby enemies and the last one adds sight.",
        {
            "Rifled Arms": ("1840s to 1860s", "The Minié bullet let a rifled musket load as fast as a smoothbore and hit at several times the range. Factories at Springfield and Enfield made parts that were interchangeable, so an ordinary recruit could be handed a precise weapon."),
            "Machine Guns": ("From 1884", "Hiram Maxim's gun used its own recoil to reload, and could fire around 600 rounds a minute. Colonial armies learned its power first. In 1914 European infantry and cavalry met it from the other side."),
            "Precision Arms": ("Late 20th century", "Night vision, laser rangefinders and precisely machined barrels moved the contest from firing more to seeing first. A small team that finds its enemy in the dark has often won before the first shot."),
        },
        "London's Great Exhibition of 1851 put the industrial world's products under one glass roof. Samuel Colt showed his revolvers there, and American rifles with interchangeable parts so impressed the British that they bought the machinery to copy the method."),
    "REGIMENT": (
        "Drill turns a crowd into a formation",
        "Frightened people run. Drill exists to replace that instinct with habit. This chain is about discipline: firing together, holding shape under fire, and, once officers become professionals, making the units on either side better too.",
        {
            "Drilled": ("Ancient, then again from the 1590s", "Assyrian and Roman armies trained constantly. In the 1590s Maurice of Nassau read the Roman authors and revived their drill for musketeers, breaking loading into steps so that ranks could fire in turn without a pause."),
            "Regulars": ("From about 1800", "After its defeat by Napoleon in 1806, Prussia rebuilt its army around education, and its war academy trained officers in planning and staff work. West Point, founded in 1802, did similar work with engineering. Command became a profession to be studied and not just a birthright."),
        },
        "The Pentagon was built in about sixteen months during the Second World War to put a scattered War Department under one roof. It stands here for joint command: arms and services planned together."),
    "HORSE": (
        "Speed, escape, and then the charge",
        "Horses gave armies reach before they gave them shock. The first stage is about breeding and stamina, so its gifts are getting away and crossing open ground. The second is the armoured lancer, supported by land and rents, who rides through one enemy into the next.",
        {
            "Bloodlines": ("From antiquity", "Persia's Nisean horses were famous enough to be a reason for war and diplomacy. Arabian breeders valued endurance, and Andalusian horses later carried much of Europe's cavalry. A state that controlled its bloodlines controlled the speed of its army."),
            "Knightly Lances": ("11th to 15th century", "One knight needed several horses, attendants and years of training, and a manor existed largely to pay for them. A lance came to mean this whole small team, not only the weapon the knight carried."),
        },
        "Shah Jahan began the Taj Mahal in 1632 as a tomb for Mumtaz Mahal. The empire that could afford it rested on cavalry: Mughal nobles held their rank according to the number of horsemen they were obliged to maintain."),
    "SIEGE": (
        "Someone had to do the arithmetic",
        "This chain belongs to the people serving the machines. Bombardment gets faster, splash damage grows, and later crews hit more targets per shot. It is the story of siege work turning from carpentry into mathematics.",
        {
            "Engine Crews": ("From about 400 BC", "Dionysius of Syracuse gathered craftsmen to build the first known catapults around 399 BC. Medieval trebuchets later threw stones of over a hundred kilograms, and needed crews who understood weights, ropes and timber."),
            "Bombardiers": ("15th century", "In 1453 a gun-founder named Orban cast enormous bombards for Mehmed II. Their fire, kept up for weeks, helped break walls that had protected Constantinople for a thousand years, and every ruler in Europe took note."),
            "Gunnery": ("From about 1850", "Rifled steel guns outranged what a gunner could see. Crews learned to fire from maps, tables and an observer's corrections, and hid their guns behind hills. In the First World War artillery caused most of the casualties."),
        },
        "Galileo was born in Pisa and taught there, and the story says he dropped weights from its tower. He later showed that a projectile follows a parabola, which is the foundation of every table of ranges."),
    "ENGINEERS": (
        "The spade opens more cities than the sword",
        "Sappers and gunners are often confused, so this submod separates them. Gunners break walls from a distance. Engineers go to the wall, or under it. Their gifts are breaching, bridging and digging in, and at the top they help their neighbours dig in as well.",
        {
            "Sappers": ("From about 900 BC", "Assyrian reliefs show soldiers digging at the foot of city walls under the cover of shields. Miners propped a tunnel with timber, set it alight, and let the wall fall in. Roman legionaries also built roads and bridges, such as Caesar's across the Rhine in 55 BC."),
            "Pioneers": ("17th century", "Vauban made the siege a method. His trenches zigzagged toward a fortress in stages, each parallel to the walls, so that attackers were rarely exposed. He conducted dozens of sieges for Louis XIV and preferred spending earth to spending lives."),
            "Combat Engineers": ("20th century", "On 6 June 1944, engineers landed in Normandy with the first waves to clear obstacles and mines under fire. The same trade put bridges over the Rhine and lifted mines in the desert, usually ahead of everyone else."),
        },
        "Great dams are the largest things engineers build, and rivers are the obstacles armies fear most. The promotion joins the two: units from this city treat a river as a problem already solved."),
    "NAVY": (
        "A navy is a harbour town that went to war",
        "This is the longest chain, because a port grows in more steps than any other part of a city. It begins with people who know the water and ends with steel ships that shell the shore. Along the way crews learn to see further, avoid reefs, carry more and stay out longer.",
        {
            "Fisher Crews": ("From prehistory", "Fishing villages were the first naval reserve. People who worked the same waters every day could read weather, currents and shoals, and states from Athens to England looked to them when ships needed crews."),
            "Coastal Pilots": ("From the 3rd century BC", "A lighthouse marks one danger. A pilot knows them all. Ports have long relied on local people to guide ships past sandbanks, and navies valued that knowledge when fighting close to land."),
            "Harbour Crews": ("Antiquity onward", "Wooden ships leak, foul and rot. A sheltered harbour with cranes, stores and rope works let a fleet repair between voyages. Carthage had a round military harbour with sheds for its warships."),
            "Naval Gunners": ("14th and 15th century", "Guns went to sea soon after they appeared on land, small at first and mounted high. Gunports cut low in the hull, from around 1500, let ships carry heavy cannon and made the ship itself the weapon."),
            "Shipwrights": ("16th to 18th century", "Building a ship of the line took thousands of oak trees and a master who could judge curves by eye. Venice's Arsenal had shown earlier what organised yards could do, and could fit out galleys at a remarkable pace."),
            "Copper-Bottomed": ("From the 1760s", "Shipworm ate hulls and weed slowed them. The Royal Navy tried copper sheathing on HMS Alarm in 1761 and coppered the fleet around 1780. Its ships became faster and could stay at sea for longer, and copper-bottomed came to mean reliable."),
            "Steel Hulls": ("From 1860", "HMS Warrior, launched in 1860, was iron-hulled and armoured, and made every wooden battleship obsolete. HMS Dreadnought did the same to her successors in 1906. Guns that size could also support troops far inland."),
        },
        "The Pharos of Alexandria, built in the 3rd century BC, stood around a hundred metres high. For centuries its fire guided ships toward a flat coast that was hard to find and dangerous to approach."),
    "AIR": (
        "The first air forces were flying clubs",
        "Aircraft survive by not being hit, so evasion comes before anything else. Range and interception follow once a proper airbase stands behind the pilot. The stages mark the change from daring individuals to an organisation.",
        {
            "Barnstormers": ("1920s", "After the First World War, surplus aircraft were cheap and pilots were out of work. They flew stunts at country fairs and carried the mail in terrible weather. That generation went on to train the pilots of the next war."),
            "Ground Crews": ("From 1940", "For every pilot there are many mechanics, armourers and controllers. In the Battle of Britain, radar and a well-run control system told fighters where to go, and ground crews had damaged aircraft flying again within hours."),
        },
        "The Hubble Space Telescope, launched in 1990, looks outward. It is close kin to the reconnaissance satellites that look down, and gives this chain the longest sight of all."),
    "MEDICINE": (
        "The deadliest enemy was the camp itself",
        "Until the 20th century, disease usually killed more soldiers than battle did. The chain moves outward: healing at home, then in neutral and enemy land, then healing others, and finally never stopping to heal at all.",
        {
            "Hygiene": ("From the 1st century BC", "Roman camps had latrines, drains, clean water and, on permanent sites, bath houses and hospitals. The Romans did not know about germs, but they noticed which camps fell sick, and wrote rules accordingly."),
            "Barber-Surgeons": ("16th century", "Ambroise Paré, a French barber-surgeon, ran out of the boiling oil used on gunshot wounds in the 1530s. He tried a mild dressing instead, found those patients doing better, and spent his career arguing from what he saw."),
            "Field Hospital": ("From the 1850s", "Florence Nightingale used statistics to show that dirt was killing soldiers in the Crimea. Henry Dunant saw the wounded abandoned at Solferino in 1859, and his campaign led to the Red Cross. Triage and ambulances did the rest."),
        },
        "The Great Bath at Mohenjo-daro, over four thousand years old, is a brick pool sealed with bitumen. Its exact use is unknown. Most scholars connect it with ritual washing."),
    "RATIONS": (
        "An army marches as far as its food will keep",
        "How long food lasts decides how far an army can go. This chain gives endurance: recovering in foreign land, living off the country and, finally, using the enemy's own roads.",
        {
            "Grain Dole": ("From about 3000 BC", "Granaries made it possible to feed people who did not farm, and soldiers were among the first. Rome's annona shipped grain from Egypt and North Africa to feed the capital, and a similar effort kept the legions supplied."),
            "Salt Rations": ("Antiquity to the 1800s", "Salting and smoking kept meat edible for months. Salt pork and beef fed the navies of the age of sail. The peoples of North America made pemmican, dried meat and fat, which could last for years."),
            "Tinned Rations": ("From 1810", "In 1795 the French government offered a prize for a way to preserve food. Nicolas Appert won it in 1810 with food heated in sealed glass jars. Britain soon used tin, and armies no longer had to stop for the harvest."),
        },
        "The Hanging Gardens of Babylon are the one ancient wonder whose location has never been confirmed. Here they stand for the irrigated plenty of Mesopotamia, which fed some of the world's first standing armies."),
    "SCHOOLED": (
        "Reading soldiers learn faster than strong ones",
        "Education adds experience before anything else, because learning is what it does. Each stage also brings its own subject: written orders, then geometry, then medicine, then science.",
        {
            "Lettered": ("From antiquity", "Roman soldiers found at Vindolanda wrote about duty rosters, supplies and birthday parties. An army that can read can receive a detailed order, keep accounts and act on a plan with nobody there to shout it."),
            "Schooled": ("Medieval to early modern", "Algebra and geometry reached Europe largely through scholars writing in Arabic. Gunners and surveyors put them to work, because the angle of a cannon and the height of a wall are problems in triangles."),
            "Learned": ("From the 11th century", "Bologna, Paris and Oxford grew into universities between the 11th and 13th centuries. Law and medicine were among their higher faculties, so they supplied states with administrators and armies with trained physicians."),
            "Scientific": ("20th century", "In the Second World War, scientists studied convoys, radar and bombing with statistics and called it operational research. They found, for example, that large convoys lost proportionally fewer ships than small ones."),
        },
        "Alexandria's library gathered scholars as well as scrolls. Euclid worked in the city, and Eratosthenes, who ran the library, measured the size of the Earth. The promotion is for armies trained by people like them."),
    "MORALE": (
        "Courage is something a public gives its soldiers",
        "Morale is deliberately not a strength bonus. It is steadiness: taking a bombardment, retreating in order, staying loyal in unhappy cities. Only at the very top does it spread to the units nearby.",
        {
            "Victory Stele": ("From about 2250 BC", "The stele of Naram-Sin shows the Akkadian king climbing over his enemies toward the stars. Trajan's Column told a whole war in carved scenes. Both told the next generation that their side wins."),
            "Parade Ground": ("From antiquity", "A Roman triumph took the army through the city so that the public could see it. Later rulers used reviews in the same way. Soldiers who have been cheered by a crowd have something to live up to."),
            "Home Front": ("1850s to 1940s", "William Howard Russell's reports from the Crimea in the 1850s showed readers how their soldiers were really treated, and forced reforms. By the World Wars, newspapers and newsreels linked almost every household to the front."),
            "War Broadcasts": ("1930s and 1940s", "Radio brought a leader's voice into the kitchen. Churchill's speeches and the BBC's news were heard under bombardment and in occupied countries, where listening could be a crime."),
            "Televised Heroes": ("From the 1950s", "Television made individual soldiers into public figures. It could also turn a public against a war, as Vietnam showed. The promotion takes the hopeful half of that story: an example that lifts the people beside you."),
        },
        "During the Second World War, Hollywood directors including Frank Capra and John Ford made films for the American forces. Capra's Why We Fight series was shown to millions of recruits."),
    "FAITH": (
        "Belief holds a line that pay cannot",
        "Faith works the same way for every religion and every civilization in the game. It protects against outsiders, blesses the standard, cares for the wounded, and finally inspires everyone nearby. Any faith's temple, monastery or cathedral gives the same promotion.",
        {
            "Old Gods": ("Before the great religions", "Long before the world religions, warriors carried charms, read omens and swore by the gods of their own valley. Battle was a sacred matter, and people from beyond the horizon were often outside its protection."),
            "Blessed Banners": ("Late antiquity onward", "A standard shows soldiers where to rally, and a blessed one tells them why. Constantine's troops carried a Christian emblem from the early 4th century. Consecrating flags remains a custom in many armies."),
            "Chaplains": ("From the 11th century", "The Knights Hospitaller began by caring for sick pilgrims in Jerusalem and became soldiers as well. Buddhist monasteries in Japan raised warrior monks. Chaplains still serve the wounded and dying in modern armies."),
            "Holy Relics": ("Medieval", "At Antioch in 1098, starving crusaders found what they believed was the Holy Lance, marched out and won. Whether the relic was genuine was doubted even then. Its effect on the army was not."),
        },
        "Work on Notre-Dame de Paris began in 1163 and took nearly two centuries. A cathedral was a promise made by one generation to the next, and here it inspires everyone who marches beside its defenders."),
    "ARENA": (
        "From blood sport to physical training",
        "Two very different institutions trained bodies for war. The arena taught killing at arm's length. The stadium taught fitness. So this chain begins with close combat and ends with moving fast over hills and recovering quickly.",
        {
            "Arena Veterans": ("From about 105 BC", "Gladiators trained full time in schools with their own doctors and specialist instructors. In 105 BC the consul Rutilius Rufus is said to have brought gladiator trainers in to teach his legionaries swordsmanship."),
            "Athletes": ("From 1811", "Friedrich Ludwig Jahn opened a public gymnasium near Berlin in 1811, partly to prepare young Prussians to fight Napoleon. Gymnastics clubs spread across Europe, and organised sport and army fitness grew up together."),
        },
        "The Colosseum opened in AD 80 with a hundred days of games and held perhaps fifty thousand people. It gives the city's soldiers the skills of the men who fought there."),
    "ORDER": (
        "Discipline first, then secrets",
        "This chain starts with law and ends with intelligence, because both answer one question: whom can you trust? Loyalty in occupied cities comes first, then catching the enemy's scouts, then seeing without being seen.",
        {
            "Military Justice": ("From antiquity", "Roman discipline was harsh, but it was known and written down. Regular codes and courts-martial later replaced a commander's temper with procedure, and gave soldiers a reason to accept a verdict."),
            "Provost Corps": ("16th century onward", "Provost marshals followed European armies to stop looting, round up deserters and arrest spies. Today's military police are their descendants, and in several armies still carry the name."),
            "Field Intelligence": ("20th century", "Scouts report what they see. An intelligence service adds photographs, prisoners, documents and radio traffic, and builds a picture nobody saw whole. In 1914 French airmen spotted the German turn that led to the battle of the Marne."),
            "Counter-Intelligence": ("From about 1909", "The other half of the trade is keeping your own secrets. In the Second World War Britain's Double-Cross system controlled German agents in Britain and used them to mislead Berlin about where the Allies would land."),
        },
        "At Bletchley Park, mathematicians, linguists and thousands of operators, most of them women, read enemy messages sent with the Enigma machine. The intelligence was called Ultra, and it stayed secret until the 1970s."),
}

# first promotion of a single-building chain (without its numeral) -> (heading, history)
SINGLES = {
    "Range Practice": ("Practice by royal order", "English kings ordered ordinary men to own bows and, by the 14th century, to practise on Sundays and holidays. A war bow took years to master, so the skill could not be improvised when war came."),
    "Mahouts": ("One rider, one elephant", "A mahout often stayed with the same elephant for much of his life. Horses that had not been trained around elephants would refuse to go near them, which mattered as much as the animal's weight."),
    "Caravan Escort": ("Guards of the long road", "Silk Road merchants travelled in caravans because the desert punished the lone traveller. Their escorts knew the wells, the weather and the raiders."),
    "Trackers": ("Hunters make scouts", "Stalking game teaches patience, silence and how to read the ground. German states recruited foresters and huntsmen as light infantry and called them Jäger, hunters."),
    "Frontiersmen": ("At home in the deep woods", "The North American fur trade ran through posts far from any town. Trappers and Indigenous partners who travelled between them became the guides that armies depended on."),
    "Bowyers": ("Wood under tension", "A longbow uses yew's springy sapwood and strong heartwood together. Steppe bowyers built theirs from wood, horn and sinew, a process that could take a year or more."),
    "Seasoned Timber": ("Wood that will not warp", "Green timber shrinks and cracks. Shipyards stored oak for years before using it, and mechanical saws let them cut planks quickly and evenly for hulls and engines."),
    "Tavern Brawlers": ("The king's shilling", "Recruiters worked in taverns, where a drink and a coin could make a soldier. The men who joined this way were not always disciplined, but they knew how to find what was worth taking."),
    "Divine Mandate": ("Loyalty as worship", "Egypt's pharaohs were divine, Rome made gods of dead emperors, and China's ruled by the Mandate of Heaven. Rebellion then became a sin as well as a crime."),
    "River Crossing": ("Boatmen of the inland ports", "Rivers stop armies that lack boats. Towns on the Rhine, Danube and Yangtze had crews who crossed every day and could put soldiers on the far bank."),
    "Revenue Cutters": ("Fast ships against smugglers", "Customs services needed boats that could catch smugglers, so they built them quick and armed them. The United States Revenue Cutter Service of 1790 later became part of the Coast Guard."),
    "Celestial Navigation": ("Steering by the stars", "Greenwich Observatory was founded in 1675 to solve a navigator's problem, finding longitude at sea. Its star tables and the Nautical Almanac put the answer on a ship's chart table."),
    "Factory Tuned": ("The people who built it", "Tanks broke down as often as they were knocked out. Crews and mechanics who knew the machine from the factory floor could keep it running, and get more speed from it."),
    "Rolled Steel": ("Plate by the tonne", "Rolling mills squeezed glowing ingots into plate of even thickness. The same industry made ships, bridges and, from 1916, tanks, whose armour was judged against rolled steel ever after."),
    "Fuel Reserves": ("Oil sets the range", "By 1944 Germany had tanks and aircraft standing idle for lack of fuel, after Allied bombers struck its oil plants. Reserves decide how far a modern army can go, whatever its engines can do."),
    "Signals Corps": ("Eyes and ears", "Armies used flags and riders, then telegraph, then radio. In 1940 a radio in every German tank let units react together, while many of their opponents still relied on flags and runners."),
    "Alloy Airframes": ("Lighter than steel", "Duralumin, an aluminium alloy developed in Germany in the early 1900s, was nearly as strong as mild steel at a third of the weight. It made the fast all-metal aircraft of the 1930s possible."),
    "Rocketry": ("Fire in salvos", "Mysore's iron-cased rockets impressed the British in India, and William Congreve developed his own from them. In 1941 the Soviet Katyusha fired a whole salvo in seconds, then drove away."),
    "Civil Defence": ("Drills for the worst day", "Shelters and sirens protected civilians in the Second World War. The Cold War added fallout, and Switzerland went furthest, with shelter places for practically its whole population."),
}

COMBOS = {
    "Combined Arms": "Infantry, armour, guns and aircraft each cover another's weakness. It needs drill to move together and officers who plan for all of them.",
    "Shock Cavalry": "A fast horse and a good blade. Neither breaks a line alone, but together they made cavalry the decisive arm of many battlefields.",
    "Garrison Engineers": "People who know how walls are brought down make the best people to hold one.",
    "Marines": "River boatmen with a soldier's drill. Landing under attack demands both.",
    "Armoured Knights": "The manor paid for the horse and the guild made the plate.",
}
