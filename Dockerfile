FROM python:3.14
WORKDIR /main
COPY . .
RUN pip install -r requirements.txt 
RUN mkdir -p /app/Archive /app/Errors /app/temp
ENV DISPLAY=host.docker.internal:0.0
CMD ["python", "main.py"]
