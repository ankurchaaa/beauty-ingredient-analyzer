import re
from sqlalchemy.orm import Session
from .models import Ingredient

NEGATIVE_WEIGHTS = {
    "allergen": 10,
    "irritant": 8,
    "comedogenic": 7,
}
POSITIVE_WEIGHTS = {
    "moisturizing": 5,
    "anti_acne": 5,
    "soothing": 4,
    "antioxidant": 4,
}


def normalize_name(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip().lower())


def parse_ingredients(ingredients_raw: str) -> list[str]:
    parts = re.split(r"[,;\n]+", ingredients_raw)
    return [part.strip() for part in parts if part.strip()]


def analyze_ingredients(db: Session, ingredients_raw: str) -> dict:
    parsed = parse_ingredients(ingredients_raw)
    ingredients = db.query(Ingredient).all()
    known_by_name = {normalize_name(item.name): item for item in ingredients}

    score = 100
    warnings: list[str] = []
    benefits: list[str] = []
    unknown: list[str] = []

    for ingredient_name in parsed:
        ingredient = known_by_name.get(normalize_name(ingredient_name))
        if ingredient is None:
            unknown.append(ingredient_name)
            continue

        for prop in ingredient.properties:
            prop_type = prop.property_type
            if prop_type in NEGATIVE_WEIGHTS:
                score -= NEGATIVE_WEIGHTS[prop_type]
                message = prop.description or f"{ingredient.name}: свойство {prop_type}"
                warnings.append(message)
            elif prop_type in POSITIVE_WEIGHTS:
                score += POSITIVE_WEIGHTS[prop_type]
                message = prop.description or f"{ingredient.name}: полезное свойство {prop_type}"
                benefits.append(message)

    score = max(0, min(100, score))

    if score >= 85:
        summary = "Состав выглядит удачным: найдено мало потенциально проблемных компонентов."
    elif score >= 65:
        summary = "Состав средний: есть полезные компоненты, но стоит обратить внимание на предупреждения."
    else:
        summary = "Состав спорный: найдено несколько потенциально проблемных компонентов."

    return {
        "score": score,
        "summary": summary,
        "warnings": warnings,
        "benefits": benefits,
        "unknown_ingredients": unknown,
    }
