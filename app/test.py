from app.agents.workflow import classify
tests = {
    "I want refund for my cancelled order ORD-1010": "refund",
    "Refund ORD-1006": "refund",
    "Please refund ORD-1002": "refund",
    "ORD-1006 refund": "refund",
    "What is the refund status for ORD-1006": "status",
    "Where is my refund for ORD-1006": "status",
    "What is the status of my order ORD-1001?": "status",
    "What is your refund policy?": "policy",
    "How many days to get a refund for ORD-1002?": "policy",
    "Hello": "general",
    "Can I get my money back for ORD-1002?": "refund",
    "Cancel my order ORD-1004": "refund",
    "Where is my order ORD-1008?": "status",
    "Refund policy for damaged items": "policy",
    "My name is Raj and I prefer email": "general",
    "refund": "refund",
    "I need a refund": "refund",
    "refund policy": "policy",
    "Refund status": "status",
}
for q, want in tests.items():
    got = classify(q)
    print('OK ' if got == want else f'BAD (got {got})', want, '|', q)