from services.order_service import lookup_order


def test_returns_order_when_number_and_email_match():
    result = lookup_order("ORD-1001", "john@example.com")

    assert result["found"] is True
    assert result["order_number"] == "ORD-1001"
    assert result["status"] == "shipped"
    assert result["tracking_number"] == "TRK123456"


def test_does_not_return_another_customers_order():
    # ORD-1003 belongs to Alice: John's email must not unlock it
    result = lookup_order("ORD-1003", "john@example.com")

    assert result == {"found": False, "message": "Order not found."}


def test_unknown_order_number():
    result = lookup_order("ORD-9999", "john@example.com")

    assert result["found"] is False


def test_result_does_not_include_customer_details():
    result = lookup_order("ORD-1001", "john@example.com")

    assert "customer_email" not in result
    assert "customer_name" not in result
