FROM python:3.13-slim
WORKDIR /app
COPY geometry.py judge.py server.py ./
USER 65534:65534
EXPOSE 31337
CMD ["python", "-B", "-u", "server.py", "--tcp"]
