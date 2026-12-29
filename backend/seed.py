"""Run `python seed.py` to populate starter categories and sample products."""

from app import create_app
from app.seed import seed_demo_data

if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        result = seed_demo_data()
    print(f"Demo catalog ready: {result['categories_created']} categories, {result['products_created']} products added.")
