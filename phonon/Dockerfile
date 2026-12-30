FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY normalize.py formulas.py dictionary.txt server.py start.py ./
# Published images contain the full model here, local builds only its description.
COPY model/ ./model/
CMD ["python", "start.py"]
