from sqlalchemy import ForeignKey, Integer, String, Text, UniqueConstraint, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

class User(Base):
  __tablename__ = "users"
  id: Mapped[int] = mapped_column(Integer,primary_key=True)
  username:Mapped[str] = mapped_column(String(30),unique=True, index=True, nullable=False)
  email:Mapped[str] = mapped_column(String(255),unique=True, index=True, nullable=False)
  password_hash:Mapped[str] = mapped_column(String(255), nullable=False)
  profile_pic:Mapped[str | None] = mapped_column(String(255), nullable=True, default=None)

  posts: Mapped[list["Post"]] = relationship(
    back_populates="author",
    cascade="all, delete-orphan",
    passive_deletes=True,
  )

  likes: Mapped[list["Like"]] = relationship(
    back_populates="user",
    cascade="all, delete-orphan",
    passive_deletes=True,

  )

  comments: Mapped[list["Comment"]] = relationship(
    back_populates="user",
    cascade="all, delete-orphan",
    passive_deletes=True,
  )

class Post(Base):
  __tablename__ = "posts"
  id:Mapped[int] = mapped_column(Integer, primary_key=True)
  author_id:Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
  title:Mapped[str] = mapped_column(String(150), nullable=False)
  is_veg:Mapped[bool] = mapped_column(Boolean, nullable=False, index=True)
  ingredients:Mapped[str] = mapped_column(Text, nullable=False)
  steps:Mapped[str] = mapped_column(Text, nullable=False)
  image:Mapped[str | None] = mapped_column(String(255), nullable=True, default=None)

  author: Mapped["User"] = relationship(
    back_populates="posts",
  )

  likes:Mapped[list["Like"]] = relationship(
    back_populates="post",  
    cascade="all, delete-orphan",
    passive_deletes=True,
  )

  comments:Mapped[list["Comment"]] = relationship(
    back_populates="post",  
    cascade="all, delete-orphan",
    passive_deletes=True,
  )

class Like(Base):
  __tablename__ = "likes"
  __table_args__ = (UniqueConstraint("user_id", "post_id"),)

  id:Mapped[int] = mapped_column(Integer, primary_key=True)
  user_id:Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
  post_id:Mapped[int] = mapped_column(Integer, ForeignKey("posts.id", ondelete="CASCADE"))

  user: Mapped["User"] = relationship(back_populates="likes")
  post: Mapped["Post"] = relationship(back_populates="likes")

class Comment(Base):
  __tablename__ = "comments"
  id:Mapped[int] = mapped_column(Integer, primary_key=True)
  user_id:Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
  post_id:Mapped[int] = mapped_column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), index=True)
  body:Mapped[str] = mapped_column(Text, nullable=False)

  user: Mapped["User"] = relationship(back_populates="comments")
  post: Mapped["Post"] = relationship(back_populates="comments")




  