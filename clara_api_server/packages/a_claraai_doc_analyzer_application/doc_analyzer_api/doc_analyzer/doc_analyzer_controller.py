from sqlite3 import IntegrityError
from fastapi import FastAPI, APIRouter, Depends, Request, HTTPException
import logging
import uvicorn
from pydantic import BaseModel, Field, ValidationError
from uuid import UUID
from typing import Optional, List
import doc_anlyzer_models as models
from doc_analyzer_repo import engine, SessionLocal
from sqlalchemy.orm import Session
import json
from sqlalchemy.exc import IntegrityError as InnegityError




app = FastAPI(
    title="Document Analyzer API",
    description="API for Document Analyzer Service",
    version="1.0.0",
)


# document_analyzer = APIRouter(
#     tags=["Document Analyzer"],
#     prefix="/api/v1",
# )




models.Base.metadata.create_all(bind=engine)

def get_db():
    try:
        db = SessionLocal()
        yield db
    finally:
        db.close()


class DocumentsBook(BaseModel):
    name: str = Field(min_length=1, max_length=100, repr=True, description="Name of the document book")
    author_name: str = Field(min_length=1, max_length=50, repr=True, description="Author of the document book")
    page_count: int = Field(gt=0, lt=10000, repr=True, description="Number of pages in the document book")
    description: Optional[str] = Field(default=None, max_length=500, repr=True, description="Description of the document book")
    rating: float = Field(ge=0.0, le=5.0, repr=True, description="Rating of the document book")


    class Config:
        orm_mode = True

document_list = []


@app.get("/read-documets-book")
def read_api(
    request: Request,
    db: Session = Depends(get_db)
    ):
    document_list = db.query(models.DocumentsBook).all()
    result = [
        {
            "id": doc.id,
            "name": doc.name,
            "author_name": doc.author_name,
            "page_count": doc.page_count,
            "description": doc.description,
            "rating": doc.rating,
        }
        for doc in document_list
    ]

    print(result)
    print(type(document_list))
    return {"documents": document_list}


@app.post("/create-document")
def create_document(
    request:Request,
    payload: DocumentsBook,
    db: Session = Depends(get_db)
    ):
    """
    Endpoint to analyze documents based on the provided payload.
    """
    try:
        # rest_id = request.state.rest_id
        analysis_result = {"status": "success", "data": payload}
        book_models_db = models.DocumentsBook()
        book_models_db.name = payload.name
        book_models_db.author_name = payload.author_name
        book_models_db.page_count = payload.page_count
        book_models_db.description = payload.description
        book_models_db.rating = payload.rating

        db.add(book_models_db)
        db.commit()
        db.refresh(book_models_db)

        # logger._state.info(f"Document created successfully: {payload}")
        return {
            "status": "success",
            "data": {
                "id": book_models_db.id,
                "name": book_models_db.name,
                "author_name": book_models_db.author_name,
                "page_count": book_models_db.page_count,
                "description": book_models_db.description,
                "rating": book_models_db.rating,
            }
        }
    
    except InnegityError as e:
        db.rollback()
        logging.exception(f"IntegrityError during document creation: {e}")
        raise HTTPException(status_code=400, detail="Document with the same attributes already exists")

    except Exception as e:
        logging.error(f"Error during document analysis: {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")



@app.put("/update-document")
def update_document(
    request: Request,
    document_id: int,
    payload: DocumentsBook,
    db: Session = Depends(get_db)
    ):

    try: 
        book_models_db = db.query(models.DocumentsBook).filter(models.DocumentsBook.id == document_id).first()
        if not book_models_db:
            raise HTTPException(
                status_code=404,
                detail="Document not found"
                )

        book_models_db.name = payload.name
        book_models_db.author_name = payload.author_name
        book_models_db.page_count = payload.page_count
        book_models_db.description = payload.description
        book_models_db.rating = payload.rating

        db.commit()
        db.refresh(book_models_db)

    except InnegityError as e:
        db.rollback()
        logging.exception(f"IntegrityError during document update: {e}")
        raise HTTPException(status_code=400, detail="Document with the same attributes already exists")

    except Exception as e:
        logging.error(f"Error during document update: {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")

    return {"message": f"Document updated successfully "}


@app.delete("/delete-document")
def delete_document(
    request: Request,
    document_id: UUID,
    db: Session = Depends(get_db)
):
    
    try:
        
        book_model_db = db.query(models.DocumentsBook).filter(models.DocumentsBook.id == document_id).first()
        if not book_model_db:
            raise HTTPException(
                status_code=404,
                detail="Document not found"
                )
        db.delete(book_model_db)
        db.commit()
        db.refresh(book_model_db)

    except IntegrityError as e:
        db.rollback()
        logging.exception(f"IntegrityError during document deletion: {e}")
        raise HTTPException(status_code=400, detail="Integrity error during deletion")
    
    except Exception as err:
        logging.error(f"Error during document deletion: {err}")
        raise HTTPException(status_code=500, detail="Internal Server Error")





if __name__=="__main__":
    uvicorn.run(
        port=8000, 
        app="doc_analyzer_controller:app", 
        reload=True, 
        log_level="info", 
        host="127.0.0.1", 
        workers=2
        )





