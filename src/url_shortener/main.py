import uvicorn


def main() -> None:
    uvicorn.run("url_shortener.app:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    main()
