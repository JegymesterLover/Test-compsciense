FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir paho-mqtt==2.1.0 mysql-connector-python==9.4.0
COPY collector.py .
CMD ["python", "-u", "collector.py"]
