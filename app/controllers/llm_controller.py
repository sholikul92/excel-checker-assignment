import os
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel
from app.services.assessment_service import generate_assignment_logic, handle_assessment_submission
from app.clients.gemini_client import get_gemini_client

app = FastAPI(title="Excel Grading Engine API", version="1.0")

UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'xlsx'}

class GenerateInput(BaseModel):
    topic: str = "VLOOKUP"
    level: str = "Basic"

def allowed_file(filename: str):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def check_gemini_client(client = Depends(get_gemini_client)):
    if not client:
        raise HTTPException(status_code=500, detail="Gemini Client not initialized. Check GEMINI_API_KEY.")
    return client

@app.get("/")
async def home_route():
    return {"message": "Excel Assessment Engine POC Running! Access /docs for Swagger UI."}

@app.post("/api/generate_assignment", status_code=201)
async def generate_assignment_route(input_data: GenerateInput, gemini_client = Depends(check_gemini_client)):
    assignment_data, error = generate_assignment_logic(input_data.topic, input_data.level)
    
    if error:
        raise HTTPException(status_code=500, detail=error)

    return {
        "status": "success",
        "assignment_id": assignment_data['assignment_id'],
        "problem_description": assignment_data['problem_description'],
        "lookup_instruction": assignment_data['lookup_instruction'],
        "download_url": f"/api/download_template/{assignment_data['assignment_id']}"
    }

@app.get("/api/download_template/{assignment_id}")
async def download_template_route(assignment_id: str):
    template_path = os.path.join(UPLOAD_FOLDER, f"{assignment_id}_template.xlsx")
    
    if os.path.exists(template_path):
        return FileResponse(
            path=template_path,
            filename=f"assignment_{assignment_id}.xlsx",
            media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
    raise HTTPException(status_code=404, detail="Template not found.")


@app.post("/api/submit_assignment/{assignment_id}")
async def upload_file_route(assignment_id: str, file: UploadFile = File(...)):
    if not allowed_file(file.filename):
        raise HTTPException(status_code=400, detail="File type not allowed. Must be .xlsx.")
    
    file_path = None
    try:
        filename = f"{assignment_id}_student_submission.xlsx"
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        
        with open(file_path, 'wb') as buffer:
            shutil.copyfileobj(file.file, buffer)

        analysis_result, error = handle_assessment_submission(assignment_id, file_path)
        
        if error:
            raise HTTPException(status_code=404, detail=error)

        return {
            "status": "success",
            "score": analysis_result['skor'],
            "feedback": analysis_result['umpan_balik'],
            "assignment_id": assignment_id
        }

    except HTTPException:
        raise
    except Exception as e:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Server error during submission processing: {e}")