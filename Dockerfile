# 1. Lightweight official Python 3.12 base image lo (fast & stable)
FROM python:3.12-slim

# 2. Container ke andar /app folder ko working directory banao
WORKDIR /app

# 3. Pehle sirf requirements copy karke install karo (Docker caching ke liye)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# 4. Ab sirf apna application code copy karo
COPY app.py guardrails.py ./

# 5. Document karo ki app port 8000 par chalega
EXPOSE 8000

# 6. Server start karo (0.0.0.0 zaroori hai taaki container ke bahar se access ho sake)
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]