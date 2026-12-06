FROM python:3.12-slim
WORKDIR /app
RUN pip install requests
COPY worker.py .
CMD ["python","-u","worker.py"]
