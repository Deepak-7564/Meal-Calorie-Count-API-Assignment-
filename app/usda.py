from typing import Any, Optional
import difflib
import httpx
from fastapi import HTTPException, status
from .config import getSettings
from .cache import SimpleTtlCache


settings = getSettings()
cache = SimpleTtlCache(ttlSeconds=600, maxSize=512)


# A small fallback dataset for local testing and for when there's no API key.
sampleFoods = [
    {
        "description": "Chicken biryani",
        "foodNutrients": [
            {"nutrientName": "Energy", "unitName": "kcal", "value": 280.0},
        ],
        "servingSize": 100,
        "servingSizeUnit": "g",
    },
    {
        "description": "Macaroni and cheese",
        "foodNutrients": [
            {"nutrientName": "Energy", "unitName": "kcal", "value": 164.0},
        ],
        "servingSize": 100,
        "servingSizeUnit": "g",
    },
    {
        "description": "Grilled salmon",
        "foodNutrients": [
            {"nutrientName": "Energy", "unitName": "kcal", "value": 208.0},
        ],
        "servingSize": 100,
        "servingSizeUnit": "g",
    },
    {
        "description": "Paneer butter masala",
        "foodNutrients": [
            {"nutrientName": "Energy", "unitName": "kcal", "value": 320.0},
        ],
        "servingSize": 100,
        "servingSizeUnit": "g",
    },
]


def fetchUsdaFoods(query: str) -> list[dict[str, Any]]:
    """Fetch foods from USDA, or use the sample set if no key is present."""
    if settings.useFakeUsda or not settings.usdaApiKey:
        return sampleFoods

    cacheKey = f"usda:{query.lower()}"
    cached = cache.get(cacheKey)
    if cached is not None:
        return cached  # type: ignore[return-value]

    params = {
        "query": query,
        "api_key": settings.usdaApiKey,
        "pageSize": settings.usdaPageSize,
    }
    url = "https://api.nal.usda.gov/fdc/v1/foods/search"
    with httpx.Client(timeout=15.0) as client:
        resp = client.get(url, params=params)
    if resp.status_code != 200:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="USDA service error")
    data = resp.json()
    foods = data.get("foods") or []
    cache.set(cacheKey, foods)
    return foods


def chooseBestFood(query: str, foods: list[dict[str, Any]]) -> Optional[dict[str, Any]]:
    """Pick the best description match using a simple fuzzy ratio."""
    if not foods:
        return None
    # score by fuzzy ratio on description
    best = None
    bestScore = -1.0
    for f in foods:
        desc = str(f.get("description") or "")
        score = difflib.SequenceMatcher(a=query.lower(), b=desc.lower()).ratio()
        if score > bestScore:
            bestScore = score
            best = f
    return best


def extractCaloriesPer100g(food: dict[str, Any]) -> Optional[float]:
    """Find energy (kcal) per 100g. Fallback to kJ if needed."""
    nutrients = food.get("foodNutrients") or []
    # Prefer kcal
    for n in nutrients:
        name = (n.get("nutrientName") or "").lower()
        unit = (n.get("unitName") or "").lower()
        if "energy" in name and unit == "kcal":
            try:
                return float(n.get("value"))
            except Exception:
                continue
    # Fallback: convert from kJ to kcal
    for n in nutrients:
        name = (n.get("nutrientName") or "").lower()
        unit = (n.get("unitName") or "").lower()
        if "energy" in name and unit == "kj":
            try:
                kj = float(n.get("value"))
                return kj * 0.239006
            except Exception:
                continue
    return None


def computeCaloriesPerServing(food: dict[str, Any]) -> Optional[float]:
    """Scale kcal/100g to the serving size when available."""
    per100 = extractCaloriesPer100g(food)
    if per100 is None:
        return None
    size = food.get("servingSize")
    unit = food.get("servingSizeUnit")
    try:
        sizeNum = float(size) if size is not None else None
    except Exception:
        sizeNum = None
    if sizeNum and unit and str(unit).lower() == "g":
        # scale per 100g
        return per100 * (sizeNum / 100.0)
    # No serving info; treat 100g as one serving
    return per100


def getCaloriesForDish(dishName: str) -> tuple[float, str]:
    """Main entry: return (calories_per_serving, matched_description)."""
    foods = fetchUsdaFoods(dishName)
    if not foods:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dish not found")
    best = chooseBestFood(dishName, foods)
    if not best:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dish not found")
    cps = computeCaloriesPerServing(best)
    if cps is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Calories unavailable for this dish")
    matchName = str(best.get("description") or dishName)
    return cps, matchName


