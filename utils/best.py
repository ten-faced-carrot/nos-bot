# Izzy's BEST (Boolean Expression Satisfiabililty Thingamabob)

def evaluate(expression, context):
    operator = expression["operator"]

    if operator == "AND":
        return all(
            evaluate(child, context)
            for child in expression["conditions"]
        )

    if operator == "OR":
        return any(
            evaluate(child, context)
            for child in expression["conditions"]
        )

    if operator == "NOT":
        return not evaluate(
            expression["condition"], context
        )

    if operator == "PREDICATE":
        return context[expression["name"]]

    raise ValueError(f"Unknown operator: {operator}")