"""Idempotent demo catalog seeder for a freshly created database."""

from .extensions import db
from .models import Category, Product

CATEGORIES = [
    ("Men's Clothing", "Shirts, trousers, polos and outerwear for men"),
    ("Women's Clothing", "Tops, dresses, tunics and outerwear for women"),
    ("Footwear", "Sneakers, loafers and formal shoes"),
    ("Accessories", "Belts, scarves, bags and wallets"),
]

PRODUCTS = [
    # (category, name, description, price, stock, sizes, colors, occasion, style)
    ("Men's Clothing", "Classic White Cotton Shirt", "Breathable 100% cotton shirt with a clean tailored collar, ideal for office and everyday wear.", 3200, 18, "S,M,L,XL", "White,Light Blue", "Formal", "Classic"),
    ("Men's Clothing", "Navy Slim Fit Casual Shirt", "Soft brushed cotton slim-fit shirt for smart casual outings.", 2950, 14, "S,M,L,XL", "Navy,Charcoal", "Casual", "Slim Fit"),
    ("Men's Clothing", "Charcoal Formal Blazer", "Structured single-breasted blazer with notch lapels for meetings and events.", 9800, 6, "M,L,XL", "Charcoal,Black", "Formal", "Classic"),
    ("Men's Clothing", "Olive Utility Overshirt", "Lightweight cotton-twill overshirt that layers well over tees.", 4200, 12, "S,M,L,XL", "Olive,Beige", "Casual", "Relaxed"),
    ("Women's Clothing", "Ivory Linen Midi Dress", "Airy linen blend midi dress with a defined waist and soft A-line skirt.", 6400, 10, "XS,S,M,L", "Ivory,Sage", "Casual", "Relaxed"),
    ("Women's Clothing", "Black Tailored Trousers", "High-waist straight-leg trousers with a smooth drape for workwear.", 4600, 16, "XS,S,M,L", "Black,Navy", "Formal", "Classic"),
    ("Women's Clothing", "Ribbed Knit Top", "Stretch rib-knit top with a versatile crew neckline for layering.", 2400, 20, "XS,S,M,L", "Cream,Black,Rust", "Casual", "Slim Fit"),
    ("Footwear", "Minimal White Sneakers", "Low-top faux-leather sneakers with cushioned insoles for daily comfort.", 5500, 15, "39,40,41,42,43,44", "White", "Casual", "Streetwear"),
    ("Footwear", "Brown Leather Loafers", "Polished slip-on loafers that pair with formal and smart casual looks.", 7200, 9, "39,40,41,42,43", "Brown,Black", "Formal", "Classic"),
    ("Accessories", "Woven Leather Belt", "Adjustable full-grain leather belt with a brushed metal buckle.", 1850, 25, "S,M,L,XL", "Brown,Black", "Casual", "Classic"),
    ("Accessories", "Soft Knit Scarf", "Lightweight textured scarf for cool evenings and travel.", 1450, 22, "One Size", "Grey,Beige,Navy", "Casual", "Relaxed"),
]


def seed_demo_data() -> dict:
    """Create starter categories and products only when they do not already exist."""
    created_categories = 0
    created_products = 0
    cat_map = {}

    for name, description in CATEGORIES:
        cat = Category.query.filter_by(name=name).first()
        if cat is None:
            cat = Category(name=name, description=description)
            db.session.add(cat)
            db.session.flush()
            created_categories += 1
        cat_map[name] = cat

    for cat_name, name, description, price, stock, sizes, colors, occasion, style in PRODUCTS:
        if Product.query.filter_by(name=name).first():
            continue
        db.session.add(
            Product(
                category_id=cat_map[cat_name].id,
                name=name,
                description=description,
                price=price,
                stock=stock,
                sizes=sizes,
                colors=colors,
                occasion=occasion,
                style=style,
            )
        )
        created_products += 1

    db.session.commit()
    return {"categories_created": created_categories, "products_created": created_products}
