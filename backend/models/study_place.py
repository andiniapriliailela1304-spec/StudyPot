
from sqlalchemy import CheckConstraint, Column, Integer, String, Text, Float, Boolean
from data_access.database import Base


class StudyPlace(Base):
    __tablename__ = "study_places"
    __table_args__ = (
        CheckConstraint(
            "verification_status IN ('unverified', 'verified', 'rejected')",
            name="ck_study_places_verification_status",
        ),
        CheckConstraint("total_seats >= 0", name="ck_study_places_total_seats"),
    )

    id = Column(Integer, primary_key=True, index=True)

    # Informasi tempat
    name = Column(String(150), nullable=False)
    address = Column(Text, nullable=False)
    district = Column(String(100))
    category = Column(String(50), nullable=False)
    description = Column(Text)

    # Fasilitas
    facilities = Column(Text)
    access_type = Column(String(30), default="public", nullable=False)
    total_seats = Column(Integer, default=0, nullable=False)

    # Lokasi dan kontak
    latitude = Column(Float)
    longitude = Column(Float)
    phone = Column(String(30))
    website = Column(String(255))

    # Status tempat
    verification_status = Column(
        String(30),
        default="unverified",
        nullable=False,
    )
    is_active = Column(Boolean, default=True, nullable=False)
