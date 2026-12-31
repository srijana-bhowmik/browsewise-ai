from fastapi import APIRouter, Depends

from app.api.dependencies import date_range, get_service, require_token
from app.api.schemas.requests import OverrideRequest

router = APIRouter(prefix="/api", tags=["analytics and ML"], dependencies=[Depends(require_token)])


@router.get("/analytics/overview")
def overview(period=Depends(date_range), service=Depends(get_service)):
    return service.overview(**period)


@router.get("/analytics/websites")
def websites(period=Depends(date_range), service=Depends(get_service)):
    return service.websites(**period)


@router.get("/analytics/trend")
def trend(domain: str, period=Depends(date_range), service=Depends(get_service)):
    return service.trend(domain, **period)


@router.post("/analytics/category", status_code=204)
def set_category(body: OverrideRequest, service=Depends(get_service)):
    service.set_override(body.domain, body.category)


@router.get("/ml/clusters")
def clusters(period=Depends(date_range), service=Depends(get_service)):
    return service.clusters(**period)


@router.get("/ml/behaviour")
def behaviour(period=Depends(date_range), service=Depends(get_service)):
    return service.behaviour(**period)


@router.get("/ml/sequence")
def sequence(period=Depends(date_range), service=Depends(get_service)):
    return service.sequence(**period)


@router.get("/ml/classifier")
def classifier(service=Depends(get_service)):
    return service.classifier_metrics()
