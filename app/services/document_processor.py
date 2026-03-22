import os
import asyncio
from typing import Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.models import Document, DocumentStatus
from app.config import settings


async def process_document(document_id: str, db: AsyncSession):
    from app.database import AsyncSessionLocal
    
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalar_one_or_none()
        
        if not document:
            return
        
        try:
            document.status = DocumentStatus.PROCESSING
            await session.commit()
            
            extracted_text = await extract_text(document.file_path, document.file_type)
            document.extracted_text = extracted_text
            
            structured_data = await extract_structured_data(document.file_path, document.file_type)
            document.structured_data = structured_data
            
            document.status = DocumentStatus.COMPLETED
            document.processed_at = datetime.utcnow()
            
        except Exception as e:
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)
        
        await session.commit()


async def extract_text(file_path: str, file_type) -> str:
    if file_type.value == "pdf":
        return await extract_text_from_pdf(file_path)
    elif file_type.value in ["docx"]:
        return await extract_text_from_docx(file_path)
    elif file_type.value in ["xlsx", "xls"]:
        return await extract_text_from_excel(file_path)
    elif file_type.value == "csv":
        return await extract_text_from_csv(file_path)
    elif file_type.value == "txt":
        return await extract_text_from_txt(file_path)
    else:
        return ""


async def extract_text_from_pdf(file_path: str) -> str:
    from pypdf import PdfReader
    
    text_parts = []
    reader = PdfReader(file_path)
    
    for page in reader.pages:
        text = page.extract_text()
        if text:
            text_parts.append(text)
    
    return "\n\n".join(text_parts)


async def extract_text_from_docx(file_path: str) -> str:
    from docx import Document as DocxDocument
    
    doc = DocxDocument(file_path)
    text_parts = []
    
    for para in doc.paragraphs:
        if para.text:
            text_parts.append(para.text)
    
    for table in doc.tables:
        for row in table.rows:
            row_text = [cell.text for cell in row.cells]
            text_parts.append(" | ".join(row_text))
    
    return "\n".join(text_parts)


async def extract_text_from_excel(file_path: str) -> str:
    import pandas as pd
    
    text_parts = []
    
    if file_path.endswith(".xlsx"):
        excel_file = pd.ExcelFile(file_path, engine="openpyxl")
    else:
        excel_file = pd.ExcelFile(file_path, engine="xlrd")
    
    for sheet_name in excel_file.sheet_names:
        df = pd.read_excel(excel_file, sheet_name=sheet_name)
        text_parts.append(f"=== Sheet: {sheet_name} ===")
        text_parts.append(df.to_string())
        text_parts.append("")
    
    return "\n\n".join(text_parts)


async def extract_text_from_csv(file_path: str) -> str:
    import pandas as pd
    
    df = pd.read_csv(file_path)
    return df.to_string()


async def extract_text_from_txt(file_path: str) -> str:
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


async def extract_structured_data(file_path: str, file_type) -> dict:
    structured = {
        "type": file_type.value,
        "tables": [],
        "key_values": {}
    }
    
    if file_type.value in ["xlsx", "xls", "csv"]:
        import pandas as pd
        
        if file_type.value == "csv":
            df = pd.read_csv(file_path)
            tables = [{"name": "data", "columns": list(df.columns), "row_count": len(df)}]
        else:
            excel_file = pd.ExcelFile(file_path, engine="openpyxl" if file_type.value == "xlsx" else "xlrd")
            tables = []
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(excel_file, sheet_name=sheet_name)
                tables.append({
                    "name": sheet_name,
                    "columns": list(df.columns),
                    "row_count": len(df)
                })
        
        structured["tables"] = tables
    
    return structured
