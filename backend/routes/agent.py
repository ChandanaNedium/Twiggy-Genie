import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from database import get_db
from models import User
from auth import get_current_user
from schemas import ChatRequest
from services.agent import handle_chat

router = APIRouter(prefix='/api', tags=['Genie agent'])


@router.post('/chat')
def chat(p: ChatRequest, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    return handle_chat(db, u, p.message)


@router.get('/chat/stream')
def chat_stream(message: str, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    result = handle_chat(db, u, message)

    async def events():
        for i in range(0, len(result['reply']), 24):
            yield 'data: ' + json.dumps({'delta': result['reply'][i:i + 24]}) + '\n\n'
        yield 'data: ' + json.dumps({
            'done': True,
            'cart': result['cart'],
            'tool_trace': result['tool_trace'],
            'items': result['items'],
            'needs_confirmation': result['needs_confirmation'],
            'quick_replies': result.get('quick_replies', []),
        }) + '\n\n'

    return StreamingResponse(
        events(),
        media_type='text/event-stream',
        headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'},
    )
