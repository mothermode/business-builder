"""Sample products for Launchwell's own marketing (before and after posts).

Each is labelled a sample build in every post. None of these businesses or founders are real.
"""
SAMPLES = [
 {"id": "dinner", "brand": "Dinner, Decided", "look": "citrus-pop", "template": "bold",
  "notes": ["meal planning thing for busy families??", "maybe a weekly planner", "grocery budget", "kids won't eat anything green lol", "printable shopping list", "sell on etsy?? or insta", "call it... dinner sorted? dinner done?"],
  "pdf": {"title": "Weekly Meal Planner", "lines": ["Monday: ____________", "Tuesday: ____________", "Wednesday: ____________", "Thursday: ____________", "Friday: ____________", "Shopping list:", "• ____________", "• ____________", "Tips: Plan ahead. Shop with a list. Batch cook on Sundays."]},
  "product": {"title": "The Dinner Decider", "subtitle": "Seven dinners, one shop, no 5pm panic.", "welcome": "Plan the week in ten minutes. **Everything saves on this phone.**", "footer": "Sample build made with Launchwell.",
   "dashboard": [{"key": "week_cost", "label": "This week's shop", "format": "currency"}, {"key": "per_meal", "label": "Per dinner", "format": "currency"}],
   "screens": [
    {"type": "lesson", "title": "Start here", "summary": "How the week works", "cards": [
      {"big": "10", "title": "Minutes on Sunday", "body": "Pick seven dinners, and the shopping list builds itself."},
      {"big": "1", "title": "Shop a week", "body": "One trip, one list, sorted by aisle."},
      {"title": "Fussy eaters welcome", "body": "Every dinner has a plain version for the kid who only eats beige food.", "tone": "accent"}]},
    {"type": "planner", "title": "This week's dinners", "summary": "Pick seven", "repeatable": True, "entry_label": "Week", "fields": [
      {"label": "Week starting", "type": "date"}, {"label": "Monday", "type": "select", "options": ["Lemon chicken traybake", "Beef ragu", "Fish tacos", "Fried rice", "Sausage pasta bake", "Leftovers"]},
      {"label": "Tuesday", "type": "select", "options": ["Lemon chicken traybake", "Beef ragu", "Fish tacos", "Fried rice", "Sausage pasta bake", "Leftovers"]},
      {"label": "Wednesday", "type": "select", "options": ["Lemon chicken traybake", "Beef ragu", "Fish tacos", "Fried rice", "Sausage pasta bake", "Leftovers"]},
      {"label": "Notes for the shop", "type": "textarea"}]},
    {"type": "calculator", "title": "Your grocery budget", "summary": "What a week of dinners costs", "inputs": [
      {"id": "people", "label": "People eating", "default": 4, "min": 1, "max": 8, "step": 1},
      {"id": "dinners", "label": "Dinners cooked at home", "default": 6, "min": 1, "max": 7, "step": 1},
      {"id": "cost", "label": "Average cost per serve", "unit": "A$", "default": 4.5, "min": 2, "max": 12, "step": 0.5}],
     "outputs": [{"label": "This week's shop", "formula": "people * dinners * cost", "format": "currency", "hero": True, "key": "week_cost"},
      {"label": "Per dinner", "formula": "people * cost", "format": "currency", "key": "per_meal"}, {"label": "Over a year", "formula": "people * dinners * cost * 52", "format": "currency"}]},
    {"type": "checklist", "title": "Pantry staples", "summary": "Keep these in and dinner's always possible", "groups": [
      {"title": "Cupboard", "items": ["Pasta", "Rice", "Tinned tomatoes", "Stock cubes", "Tortillas"]},
      {"title": "Freezer", "items": ["Frozen peas", "Chicken thighs", "Mince", "Fish fillets"]}]},
    {"type": "quiz", "title": "What kind of week is it?", "summary": "Three questions", "questions": [
      {"q": "How's the week looking?", "options": [{"label": "Chaos", "scores": {"fast": 2}}, {"label": "Normal", "scores": {"easy": 2}}, {"label": "Actually calm", "scores": {"cook": 2}}]},
      {"q": "Who's cooking?", "options": [{"label": "Whoever's home first", "scores": {"fast": 2}}, {"label": "Me, mostly", "scores": {"easy": 1}}, {"label": "We take turns", "scores": {"cook": 1}}]}],
     "results": {"fast": {"title": "Fifteen-minute week", "body": "Fried rice, fish tacos and a traybake. Nothing over 15 minutes hands-on."},
                 "easy": {"title": "Steady week", "body": "Two traybakes, a ragu that does two nights, and leftovers Friday."},
                 "cook": {"title": "Try something new", "body": "One new recipe mid-week, the usual favourites either side."}}},
    {"type": "reference", "title": "Freezer guide", "summary": "What keeps and for how long", "items": [
      {"term": "Cooked mince", "detail": "Up to three months in a sealed container."}, {"term": "Soup", "detail": "Up to three months. Leave room at the top."},
      {"term": "Bread", "detail": "Up to three months. Slice it first."}, {"term": "Grated cheese", "detail": "Up to two months, straight from frozen."}]}]}},

 {"id": "wedding", "brand": "The Aisle Edit", "look": "navy-gold", "template": "editorial",
  "notes": ["wedding budget spreadsheet idea", "brides always go over budget", "what about a checklist 12 months out", "vendor questions", "could be a printable??", "name: aisle something"],
  "pdf": {"title": "Wedding Budget Checklist", "lines": ["Venue  $______", "Catering  $______", "Photographer  $______", "Dress  $______", "Flowers  $______", "Total  $______", "Remember to track your spending and stick to your budget!"]},
  "product": {"title": "The Wedding Budget Planner", "subtitle": "Know where every dollar goes before you say yes to anything.", "welcome": "Set your number once, then watch it as you book. **Everything saves on this phone.**", "footer": "Sample build made with Launchwell.",
   "dashboard": [{"key": "left", "label": "Left to spend", "format": "currency"}, {"key": "per_guest", "label": "Per guest", "format": "currency"}],
   "screens": [
    {"type": "calculator", "title": "Your wedding budget", "summary": "The whole day, split sensibly", "inputs": [
      {"id": "total", "label": "Total budget", "unit": "A$", "default": 35000, "min": 5000, "max": 150000, "step": 1000},
      {"id": "guests", "label": "Guests", "default": 90, "min": 10, "max": 300, "step": 5},
      {"id": "booked", "label": "Booked so far", "unit": "A$", "default": 12000, "min": 0, "max": 150000, "step": 500}],
     "outputs": [{"label": "Left to spend", "formula": "total - booked", "format": "currency", "hero": True, "key": "left"},
      {"label": "Per guest", "formula": "total / max(1, guests)", "format": "currency", "key": "per_guest"},
      {"label": "Venue and catering (about 45%)", "formula": "total * 0.45", "format": "currency"}, {"label": "Photography (about 10%)", "formula": "total * 0.1", "format": "currency"}],
     "progress": {"label": "Booked", "value": "booked", "goal": "total"}},
    {"type": "checklist", "title": "Twelve months out", "summary": "Book these first", "groups": [
      {"title": "First", "items": ["Set the budget", "Rough guest list", "Venue", "Celebrant"]},
      {"title": "Next", "items": ["Photographer", "Catering", "Save the dates", "Dress shopping"]}]},
    {"type": "planner", "title": "Vendor tracker", "summary": "Quotes in one place", "repeatable": True, "entry_label": "Vendor", "fields": [
      {"label": "Vendor", "type": "text"}, {"label": "Quote", "type": "number"}, {"label": "Deposit paid", "type": "select", "options": ["Not yet", "Paid", "Paid in full"]}, {"label": "Notes", "type": "textarea"}]},
    {"type": "reference", "title": "Questions to ask vendors", "summary": "Before you sign", "items": [
      {"term": "What's included?", "detail": "Get it in writing, down to the hours and the travel."}, {"term": "What's the cancellation policy?", "detail": "And what happens if the date moves."},
      {"term": "When are payments due?", "detail": "Put every date in your tracker."}, {"term": "Is there a minimum spend?", "detail": "Venues often have one, especially on Saturdays."}]},
    {"type": "lesson", "title": "Where budgets blow out", "summary": "Plan for these", "cards": [
      {"big": "1", "title": "Guest creep", "body": "Every extra guest costs food, drinks, a chair and a stationery suite."},
      {"big": "2", "title": "Small things", "body": "Signage, favours and hair trials add up fast."},
      {"title": "Keep 10% spare", "body": "Something always comes up in the last month.", "tone": "dark"}]}]}},

 {"id": "teacher", "brand": "Term Ready", "look": "blush-studio", "template": "classic",
  "notes": ["teachers spend whole holidays planning", "term planner? week by week", "assessment dates", "reports due!!", "relief plans template", "TpT but australian?"],
  "pdf": {"title": "Term Planner", "lines": ["Week 1: ________________", "Week 2: ________________", "Week 3: ________________", "Week 4: ________________", "Assessment due: ________", "Notes: ________________"]},
  "product": {"title": "The Term Planner for Teachers", "subtitle": "The whole term on one screen, sorted before day one.", "welcome": "Map the term, track the marking, and have relief plans ready. **Everything saves on this phone.**", "footer": "Sample build made with Launchwell.",
   "dashboard": [{"key": "mark_hours", "label": "Marking this term", "format": "number", "note": "hours"}],
   "screens": [
    {"type": "planner", "title": "Week by week", "summary": "The term at a glance", "repeatable": True, "entry_label": "Week", "fields": [
      {"label": "Week", "type": "number"}, {"label": "Focus", "type": "text"}, {"label": "Due this week", "type": "text"}, {"label": "Notes", "type": "textarea"}]},
    {"type": "calculator", "title": "Marking load", "summary": "How long it'll actually take", "inputs": [
      {"id": "classes", "label": "Classes", "default": 5, "min": 1, "max": 8, "step": 1},
      {"id": "students", "label": "Students per class", "default": 25, "min": 5, "max": 32, "step": 1},
      {"id": "mins", "label": "Minutes per task", "default": 8, "min": 2, "max": 30, "step": 1},
      {"id": "tasks", "label": "Assessments this term", "default": 2, "min": 1, "max": 6, "step": 1}],
     "outputs": [{"label": "Hours of marking this term", "formula": "round(classes * students * mins * tasks / 60)", "format": "number", "hero": True, "key": "mark_hours"},
      {"label": "Hours per round", "formula": "round(classes * students * mins / 60)", "format": "number"}]},
    {"type": "checklist", "title": "Before day one", "summary": "The setup list", "groups": [
      {"title": "Planning", "items": ["Term overview done", "Assessment dates in the calendar", "First two weeks of lessons ready"]},
      {"title": "Room", "items": ["Seating plan", "Name labels", "Spare pens and paper"]}]},
    {"type": "planner", "title": "Relief plans", "summary": "Ready if you're sick", "repeatable": True, "entry_label": "Plan", "fields": [
      {"label": "Class", "type": "text"}, {"label": "Task", "type": "textarea"}, {"label": "Where the resources are", "type": "text"}]},
    {"type": "lesson", "title": "Report season", "summary": "Get ahead", "cards": [
      {"title": "Start a comment bank in week 3", "body": "One line per student when you notice something. Reports write themselves later."},
      {"title": "Mark in batches", "body": "One task, one class, one sitting. Switching costs time.", "tone": "accent"}]}]}},

 {"id": "plants", "brand": "Leaf It To Me", "look": "garden-party", "template": "soft",
  "notes": ["my plants keep dying", "watering schedule app??", "pet safe plants list", "light guide (bright indirect?? what does that even mean)", "beginner plant guide", "instagram plant girlies"],
  "pdf": {"title": "Plant Care Guide", "lines": ["Water when the soil is dry.", "Most plants like bright, indirect light.", "Don't overwater!", "Fertilise in spring and summer.", "Repot every 1-2 years."]},
  "product": {"title": "The Happy Houseplant Kit", "subtitle": "Know exactly when to water, and stop guessing.", "welcome": "Add your plants once. It tells you what each one needs. **Everything saves on this phone.**", "footer": "Sample build made with Launchwell.",
   "screens": [
    {"type": "quiz", "title": "What's your light?", "summary": "Find the right spot", "questions": [
      {"q": "Where's the plant?", "options": [{"label": "Next to a north-facing window", "scores": {"bright": 2}}, {"label": "A few metres from a window", "scores": {"medium": 2}}, {"label": "Hallway or bathroom", "scores": {"low": 2}}]},
      {"q": "Can you read a book there at midday without a lamp?", "options": [{"label": "Easily", "scores": {"bright": 1}}, {"label": "Just", "scores": {"medium": 1}}, {"label": "Not really", "scores": {"low": 1}}]}],
     "results": {"bright": {"title": "Bright indirect", "body": "Fiddle leaf figs, monsteras and most succulents will love it."},
                 "medium": {"title": "Medium light", "body": "Pothos, peace lilies and calatheas are happy here."},
                 "low": {"title": "Low light", "body": "Snake plants and ZZ plants cope. Nothing will grow fast."}}},
    {"type": "tracker", "title": "Watering tracker", "summary": "Tick when you water", "rows": ["Monstera", "Pothos", "Snake plant", "Peace lily"], "periods": 14, "period_label": "Day"},
    {"type": "reference", "title": "Pet-safe plants", "summary": "Safe with cats and dogs", "items": [
      {"term": "Calathea", "detail": "Non-toxic to cats and dogs."}, {"term": "Parlour palm", "detail": "Non-toxic, and fine in lower light."},
      {"term": "Boston fern", "detail": "Non-toxic. Likes humidity."}, {"term": "Spider plant", "detail": "Non-toxic, though cats love to chew it."}]},
    {"type": "checklist", "title": "Rescue checklist", "summary": "When a plant looks sad", "groups": [
      {"title": "Check", "items": ["Soil soggy or bone dry?", "Roots coming out the bottom?", "Leaves yellow or brown and crispy?", "Moved recently?"]}]},
    {"type": "lesson", "title": "Watering, explained", "summary": "The finger test", "cards": [
      {"big": "2cm", "title": "The finger test", "body": "Push a finger in. Dry two centimetres down? Water. Damp? Wait."},
      {"title": "Water properly", "body": "Until it runs out the bottom, then empty the saucer.", "tone": "accent"}]}]}},

 {"id": "market", "brand": "Stall Smart", "look": "modern-mono", "template": "classic",
  "notes": ["market stall money - never know if i made a profit", "stock count before and after", "pricing calculator for handmade stuff", "stall fees eat everything", "simple bookkeeping?"],
  "pdf": {"title": "Market Day Sales Log", "lines": ["Date: ________", "Stall fee: $______", "Sales: $______", "Expenses: $______", "Profit: $______"]},
  "product": {"title": "The Market Stall Money Tracker", "subtitle": "Know if a market was worth it before you pack the car.", "welcome": "Log each market in two minutes and see your real profit. **Everything saves on this phone.**", "footer": "Sample build made with Launchwell. General information only, not tax advice.",
   "dashboard": [{"key": "profit", "label": "Last market's profit", "format": "currency"}, {"key": "hourly", "label": "Per hour", "format": "currency"}],
   "screens": [
    {"type": "calculator", "title": "Was it worth it?", "summary": "Your real profit, per market", "inputs": [
      {"id": "sales", "label": "Sales", "unit": "A$", "default": 860, "min": 0, "max": 5000, "step": 10},
      {"id": "fee", "label": "Stall fee", "unit": "A$", "default": 90, "min": 0, "max": 500, "step": 5},
      {"id": "stock", "label": "Cost of what you sold", "unit": "A$", "default": 280, "min": 0, "max": 3000, "step": 10},
      {"id": "other", "label": "Fuel, parking, card fees", "unit": "A$", "default": 45, "min": 0, "max": 300, "step": 5},
      {"id": "hours", "label": "Hours including setup", "default": 8, "min": 1, "max": 16, "step": 0.5}],
     "outputs": [{"label": "Profit", "formula": "sales - fee - stock - other", "format": "currency", "hero": True, "key": "profit"},
      {"label": "Per hour", "formula": "(sales - fee - stock - other) / hours", "format": "currency", "key": "hourly"},
      {"label": "Margin", "formula": "(sales - fee - stock - other) / max(1, sales) * 100", "format": "percent"}]},
    {"type": "calculator", "title": "Price it properly", "summary": "Handmade pricing", "inputs": [
      {"id": "materials", "label": "Materials per item", "unit": "A$", "default": 6, "min": 0, "max": 200, "step": 0.5},
      {"id": "mins", "label": "Minutes to make", "default": 25, "min": 1, "max": 600, "step": 5},
      {"id": "rate", "label": "Your hourly rate", "unit": "A$", "default": 30, "min": 10, "max": 120, "step": 5}],
     "outputs": [{"label": "Price it at least", "formula": "(materials + mins / 60 * rate) * 1.2", "format": "currency", "hero": True}]},
    {"type": "planner", "title": "Market log", "summary": "Every market in one place", "repeatable": True, "entry_label": "Market", "fields": [
      {"label": "Market", "type": "text"}, {"label": "Date", "type": "date"}, {"label": "Profit", "type": "number"}, {"label": "Best seller", "type": "text"}, {"label": "Go back?", "type": "select", "options": ["Yes", "Maybe", "No"]}]},
    {"type": "checklist", "title": "Pack list", "summary": "Nothing left at home", "groups": [
      {"title": "Stall", "items": ["Table and cloth", "Gazebo and weights", "Signage and price tags", "Float in small change", "Card reader, charged"]}]}]}},
]
