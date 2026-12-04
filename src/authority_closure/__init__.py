"""Authority closure: what a payment object permits, not what it claims."""

from .check import check_batch, check_object, nonces_for
from .closure import effects_for, total_exposure
from .corpus import load_corpus, load_mandate, scan
from .effects import Effect, Violation
from .mandate_view import MandateView
from .parsers import (
    Batch,
    Erc20Approval,
    ParseError,
    PaymentObject,
    Permit2Allowance,
    Permit2Signature,
    TransferAuthorization,
    X402Payment,
    parse_object,
)

__all__ = [
    "Batch",
    "Effect",
    "Erc20Approval",
    "MandateView",
    "ParseError",
    "PaymentObject",
    "Permit2Allowance",
    "Permit2Signature",
    "TransferAuthorization",
    "Violation",
    "X402Payment",
    "check_batch",
    "check_object",
    "effects_for",
    "load_corpus",
    "load_mandate",
    "nonces_for",
    "parse_object",
    "scan",
    "total_exposure",
]

__version__ = "0.1.1"
