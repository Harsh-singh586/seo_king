from fastapi import FastAPI, HTTPException

from .config import get_settings
from .database import connect, initialize_database, join_lines, row_to_dict, split_lines
from .models import Project, ProjectCreate

settings = get_settings()
initialize_database(settings.database_path)

app = FastAPI(title=settings.app_name)


def serialize_project(row) -> Project:
    data = row_to_dict(row)
    data["target_locations"] = split_lines(data.pop("target_locations"))
    data["services"] = split_lines(data.pop("services"))
    data["competitors"] = split_lines(data.pop("competitors"))
    return Project(**data)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


@app.get("/projects", response_model=list[Project])
def list_projects() -> list[Project]:
    with connect(settings.database_path) as connection:
        rows = connection.execute("SELECT * FROM projects ORDER BY updated_at DESC, id DESC").fetchall()
    return [serialize_project(row) for row in rows]


@app.post("/projects", response_model=Project, status_code=201)
def create_project(payload: ProjectCreate) -> Project:
    with connect(settings.database_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO projects (
              name,
              domain,
              business_description,
              target_locations,
              services,
              competitors
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                payload.name,
                payload.domain,
                payload.business_description,
                join_lines(payload.target_locations),
                join_lines(payload.services),
                join_lines(payload.competitors),
            ),
        )
        connection.commit()
        row = connection.execute("SELECT * FROM projects WHERE id = ?", (cursor.lastrowid,)).fetchone()

    if row is None:
        raise HTTPException(status_code=500, detail="Project was not saved")
    return serialize_project(row)
