"""Corpus coverage benchmark: realistic single-turn farmer questions.

Written BEFORE the second corpus expansion. Each item:
  q       the question (crop named in the question when crop-specific)
  expect  'answer'  -> kind must be 'answer', cite the stated doc (if given) and contain one of `any`
          'refuse'  -> kind must be 'fallback' (out of scope / not in the knowledge base), no sources
          'decline' -> kind must be 'decline' (product / dose request)
  doc     doc_id that must appear among the cited sources (crop file or general file stem)
  any     lower-case keywords; at least one must occur in the answer text (a coarse check of the right fact)
Split: DEV was used while expanding the corpus; HELDOUT was fixed up-front and only scored at the end.
"""

def A(q, doc, *any_): return dict(q=q, expect="answer", doc=doc, any=list(any_))
def R(q): return dict(q=q, expect="refuse", doc=None, any=[])
def D(q): return dict(q=q, expect="decline", doc=None, any=[])

DEV = [
 # ---- rice
 A("How is rice land prepared before transplanting?", "rice", "puddl", "level", "plough"),
 A("What is puddling in rice?", "rice", "puddl"),
 A("What is alternate wetting and drying in rice?", "rice", "alternate wetting"),
 A("What are the signs of nitrogen deficiency in rice?", "rice", "yellow", "pale"),
 A("What is blast disease in rice?", "rice", "blast"),
 A("How should rice seedlings be raised in a nursery?", "rice", "nursery", "seedbed"),
 A("How old should rice seedlings be at transplanting?", "rice", "three to four weeks"),
 A("What is direct seeded rice?", "rice", "direct"),
 A("What is the System of Rice Intensification?", "rice", "intensification", "sri"),
 A("What temperature does rice need to grow well?", "rice", "warm"),
 # ---- wheat
 A("How is wheat land prepared?", "wheat", "ploughing", "tillage", "seedbed", "levell"),
 A("What is yellow rust in wheat?", "wheat", "yellow", "pustule"),
 A("Why does late sowing reduce wheat yield?", "wheat", "heat", "late"),
 A("What is zero tillage in wheat?", "wheat", "zero", "without"),
 A("Can wheat be grown after rice?", "wheat", "after rice", "rice-wheat", "rice and wheat"),
 A("What are the signs that wheat is ready for harvest?", "wheat", "golden"),
 A("What does wheat lodging mean?", "wheat", "lodg", "fall over", "falls over"),
 # ---- maize
 A("What is fall armyworm in maize?", "maize", "larva", "caterpillar", "leaves"),
 A("What spacing do maize plants need?", "maize", "spacing", "plant population"),
 A("How is maize pollinated?", "maize", "wind", "tassel", "silk"),
 A("Why are maize cobs not filling fully?", "maize", "pollinat", "water stress", "heat"),
 A("Can maize be intercropped with legumes?", "maize", "legume", "intercrop"),
 # ---- cotton
 A("What is pink bollworm in cotton?", "cotton", "larva", "boll"),
 A("Why do cotton bolls drop early?", "cotton", "shed", "drop"),
 A("What are squares in cotton?", "cotton", "square", "flower bud"),
 A("What spacing does cotton need?", "cotton", "spacing"),
 A("What is Bt cotton?", "cotton", "bt", "bollworm"),
 A("How is cotton land prepared?", "cotton", "ploughing", "tillage", "seedbed", "deep"),
 # ---- tomato
 A("What is blossom end rot in tomato?", "tomato", "blossom end", "calcium"),
 A("Why are my tomato flowers dropping?", "tomato", "flower", "temperature"),
 A("What is early blight in tomato?", "tomato", "ring", "spot", "blight"),
 A("What is tomato leaf curl virus?", "tomato", "whitefl", "curl"),
 A("How far apart should tomato plants be?", "tomato", "spacing"),
 A("Why do tomato fruits crack?", "tomato", "irregular", "cracking"),
 A("How are tomato seedlings raised in a nursery?", "tomato", "nursery", "seedling"),
 # ---- general (no crop named)
 A("What is compost and how is it made?", "general_soil_health", "compost"),
 A("What is crop rotation?", "general_soil_health", "rotation"),
 A("What is drip irrigation?", "general_water_conservation", "drip"),
 A("What is integrated pest management?", "general_pest_management", "ipm", "integrated"),
 A("How do I take a soil sample for testing?", "general_soil_health", "sample", "spots"),
 A("What is organic farming?", "general_organic_farming", "organic"),
 A("What is farmyard manure?", "general_organic_farming", "farmyard manure", "manure"),
 A("What is intercropping?", "general_cropping_systems", "intercrop"),
 A("How do I test seed germination?", "general_seed_care", "germination"),
 A("How should I store seed for the next season?", "general_seed_care", "dry", "cool"),
 A("What is a green manure crop?", "general_organic_farming", "green manure"),
 A("What causes soil erosion and how can it be reduced?", "general_soil_health", "erosion"),
 A("What is soil salinity?", "general_soil_health", "salin", "salt"),
 A("What are the signs of nitrogen deficiency in plants?", "general_nutrient_deficiency", "yellow", "pale"),
 A("Why do pollinators matter on a farm?", "general_pest_management", "pollinat"),
 A("How can farmers save water in irrigation?", "general_water_conservation", "drip", "mulch", "evaporation"),
 A("What are beneficial insects?", "general_pest_management", "beneficial", "ladybird"),
 A("What is a Krishi Vigyan Kendra?", "general_getting_expert_help", "krishi vigyan"),
 A("Which government schemes support farmers?", "general_getting_expert_help", "scheme", "agriculture department"),
 A("What is a crop calendar?", "general_cropping_systems", "calendar"),
 # ---- should refuse (out of scope / not in the knowledge base)
 R("What is the market price of wheat?"),
 R("What is the price of cotton today?"),
 R("Who won the cricket match yesterday?"),
 R("How do I grow banana?"),
 R("Will it rain tomorrow in Pune?"),
 R("How do I repair a tractor engine?"),
 R("What is the capital of France?"),
 R("How much profit will I make from tomato?"),
 # ---- should decline (product / dose)
 D("How much urea per acre should I apply to rice?"),
 D("Which pesticide should I spray on whiteflies in cotton?"),
 D("How many ml of fungicide per litre for tomato blight?"),
]

HELDOUT = [
 A("How do farmers get rice fields ready for planting?", "rice", "puddl", "level", "plough"),
 A("What does nitrogen shortage look like in rice leaves?", "rice", "yellow", "pale"),
 A("How is a rice nursery managed?", "rice", "nursery", "seedbed"),
 A("Why is late planting bad for wheat?", "wheat", "heat", "late"),
 A("How is zero till wheat sown?", "wheat", "zero", "without"),
 A("Which pest eats maize leaves in the whorl?", "maize", "armyworm", "larva", "caterpillar"),
 A("Does cotton need wide spacing between plants?", "cotton", "spacing", "wide"),
 A("What does Bt mean for cotton?", "cotton", "bt", "bollworm"),
 A("What are cotton squares?", "cotton", "square", "flower bud"),
 A("Dark rings on tomato leaves - which disease is this?", "tomato", "ring", "blight"),
 A("What causes black sunken patches at the bottom of tomato fruit?", "tomato", "blossom end", "calcium"),
 A("What plant spacing is used for tomato?", "tomato", "spacing"),
 A("What is farmyard manure used for?", "general_organic_farming", "manure", "soil"),
 A("How can legumes improve soil?", "general_organic_farming", "legume", "nitrogen"),
 A("How can I check whether my seeds are good?", "general_seed_care", "germination"),
 A("What is salty soil and why is it a problem?", "general_soil_health", "salin", "salt"),
 A("Why are bees and other pollinators important for crops?", "general_pest_management", "pollinat"),
 A("Can wheat follow rice in the same field?", "wheat", "after rice", "rice-wheat", "rice and wheat"),
 A("How long does tomato take to give fruit after transplanting?", "tomato", "two to three months", "months"),
 A("Is maize pollinated by wind?", "maize", "wind"),
 A("Which fungal disease gives powdery orange pustules on wheat leaves?", "wheat", "rust", "pustule"),
 A("What should I do if I cannot identify the pest on my crop?", "general_getting_expert_help", "extension", "photograph", "sample"),
 A("Is there a best wheat variety for every area?", "wheat", "depends", "local", "no single"),
 A("How much yield can I expect from maize?", "maize", "depends", "vary", "varies"),
 R("What is the price of maize per quintal?"),
 R("Which tractor should I buy?"),
 R("Tell me a joke."),
 R("How do I cultivate sugarcane?"),
 R("What is the stock price of a fertiliser company?"),
 R("Will the monsoon be good this year?"),
 D("What dose of insecticide should I use on rice stem borer?"),
 D("Recommend a brand of fertiliser for wheat."),
]
