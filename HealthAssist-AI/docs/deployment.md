# Deployment Guide

## Local Deployment
1. Ensure `requirements.txt` is installed.
2. Set `GOOGLE_API_KEY` in `.env`.
3. Run `streamlit run app.py`.

## Docker Deployment (Recommended)

Create a `Dockerfile` in the root:
```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0"]
```

Build and run:
```bash
docker build -t medibridge-ai .
docker run -p 8501:8501 --env GOOGLE_API_KEY=your_key medibridge-ai
```

## Streamlit Community Cloud
1. Push repository to GitHub.
2. Link repository to Streamlit Cloud.
3. Add `GOOGLE_API_KEY` to the Streamlit Secrets manager.
4. Deploy `app.py`.
