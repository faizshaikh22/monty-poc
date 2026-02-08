FROM python:3.12-slim

WORKDIR /app

COPY excel_monty_app/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY excel_monty_app /app/excel_monty_app

# Create uploads directory inside container
RUN mkdir -p /app/excel_monty_app/uploads

EXPOSE 8000

CMD ["uvicorn", "excel_monty_app.main:app", "--host", "0.0.0.0", "--port", "8000"]
