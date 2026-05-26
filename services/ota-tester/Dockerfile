FROM python:3.12-slim

WORKDIR /app

COPY services/ota-tester/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY services/ota-tester/main.py /app/main.py

EXPOSE 5100
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "5100"]
