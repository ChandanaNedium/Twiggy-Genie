from pathlib import Path
import json
from database import engine,SessionLocal,Base
from models import Restaurant,Dish
DATA=Path(__file__).parent/'data'
Base.metadata.create_all(bind=engine)
def seed_database():
 db=SessionLocal()
 try:
  for x in json.load(open(DATA/'restaurants.json',encoding='utf-8')):db.merge(Restaurant(**x))
  db.commit()
  for x in json.load(open(DATA/'dishes.json',encoding='utf-8')):db.merge(Dish(**x))
  db.commit();print(f"Imported {db.query(Restaurant).count()} restaurants and {db.query(Dish).count()} dishes")
 finally:db.close()
if __name__=='__main__':seed_database()
