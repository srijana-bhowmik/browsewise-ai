from fastapi import APIRouter, Depends

from app.api.dependencies import get_service, require_token
from app.api.schemas.requests import ConnectRequest

router = APIRouter(prefix="/api/history", tags=["history"], dependencies=[Depends(require_token)])


@router.get("/profiles")
def profiles(service=Depends(get_service)):
    return service.profiles()


@router.post("/connect")
def connect(body: ConnectRequest, service=Depends(get_service)):
    return service.connect(body.path, body.consent)


@router.post("/analyse")
def analyse(service=Depends(get_service)):
    return service.analyse()


@router.post("/sample", status_code=201)
def sample(service=Depends(get_service)):
    return service.load_sample()


@router.delete("/data", status_code=204)
def delete_data(service=Depends(get_service)):
    service.delete_data()
