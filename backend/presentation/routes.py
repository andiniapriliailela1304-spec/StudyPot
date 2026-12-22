from fastapi import APIRouter

from presentation.system_routes import router as system_router
from presentation.auth_routes import router as auth_router
from presentation.place_routes import router as place_router
from presentation.criteria_routes import router as criteria_router
from presentation.checkin_routes import router as checkin_router
from presentation.audit_routes import router as audit_router

router = APIRouter()
router.include_router(system_router)
router.include_router(auth_router)
router.include_router(place_router)
router.include_router(criteria_router)
router.include_router(checkin_router)
router.include_router(audit_router)
