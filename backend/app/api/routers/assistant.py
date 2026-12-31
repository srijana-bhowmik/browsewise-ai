from fastapi import APIRouter, Depends, Response

from app.api.dependencies import date_range, get_service, require_token
from app.api.schemas.requests import ChatRequest, PdfRequest

router = APIRouter(prefix="/api", tags=["GenAI"], dependencies=[Depends(require_token)])


@router.get("/insights/report")
def report(period=Depends(date_range), service=Depends(get_service)):
    return service.report(**period)


@router.post("/insights/pdf")
def pdf(body: PdfRequest, service=Depends(get_service)):
    content = service.report_pdf(body.report.model_dump(), body.mode)
    return Response(content, media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="browsewise-report.pdf"'})


@router.post("/ai/chat")
def chat(body: ChatRequest, service=Depends(get_service)):
    return service.chat(body.question)


@router.get("/ai/history")
def history(service=Depends(get_service)):
    return service.chat_history()
