from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/skills")
async def list_skills(request: Request):
    skills = request.app.state.registry.list_skills()
    return {
        "skills": [
            {"name": s.name, "description": s.description, "version": s.version}
            for s in skills
        ]
    }


@router.post("/skills/{name}/enable")
async def enable_skill(name: str, request: Request):
    request.app.state.registry.enable(name)
    return {"status": "ok"}


@router.post("/skills/{name}/disable")
async def disable_skill(name: str, request: Request):
    request.app.state.registry.disable(name)
    return {"status": "ok"}


@router.post("/skills/{name}/reload")
async def reload_skill(name: str, request: Request):
    request.app.state.registry.reload(name)
    return {"status": "ok"}
