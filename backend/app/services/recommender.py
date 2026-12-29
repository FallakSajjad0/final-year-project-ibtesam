import math
import re
from collections import Counter
from typing import Any
from ..models import Category, Product

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    _HAS_SKLEARN = True
except ImportError:
    _HAS_SKLEARN = False


def _compute_tfidf_cosine(corpus: list[str], query: str) -> list[float]:
    """Compute cosine similarity between query and each document in corpus."""
    if not corpus:
        return []
    if _HAS_SKLEARN:
        vectorizer = TfidfVectorizer(stop_words="english")
        matrix = vectorizer.fit_transform(corpus + [query])
        sims = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
        return [float(s) for s in sims]

    # Pure-Python TF-IDF + cosine similarity (exact fallback when sklearn is absent)
    stop_words = {"a", "an", "the", "and", "or", "for", "with", "in", "on", "to", "of", "is", "are", "i", "want"}
    tokenize = lambda s: [w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in stop_words]

    docs_tokens = [tokenize(d) for d in corpus]
    q_tokens = tokenize(query)
    if not q_tokens:
        return [0.0] * len(corpus)

    n_docs = len(docs_tokens) + 1
    df: Counter[str] = Counter()
    for tokens in docs_tokens + [q_tokens]:
        df.update(set(tokens))

    def vectorize(tokens: list[str]) -> dict[str, float]:
        tf = Counter(tokens)
        total = len(tokens) or 1
        return {
            term: (count / total) * (math.log((n_docs + 1) / (df[term] + 1)) + 1.0)
            for term, count in tf.items()
        }

    q_vec = vectorize(q_tokens)
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0
    scores: list[float] = []
    for tokens in docs_tokens:
        d_vec = vectorize(tokens)
        d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0
        dot = sum(q_vec[t] * d_vec.get(t, 0.0) for t in q_vec)
        scores.append(dot / (q_norm * d_norm))
    return scores


def _product_feature_text(product: Product) -> str:
    cat_name = product.category.name if product.category else ""
    return " ".join(
        [
            product.name or "",
            cat_name,
            product.occasion or "",
            product.style or "",
            product.colors or "",
            product.description or "",
        ]
    ).lower()


def _budget_score(price: float, min_budget: float | None, max_budget: float | None) -> tuple[float, str | None]:
    if min_budget is None and max_budget is None:
        return 1.0, None
    lo = float(min_budget) if min_budget is not None else 0.0
    hi = float(max_budget) if max_budget is not None else float("inf")

    if lo <= price <= hi:
        return 1.0, f"Within budget (Rs. {int(price):,})"

    # Soft decay outside budget so near-budget items still surface when exact matches are scarce
    if price < lo and lo > 0:
        ratio = max(0.0, 1.0 - (lo - price) / lo)
        return ratio * 0.5, None
    if hi < float("inf") and hi > 0:
        ratio = max(0.0, 1.0 - (price - hi) / hi)
        return ratio * 0.4, None
    return 0.0, None


def recommend_by_preferences(
    category: str = "",
    occasion: str = "",
    color: str = "",
    style: str = "",
    min_budget: float | None = None,
    max_budget: float | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Rank active in-stock products using content-based TF-IDF + attribute matching."""
    products = Product.query.filter(Product.is_active.is_(True), Product.stock > 0).all()
    if not products:
        return []

    query_parts = [p.strip().lower() for p in (category, occasion, color, style) if p and p.strip()]
    tfidf_scores = [0.0] * len(products)

    if query_parts:
        corpus = [_product_feature_text(p) for p in products]
        query_text = " ".join(query_parts)
        tfidf_scores = _compute_tfidf_cosine(corpus, query_text)

    ranked: list[dict[str, Any]] = []
    cat_q = category.strip().lower()
    occ_q = occasion.strip().lower()
    col_q = color.strip().lower()
    sty_q = style.strip().lower()

    for idx, product in enumerate(products):
        reasons: list[str] = []
        attr_score = 0.0
        max_attr = 0.0

        if cat_q:
            max_attr += 1.0
            p_cat = (product.category.name if product.category else "").lower()
            if cat_q in p_cat or p_cat in cat_q:
                attr_score += 1.0
                reasons.append(f"Category: {product.category.name}")

        if occ_q:
            max_attr += 1.0
            if occ_q in (product.occasion or "").lower():
                attr_score += 1.0
                reasons.append(f"Occasion: {product.occasion}")

        if col_q:
            max_attr += 1.0
            if any(col_q in c.lower() for c in product.color_list):
                attr_score += 1.0
                reasons.append(f"Color: {color.strip().title()}")

        if sty_q:
            max_attr += 0.8
            if sty_q in (product.style or "").lower():
                attr_score += 0.8
                reasons.append(f"Style: {product.style}")

        b_score, b_reason = _budget_score(product.price, min_budget, max_budget)
        if min_budget is not None or max_budget is not None:
            max_attr += 1.0
            attr_score += b_score
            if b_reason:
                reasons.append(b_reason)

        norm_attr = (attr_score / max_attr) if max_attr > 0 else 0.5
        combined = 0.65 * norm_attr + 0.35 * tfidf_scores[idx] if query_parts else norm_attr
        match_pct = min(99, max(1, round(combined * 100)))

        item = product.to_dict()
        item["match_score"] = match_pct
        item["match_reasons"] = reasons if reasons else ["Popular in-stock garment"]
        ranked.append(item)

    ranked.sort(key=lambda x: (x["match_score"], -x["price"]), reverse=True)
    return ranked[:limit]


def get_similar_products(product_id: int, limit: int = 6) -> list[dict[str, Any]]:
    """Find similar active products using TF-IDF cosine similarity + price proximity."""
    target = Product.query.get(product_id)
    if not target:
        return []

    candidates = Product.query.filter(
        Product.is_active.is_(True),
        Product.id != product_id,
    ).all()
    if not candidates:
        return []

    target_text = _product_feature_text(target)
    corpus = [_product_feature_text(p) for p in candidates]
    sims = _compute_tfidf_cosine(corpus, target_text)

    results: list[dict[str, Any]] = []
    for idx, cand in enumerate(candidates):
        reasons: list[str] = []
        bonus = 0.0
        if cand.category_id == target.category_id:
            bonus += 0.2
            reasons.append("Same category")
        if cand.occasion.lower() == target.occasion.lower():
            bonus += 0.15
            reasons.append(f"Same occasion ({cand.occasion})")
        if target.price > 0:
            price_diff_ratio = abs(cand.price - target.price) / target.price
            if price_diff_ratio <= 0.3:
                bonus += 0.1
                reasons.append("Similar price range")

        score = min(0.99, float(sims[idx]) * 0.7 + bonus)
        item = cand.to_dict()
        item["match_score"] = max(1, round(score * 100))
        item["match_reasons"] = reasons if reasons else ["Similar garment attributes"]
        results.append(item)

    results.sort(key=lambda x: x["match_score"], reverse=True)
    return results[:limit]


def _extract_budget_from_text(text: str) -> tuple[float | None, float | None]:
    cleaned = text.replace(",", "")
    range_match = re.search(r"(\d{3,6})\s*(?:-|to)\s*(\d{3,6})", cleaned)
    if range_match:
        lo, hi = float(range_match.group(1)), float(range_match.group(2))
        return (min(lo, hi), max(lo, hi))

    under_match = re.search(r"(?:under|below|max|less than|upto|up to)\s*(?:rs\.?|pkr)?\s*(\d{3,6})", cleaned)
    if under_match:
        return (None, float(under_match.group(1)))

    over_match = re.search(r"(?:above|over|min|more than)\s*(?:rs\.?|pkr)?\s*(\d{3,6})", cleaned)
    if over_match:
        return (float(over_match.group(1)), None)

    around_match = re.search(r"(?:around|budget|rs\.?|pkr)\s*(\d{3,6})", cleaned)
    if around_match:
        val = float(around_match.group(1))
        return (val * 0.7, val * 1.3)

    return (None, None)


def fashion_assistant_reply(message: str, limit: int = 5) -> dict[str, Any]:
    """Parse a natural-language garment request and return real matching store products."""
    text = (message or "").strip()
    if not text:
        return {
            "reply": "Tell me what you are looking for — for example, occasion, color, category, or budget (e.g., 'Casual black shirt under Rs. 4000').",
            "extracted_preferences": {},
            "recommendations": [],
        }

    lower = text.lower()
    min_budget, max_budget = _extract_budget_from_text(lower)

    # Dynamically inspect categories, occasions, and colors from real DB rows
    categories = [c.name for c in Category.query.all()]
    products = Product.query.filter(Product.is_active.is_(True), Product.stock > 0).all()

    if not products:
        return {
            "reply": "There are currently no in-stock garments in the store catalog. Please ask the store administrator to add products.",
            "extracted_preferences": {},
            "recommendations": [],
        }

    detected_category = next((c for c in categories if c.lower() in lower), "")
    known_occasions = sorted({p.occasion for p in products if p.occasion})
    detected_occasion = next((o for o in known_occasions if o.lower() in lower), "")

    known_colors = sorted({c for p in products for c in p.color_list})
    detected_color = next((c for c in known_colors if c.lower() in lower), "")

    known_styles = sorted({p.style for p in products if p.style})
    detected_style = next((s for s in known_styles if s.lower() in lower), "")

    # Also run TF-IDF against the full user prompt so keywords like "shirt", "jacket", "kurta", "cotton" match
    corpus = [_product_feature_text(p) for p in products]
    sims = _compute_tfidf_cosine(corpus, lower)

    scored: list[dict[str, Any]] = []
    for idx, product in enumerate(products):
        b_score, b_reason = _budget_score(product.price, min_budget, max_budget)
        attr_hits = 0.0
        attr_total = 0.0
        reasons: list[str] = []

        if detected_category:
            attr_total += 1.0
            if product.category and detected_category.lower() == product.category.name.lower():
                attr_hits += 1.0
                reasons.append(f"Category: {product.category.name}")
        if detected_occasion:
            attr_total += 1.0
            if detected_occasion.lower() in product.occasion.lower():
                attr_hits += 1.0
                reasons.append(f"Occasion: {product.occasion}")
        if detected_color:
            attr_total += 1.0
            if any(detected_color.lower() == c.lower() for c in product.color_list):
                attr_hits += 1.0
                reasons.append(f"Color: {detected_color}")
        if detected_style:
            attr_total += 0.8
            if detected_style.lower() in product.style.lower():
                attr_hits += 0.8
                reasons.append(f"Style: {product.style}")
        if min_budget is not None or max_budget is not None:
            attr_total += 1.0
            attr_hits += b_score
            if b_reason:
                reasons.append(b_reason)

        norm_attr = (attr_hits / attr_total) if attr_total > 0 else 0.0
        final_score = float(sims[idx]) * 0.55 + norm_attr * 0.45 if attr_total > 0 else float(sims[idx])

        # Filter out completely irrelevant items when user gave specific constraints
        if final_score > 0.05 or (attr_total > 0 and norm_attr >= 0.5):
            item = product.to_dict()
            item["match_score"] = min(99, max(10, round(final_score * 100)))
            item["match_reasons"] = reasons if reasons else ["Matches your style description"]
            scored.append(item)

    scored.sort(key=lambda x: x["match_score"], reverse=True)
    top_matches = scored[:limit]

    extracted = {
        "category": detected_category,
        "occasion": detected_occasion,
        "color": detected_color,
        "style": detected_style,
        "min_budget": min_budget,
        "max_budget": max_budget,
    }

    if not top_matches:
        reply = "I couldn't find an exact in-stock match for that request. Try broadening your color or budget range."
    else:
        parts = []
        if detected_occasion:
            parts.append(f"{detected_occasion.lower()} wear")
        if detected_color:
            parts.append(f"in {detected_color}")
        if detected_category:
            parts.append(f"({detected_category})")
        if max_budget is not None:
            parts.append(f"under Rs. {int(max_budget):,}")
        summary = " ".join(parts) if parts else "your request"
        reply = f"I found {len(top_matches)} in-stock garment(s) matching {summary}. Here are the top picks:"

    return {
        "reply": reply,
        "extracted_preferences": extracted,
        "recommendations": top_matches,
    }
