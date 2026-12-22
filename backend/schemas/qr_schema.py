from pydantic import BaseModel


class QRCodeResponse(BaseModel):
    seat_id: int
    seat_number: str
    qr_code_url: str