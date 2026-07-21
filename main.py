from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Annotated, Literal, Optional
from fastapi.responses import JSONResponse

import models
from database import engine, SessionLocal

app = FastAPI()

models.Base.metadata.create_all(bind=engine)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]

Genre = Literal["action", "comedy", "drama", "thriller"]

class MovieCreate(BaseModel):
    movie_id: int
    title: str
    director: str
    genre: Genre
    duration: int = Field(gt=0, description="Duration must be a positive integer")
    rating: float = Field(ge=0.0, le=5.0, description="Rating must be between 0 and 5")


class MovieUpdate(BaseModel):
    title: Optional[str] = Field(default=None)
    director: Optional[str] = Field(default=None)
    genre: Optional[Genre] = Field(default=None)
    duration: Optional[int] = Field(default=None, gt=0)
    rating: Optional[float] = Field(default=None, ge=0.0, le=5.0)

@app.get('/movies')
def read_all_movies(db: db_dependency):
    return db.query(models.Movie).all()


@app.get('/movies/sort')
def sort_movies(db: db_dependency, sort_by: Literal["duration", "rating"] = "rating", order: Literal["asc", "desc"] = "desc"):
    query = db.query(models.Movie)
    column = getattr(models.Movie, sort_by)
    if order == "desc":
        query = query.order_by(column.desc())
    else:
        query = query.order_by(column.asc())
        
    return query.all()

@app.get('/movies/{movie_id}')
def read_movie_by_id(movie_id: int, db: db_dependency):
    movie = db.query(models.Movie).filter(models.Movie.movie_id == movie_id).first()
    if movie is not None:
        return movie
    raise HTTPException(status_code=404, detail="Movie not found")

@app.post('/create_movies', status_code=status.HTTP_201_CREATED)

def create_movie(new_movie: MovieCreate, db: db_dependency):
    existing_movie = db.query(models.Movie).filter(models.Movie.movie_id == new_movie.movie_id).first()
    if existing_movie is not None:
        raise HTTPException(status_code=400, detail="Movie with this movie_id already exists")
    
    movie_model = models.Movie(**new_movie.model_dump())
    db.add(movie_model)
    db.commit()
    db.refresh(movie_model)
    return movie_model

@app.put('/movies/{movie_id}')
def update_movie(movie_id: int, update_data: MovieUpdate, db: db_dependency):
    movie = db.query(models.Movie).filter(models.Movie.movie_id == movie_id).first()
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    
    updated_fields = update_data.model_dump(exclude_unset=True)
    
    for key, value in updated_fields.items():
        setattr(movie, key, value)
        
    db.commit()
    db.refresh(movie)
    return movie

@app.delete('/movies/{movie_id}')
def delete_movie(movie_id: int, db: db_dependency):
    movie = db.query(models.Movie).filter(models.Movie.movie_id == movie_id).first()
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")
        
    db.query(models.Movie).filter(models.Movie.movie_id == movie_id).delete()
    db.commit()
    
    return JSONResponse(status_code=200, content={"message": "Movie deleted successfully"})