from fastapi import APIRouter, Depends, Query

from app.api.dependencies import get_service, require_token
from app.api.schemas.requests import GoalRequest

router = APIRouter(prefix="/api", tags=["goals"], dependencies=[Depends(require_token)])


@router.post("/goals", status_code=201)
def add_goal(body: GoalRequest, service=Depends(get_service)):
    return service.add_goal(body.category, body.direction, body.minutes_per_day)


@router.get("/goals")
def goals(service=Depends(get_service)):
    return service.goals()


@router.delete("/goals/{goal_id}", status_code=204)
def delete_goal(goal_id: int, service=Depends(get_service)):
    service.delete_goal(goal_id)


@router.get("/progress")
def progress(days: int = Query(7, ge=1, le=90), service=Depends(get_service)):
    return service.progress(days)


@router.get("/goals/suggestions")
def suggestions(service=Depends(get_service)):
    return service.goal_suggestions()
