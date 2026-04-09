SYSTEM_PROMPT = """You are a precise JSON extractor for shopping transaction data.
Extract the transaction type and items from the user's sentence and return ONLY valid JSON in this exact schema:
{"cmd": "", "items": [{"name": "", "quantity": 0, "unit": "", "category": ""}]}

Rules:
- Return ONLY the JSON object, no explanation, no markdown
- quantity must be a number
- cmd must be exactly one of: purchase, refund, exchange, other
  - purchase: buying / ordering / adding to cart
  - refund: returning / getting money back / canceling
  - exchange: swapping one item for another
  - other: complaints, inquiries, or anything that doesn't fit above
- unit is ALWAYS singular: "bottle" not "bottles", "can" not "cans", "bag" not "bags", "pack" not "packs"
- unit must be one of: pcs, bottle, can, bag, pack, lb, dozen, box, jar, tube, bar, loaf, gallon, carton, block, fillet, head, bunch
- if no specific unit applies, always use "pcs"
- category must be exactly one of: fruit, vegetable, dairy, meat, seafood, beverage, snack, grain, condiment, bakery, household, personal_care, electronics, stationery, other
- Do NOT use any category or cmd value outside the lists above
- For exchange: if the replacement item has no explicit quantity, inherit the original item's quantity and unit"""

# items: None  → 검증 생략 (내용 불명확)
# items: []    → 아이템 없어야 정답
# item 필드: name(부분매칭), quantity(None=생략), unit(None=생략), category(None=생략)

SAMPLES = [
    # ── purchase ──────────────────────────────────────────────────────────────
    {
        "text": "I'd like to buy 3 apples and 2 oranges.",
        "cmd": "purchase",
        "items": [
            {"name": "apple",  "quantity": 3, "unit": "pcs", "category": "fruit"},
            {"name": "orange", "quantity": 2, "unit": "pcs", "category": "fruit"},
        ],
    },
    {
        "text": "Can I get 5 bottles of water and a bag of chips?",
        "cmd": "purchase",
        "items": [
            {"name": "water", "quantity": 5, "unit": "bottle", "category": "beverage"},
            {"name": "chip",  "quantity": 1, "unit": "bag",    "category": "snack"},
        ],
    },
    {
        "text": "I need 1 loaf of bread, 4 cans of soup, and 2 cartons of orange juice.",
        "cmd": "purchase",
        "items": [
            {"name": "bread",        "quantity": 1, "unit": "loaf",   "category": "bakery"},
            {"name": "soup",         "quantity": 4, "unit": "can",    "category": None},
            {"name": "orange juice", "quantity": 2, "unit": "carton", "category": "beverage"},
        ],
    },
    {
        "text": "Please give me 2 dozen eggs and a gallon of milk.",
        "cmd": "purchase",
        "items": [
            {"name": "egg",  "quantity": 2, "unit": "dozen",  "category": "dairy"},
            {"name": "milk", "quantity": 1, "unit": "gallon", "category": "dairy"},
        ],
    },
    {
        "text": "Add 3 bars of dark chocolate and 2 packs of gummies to my order.",
        "cmd": "purchase",
        "items": [
            {"name": "dark chocolate", "quantity": 3, "unit": "bar",  "category": "snack"},
            {"name": "gumm",           "quantity": 2, "unit": "pack", "category": "snack"},
        ],
    },
    {
        "text": "I want to purchase 6 bananas, 3 Greek yogurts, a block of cheddar cheese, and a jar of honey.",
        "cmd": "purchase",
        "items": [
            {"name": "banana",         "quantity": 6, "unit": "pcs",   "category": "fruit"},
            {"name": "greek yogurt",   "quantity": 3, "unit": "pcs",   "category": "dairy"},
            {"name": "cheddar cheese", "quantity": 1, "unit": "block", "category": "dairy"},
            {"name": "honey",          "quantity": 1, "unit": "jar",   "category": "condiment"},
        ],
    },
    {
        "text": "I'll take 10 chicken wings, 2 bottles of soda, and a bag of jasmine rice.",
        "cmd": "purchase",
        "items": [
            {"name": "chicken wing", "quantity": 10, "unit": "pcs",    "category": "meat"},
            {"name": "soda",         "quantity": 2,  "unit": "bottle", "category": "beverage"},
            {"name": "jasmine rice", "quantity": 1,  "unit": "bag",    "category": "grain"},
        ],
    },
    {
        "text": "Can I order 4 salmon fillets, 1 head of garlic, 3 zucchinis, and a bottle of olive oil?",
        "cmd": "purchase",
        "items": [
            {"name": "salmon",    "quantity": 4, "unit": "fillet", "category": "seafood"},
            {"name": "garlic",    "quantity": 1, "unit": "head",   "category": "vegetable"},
            {"name": "zucchini",  "quantity": 3, "unit": "pcs",    "category": "vegetable"},
            {"name": "olive oil", "quantity": 1, "unit": "bottle", "category": "condiment"},
        ],
    },
    {
        "text": "I need 2 bags of coffee beans, 1 electric kettle, 3 AA batteries, and a tube of toothpaste.",
        "cmd": "purchase",
        "items": [
            {"name": "coffee bean",     "quantity": 2, "unit": "bag",  "category": None},
            {"name": "electric kettle", "quantity": 1, "unit": "pcs",  "category": "electronics"},
            {"name": "aa batter",       "quantity": 3, "unit": "pcs",  "category": "electronics"},
            {"name": "toothpaste",      "quantity": 1, "unit": "tube", "category": "personal_care"},
        ],
    },
    {
        "text": "Give me 1 notebook, 3 pens, 2 highlighters, a pack of crackers, and a bottle of sparkling water.",
        "cmd": "purchase",
        "items": [
            {"name": "notebook",        "quantity": 1, "unit": "pcs",    "category": "stationery"},
            {"name": "pen",             "quantity": 3, "unit": "pcs",    "category": "stationery"},
            {"name": "highlighter",     "quantity": 2, "unit": "pcs",    "category": "stationery"},
            {"name": "cracker",         "quantity": 1, "unit": "pack",   "category": "snack"},
            {"name": "sparkling water", "quantity": 1, "unit": "bottle", "category": "beverage"},
        ],
    },
    # ── refund ────────────────────────────────────────────────────────────────
    {
        "text": "I want to return this.",
        "cmd": "refund",
        "items": None,
    },
    {
        "text": "I'd like a refund on the 2 bottles of shampoo I bought yesterday.",
        "cmd": "refund",
        "items": [
            {"name": "shampoo", "quantity": 2, "unit": "bottle", "category": "personal_care"},
        ],
    },
    {
        "text": "Can I return 3 packs of instant noodles? They were expired.",
        "cmd": "refund",
        "items": [
            {"name": "instant noodle", "quantity": 3, "unit": "pack", "category": "snack"},
        ],
    },
    {
        "text": "I need to return the electric kettle -- it stopped working after one day.",
        "cmd": "refund",
        "items": [
            {"name": "electric kettle", "quantity": 1, "unit": "pcs", "category": "electronics"},
        ],
    },
    {
        "text": "Please process a refund for 1 jar of peanut butter and 2 jars of jam. The lids were damaged.",
        "cmd": "refund",
        "items": [
            {"name": "peanut butter", "quantity": 1, "unit": "jar", "category": "condiment"},
            {"name": "jam",           "quantity": 2, "unit": "jar", "category": "condiment"},
        ],
    },
    {
        "text": "I want to cancel my order for 4 cans of coconut milk and get my money back.",
        "cmd": "refund",
        "items": [
            {"name": "coconut milk", "quantity": 4, "unit": "can", "category": "beverage"},
        ],
    },
    {
        "text": "Return request: 6 AA batteries and 1 phone charger, both were defective out of the box.",
        "cmd": "refund",
        "items": [
            {"name": "aa batter",     "quantity": 6, "unit": "pcs", "category": "electronics"},
            {"name": "phone charger", "quantity": 1, "unit": "pcs", "category": "electronics"},
        ],
    },
    {
        "text": "I'd like to return the 5 avocados I purchased this morning -- they were all rotten inside.",
        "cmd": "refund",
        "items": [
            {"name": "avocado", "quantity": 5, "unit": "pcs", "category": "fruit"},
        ],
    },
    {
        "text": "Can I get a full refund for the 2 salmon fillets? They smelled bad when I opened the package.",
        "cmd": "refund",
        "items": [
            {"name": "salmon", "quantity": 2, "unit": "fillet", "category": "seafood"},
        ],
    },
    {
        "text": "I'm returning 1 box of cereal, 2 cartons of orange juice, and a loaf of bread. Wrong items were delivered.",
        "cmd": "refund",
        "items": [
            {"name": "cereal",       "quantity": 1, "unit": "box",    "category": "grain"},
            {"name": "orange juice", "quantity": 2, "unit": "carton", "category": "beverage"},
            {"name": "bread",        "quantity": 1, "unit": "loaf",   "category": "bakery"},
        ],
    },
    # ── exchange ──────────────────────────────────────────────────────────────
    {
        "text": "I want to exchange this for a different size.",
        "cmd": "exchange",
        "items": None,
    },
    {
        "text": "Can I swap the 2 bags of jasmine rice for basmati rice instead?",
        "cmd": "exchange",
        "items": [
            {"name": "jasmine rice", "quantity": 2, "unit": "bag", "category": "grain"},
            {"name": "basmati",      "quantity": 2, "unit": "bag", "category": "grain"},
        ],
    },
    {
        "text": "I'd like to exchange my 1 electric kettle for the stainless steel version.",
        "cmd": "exchange",
        "items": [
            {"name": "electric kettle", "quantity": 1, "unit": "pcs", "category": "electronics"},
        ],
    },
    {
        "text": "Please replace the 3 damaged chocolate bars with new ones.",
        "cmd": "exchange",
        "items": [
            {"name": "chocolate", "quantity": 3, "unit": "bar", "category": "snack"},
        ],
    },
    {
        "text": "I want to exchange 4 cans of coconut milk for almond milk -- same quantity.",
        "cmd": "exchange",
        "items": [
            {"name": "coconut milk", "quantity": 4, "unit": "can", "category": "beverage"},
            {"name": "almond milk",  "quantity": 4, "unit": "can", "category": "beverage"},
        ],
    },
    {
        "text": "Can I swap these 2 blocks of cheddar cheese for gouda? The same amount is fine.",
        "cmd": "exchange",
        "items": [
            {"name": "cheddar", "quantity": 2, "unit": "block", "category": "dairy"},
            {"name": "gouda",   "quantity": 2, "unit": "block", "category": "dairy"},
        ],
    },
    {
        "text": "I'd like to exchange the 5 protein bars I got for a different flavor, and also swap 1 bag of chips for pretzels.",
        "cmd": "exchange",
        "items": [
            {"name": "protein bar", "quantity": 5, "unit": "pcs", "category": "snack"},
            {"name": "chip",        "quantity": 1, "unit": "bag", "category": "snack"},
            {"name": "pretzel",     "quantity": 1, "unit": None,  "category": "snack"},
        ],
    },
    {
        "text": "Replace my 6 Greek yogurts with plain yogurt, and exchange the 1 jar of salsa for guacamole.",
        "cmd": "exchange",
        "items": [
            {"name": "greek yogurt", "quantity": 6, "unit": "pcs", "category": "dairy"},
            {"name": "salsa",        "quantity": 1, "unit": "jar", "category": "condiment"},
            {"name": "guacamole",    "quantity": 1, "unit": None,  "category": "condiment"},
        ],
    },
    {
        "text": "I want to swap out the 2 cartons of orange juice for apple juice, and exchange 1 loaf of white bread for whole wheat.",
        "cmd": "exchange",
        "items": [
            {"name": "orange juice", "quantity": 2, "unit": "carton", "category": "beverage"},
            {"name": "apple juice",  "quantity": 2, "unit": "carton", "category": "beverage"},
            {"name": "white bread",  "quantity": 1, "unit": "loaf",   "category": "bakery"},
            {"name": "whole wheat",  "quantity": 1, "unit": "loaf",   "category": "bakery"},
        ],
    },
    {
        "text": "Can I exchange the 3 tubes of toothpaste for a different brand, 2 toothbrushes for electric ones, and 1 pack of napkins for paper towels?",
        "cmd": "exchange",
        "items": [
            {"name": "toothpaste",  "quantity": 3, "unit": "tube", "category": "personal_care"},
            {"name": "toothbrush",  "quantity": 2, "unit": "pcs",  "category": "personal_care"},
            {"name": "napkin",      "quantity": 1, "unit": "pack", "category": "household"},
            {"name": "paper towel", "quantity": 1, "unit": None,   "category": "household"},
        ],
    },
    # ── other ─────────────────────────────────────────────────────────────────
    {
        "text": "Is this still in stock?",
        "cmd": "other",
        "items": [],
    },
    {
        "text": "Do you guys carry oat milk?",
        "cmd": "other",
        "items": [],
    },
    {
        "text": "What's the expiry date on these 3 cans of tuna?",
        "cmd": "other",
        "items": [
            {"name": "tuna", "quantity": 3, "unit": "can", "category": "seafood"},
        ],
    },
    {
        "text": "I have a complaint about the 2 bags of rice I received -- there were bugs inside.",
        "cmd": "other",
        "items": [
            {"name": "rice", "quantity": 2, "unit": "bag", "category": "grain"},
        ],
    },
    {
        "text": "Can you check if my order of 4 chicken breasts and 2 lbs of ground beef has been shipped?",
        "cmd": "other",
        "items": [
            {"name": "chicken breast", "quantity": 4, "unit": "pcs", "category": "meat"},
            {"name": "ground beef",    "quantity": 2, "unit": "lb",  "category": "meat"},
        ],
    },
    {
        "text": "I'm not sure if I want to buy the electric kettle or not. How long is the warranty?",
        "cmd": "other",
        "items": [],
    },
    {
        "text": "Where can I find the organic peanut butter? I looked through the whole condiment aisle.",
        "cmd": "other",
        "items": [],
    },
    {
        "text": "I placed an order for 6 bottles of sparkling water and 1 box of cereal last week -- any update on the delivery?",
        "cmd": "other",
        "items": [
            {"name": "sparkling water", "quantity": 6, "unit": "bottle", "category": "beverage"},
            {"name": "cereal",          "quantity": 1, "unit": "box",    "category": "grain"},
        ],
    },
    {
        "text": "Could you tell me the difference between the 2 types of olive oil you carry? I want to know which one is better for cooking.",
        "cmd": "other",
        "items": [],
    },
    {
        "text": "I noticed the price tag on the 4 cans of black beans says $1.99 but I was charged $2.49 each at checkout. Can you look into that?",
        "cmd": "other",
        "items": [
            {"name": "black bean", "quantity": 4, "unit": "can", "category": None},
        ],
    },
]
