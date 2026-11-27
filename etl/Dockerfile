FROM python:3.12-slim
WORKDIR /etl
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY etl.py .
ENV DATA_DIR=/etl/data
CMD ["python", "etl.py"]