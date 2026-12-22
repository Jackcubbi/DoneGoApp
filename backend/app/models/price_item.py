from sqlalchemy import Column, Float, ForeignKey, Integer, String

from app.database import Base


class PriceItem(Base):
    """One line of a project's price list (hinnasto).

    Every project has its own list: names, prices and units come from that project's
    price document. `kind` says how the price is calculated; `unit` is free text as
    written in the document ("m²", "jm", "tk", "m³", "erä" ...).
    """

    __tablename__ = "price_items"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    parent_id = Column(Integer, ForeignKey("price_items.id"), nullable=True)  # sub-part of a main item
    position = Column(Integer, nullable=False, default=0)
    code = Column(String, nullable=True)
    name = Column(String, nullable=False)
    kind = Column(String, nullable=False, default="qty")  # qty | hourly | pct
    unit = Column(String, nullable=True)
    # €/unit; for "pct" the percentage; for "hourly" NULL means the project's hour price
    price = Column(Float, nullable=True)
