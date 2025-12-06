from app.controllers.llm_controller import app
import uvicorn
import os
from dotenv import load_dotenv

load_dotenv() 

if not os.path.exists('uploads'):
    os.makedirs('uploads')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8000))
    
    print(f"Server is starting on http://localhost:{port}")
    
    uvicorn.run(
        "app.controllers.llm_controller:app", 
        host="0.0.0.0", 
        port=port, 
        reload=True,
        log_level="info"
    )