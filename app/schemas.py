from decimal import Decimal
from typing import Any

from marshmallow import Schema, ValidationError, fields, validate, validates_schema


class FundCreate(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=160))
    slug = fields.String(
        required=True,
        validate=[
            validate.Length(min=1, max=180),
            validate.Regexp(
                r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
                error="Use lowercase letters, numbers, and single hyphens.",
            ),
        ],
    )
    description = fields.String(
        load_default="",
        allow_none=True,
        validate=validate.Length(max=2000),
    )
    status = fields.String(
        load_default="draft",
        validate=validate.OneOf(["draft", "open", "closed", "archived"]),
    )
    target_raise = fields.Decimal(required=True, places=2, data_key="targetRaise")
    capacity_limit = fields.Decimal(required=True, places=2, data_key="capacityLimit")
    current_nav = fields.Decimal(required=True, places=4, data_key="currentNav")
    total_shares = fields.Integer(required=True, strict=True, data_key="totalShares")
    show_on_dashboard = fields.Boolean(load_default=True, data_key="showOnDashboard")

    @validates_schema
    def validate_amounts(self, data: dict[str, Any], **_: Any) -> None:
        errors: dict[str, list[str]] = {}

        for key in ("target_raise", "capacity_limit", "current_nav"):
            value = data.get(key)
            if isinstance(value, Decimal) and value < 0:
                errors[key] = ["Must be greater than or equal to 0."]

        total_shares = data.get("total_shares")
        if isinstance(total_shares, int) and total_shares <= 0:
            errors["total_shares"] = ["Must be greater than 0."]

        target_raise = data.get("target_raise")
        capacity_limit = data.get("capacity_limit")
        if (
            isinstance(target_raise, Decimal)
            and isinstance(capacity_limit, Decimal)
            and capacity_limit < target_raise
        ):
            errors["capacity_limit"] = ["Must be greater than or equal to targetRaise."]

        if errors:
            raise ValidationError(errors)
