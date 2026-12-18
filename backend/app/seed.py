
from app.database import Base, engine, SessionLocal
from app.models import Customer, Order


def seed_database():

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        # Avoid duplicating sample records
        if db.query(Customer).first():
            print("Sample data already exists.")
            return

        customer1 = Customer(
            name="John Smith",
            email="john@example.com"
        )

        customer2 = Customer(
            name="Alice Brown",
            email="alice@example.com"
        )

        db.add_all([customer1, customer2])
        db.flush()

        orders = [
            Order(
                order_number="ORD-1001",
                customer_id=customer1.id,
                product_name="Wireless Headphones",
                quantity=1,
                total_amount=89.99,
                status="shipped",
                tracking_number="TRK123456"
            ),
            Order(
                order_number="ORD-1002",
                customer_id=customer1.id,
                product_name="Mechanical Keyboard",
                quantity=1,
                total_amount=129.99,
                status="processing"
            ),
            Order(
                order_number="ORD-1003",
                customer_id=customer2.id,
                product_name="USB-C Hub",
                quantity=2,
                total_amount=59.98,
                status="delivered",
                tracking_number="TRK789012"
            )
        ]

        db.add_all(orders)
        db.commit()

        print("Sample data created successfully.")

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
