from sqlalchemy import Column, Float, Integer, String, ForeignKey
from sqlalchemy.orm import relationship

from app.database import Base


class WorkEntry(Base):
    __tablename__ = "work_entries"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("weekly_reports.id"), nullable=False)
    day = Column(String, nullable=False)        # Ma Ti Ke To Pe La Su
    hours = Column(String, nullable=True)       # e.g. "21/22/23"
    area = Column(String, nullable=True)        # m2
    objects = Column(String, nullable=True)      # Kohteet
    objects_fi = Column(String, nullable=True)   # Finnish translation of objects (cached)
    description = Column(String, nullable=True) # Työnkuvaus free text
    work_code = Column(Integer, nullable=True)
    # Price list item, with a snapshot taken when the report is saved: later price
    # changes never alter a saved report
    price_item_id = Column(Integer, nullable=True)
    base_item_id = Column(Integer, nullable=True)      # % surcharge: the item it applies to
    quantity = Column(String, nullable=True)           # "12.5", in the item's unit
    item_name = Column(String, nullable=True)
    item_kind = Column(String, nullable=True)          # qty | hourly | pct
    item_unit = Column(String, nullable=True)
    unit_price = Column(Float, nullable=True)
    amount = Column(Float, nullable=True)              # the row's earnings (€)
    item_part = Column(Integer, nullable=True)         # 1: a sub-part (stage) of a main item, 0: a whole item
    overtime = Column(Integer, nullable=True)          # overtime premium on the row's hours: 50, 100 or 200 (%)
    time_entry_id = Column(Integer, nullable=True)     # made by the timer (Ajastin)

    report = relationship("WeeklyReport", back_populates="entries")
