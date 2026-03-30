"""Tests for Pydantic database models."""

from __future__ import annotations

import datetime

import pytest
from pydantic import ValidationError

from grocery_bot.database.models import CommunityPromotion, UserPromotion


class TestUserPromotion:
    def test_valid_minimal(self) -> None:
        promo = UserPromotion(user_id=1, store_name="Coles", item_name="Chicken")
        assert promo.user_id == 1
        assert promo.store_name == "Coles"
        assert promo.item_name == "Chicken"
        assert promo.status == "active"
        assert promo.reminder_sent == 0
        assert promo.member_card_req is False
        assert promo.stock_limited is False

    def test_valid_full(self) -> None:
        promo = UserPromotion(
            id=42,
            user_id=999,
            store_name="Woolworths",
            item_name="Beef Mince",
            description="500g pack",
            discount_type="special_price",
            discount_value=None,
            original_price=9.99,
            sale_price=6.50,
            unit_quantity="500g",
            member_card_req=True,
            stock_limited=True,
            expiry_date=datetime.date(2026, 4, 10),
            status="active",
            reminder_sent=1,
            source="manual",
            notes="Great deal",
        )
        assert promo.id == 42
        assert promo.expiry_date == datetime.date(2026, 4, 10)
        assert promo.member_card_req is True
        assert promo.sale_price == 6.50

    def test_missing_required_user_id(self) -> None:
        with pytest.raises(ValidationError):
            UserPromotion(store_name="Coles", item_name="Chicken")  # type: ignore[call-arg]

    def test_missing_required_store_name(self) -> None:
        with pytest.raises(ValidationError):
            UserPromotion(user_id=1, item_name="Chicken")  # type: ignore[call-arg]

    def test_missing_required_item_name(self) -> None:
        with pytest.raises(ValidationError):
            UserPromotion(user_id=1, store_name="Coles")  # type: ignore[call-arg]

    def test_optional_fields_default_none(self) -> None:
        promo = UserPromotion(user_id=1, store_name="ALDI", item_name="Bread")
        assert promo.id is None
        assert promo.description is None
        assert promo.discount_type is None
        assert promo.discount_value is None
        assert promo.expiry_date is None
        assert promo.notes is None

    def test_status_accepts_used_and_expired(self) -> None:
        for status in ("active", "used", "expired"):
            promo = UserPromotion(user_id=1, store_name="X", item_name="Y", status=status)
            assert promo.status == status

    def test_date_field_type(self) -> None:
        promo = UserPromotion(
            user_id=1,
            store_name="Coles",
            item_name="Milk",
            expiry_date=datetime.date(2026, 5, 1),
        )
        assert isinstance(promo.expiry_date, datetime.date)


class TestCommunityPromotion:
    def test_valid_minimal(self) -> None:
        promo = CommunityPromotion(store_name="Coles", item_name="Eggs")
        assert promo.store_name == "Coles"
        assert promo.item_name == "Eggs"
        assert promo.source == "user"
        assert promo.flag_count == 0
        assert promo.upvote_count == 0

    def test_valid_scraper_source(self) -> None:
        promo = CommunityPromotion(
            store_name="Coles",
            item_name="Cheese",
            source="scraper",
            expiry_date=datetime.date(2026, 4, 15),
        )
        assert promo.source == "scraper"
        assert promo.expiry_date == datetime.date(2026, 4, 15)

    def test_missing_required_store_name(self) -> None:
        with pytest.raises(ValidationError):
            CommunityPromotion(item_name="Eggs")  # type: ignore[call-arg]

    def test_missing_required_item_name(self) -> None:
        with pytest.raises(ValidationError):
            CommunityPromotion(store_name="Coles")  # type: ignore[call-arg]

    def test_optional_fields_default_none(self) -> None:
        promo = CommunityPromotion(store_name="Woolworths", item_name="Butter")
        assert promo.id is None
        assert promo.shared_by is None
        assert promo.telegram_msg_id is None
        assert promo.expiry_date is None

    def test_counter_defaults(self) -> None:
        promo = CommunityPromotion(store_name="ALDI", item_name="Pasta")
        assert promo.flag_count == 0
        assert promo.upvote_count == 0
