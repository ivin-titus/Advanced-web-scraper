import os
import traceback

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from scraper_utils import (
    scrape_archive_docs,
    scrape_by_class,
    scrape_by_element,
    scrape_by_id,
    scrape_links,
)

app = FastAPI()

# CORS configuration
origins = [
    "https://ws.abinthomas.dev",
    "https://ws-ui-ten.vercel.app",
    "https://wsapi.abinthomas.dev",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {"message": "Web Scraping API is running"}


@app.get("/scrape-element")
def scrape_element(url: str, element: str):
    try:
        return scrape_by_element(url, element)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/scrape-hiddenlinks")
def scrape_hidden_links(url: str):
    try:
        _dir = os.getcwd()
        file_path = f"{_dir}/Results/hiddenlinks.txt"
        if os.path.exists(file_path):
            os.remove(file_path)
            open(file_path, "w").close()

        scrape_links(url, output_file=file_path)
        return FileResponse(
            file_path,
            media_type="application/octet-stream",
            filename="hiddenlinks.txt",
        )
    except Exception as e:
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/confi-doc")
def scrape_confidential(url: str):
    try:
        _dir = os.getcwd()
        file_path = f"{_dir}/Results/links.txt"
        if os.path.exists(file_path):
            os.remove(file_path)
            open(file_path, "w").close()

        scrape_archive_docs(url, output_file=file_path)
        return FileResponse(
            file_path,
            media_type="application/octet-stream",
            filename="documentlinks.txt",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/scrape-class")
def scrape_class(url: str, _class: str):
    try:
        return scrape_by_class(url, _class)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/scrape-id")
def scrape_id(url: str, _id: str):
    try:
        return scrape_by_id(url, _id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
