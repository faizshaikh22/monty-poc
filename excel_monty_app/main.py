from fastapi import FastAPI, UploadFile, File, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import shutil
import os
import uuid
from .agent import run_agent

app = FastAPI()

# Mount static files
app.mount("/static", StaticFiles(directory="excel_monty_app/static"), name="static")

UPLOAD_DIR = "excel_monty_app/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.get("/")
async def get():
    return HTMLResponse(content=open("excel_monty_app/static/index.html", "r").read())

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    # Sanitize filename
    safe_filename = os.path.basename(file.filename)
    filename = f"{uuid.uuid4()}_{safe_filename}"
    filepath = os.path.join(UPLOAD_DIR, filename)
    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return JSONResponse({"filename": filename, "filepath": filepath})

@app.websocket("/ws/run/{filename}")
async def websocket_endpoint(websocket: WebSocket, filename: str):
    await websocket.accept()

    # Sanitize filename
    safe_filename = os.path.basename(filename)
    filepath = os.path.join(UPLOAD_DIR, safe_filename)

    # Prevent path traversal check
    if not os.path.abspath(filepath).startswith(os.path.abspath(UPLOAD_DIR)):
         await websocket.send_json({"type": "error", "content": "Invalid filename"})
         await websocket.close()
         return

    if not os.path.exists(filepath):
        await websocket.send_json({"type": "error", "content": "File not found"})
        await websocket.close()
        return

    try:
        while True:
            data = await websocket.receive_text()
            # Expecting just the question string or JSON with "question"
            # For simplicity, treat as question string
            question = data

            await websocket.send_json({"type": "log", "content": f"Processing question: {question}"})

            async for event in run_agent(filepath, question):
                await websocket.send_json(event)

            await websocket.send_json({"type": "done", "content": "Analysis complete."})

    except WebSocketDisconnect:
        print("Client disconnected")
    except Exception as e:
        await websocket.send_json({"type": "error", "content": str(e)})
