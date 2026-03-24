from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from doc_analyzer_repo import Base


# Base = declarative_base()

class DocumentsBook(Base):
    __tablename__ = "documents_book"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    name = Column(String(100), nullable=False, index=True, comment="Name of the document book")
    author_name = Column(String(50), nullable=False, index=True, comment="Author of the document book")
    page_count = Column(Integer, nullable=False, comment="Number of pages in the document book")
    description = Column(Text, nullable=True, comment="Description of the document book")    # allow null
    rating = Column(Float, nullable=True, comment="Rating of the document book") 

    # def __repr__(self):
    #     return f"<DocumentsBook(id={self.id}, name={self.name}, author_name={self.author_name}, page_count={self.page_count}, rating={self.rating})>"                           



# class DocumentBookAuthor(Base):
#     """SQLAlchemy model for a book author."""
#     __tablename__ = "DocumentsBook_author"

#     id = Column(Integer, primary_key= True, unique=True, index=True)
#     author_name = Column(String, nullable=False, index=True, comment="Author of the document book")
#     biography = Column(Text, nullable=True, comment="Biography of the author")
#     # One author can have many written documents/books
#     written_documents = relationship(
#         "DocumentsBook",
#         back_populates="author",
#         cascade="all, delete-orphan",
#     )