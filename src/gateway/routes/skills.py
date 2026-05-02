from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/skills")
async def list_skills(request: Request):
    registry = request.app.state.registry
    return {
        "skills": [
            {
                "name": entry.meta.name,
                "description": entry.meta.description,
                "version": entry.meta.version,
                "enabled": entry.enabled,
            }
            for entry in registry._entries.values()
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
