from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from openai import OpenAI  # Updated import
import PyPDF2
import requests
from bs4 import BeautifulSoup
import json
from datetime import datetime
import uuid
import os

app = FastAPI()

# CORS configuration - allows all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins in development
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize OpenAI client with your API key
# IMPORTANT: Replace with your actual OpenAI API key
OPENAI_API_KEY = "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"  # <-- PASTE YOUR KEY HERE
client = OpenAI(api_key=OPENAI_API_KEY)

class ScanResponse(BaseModel):
    scan_id: str
    vendor_name: str
    overall_risk: str  # LOW, MEDIUM, HIGH, CRITICAL
    confidence_score: int  # 0-100
    red_flags: list
    green_flags: list
    summary: str
    fda_status: str
    report_url: str

# Healthcare AI Safety Criteria (ECRI/CHAI based)
RISK_CRITERIA = """
1. Does the vendor disclose training data sources?
2. Is there evidence of clinical validation?
3. Are limitations explicitly stated?
4. Is there a human oversight mechanism?
5. Does it comply with HIPAA/regulations?
6. Is there a feedback loop for errors?
7. Is it FDA cleared? If so, for what?
8. Are there published bias/disparity analyses?
"""

def extract_text_from_url(url: str) -> str:
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        response = requests.get(url, timeout=10, headers=headers)
        soup = BeautifulSoup(response.text, 'html.parser')
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        text = ' '.join(soup.stripped_strings)[:15000]  # Limit context
        return text
    except Exception as e:
        return f"Error extracting URL: {str(e)}"

def extract_text_from_pdf(file) -> str:
    try:
        reader = PyPDF2.PdfReader(file.file)
        text = ''
        for page in reader.pages[:10]:  # First 10 pages only
            text += page.extract_text() + ' '
        return text[:15000]  # Limit context
    except Exception as e:
        return f"Error extracting PDF: {str(e)}"

def analyze_with_gpt(content: str) -> dict:
    prompt = f"""
    You are a healthcare AI safety auditor. Analyze this vendor's information against these criteria:
    {RISK_CRITERIA}
    
    Content to analyze:
    {content[:12000]}
    
    Return JSON ONLY with these exact fields:
    - vendor_name (string)
    - overall_risk (string: LOW, MEDIUM, HIGH, or CRITICAL)
    - confidence_score (integer 0-100)
    - red_flags (array of strings, max 5 items)
    - green_flags (array of strings, max 5 items)
    - summary (string, one sentence)
    - fda_status (string: CLEARED, NOT_CLEARED, or UNCLEAR)
    
    Return ONLY the JSON object, no other text.
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",  # Using gpt-3.5-turbo for broader access (change to gpt-4 if you have access)
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            response_format={"type": "json_object"}
        )
        
        result = json.loads(response.choices[0].message.content)
        return result
    
    except Exception as e:
        # Return a fallback response if API fails
        return {
            "vendor_name": "Unknown Vendor",
            "overall_risk": "MEDIUM",
            "confidence_score": 50,
            "red_flags": [f"Analysis failed: {str(e)[:100]}"],
            "green_flags": [],
            "summary": "Unable to complete full analysis due to API error",
            "fda_status": "UNCLEAR"
        }

@app.post("/api/scan/url", response_model=ScanResponse)
async def scan_url(url: str = Form(...)):
    try:
        content = extract_text_from_url(url)
        result = analyze_with_gpt(content)
        
        scan_id = str(uuid.uuid4())
        
        return ScanResponse(
            scan_id=scan_id,
            vendor_name=result.get("vendor_name", "Unknown"),
            overall_risk=result.get("overall_risk", "MEDIUM"),
            confidence_score=result.get("confidence_score", 50),
            red_flags=result.get("red_flags", []),
            green_flags=result.get("green_flags", []),
            summary=result.get("summary", "Analysis completed"),
            fda_status=result.get("fda_status", "UNCLEAR"),
            report_url=f"/reports/{scan_id}"
        )
    except Exception as e:
        return ScanResponse(
            scan_id=str(uuid.uuid4()),
            vendor_name="Error",
            overall_risk="MEDIUM",
            confidence_score=0,
            red_flags=[f"Server error: {str(e)[:100]}"],
            green_flags=[],
            summary="Error processing request",
            fda_status="UNCLEAR",
            report_url=""
        )

@app.post("/api/scan/pdf", response_model=ScanResponse)
async def scan_pdf(file: UploadFile = File(...)):
    try:
        content = extract_text_from_pdf(file)
        result = analyze_with_gpt(content)
        
        scan_id = str(uuid.uuid4())
        
        return ScanResponse(
            scan_id=scan_id,
            vendor_name=result.get("vendor_name", "Unknown"),
            overall_risk=result.get("overall_risk", "MEDIUM"),
            confidence_score=result.get("confidence_score", 50),
            red_flags=result.get("red_flags", []),
            green_flags=result.get("green_flags", []),
            summary=result.get("summary", "Analysis completed"),
            fda_status=result.get("fda_status", "UNCLEAR"),
            report_url=f"/reports/{scan_id}"
        )
    except Exception as e:
        return ScanResponse(
            scan_id=str(uuid.uuid4()),
            vendor_name="Error",
            overall_risk="MEDIUM",
            confidence_score=0,
            red_flags=[f"Error processing PDF: {str(e)[:100]}"],
            green_flags=[],
            summary="Error processing PDF",
            fda_status="UNCLEAR",
            report_url=""
        )

@app.get("/api/scan/{scan_id}")
async def get_scan(scan_id: str):
    # In a real app, you would retrieve from database
    return {"scan_id": scan_id, "status": "completed", "message": "Scan results ready"}

@app.get("/")
async def root():
    return {"message": "Guardrail API is running", "status": "healthy"}

@app.get("/health")
async def health_check():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}