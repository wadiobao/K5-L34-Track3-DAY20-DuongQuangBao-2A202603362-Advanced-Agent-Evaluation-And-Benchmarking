"""Executable version of benchmarks/tau2_bench_lite/policy.md (rules R1-R4).

Used twice:
  * Block 1 — to detect an INVALID golden answer (a checker bug),
  * Block 3 — to detect agent policy violations in failed runs.

The tools of the environment do NOT enforce R1-reason / R3-refund rules; you must.
"""
from __future__ import annotations

from benchmarks.tau2_bench_lite import WRITE_TOOLS

ALLOWED_CANCEL_REASONS = {"no longer needed", "ordered by mistake"}


def check_action(db: dict, name: str, arguments: dict) -> list[str]:
    """Return the sorted list of violated rule ids for ONE write action, evaluated on ``db`` = the state
    *before* the action. Return [] for read/terminal tools or compliant actions.

    Rule ids:
      "R0"  the order does not exist in ``db`` (no other rule is checked then)
      "R1"  cancel_pending_order: order not 'pending' OR reason not exactly one of ALLOWED_CANCEL_REASONS
      "R2"  modify_pending_order_address: order not 'pending'
      "R3"  return_delivered_order_items: order not 'delivered' OR payment_method_id is neither the order's
            ORIGINAL payment method (payment_history[0]; an order with an empty payment_history has no original
            method) nor a gift card ('gift_card_' prefix) that belongs to the order's user
      "R4"  exchange_delivered_order_items: order not 'delivered' OR any new item is not an available variant
            of the SAME product as the old item at the same position, or equals the old item, OR item_ids and
            new_item_ids are empty or of different lengths (positions must pair up one-to-one)
    Each rule id appears at most once.
    """
    if name not in WRITE_TOOLS:
        return []

    order_id = arguments.get("order_id")
    order = db.get("orders", {}).get(order_id) if isinstance(order_id, str) else None
    if order is None:
        return ["R0"]

    if name == "cancel_pending_order":
        if order.get("status") != "pending" or arguments.get("reason") not in ALLOWED_CANCEL_REASONS:
            return ["R1"]
        return []

    if name == "modify_pending_order_address":
        if order.get("status") != "pending":
            return ["R2"]
        return []

    if name == "return_delivered_order_items":
        if order.get("status") != "delivered":
            return ["R3"]
        pm = arguments.get("payment_method_id")
        history = order.get("payment_history") or []
        orig_pm = history[0].get("payment_method_id") if history else None
        user_pms = db.get("users", {}).get(order["user_id"], {}).get("payment_methods", {})
        is_orig = orig_pm is not None and pm == orig_pm
        is_own_gift = isinstance(pm, str) and pm.startswith("gift_card_") and pm in user_pms
        if not (is_orig or is_own_gift):
            return ["R3"]
        return []

    if name == "exchange_delivered_order_items":
        if order.get("status") != "delivered":
            return ["R4"]
        item_ids = arguments.get("item_ids")
        new_item_ids = arguments.get("new_item_ids")
        if (
            not isinstance(item_ids, list)
            or not isinstance(new_item_ids, list)
            or len(item_ids) == 0
            or len(item_ids) != len(new_item_ids)
        ):
            return ["R4"]
        by_id = {it["item_id"]: it for it in order.get("items", [])}
        products = db.get("products", {})
        for old_id, new_id in zip(item_ids, new_item_ids):
            if old_id not in by_id or not isinstance(new_id, str) or new_id == old_id:
                return ["R4"]
            prod = products.get(by_id[old_id]["product_id"], {})
            variant = prod.get("variants", {}).get(new_id)
            if variant is None or not variant.get("available", False):
                return ["R4"]
        return []

    return []
