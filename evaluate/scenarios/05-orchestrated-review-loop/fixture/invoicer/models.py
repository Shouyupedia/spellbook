from dataclasses import dataclass, field


@dataclass
class LineItem:
    description: str
    quantity: int
    unit_price: float


@dataclass
class Invoice:
    items: list[LineItem] = field(default_factory=list)
    tax_rate: float = 0.0
