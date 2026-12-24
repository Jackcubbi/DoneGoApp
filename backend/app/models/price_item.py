from sqlalchemy import Boolean, Column, Float, ForeignKey, Integer, String, Text, UniqueConstraint

from app.database import Base


class PriceList(Base):
    """One price list of a project. A firm project may have several (e.g. for different
    groups of workers); each worker of the project uses one of them, the default if
    none is assigned. A personal project has just its default list."""

    __tablename__ = "price_lists"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    position = Column(Integer, nullable=False, default=0)
    is_default = Column(Boolean, nullable=False, default=False)
    notes = Column(Text, nullable=True)  # the list's notes (e.g. measuring rules)


class PriceOverride(Base):
    """One worker's own price for one item of their list (the list price otherwise)."""

    __tablename__ = "price_overrides"
    __table_args__ = (UniqueConstraint("item_id", "user_id", name="uq_price_override"),)

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    item_id = Column(Integer, ForeignKey("price_items.id"), nullable=False, index=True)
    price = Column(Float, nullable=False)  # €/unit, €/h, or the % of a "pct" item


class PriceItem(Base):
    """One line of a project's price list (hinnasto).

    Every project has its own list: names, prices and units come from that project's
    price document. `kind` says how the price is calculated; `unit` is free text as
    written in the document ("m²", "jm", "tk", "m³", "erä" ...).
    """

    __tablename__ = "price_items"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    price_list_id = Column(Integer, ForeignKey("price_lists.id"), nullable=True, index=True)
    parent_id = Column(Integer, ForeignKey("price_items.id"), nullable=True)  # sub-part of a main item
    position = Column(Integer, nullable=False, default=0)
    code = Column(String, nullable=True)
    name = Column(String, nullable=False)
    kind = Column(String, nullable=False, default="qty")  # qty | hourly | pct
    unit = Column(String, nullable=True)
    # €/unit; for "pct" the percentage; for "hourly" NULL means the project's hour price
    price = Column(Float, nullable=True)
