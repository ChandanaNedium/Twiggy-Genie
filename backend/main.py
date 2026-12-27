from contextlib import asynccontextmanager
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import Base, engine, SessionLocal
import models
from seed import seed_database
from routes.users import router as users_router
from routes.restaurants import router as restaurants_router
from routes.cart import router as cart_router
from routes.orders import router as orders_router
from routes.agent import router as agent_router

Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db = SessionLocal()
    try:
        if db.query(models.Restaurant).count() == 0:
            seed_database()
    finally:
        db.close()
    yield


app = FastAPI(
    title='Twiggy Genie Commerce API',
    description='Safe AI-powered food ordering platform',
    version='2.0.0',
    lifespan=lifespan,
)
origins = ['http://localhost:5173', 'http://127.0.0.1:5173'] + [
    x.strip() for x in os.getenv('CORS_ORIGINS', '').split(',') if x.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r'^https://.*\.vercel\.app$',
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)
for r in (users_router, restaurants_router, cart_router, orders_router, agent_router):
    app.include_router(r)


@app.get('/')
def home():
    return {
        'message': 'Welcome to Twiggy Genie API',
        'docs': '/docs',
        'health': '/health',
        'mcp': 'Run python mcp_server.py for Streamable HTTP MCP at /mcp',
    }


@app.get('/health')
def health():
    return {'status': 'healthy'}
