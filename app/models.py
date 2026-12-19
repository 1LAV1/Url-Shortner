from database import Base
from sqlalchemy import Column,Integer,String,Boolean,ForeignKey,Text,text
from sqlalchemy.sql.sqltypes import TIMESTAMP
from sqlalchemy.orm import relationship


class Users(Base):
    __tablename__="users"


    id =Column(Integer,primary_key=True,nullable=False)
    username=Column(String,nullable=False,unique=True)
    password_hash=Column(String,nullable=False)
    created_at=Column(TIMESTAMP(timezone=True),
                      nullable=False,server_default=text('now()'))
    urls = relationship("Urls", back_populates="user")


class Urls(Base):
    __tablename__="urls"


    id=Column(Integer,nullable=False,primary_key=True)
    original_url=Column(Text,nullable=False)
    short_code=Column(String,unique=True,nullable=False)
    user_id=Column(Integer,ForeignKey("users.id",ondelete="SET NULL"),nullable=True)
    created_at=Column(TIMESTAMP(timezone=True),
                      nullable=False,server_default=text('now()'))
    last_clicked_at = Column(TIMESTAMP(timezone=True), 
                      nullable=True)
    
    is_active = Column(
    Boolean,
    nullable=False,
    server_default=text("true")
    )
    expiration_date=Column(TIMESTAMP(timezone=True),nullable=True)
    user = relationship("Users", back_populates="urls")
    clicks = relationship("UrlClick", back_populates="url")
    click_count = Column(Integer, nullable=False, server_default=text("0"))

class UrlClick(Base):
    __tablename__="url_clicks"

    id=Column(Integer,nullable=False,primary_key=True)
    url_id=Column(Integer,ForeignKey("urls.id",ondelete="CASCADE"),nullable=False)
    clicked_at=Column(TIMESTAMP(timezone=True),
                      nullable=False,server_default=text('now()'))
    referrer=Column(String,nullable=True)
    user_agent=Column(String,nullable=True)
    url = relationship("Urls", back_populates="clicks")
    
    
    
